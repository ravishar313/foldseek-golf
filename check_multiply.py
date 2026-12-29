"""Check every encoder matrix product and cross-check the letters using einsum."""
import numpy as np, golf, warnings, tarfile, tempfile, ast
from pathlib import Path
import collections, sys, hashlib
archive=Path(sys.argv[1])
assert hashlib.sha256(archive.read_bytes()).hexdigest()=="8ffa8774e89af61072b4d19ddaf4614dc714007dfcffc79f5307c0af8afa7031"
counts=collections.Counter()
with tempfile.TemporaryDirectory() as td:
 root=Path(td)
 with tarfile.open(archive) as t:
  for m in t:
   if m.isfile():(root/Path(m.name).name).write_bytes(t.extractfile(m).read())
 def checkmm(a,b):
  with warnings.catch_warnings(record=True) as w:
   warnings.simplefilter("always")
   z = a @ b
  for u in w:counts[str(u.message)]+=1
  assert np.isfinite(z).all()
  return z
 class Check(ast.NodeTransformer):
  def visit_BinOp(self,n):
   if isinstance(n.op,ast.MatMult):
    return ast.copy_location(ast.Call(ast.Name(id='_checkmm',ctx=ast.Load()),[n.left,n.right],[]),n)
   return self.generic_visit(n)
 source=ast.fix_missing_locations(Check().visit(ast.parse(Path(golf.__file__).read_text())))
 env=dict(golf.__dict__,_checkmm=checkmm)
 exec(compile(source,'golf.py','exec'),env)
 encoded=[env['E'](p) for p in sorted(root.iterdir())]
 env['_checkmm']=lambda a,b:np.einsum('ij,jk->ik',a,b,optimize=False)
 out=[env['E'](p)for p in sorted(root.iterdir())]
 print('chains',len(encoded),'matrix multiply warnings',counts,'nonfinite products',0,'letter differences against einsum',sum((x!=y).sum() for x,y in zip(encoded,out)))
 assert len(encoded)==284 and all(np.array_equal(x,y) for x,y in zip(encoded,out))
