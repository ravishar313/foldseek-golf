"""Run with the directory of 30 example chains, scop.tar.gz and Foldseek 11."""
from pathlib import Path
import hashlib, json, subprocess, sys, tarfile, tempfile
import numpy as np

root = Path(__file__).resolve().parent
queries, archive, fs = map(lambda x: Path(x).resolve(), sys.argv[1:])
def run(*args):
    return subprocess.check_output([fs, *args], text=True).strip()
assert run('version') == 'b853a934220a12e4a1815dbc7640b88dc9f17c75'
assert hashlib.sha256(archive.read_bytes()).hexdigest() == '8ffa8774e89af61072b4d19ddaf4614dc714007dfcffc79f5307c0af8afa7031'
rules = [(root / (s+'.py')).read_bytes() for s in ['rank206','score']]
print(json.dumps(dict(sizes=list(map(len,rules)),sha256=[hashlib.sha256(r).hexdigest() for r in rules])),flush=True)
tiny, full = [compile(r, 'rule', 'eval') for r in rules]
q = sorted(queries.iterdir())
assert len(q) == 30
with tempfile.TemporaryDirectory() as tmp:
    w = Path(tmp)
    (w/'scop').mkdir()
    with tarfile.open(archive) as tar:
        for m in tar:
            if m.isfile(): (w/'scop'/Path(m.name).name).write_bytes(tar.extractfile(m).read())
    for folder, n in [(queries,30),(w/'scop',284)]:
        paths = sorted(folder.iterdir())
        assert len(paths)==n
        out = w/str(n)
        run('easy-search',queries,folder,out,w/('tmp'+str(n)),'--threads','1','--exhaustive-search','1','--sort-by-structure-bits','0','-e','1000000','--format-output','query,target,bits','-v','1')
        ref = {(a,b):int(s) for a,b,s in map(str.split,out.read_text().splitlines())}
        assert len(ref)==30*n
        data = [p.read_text() for p in paths]
        nt = lambda s:sum(l[13:15]=='CA' for l in s.splitlines())
        sizes = np.array(list(map(nt,data)))
        for s in data:
            assert nt(s)>19 and all(l[:4]=='ATOM' and l[12:16].strip()=='CA' for l in s.splitlines() if l[13:15]=='CA')
        stats = []
        for p in q:
            x = np.array([p.read_text()]+data, dtype=object)
            v = np.array([ref[p.name,t.name] for t in paths])
            a = eval(full,dict(np=np,x=x))
            assert a==sorted([(int(s),k) for k,s in enumerate(v)],key=lambda e:-e[0]), p.name
            b = list(eval(tiny,dict(np=np,x=x)))
            assert sorted(b)==list(range(n))
            other = lambda order:[i for i in order if paths[i].name!=p.name]
            best = max(v[other(range(n))])
            rank = lambda order:next(j for j,i in enumerate(other(order),1) if v[i]==best)
            stats.append((rank(b),rank(abs(sizes-nt(x[0])).argsort()),sum(v[other(range(n))]==best)))
        r,l,ties=np.transpose(stats)
        print(json.dumps(dict(targets=n,scores_matched=len(ref),queries=len(q),tiny_top1=int((r==1).sum()),tiny_in_first_5=int((r<=5).sum()),tiny_median=float(np.median(r)),length_top1=int((l==1).sum()),tied_queries=int((ties>1).sum()),best_hit_ranks=r.tolist())),flush=True)
