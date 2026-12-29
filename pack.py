"""Repack constant data from steineggerlab/foldseek 11-b853a93. No test inputs."""
import re, sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
import numpy as np
src = Path(sys.argv[1])
def table(path, scale):
    lines = (src / path).read_text().splitlines()
    assert ''.join(lines[3].split()) == 'ACDEFGHIKLMNPQRSTVWYX'
    p = np.array(lines[1].split()[4:], float)
    p[:-1] *= 1 - p[-1]
    scores = np.array([l.split()[1:] for l in lines[4:] if l.strip()], float)
    # Reconstruct joint probabilities before rounding, as in Foldseek 11.
    joint = np.exp(float(lines[2].split()[-1]) * scores) * np.outer(p, p)
    marginal = joint.sum(1)
    marginal[-1] = 1e-5
    bits = np.float32(scale) * np.log2(joint / np.outer(marginal, marginal))
    m = (bits + np.copysign(.5, bits)).astype('i1')
    assert (m.T == m).all()
    return m[np.triu_indices(21)].tobytes(), (m @ p).astype('<f4').tobytes()
aa, background = table('lib/mmseqs/data/blosum62.out', 1.4)
ss, _ = table('data/mat3di.out', 2.1)
model = (src / 'data/encoder_weights_3di.kerasify').read_bytes()
assert len(model) == 1032
weights = model[20:460] + model[480:920] + model[940:1028]
header = (src / 'lib/3di/structureto3di.h').read_text().split('centroids[')[1].split('};')[0]
centers = np.array(re.findall(r'-?\d+\.\d+', header), float)
data = weights + background + np.rint(centers * 10000).astype('<i2').tobytes() + aa + ss
assert len(data) == 1594
Path('golf.bin').write_bytes(data)
with ZipFile('golf.pyz','w') as z:
    for ext in ['py','bin']:
        z.writestr(ZipInfo('__main__.'+ext),Path('golf.'+ext).read_bytes(),ZIP_DEFLATED,9)
