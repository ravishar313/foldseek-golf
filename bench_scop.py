"""Distinct inputs. Run python3 bench_scop.py FOLDSEEK_SOURCE FOLDSEEK_BINARY scop.tar.gz > scop.jsonl."""
import datetime as dt
import gzip, hashlib, json, os, platform, random, shutil, subprocess, sys, tarfile, tempfile, time
from pathlib import Path
from zipfile import ZipFile
import numpy as np
import golf

src, exe, data = [Path(a).resolve() for a in sys.argv[1:]]
app = Path(__file__).resolve().with_name('golf.pyz')
revision = 'b853a934220a12e4a1815dbc7640b88dc9f17c75'
regression = 'ac2cd1fde9eac1d77cd46c1b6a778e49fe8f325a'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(data)=='8ffa8774e89af61072b4d19ddaf4614dc714007dfcffc79f5307c0af8afa7031'
assert sha(app)=='75f145941b460c6c5920b2dacd59356eec38c191e6b1e45abf74c9a932276f21'
with ZipFile(app) as z:
    for ext in ['bin','py']: assert z.read('__main__.'+ext)==app.with_suffix('.'+ext).read_bytes()
os.environ.update(VECLIB_MAXIMUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
rng = random.Random(284)
sizes = [30,60,90,120,284]
exact = ['--exhaustive-search','1','--sort-by-structure-bits','0','-e','1000000']
one = ['--threads','1']
modes = {'stock':[], 'matched1':exact+one, 'matched':exact}
fmt = ['--format-output','query,target,bits','-v','1']
seen = {}
def log(**row):
    print(json.dumps(dict(time=dt.datetime.now(dt.timezone(dt.timedelta(hours=5,minutes=30))).isoformat(),**row)),flush=True)

def run(*args):
    p=subprocess.run(args,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    if p.returncode: raise RuntimeError((args[:4],p.stdout[-2000:],p.stderr[-2000:]))
    if p.stderr: sys.stderr.write(p.stderr)
    return p.stdout

def prepare():
    query.mkdir()
    for p in sorted((src/'example').glob('d*')): shutil.copyfile(p,query/p.name)
    for key in ['1tim','8tim']:
        with gzip.open(src/'example'/(key+'.pdb.gz'),'rt') as f:
            lines=[l for l in f if l.startswith('ATOM  ')]
        for c in 'AB': (query/(key+c)).write_text(''.join(l for l in lines if l[21]==c))
    with tarfile.open(data) as tar:
        pdb={Path(m.name).name:tar.extractfile(m).read() for m in tar if m.isfile()}
    assert len(pdb)==len(set(pdb.values()))==284 and len(list(query.iterdir()))==30
    assert all(n.startswith('d') and not (query/n).exists() for n in pdb)
    # Nested subsets with order fixed without consulting any results.
    order=sorted(pdb,key=lambda n: hashlib.sha256(n.encode()).digest())
    for n in sizes:
        dirs[n].mkdir()
        for name in order[:n]: (dirs[n]/name).write_bytes(pdb[name])
    run(exe,'createdb',query,work/'qdb',*one,'-v','1')
    run(exe,'createdb',dirs[284],work/'tdb',*one,'-v','1')
    return order

def job(case,n,mode,out):
    targets=paths[n]
    start=time.perf_counter_ns()
    if case=='cli':
        if mode=='golf':
            text=run(sys.executable,app,query/'d1asha_',*targets)
        else: run(exe,'easy-search',query/'d1asha_',dirs[n],out/'hits',out/'tmp',*fmt,*modes[mode])
    elif mode=='golf':
        results=[(q,sorted((-golf.score(x,y),t) for t,y in enc_t.items())) for q,x in enc_q.items()]
    else: run(exe,'search',work/'qdb',work/'tdb',out/'res',out/'tmp','-v','1',*modes[mode])
    ms=(time.perf_counter_ns()-start)/1e6
    if mode=='golf':
        if case=='cli': hits={('d1asha_',Path(t).name):int(s) for s,t in (l.split(maxsplit=1) for l in text.splitlines())}
        else: hits={(q,t):-s for q,row in results for s,t in row}
    else:
        if case!='cli': run(exe,'convertalis',work/'qdb',work/'tdb',out/'res',out/'hits',*fmt,*one)
        lines=(out/'hits').read_text().splitlines()
        hits={(q,t):int(s) for q,t,s in map(str.split,lines)}
        assert len(hits)==len(lines)
    return ms,hits

def block(case,counts,methods,reps):
    for trial in range(reps+1):
        for n in rng.sample(counts,len(counts)):
            reference={k:s for k,s in full.items() if case!='cli' or (k[0]=='d1asha_' and k[1] in names[n])}
            for mode in rng.sample(methods,len(methods)):
                with tempfile.TemporaryDirectory(dir=work) as d: ms,hits=job(case,n,mode,Path(d))
                assert hits==seen.setdefault((case,n,mode),hits) and set(hits)<=set(reference)
                mismatches=None
                if mode!='stock':
                    assert hits.keys()==reference.keys()
                    errors={k:v-reference[k] for k,v in hits.items() if v!=reference[k]}
                    mismatches=len(errors)
                    if mode!='golf': assert not errors
                    if trial==0 and errors: log(case=case,targets=n,mode=mode,first_diffs=[[*k,v]for k,v in list(errors.items())[:10]])
                log(case=case,targets=n,trial=trial,mode=mode,ms=round(ms,4),hits=len(hits),mismatches=mismatches)

assert run(exe,'version').strip()==run('git','-C',src,'rev-parse','HEAD').strip()==revision
assert regression in run('git','-C',src,'ls-tree','HEAD','regression')
log(revision=revision,regression=regression,options=modes,format=fmt,python=platform.python_version(),numpy=np.__version__,
    machine=platform.machine(),os=platform.mac_ver()[0],cpus=os.cpu_count(),sha256={p.name:sha(p) for p in [data,exe,app,Path(__file__)]})
with tempfile.TemporaryDirectory() as folder:
    work=Path(folder)
    query=work/'queries'
    dirs={n:work/str(n) for n in sizes}
    order=prepare()
    paths={n:sorted(d.iterdir()) for n,d in dirs.items()}
    names={n:set(order[:n]) for n in sizes}
    enc_q={p.name:golf.E(p) for p in sorted(query.iterdir())}
    enc_t={p.name:golf.E(p) for p in paths[284]}
    lengths=[len(v[0]) for v in enc_t.values()]
    lookup={k:t for k,t,_ in map(str.split,(work/'tdb.lookup').read_text().splitlines())}
    diff=[]
    for i,db in enumerate(['tdb','tdb_ss']):
        raw=(work/db).read_bytes()
        mismatches=0
        for k,pos,size in map(str.split,(work/(db+'.index')).read_text().splitlines()):
            ref=raw[int(pos):int(pos)+int(size)-2].decode().upper()
            seq=''.join('ACDEFGHIKLMNPQRSTVWYX'[v] for v in enc_t[lookup[k]][i])
            assert len(seq)==len(ref)
            mismatches+=sum(a!=b for a,b in zip(ref,seq))
        diff.append(mismatches)
    log(count=len(lengths),residues=sum(lengths),min=min(lengths),max=max(lengths),median=float(np.median(lengths)),aa_errors=diff[0],ss_errors=diff[1])
    with tempfile.TemporaryDirectory(dir=work) as d: _,full=job('preencoded',284,'matched1',Path(d))
    assert len(full)==8520
    block('cli',sizes,['stock','golf','matched1'],5)
    block('preencoded',[284],['stock','golf','matched1','matched'],3)
    log(complete=True)
