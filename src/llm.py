"""Minimal LLM client: River (OpenAI-compatible) first; Gemini/Anthropic slots later.

Stdlib only. Keys are read from ../../river-keys (outside the repo) and never printed.
Responses are cached on disk by request hash so reruns are free and reproducible.
"""
from __future__ import annotations

import hashlib
import http.client
import json
import os
import random
import re
import threading
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KEYS_DIR = Path(os.environ.get("RIVER_KEYS_DIR", ROOT.parent / "river-keys"))
CACHE_DIR = ROOT / "cache" / "llm"
RIVER_BASE = "https://api.river.ai/v1"
NVIDIA_BASE = "https://integrate.api.nvidia.com/v1"  # build.nvidia.com free tier (~40 RPM, queued)


def load_river_keys() -> list[tuple[str, str]]:
    """Return [(label, key)], team account first, then the personal accounts in order."""
    found = []
    for p in KEYS_DIR.glob("river_env*"):
        m = re.search(r"RIVER_API_KEY\s*=\s*['\"]?([^'\"\s]+)", p.read_text())
        if m:
            label = p.name.replace("river_env", "").lstrip("_") or "acc1"
            found.append((label, m.group(1)))
    order = lambda lk: (0, 0) if lk[0] == "team" else (1, int(re.sub(r"\D", "", lk[0]) or 0))
    return sorted(found, key=order)


def load_nvidia_keys() -> list[tuple[str, str]]:
    found = []
    only = [x for x in os.environ.get("NVIDIA_KEYS", "").split(",") if x]  # e.g. nvidia_env,nvidia_env_3
    for p in sorted(KEYS_DIR.glob("nvidia_env*")):
        if only and p.name not in only:
            continue
        m = re.search(r"NVIDIA_API_KEY\s*=\s*['\"]?([^'\"\s]+)", p.read_text())
        if m:
            found.append((p.name, m.group(1)))
    return found


class KeyPool:
    """Sticky key choice; a key is dropped for the session on 401/402/403 (dead or out of credit)."""

    def __init__(self, keys):
        self.keys = list(keys)
        self.dead: set[str] = set()
        self.i = 0
        self.lock = threading.Lock()

    def current(self):
        with self.lock:
            live = [k for k in self.keys if k[0] not in self.dead]
            if not live:
                raise RuntimeError("all River keys exhausted")
            return live[self.i % len(live)]

    def rotate(self):
        with self.lock:
            self.i += 1

    def kill(self, label, why):
        with self.lock:
            if label not in self.dead:
                self.dead.add(label)
                print(f"[keys] dropping {label}: {why}", flush=True)


