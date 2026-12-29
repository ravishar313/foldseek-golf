"""python3 accuracy/report.py HITS_DIR dir.cla.scope.2.08-stable.txt > summary.json"""
import gzip, sys, hashlib, json, collections
from pathlib import Path
import numpy as np

folder,cla=map(Path,sys.argv[1:])
assert hashlib.sha256(cla.read_bytes()).hexdigest()=='979eceafbc2cb8c50a6549d156d888478a43003e8f9e21e1940d11bcf3d728ca'
def read(file):
    rows=collections.defaultdict(dict)
    for line in gzip.open(folder/(file+'.tsv.gz'),'rt'):
        q,t,s=line.split()
        assert t not in rows[q]
        rows[q][t]=int(s)
    return rows
ours=read('ours')
tiny={q:ts for q,*ts in map(str.split,(folder/'tiny.tsv').read_text().splitlines())}
report={}
for db in ['examples','scop']:
    raw,stock=read(db+'-raw'),read(db+'-default')
    ids=sorted(raw)
    assert len(ids)==(30 if db=='examples' else 284) and all(len(r)==284 for r in raw.values())
    assert all(set(raw[q])==set(ours[q])==set(tiny[q]) and len(tiny[q])==284 for q in ids)
    same=lambda q,t: db=='scop' and t[1:5]==q[1:5]
    def top(q,seq): return [t for t in seq if not same(q,t)]
    pairs=[(top(q,ours[q]),top(q,stock[q])) for q in ids]
    diffs=[(q,t,s,ours[q][t])for q in ids for t,s in raw[q].items()if s!=ours[q][t]]
    report[db]=dict(queries=len(ids),pairs=len(ids)*284,raw_differences=len(diffs),examples=diffs[:4],
        default_hit=sum(bool(b)for a,b in pairs),same_first=sum(a[:1]==b[:1]for a,b in pairs),
        in_top5=sum(bool(b)and b[0]in a[:5]for a,b in pairs),same_top5=sum(len(set(a[:5])&set(b[:5]))for a,b in pairs))
assert set(ids)==set(next(iter(ours.values())))
sf={}
for row in cla.open():
    if row.startswith('#'): continue
    sid,pdb,_,sccs,_,h=row.split()
    if sid in raw:
        assert sid[1:5]==pdb and sid not in sf
        sf[sid]=dict(x.split('=')for x in h.split(','))['sf']
eligible=[q for q in ids if q in sf and any(sf[q]==sf[t] and not same(q,t) for t in sf)]
def results(q,seq):
    r=[t for t in seq if t in sf and not same(q,t)]
    return [r[0] if r else '-',next((i for i,t in enumerate(r,1) if sf[t]==sf[q]),0)]
rows=[[q,sf[q]]+sum([results(q,s[q]) for s in (ours,stock,tiny)],[]) for q in eligible]
with (folder.parent/'queries.tsv').open('w')as f:
    print('query','superfamily','ours','ours_rank','foldseek','foldseek_rank','tiny','tiny_rank',sep='\t',file=f)
    for r in rows:print(*r,sep='\t',file=f)
a,b,c=np.array([r[3::2] for r in rows]).T
clusters=collections.defaultdict(list)
for r in rows:clusters[r[1]].append(int(r[3]==1)-int(r[5]==1))
tot,n=np.array([(sum(z),len(z))for z in clusters.values()]).T
draw=np.random.default_rng(284).integers(len(n),size=(20000,len(n)))
report['labels']=dict(mapped=len(sf),eligible=len(rows),superfamilies=len(n),top1=[int(sum(v==1))for v in (a,b,c)],
    top5=[int(sum((v>0)&(v<=5)))for v in (a,b,c)],both=int(sum((a==1)&(b==1))),ours_only=int(sum((a==1)&(b!=1))),
    default_only=int(sum((a!=1)&(b==1))),no_default=sum(r[4]=='-' for r in rows),
    paired_pp_interval=np.quantile(100*tot[draw].sum(1)/n[draw].sum(1),[.025,.975]).round(2).tolist())
print(json.dumps(report,indent=2))
