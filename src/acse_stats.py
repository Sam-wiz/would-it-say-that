import json,glob,os,collections,re,statistics as st,sys
D=sys.argv[1]
sysd={}
for f in sorted(glob.glob(f'{D}/*/threat-model.json')):
    try: t=json.load(open(f))
    except Exception as e: print('BAD',f,e); continue
    if isinstance(t,dict): t=t.get('threats') or list(t.values())[0]
    sysd[os.path.basename(os.path.dirname(f))]=t
n=[len(v) for v in sysd.values()]
print('systems',len(sysd),'threats total',sum(n),'per system median',st.median(n),'min',min(n),'max',max(n))
norm=lambda s:re.sub(r'[^a-z ]','',s.lower()).strip()
names=collections.Counter()
for k,v in sysd.items():
    for x in {norm(t.get('threatName','')) for t in v}: names[x]+=1
print('unique threat names',len(names))
print('names appearing in >=5 systems:',sum(1 for c in names.values() if c>=5))
for nm,c in names.most_common(25): print(f'  {c:3d}  {nm}')
# share of each system's threats whose name appears in >=3 other systems
gen=[]
for k,v in sysd.items():
    g=sum(1 for t in v if names[norm(t.get('threatName',''))]>=4)
    gen.append(g/len(v))
print('mean share of a system threats whose exact name recurs in >=3 other systems: %.2f'%st.mean(gen))
cwe=collections.Counter(t.get('cwe') for v in sysd.values() for t in v)
print('top CWEs',cwe.most_common(10))
dirs=[d for d in os.listdir(D) if os.path.isdir(f'{D}/{d}') and not d.startswith('.')]
print('dirs without threat model:',[d for d in dirs if d not in sysd])