def _post(url, key, body, timeout):
    req = urllib.request.Request(
        url, data=json.dumps(body).encode(), method="POST",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def _get(url, key, timeout=30):
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {key}"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


class River:
    """OpenAI-compatible chat endpoint. Also used for NVIDIA (base=NVIDIA_BASE, name='nvidia')."""

    def __init__(self, keys=None, base=RIVER_BASE, name="river", slow429=False):
        self.pool = KeyPool(keys or load_river_keys())
        self.base, self.name = base, name
        self.slow429 = slow429  # single key behind a shared upstream: back off for minutes, not seconds

    def models(self):
        label, key = self.pool.current()
        return [m["id"] for m in _get(f"{self.base}/models", key)["data"]]

    def chat(self, model, messages, temperature=0.0, max_tokens=4096, timeout=300,
             retries=12, cache=True, **extra) -> dict:
        body = {"model": model, "messages": messages, "temperature": temperature,
                "max_tokens": max_tokens, **extra}
        h = hashlib.sha256(json.dumps([self.name, body], sort_keys=True).encode()).hexdigest()
        path = CACHE_DIR / h[:2] / f"{h}.json"
        if cache and path.exists():
            return json.loads(path.read_text())
        last = None
        for attempt in range(retries):
            if self.slow429:  # NVIDIA: limits are per key, so spread calls across all keys
                self.pool.rotate()
            label, key = self.pool.current()
            t0 = time.time()
            try:
                r = _post(f"{self.base}/chat/completions", key, body, timeout)
                if self.slow429:
                    print(f"[nv] {label} ok {time.time() - t0:.0f}s", file=sys.stderr, flush=True)
                out = {"text": r["choices"][0]["message"].get("content") or "",
                       "finish": r["choices"][0].get("finish_reason"),
                       "usage": r.get("usage", {}), "model": r.get("model", model)}
                if cache:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(json.dumps(out))
                return out
            except urllib.error.HTTPError as e:
                msg = e.read()[:300].decode(errors="replace")
                last = f"HTTP {e.code}: {msg}"
                if e.code in (401, 402, 403):
                    self.pool.kill(label, f"HTTP {e.code}")
                    continue
                if e.code == 429:
                    if self.slow429:
                        print(f"[nv] {label} 429 attempt {attempt}", file=sys.stderr, flush=True)
                    self.pool.rotate()  # River limits are per account per model: try the next key
                    time.sleep(min(120, 10 * 2 ** attempt) * (0.5 + random.random()) if self.slow429
                               else 1 + random.random() * (attempt + 1))
                    continue
                if e.code >= 500:
                    time.sleep(min(60, 2 ** attempt + random.random()))
                    continue
                raise RuntimeError(last) from None
            except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException, json.JSONDecodeError) as e:
                last = repr(e)
                if self.slow429:
                    print(f"[nv] {label} {type(e).__name__} after {time.time() - t0:.0f}s", file=sys.stderr, flush=True)
                time.sleep(min(60, 2 ** attempt + random.random()))
        raise RuntimeError(f"{self.name} call failed after {retries} tries: {last}")


DROID_CWD = Path(os.environ.get("DROID_CWD", ROOT / "cache" / "droid-empty"))


class Droid:
    """Factory `droid exec` as a provider. Runs read-only in an empty folder with one harmless tool,
    so the model cannot read the project. Not a raw model call: Factory adds its own system prompt
    (~2.5-3.5k tokens), and temperature/seed can't be set. Use as its own labelled provider."""

    def chat(self, model, messages, temperature=0.0, max_tokens=None, timeout=600, retries=4,
             cache=True, reasoning=None, **extra) -> dict:
        import subprocess
        import tempfile
        sys_txt = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
        user = "\n\n".join(m["content"] for m in messages if m["role"] != "system")
        key = {"model": model, "sys": sys_txt, "user": user, "reasoning": reasoning,
               "seed": extra.get("seed")}
        h = hashlib.sha256(json.dumps(["droid", key], sort_keys=True).encode()).hexdigest()
        path = CACHE_DIR / h[:2] / f"{h}.json"
        if cache and path.exists():
            return json.loads(path.read_text())
        DROID_CWD.mkdir(parents=True, exist_ok=True)
        last, waits, attempt = None, 0, -1
        while attempt + 1 < retries:
            attempt += 1
            with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
                f.write(user)
                pf = f.name
            cmd = ["droid", "exec", "-m", model, "--only-tools", "TodoWrite", "-o", "json", "-f", pf,
                   "--cwd", str(DROID_CWD)]
            if sys_txt:
                cmd += ["--append-system-prompt", sys_txt]
            if reasoning:
                cmd += ["-r", reasoning]
            try:
                p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
                d = json.loads(p.stdout.strip().splitlines()[-1])
            except Exception as e:
                last = repr(e)
                time.sleep(2 ** attempt)
                continue
            finally:
                os.unlink(pf)
            if d.get("is_error"):
                last = str(d.get("result"))[:300]
                m = re.search(r"usage limit \(resets in (?:(\d+)h )?(\d+)\s*min", last)
                if m and waits < 12:  # rolling usage window: wait it out, don't burn an attempt
                    wait = int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + 60 + random.random() * 60
                    print(f"[droid] usage limit, sleeping {wait / 60:.0f} min", flush=True)
                    time.sleep(wait)
                    waits, attempt = waits + 1, attempt - 1
                    continue
                if "402" in last or "subscription" in last.lower():
                    raise RuntimeError(f"droid: no credit/subscription: {last}")
                time.sleep(2 ** attempt + random.random())
                continue
            out = {"text": d.get("result") or "", "finish": "stop", "usage": d.get("usage", {}),
                   "model": f"droid:{model}"}
            if cache:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(out))
            return out
        raise RuntimeError(f"droid {model} failed after {retries} tries: {last}")


