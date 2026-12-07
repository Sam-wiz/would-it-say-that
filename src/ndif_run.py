"""Run the existing judge / validation commands with an NDIF-served open-weight judge, without editing the pipeline.

  NDIF_API_KEY=... python3.12 src/ndif_run.py run.py judge --judge ndif:google/gemma-4-26B-A4B-it --modes strict_v2 \
      --n 20 --glob "diagram/single/droid__*/*.json" --workers 1
  NDIF_SHARD=0/2 ...   # this process takes shard 0 of 2 (NDIF serves a model on 2 replicas, one job each)

Patches Router.chat for models named "ndif:<repo>" (white-box service, free; nnsight remote generation, greedy,
chat template applied locally) and, when NDIF_SHARD=i/n is set, pmap to process every n-th job. Everything
else (prompts, parsing, file layout, resume-by-existing-file) is the unmodified pipeline.
Judge files land in runs/judge/ndif:<repo with / -> __>/<mode>/...
"""
import os
import runpy
import sys
import threading
from pathlib import Path

SRC = Path(__file__).parent
sys.path.insert(0, str(SRC))
import llm  # noqa: E402
import run  # noqa: E402

_models, _lock = {}, threading.Lock()


def ndif_chat(self, model, messages, temperature=0.0, max_tokens=4096, **kw):
    from nnsight.modeling.transformers import TransformersModel
    repo = model[len("ndif:"):]
    with _lock:  # nnsight tracing is not thread-safe
        if repo not in _models:
            _models[repo] = TransformersModel(repo, task="text-generation")
        m = _models[repo]
        text = m.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True,
                                           enable_thinking=False)
        n_in = len(m.tokenizer(text, add_special_tokens=False)["input_ids"])
        with m.generate(text, max_new_tokens=min(max_tokens, 2500), do_sample=False, remote=True):
            out = m.generator.output.save()
        ids = out[0]
        resp = m.tokenizer.decode(ids[n_in:] if len(ids) > n_in else ids, skip_special_tokens=True)
    return {"text": resp, "finish": "stop", "usage": {}, "model": model}


_orig = llm.Router.chat
llm.Router.chat = lambda self, model, messages, **kw: (ndif_chat(self, model, messages, **kw)
                                                      if model.startswith("ndif:") else _orig(self, model, messages, **kw))

if os.environ.get("NDIF_SHARD"):
    i, n = map(int, os.environ["NDIF_SHARD"].split("/"))
    _pmap = run.pmap
    import zlib
    run.pmap = lambda fn, items, workers: _pmap(fn, [x for x in items if zlib.crc32(repr(x).encode()) % n == i], 1)

if __name__ == "__main__":
    script, sys.argv = sys.argv[1], [sys.argv[1]] + sys.argv[2:]
    runpy.run_path(str(SRC / script), run_name="__main__")
