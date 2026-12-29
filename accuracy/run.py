"""From the project root run python3 accuracy/run.py EXE CHAINS SCOP_TAR EMPTY_OUTPUT_DIR."""
from pathlib import Path
import sys, tempfile, subprocess, tarfile, hashlib, gzip, multiprocessing, warnings
from zipfile import ZipFile
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
import golf

def init(data):
    global encoded, tiny, texts
    encoded,texts,source=data
    tiny=compile(source,'rank206.py','eval')

def rank(item):
    q,v,text=item
    scores=sorted([(-golf.score(v,t),k) for k,t in encoded.items()])
    order=eval(tiny,dict(np=np,x=np.array([text]+texts,dtype=object)))
    names=list(encoded)
    assert sorted(order)==list(range(len(names)))
    return q,scores,[names[i] for i in order]

if __name__=='__main__':
    fs,chains,archive,out=map(lambda x:Path(x).resolve(),sys.argv[1:])
    assert subprocess.check_output([fs,'version'],text=True).strip()=='b853a934220a12e4a1815dbc7640b88dc9f17c75'
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    assert sha(archive)=='8ffa8774e89af61072b4d19ddaf4614dc714007dfcffc79f5307c0af8afa7031'
    assert sha(root/'golf.pyz')=='75f145941b460c6c5920b2dacd59356eec38c191e6b1e45abf74c9a932276f21'
    with ZipFile(root/'golf.pyz') as z:
        for ext in ['py','bin']: assert z.read('__main__.'+ext)==(root/('golf.'+ext)).read_bytes()
    small=root/'life-size/rank206.py'
    assert sha(small)=='cd3d6d29e56f2e0986396d9ad4ca2a908d7e54d6956002408807409e763f959f'
    out.mkdir(exist_ok=False)
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        d=work/'domains'
        d.mkdir()
        with tarfile.open(archive) as tar:
            for m in tar:
                if m.isfile(): (d/Path(m.name).name).write_bytes(tar.extractfile(m).read())
        targets=sorted(d.iterdir())
        queries=sorted(chains.iterdir())+targets
        assert len(targets)==284 and len(queries)==314 and len({p.name for p in queries})==314
        def run(*a): subprocess.run([fs,*a,'-v','1'],cwd=work,check=True)
        for path,key in [(d,'scop'),(chains,'examples')]: run('createdb',path,key,'--threads','1')
        for db in ['examples','scop']:
            jobs=[(db+'-default',[]),(db+'-raw',['--exhaustive-search','1','--sort-by-structure-bits','0','-e','1000000','--threads','1'])]
            if db=='scop':
                jobs.extend([('filteronly',['--sort-by-structure-bits','0']),('geomonly',['--exhaustive-search','1','-e','1000000','--sort-by-structure-bits','1'])])
            for key,flags in jobs:
                run('search',db,'scop',key,'tmp-'+key,*flags)
                run('convertalis',db,'scop',key,key+'.tsv','--format-output','query,target,bits','--threads','1')
                with gzip.open(out/(key+'.tsv.gz'),'wb') as f: f.write((work/(key+'.tsv')).read_bytes())
                print(key,len((work/(key+'.tsv')).read_text().splitlines()),flush=True)
        with warnings.catch_warnings(record=True) as ww:
            warnings.simplefilter('always', RuntimeWarning)
            enc={p.name:golf.E(p) for p in queries}
            numeric=[w for w in ww if issubclass(w.category, RuntimeWarning)]
            assert all(str(w.message).endswith('encountered in matmul') for w in numeric)
            print('NumPy matmul warnings',len(numeric),flush=True)
        data=({p.name:enc[p.name] for p in targets},[p.read_text() for p in targets],small.read_bytes())
        with multiprocessing.get_context('spawn').Pool(7,initializer=init,initargs=(data,)) as pool, gzip.open(out/'ours.tsv.gz','wt') as f, (out/'tiny.tsv').open('w') as g:
            for i,(q,hits,tinyhits) in enumerate(pool.imap(rank,((p.name,enc[p.name],p.read_text()) for p in queries)),1):
                f.writelines(f'{q}\t{t}\t{-v}\n'for v,t in hits)
                print(q,*tinyhits,sep='\t',file=g)
                if i%50==0: print(i,flush=True)
        print('complete',flush=True)