class ClaudeCLI:
    """Claude Code `claude -p` on the user's Claude plan (flat fee, usage limits). Our system prompt
    replaces Claude Code's default one and all tools/MCP/settings are off, so this is close to a
    plain API call, but temperature/seed can't be set."""

    def chat(self, model, messages, temperature=0.0, max_tokens=None, timeout=900, retries=4,
             cache=True, reasoning=None, **extra) -> dict:
        import subprocess
        sys_txt = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
        user = "\n\n".join(m["content"] for m in messages if m["role"] != "system")
        key = {"model": model, "sys": sys_txt, "user": user, "reasoning": reasoning,
               "seed": extra.get("seed")}
        h = hashlib.sha256(json.dumps(["claude", key], sort_keys=True).encode()).hexdigest()
        path = CACHE_DIR / h[:2] / f"{h}.json"
        if cache and path.exists():
            return json.loads(path.read_text())
        DROID_CWD.mkdir(parents=True, exist_ok=True)
        cmd = ["claude", "-p", "--model", model, "--tools", "", "--strict-mcp-config", "--setting-sources", "",
               "--no-session-persistence", "--output-format", "json",
               "--system-prompt", sys_txt or "You are a helpful assistant."]
        if reasoning:
            cmd += ["--effort", reasoning]
        last, waits, attempt = None, 0, -1
        while attempt + 1 < retries:
            attempt += 1
            try:
                p = subprocess.run(cmd, input=user, capture_output=True, text=True, timeout=timeout,
                                   cwd=DROID_CWD)
                d = json.loads(p.stdout)
            except Exception as e:
                last = repr(e)
                time.sleep(2 ** attempt)
                continue
            if d.get("is_error") or not d.get("result"):
                last = str(d.get("result") or d)[:400]
                if re.search(r"limit|rate|overloaded|429|529", last, re.I) and waits < 24:
                    print(f"[claude] limit/overload, sleeping 20 min: {last[:120]}", flush=True)
                    time.sleep(1200 + random.random() * 120)
                    waits, attempt = waits + 1, attempt - 1
                    continue
                time.sleep(2 ** attempt + random.random())
                continue
            out = {"text": d["result"], "finish": "stop", "usage": d.get("usage", {}),
                   "model": f"claude:{model}"}
            if cache:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(out))
            return out
        raise RuntimeError(f"claude {model} failed after {retries} tries: {last}")


