"""Local wall-clock comparison. Run python3 bench.py FOLDSEEK_SOURCE FOLDSEEK_BINARY > timings.jsonl."""
import datetime as dt
import gzip
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from zipfile import ZipFile
import numpy as np
import golf

here = Path(__file__).resolve().parent
archive = here / 'golf.pyz'
src, exe = [Path(p).resolve() for p in sys.argv[1:]]
revision = 'b853a934220a12e4a1815dbc7640b88dc9f17c75'
seed = 2763
rng = random.Random(seed)
os.environ.update(VECLIB_MAXIMUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1')
one = ['--threads','1']
exact = ['--exhaustive-search','1','--sort-by-structure-bits','0','-e','1000000']
options = {'stock':[], 'matched1':exact + one, 'matched':exact}
fmt = ['--format-output','query,target,bits']
ist = dt.timezone(dt.timedelta(hours=5,minutes=30))

def log(**row):
    print(json.dumps(dict(time=dt.datetime.now(ist).isoformat(), **row)),flush=True)

def cmd(*args):
    p = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if p.returncode: raise RuntimeError((args[:6], p.stdout[-3000:]))
    return p.stdout

def fs(*args):
    return cmd(exe, *args, '-v','1')

def timed(fn, *args):
    start = time.perf_counter_ns()
    value = fn(*args)
    return (time.perf_counter_ns()-start)/1e6, value

def fixtures():
    for d in [small,big]: d.mkdir()
    for p in sorted((src/'example').glob('d*')): shutil.copyfile(p,small/p.name)
    for entry in ['1tim','8tim']:
        with gzip.open(src/'example'/(entry+'.pdb.gz'),'rt') as f:
            lines = [l for l in f if l.startswith('ATOM  ')]
        for c in 'AB':
            (small/(entry+c)).write_text(''.join(l for l in lines if l[21]==c))
    for p in small.iterdir():
        for i in range(10): shutil.copyfile(p,big/(str(i)+'__'+p.name))
    assert len(list(small.iterdir()))==30 and len(list(big.iterdir()))==300

def decode(path):
    rows = [l.split() for l in path.read_text().splitlines()]
    hits = {(q,t):int(s) for q,t,s in rows}
    assert len(hits)==len(rows)>0
    return hits

def score_all(qs,ts):
    return {q:sorted([(-golf.score(qv,tv),t) for t,tv in ts.items()]) for q,qv in qs.items()}

def batch(mode, n, out):
    if mode=='golf':
        ms,values = timed(score_all, arrays[30],arrays[n])
        return ms,{(q,t):-s for q,ranking in values.items() for s,t in ranking}
    ms,_ = timed(fs,'search',db[30],db[n],out/'result',out/'tmp',*options[mode])
    # Search writes a native results database. Decode only for validation, outside the clock.
    fs('convertalis',db[30],db[n],out/'result',out/'out.tsv',*fmt,*one)
    return ms,decode(out/'out.tsv')

def cli(mode,n,q,out):
    if mode=='golf':
        ms,lines=timed(cmd,sys.executable,archive,small/q,*paths[n])
        values=[l.split(maxsplit=1) for l in lines.splitlines()]
        result={(q,Path(t).name):int(s) for s,t in values}
        assert len(values)==len(result)==n
        return ms,result
    ms,_=timed(fs,'easy-search',small/q,folders[n],out/'out.tsv',out/'tmp',*fmt,*options[mode])
    return ms,decode(out/'out.tsv')

def check_encoding(prefix):
    lookup = {k:n for k,n,_ in map(str.split,Path(str(prefix)+'.lookup').read_text().splitlines())}
    for i,suffix in enumerate(['','_ss']):
        raw=Path(str(prefix)+suffix).read_bytes()
        index=Path(str(prefix)+suffix+'.index').read_text().splitlines()
        assert len(index)==len(lookup)==30
        for k,pos,size in map(str.split,index):
            got=raw[int(pos):int(pos)+int(size)-2].decode().upper()
            assert got==''.join('ACDEFGHIKLMNPQRSTVWYX'[j] for j in arrays[30][lookup[k]][i])

def execute(case,mode,n,q,out):
    if case=='startup':
        if mode=='golf':
            ms,_=timed(cmd,sys.executable,'-c','import sys;sys.path.insert(0,sys.argv[1]);import golf',here)
        else:
            ms,value=timed(cmd,exe,'version')
            assert value.strip()==revision
        return ms,0
    if case=='encode':
        if mode=='golf':
            ms,values=timed(lambda:[golf.E(p) for p in paths[n]])
            for p,v in zip(paths[n],values): assert np.array_equal(v,arrays[n][p.name])
        else:
            ms,_=timed(fs,'createdb',small,out/'db',*one)
            check_encoding(out/'db')
        return ms,n
    if case=='cli': ms,hits=cli(mode,n,q,out)
    else: ms,hits=batch(mode,n,out)
    if mode=='stock':
        key=(case,n,q)
        assert hits==baseline.setdefault(key,hits), ('stock result changed',key)
        assert all((a,t) in refs[n] for a,t in hits)
    else:
        want=refs[n] if not q else {k:v for k,v in refs[n].items() if k[0]==q}
        assert hits==want, (case,mode,n,q,len(hits),len(want),[(k,s,want.get(k)) for k,s in hits.items() if want.get(k)!=s][:3])
    return ms,len(hits)

def measure(cases,reps):
    for trial in range(reps+1):
        for case,n,q,modes in rng.sample(cases,len(cases)):
            for mode in rng.sample(modes,len(modes)):
                with tempfile.TemporaryDirectory(dir=work) as d:
                    ms,count=execute(case,mode,n,q,Path(d))
                    log(case=case,trial=trial,mode=mode,targets=n,query=q,hits=count,ms=round(ms,4))

assert cmd(exe,'version').strip()==cmd('git','-C',src,'rev-parse','HEAD').strip()==revision
with ZipFile(archive) as z:
    for ext in ['py','bin']: assert z.read('__main__.'+ext)==(here/('golf.'+ext)).read_bytes()
log(revision=revision,python=platform.python_version(),numpy=np.__version__,machine=platform.machine(),os=platform.mac_ver()[0],
    cpus=os.cpu_count(),seed=seed,sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [archive,exe,Path(__file__)]},
    condition='Sequential randomized blocks. Trial 0 warms the filesystem and is excluded. Fresh output directories. CPU only.',
    options=options,fmt=fmt)
with tempfile.TemporaryDirectory() as tmp:
    work=Path(tmp)
    small,big=work/'chains',work/'copies'
    fixtures()
    folders={30:small,300:big}
    paths={n:sorted(f.iterdir()) for n,f in folders.items()}
    db={n:work/('db'+str(n)) for n in folders}
    arrays={n:{p.name:golf.E(p) for p in ps} for n,ps in paths.items()}
    baseline,refs={},{}
    for n in folders:
        fs('createdb',folders[n],db[n],*one)
        out=work/('ref'+str(n))
        out.mkdir()
        refs[n]=batch('matched1',n,out)[1]
        assert len(refs[n])==n*30
    check_encoding(db[30])
    assert all(s==refs[30][q,t.split('__')[-1]] for (q,t),s in refs[300].items())
    regular=['golf','stock','matched1']
    measure([('startup',0,'',['golf','foldseek']),('encode',30,'',['golf','foldseek']),
             ('cli',30,'d1asha_',regular),('cli',30,'1timA',regular),('cli',300,'d1asha_',regular),
             ('preencoded',30,'',regular+['matched'])],7)
    measure([('preencoded',300,'',regular+['matched'])],3)
    log(complete=True)