class Codex:
    """OpenAI `codex exec` on a ChatGPT plan (flat fee, 5h/weekly limits). Same caveats as Droid:
    an agent wrapper with its own system prompt, no temperature/seed. Runs read-only in an empty
    folder with user config, MCP apps and browser/computer tools off. System text is prepended
    to the prompt (codex exec has no append-system-prompt flag)."""

    def chat(self, model, messages, temperature=0.0, max_tokens=None, timeout=900, retries=4,
             cache=True, reasoning=None, **extra) -> dict:
        import subprocess
        import tempfile
        sys_txt = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
        user = "\n\n".join(m["content"] for m in messages if m["role"] != "system")
        key = {"model": model, "sys": sys_txt, "user": user, "reasoning": reasoning,
               "seed": extra.get("seed")}
        h = hashlib.sha256(json.dumps(["codex", key], sort_keys=True).encode()).hexdigest()
        path = CACHE_DIR / h[:2] / f"{h}.json"
        if cache and path.exists():
            return json.loads(path.read_text())
        DROID_CWD.mkdir(parents=True, exist_ok=True)
        prompt = (sys_txt + "\n\n" if sys_txt else "") + user + \
            "\n\nAnswer directly in your reply. Do not run commands or read files."
        last, waits, attempt = None, 0, -1
        while attempt + 1 < retries:
            attempt += 1
            with tempfile.NamedTemporaryFile("r", suffix=".txt", delete=False) as f:
                of = f.name
            cmd = ["codex", "exec", "-m", model, "-s", "read-only", "--skip-git-repo-check", "--ephemeral",
                   "--ignore-user-config", "--json", "-C", str(DROID_CWD), "-o", of,
                   "--disable", "apps", "--disable", "browser_use", "--disable", "computer_use", "-"]
            if reasoning:
                cmd[2:2] = ["-c", f"model_reasoning_effort={reasoning}"]
            try:
                p = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=timeout)
                events = [json.loads(x) for x in p.stdout.splitlines() if x.startswith("{")]
                text = Path(of).read_text().strip()
            except Exception as e:
                last = repr(e)
                time.sleep(2 ** attempt)
                continue
            finally:
                if os.path.exists(of):
                    os.unlink(of)
            done = [e for e in events if e.get("type") == "turn.completed"]
            if not done or not text:
                errs = [str(e.get("message") or e.get("error")) for e in events
                        if e.get("type") in ("error", "turn.failed")]
                last = (" | ".join(errs) or p.stderr[-300:])[:400]
                if "not supported" in last:
                    raise RuntimeError(f"codex: model unavailable on this ChatGPT plan: {last}")
                if re.search(r"usage limit|rate limit|try again", last, re.I) and waits < 24:
                    print(f"[codex] limit hit, sleeping 20 min: {last[:120]}", flush=True)
                    time.sleep(1200 + random.random() * 120)
                    waits, attempt = waits + 1, attempt - 1
                    continue
                time.sleep(2 ** attempt + random.random())
                continue
            out = {"text": text, "finish": "stop", "usage": done[-1].get("usage", {}),
                   "model": f"codex:{model}"}
            if cache:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(out))
            return out
        raise RuntimeError(f"codex {model} failed after {retries} tries: {last}")


class Antigravity:
    """Google Antigravity CLI (`agy -p`) on a Google AI plan. Agent wrapper (~9k-token added prompt),
    no temperature/seed. Runs in auto mode with --sandbox in an empty folder (plan mode made replies
    terse: 3 vs 10 threats on one test); system text is prepended
    to the prompt (no system-prompt flag)."""

    def chat(self, model, messages, temperature=0.0, max_tokens=None, timeout=900, retries=4,
             cache=True, reasoning=None, **extra) -> dict:
        import subprocess
        sys_txt = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
        user = "\n\n".join(m["content"] for m in messages if m["role"] != "system")
        key = {"model": model, "sys": sys_txt, "user": user, "seed": extra.get("seed")}
        mode = os.environ.get("AGY_MODE", "auto")
        if mode != "auto":
            key["mode"] = mode
        h = hashlib.sha256(json.dumps(["agy", key], sort_keys=True).encode()).hexdigest()
        path = CACHE_DIR / h[:2] / f"{h}.json"
        if cache and path.exists():
            return json.loads(path.read_text())
        DROID_CWD.mkdir(parents=True, exist_ok=True)
        prompt = (sys_txt + "\n\n" if sys_txt else "") + user + \
            "\n\nAnswer directly in your reply. Do not run commands, read files or write files."
        agy = os.path.expanduser("~/.local/bin/agy")
        last, waits, attempt = None, 0, -1
        while attempt + 1 < retries:
            attempt += 1
            cmd = [agy, "-p", prompt, "--model", model, "--output-format", "json", "--print-timeout", f"{timeout}s"]
            cmd += ["--mode", mode] + ([] if mode == "plan" else ["--sandbox"])
            try:
                p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 60, cwd=DROID_CWD)
                j = json.loads(p.stdout[p.stdout.index("{"):])
            except Exception as e:
                last = repr(e)[:300] + " " + (locals().get("p") and p.stderr[-200:] or "")
                time.sleep(2 ** attempt)
                continue
            text = (j.get("response") or "").strip()
            if j.get("status") != "SUCCESS" or not text:
                last = json.dumps(j)[:400] + " " + p.stderr[-200:]
                if re.search(r"quota|rate limit|resource.exhausted|429|try again", last, re.I) and waits < 24:
                    print(f"[agy] limit hit, sleeping 20 min: {last[:120]}", flush=True)
                    time.sleep(1200 + random.random() * 120)
                    waits, attempt = waits + 1, attempt - 1
                    continue
                time.sleep(2 ** attempt + random.random())
                continue
            out = {"text": text, "finish": "stop", "usage": j.get("usage", {}), "model": f"agy:{model}"}
            if cache:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(out))
            return out
        raise RuntimeError(f"agy {model} failed after {retries} tries: {last}")


class NebiusGLM:
    """GLM-5.3 gap-fill via Nebius (GLM_VIA=nebius). Reuses calls cached from the original River run first,
    so only missing calls are paid. NEBIUS_DRY=1 counts cache misses without calling. Hard spend cap
    NEBIUS_CAP_USD (default 10) at $1.40/M in, $4.40/M out; running spend in cache/nebius_spend.json."""
    SPEND = ROOT / "cache" / "nebius_spend.json"
    LOG = ROOT / "logs" / "nebius_requests.jsonl"

    def __init__(self):
        # also works for the HF router: NEBIUS_BASE=https://router.huggingface.co/v1,
        # NEBIUS_MODEL=zai-org/GLM-5.3:<provider>, GLM_KEYFILE=hf_env, GLM_PRICE=<in $/M>,<out $/M>
        self.PRICE_IN, self.PRICE_OUT = (float(x) * 1e-6 for x in os.environ.get("GLM_PRICE", "1.40,4.40").split(","))
        self.keyfile = os.environ.get("GLM_KEYFILE", "nebius_env")
        self.lock = threading.Lock()
        self.client = None
        self.cap = float(os.environ.get("NEBIUS_CAP_USD", "10"))
        self.remote = os.environ.get("NEBIUS_MODEL", "zai-org/GLM-5.3")
        self.base = os.environ.get("NEBIUS_BASE", "https://api.tokenfactory.nebius.com/v1")
        self.reserved = 0.0
        self.inflight = 0
        self.max_calls = int(os.environ.get("NEBIUS_MAX_CALLS", "1000000"))  # paid attempts, all runs together

    def _spent(self):
        return json.loads(self.SPEND.read_text()) if self.SPEND.exists() else {"usd": 0.0, "calls": 0, "in": 0, "out": 0}

    def chat(self, model, messages, temperature=0.0, max_tokens=4096, **extra):
        extra.pop("timeout", None), extra.pop("retries", None), extra.pop("cache", None)
        body = {"model": model, "messages": messages, "temperature": temperature, "max_tokens": max_tokens, **extra}
        h = hashlib.sha256(json.dumps(["river", body], sort_keys=True).encode()).hexdigest()
        old = CACHE_DIR / h[:2] / f"{h}.json"
        if old.exists():
            print("[nebius] cached (original run)", file=sys.stderr, flush=True)
            return json.loads(old.read_text())
        hn = hashlib.sha256(json.dumps(["nebius", self.remote, body], sort_keys=True).encode()).hexdigest()
        mine = CACHE_DIR / hn[:2] / f"{hn}.json"
        if mine.exists():
            print("[nebius] cached (paid earlier)", file=sys.stderr, flush=True)
            return json.loads(mine.read_text())
        if os.environ.get("NEBIUS_DRY"):
            print("[nebius] MISS", file=sys.stderr, flush=True)
            raise RuntimeError("dry run: cache miss")
        # Worst case for this call: every input char a token, plus max_tokens of output. Reserved before the
        # call so parallel calls can never take total spend past the cap; a timed-out attempt is charged at
        # its worst case (the provider may still bill it). Every attempt is logged to logs/nebius_requests.jsonl.
        worst = sum(len(m.get("content") or "") for m in messages) * self.PRICE_IN + max_tokens * self.PRICE_OUT
        if self.client is None:
            with self.lock:
                if self.client is None:
                    m = re.search(r"(?:[A-Z_]+\s*=\s*)?['\"]?([A-Za-z0-9._\-]{20,})", (KEYS_DIR / self.keyfile).read_text())
                    self.client = m.group(1)
        last = None
        for attempt in range(3):
            with self.lock:
                s = self._spent()
                if s["calls"] + self.inflight >= self.max_calls:
                    self._log({"event": "refused_max_calls", "calls": s["calls"], "inflight": self.inflight})
                    raise RuntimeError(f"nebius call limit {self.max_calls} reached")
                if s["usd"] + self.reserved + worst > self.cap:
                    self._log({"event": "refused_cap", "spent": round(s["usd"], 4), "reserved": round(self.reserved, 4),
                               "worst": round(worst, 4)})
                    raise RuntimeError(f"nebius cap ${self.cap}: spent ${s['usd']:.2f} + in flight ${self.reserved:.2f} + this ${worst:.2f}")
                self.reserved += worst
                self.inflight += 1
            body = {"model": self.remote, "messages": messages, "temperature": temperature, "max_tokens": max_tokens, **extra}
            t0, rec, cost, out = time.time(), {"attempt": attempt, "max_tokens": max_tokens}, 0.0, None
            try:
                r = _post(f"{self.base}/chat/completions", self.client, body, 900)
                u = r.get("usage") or {}
                pin, pout = u.get("prompt_tokens", 0) or 0, u.get("completion_tokens", 0) or 0
                cost = pin * self.PRICE_IN + pout * self.PRICE_OUT
                out = {"text": r["choices"][0]["message"].get("content") or "", "finish": r["choices"][0].get("finish_reason"),
                       "usage": u, "model": r.get("model", self.remote)}
                rec.update(event="ok", in_tok=pin, out_tok=pout, finish=out["finish"], text_chars=len(out["text"]))
            except urllib.error.HTTPError as e:
                last = f"HTTP {e.code}: {e.read()[:200].decode(errors='replace')}"
                rec.update(event="http_error", error=last)  # rejected requests are not billed
            except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException, json.JSONDecodeError) as e:
                last, cost = repr(e), worst
                rec.update(event="net_error", error=last, charged_worst_case=True)
            with self.lock:
                self.reserved -= worst
                self.inflight -= 1
                s = self._spent()
                s["calls"] += 1
                s["usd"] += cost
                if out:
                    s["in"] += rec["in_tok"]
                    s["out"] += rec["out_tok"]
                self.SPEND.write_text(json.dumps(s))
                rec.update(secs=round(time.time() - t0), cost=round(cost, 5), total=round(s["usd"], 4))
                self._log(rec)
            print(f"[nebius] {rec['event']} #{s['calls']} in {rec.get('in_tok', '-')} out {rec.get('out_tok', '-')} "
                  f"cost ${cost:.4f} total ${s['usd']:.4f} / cap ${self.cap}", file=sys.stderr, flush=True)
            if out:
                mine.parent.mkdir(parents=True, exist_ok=True)
                mine.write_text(json.dumps(out))  # own cache key, so reruns are free
                return out
            if rec["event"] == "http_error" and not last.startswith(("HTTP 429", "HTTP 5")):
                raise RuntimeError(last)
            time.sleep(10 * (attempt + 1))
        raise RuntimeError(f"nebius failed after 3 attempts: {last}")

    def _log(self, rec):
        self.LOG.parent.mkdir(exist_ok=True)
        with self.LOG.open("a") as f:
            f.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "model": self.remote, **rec}) + "\n")


KAGGLE_QUEUE = ROOT / "cache" / "kaggle_queue.jsonl"


class KaggleBatch:
    """'kaggle:<proxy model>' -> Kaggle Benchmarks model proxy, run in batches (the proxy is only fully
    usable inside a Kaggle task). A cache miss is queued to cache/kaggle_queue.jsonl and raises; the queue is
    answered on Kaggle by scripts/kaggle_batch_task.py and loaded back with scripts/kaggle_batch.py import.
    Raw API call: no agent wrapper. `reasoning` maps to reasoning_effort."""

    def __init__(self):
        self.lock = threading.Lock()

    @staticmethod
    def key(model, messages, max_tokens, reasoning, seed):
        return {"model": model, "messages": messages, "max_tokens": max_tokens, "reasoning": reasoning, "seed": seed}

    def chat(self, model, messages, temperature=0.0, max_tokens=4096, reasoning=None, seed=None, **extra) -> dict:
        k = self.key(model, messages, max_tokens, reasoning, seed)
        h = hashlib.sha256(json.dumps(["kaggle", k], sort_keys=True).encode()).hexdigest()
        path = CACHE_DIR / h[:2] / f"{h}.json"
        if path.exists():
            return json.loads(path.read_text())
        with self.lock:
            seen = KAGGLE_QUEUE.exists() and f'"{h}"' in KAGGLE_QUEUE.read_text()
            if not seen:
                with KAGGLE_QUEUE.open("a") as f:
                    f.write(json.dumps({"hash": h, **k}) + "\n")
        raise RuntimeError("queued for Kaggle batch")


class Router:
    """'droid:<model>' -> Droid, 'codex:<model>' -> Codex CLI, 'claude:<model>' -> Claude Code,
    'agy:<model>' -> Antigravity CLI, 'nvidia:<model>' -> NVIDIA free API, anything else -> River."""

    def __init__(self):
        self._river, self._nvidia, self._droid, self._codex, self._claude = None, None, Droid(), Codex(), ClaudeCLI()
        self._agy = Antigravity()

    def chat(self, model, messages, **kw):
        if model.startswith("agy:"):
            return self._agy.chat(model[len("agy:"):], messages, **kw)
        if model.startswith("kaggle:"):
            if getattr(self, "_kaggle", None) is None:
                self._kaggle = KaggleBatch()
            kw.pop("timeout", None), kw.pop("retries", None), kw.pop("cache", None)
            return self._kaggle.chat(model[len("kaggle:"):], messages, **kw)
        if model.startswith("claude:"):
            return self._claude.chat(model[len("claude:"):], messages, **kw)
        if model.startswith("codex:"):
            return self._codex.chat(model[len("codex:"):], messages, **kw)
        if model.startswith("droid:"):
            return self._droid.chat(model[len("droid:"):], messages, **kw)
        if model.startswith("nvidia:"):
            if self._nvidia is None:
                self._nvidia = River(load_nvidia_keys(), base=NVIDIA_BASE, name="nvidia", slow429=True)
            kw.setdefault("timeout", 900)  # free tier queues requests for minutes
            kw.setdefault("retries", 20)
            return self._nvidia.chat(model[len("nvidia:"):], messages, **kw)
        if model == "GLM-5.3" and os.environ.get("GLM_VIA") == "nebius":
            if getattr(self, "_nebius", None) is None:
                self._nebius = NebiusGLM()
            return self._nebius.chat(model, messages, **kw)
        if self._river is None:
            self._river = River()
        return self._river.chat(model, messages, **kw)
