# What fits in 206 bytes?

Both entries take the same input. The first item in `x` is a query and the others are potential matches, each supplied as the ASCII text of a single chain in PDB format. Each entry is one Python expression using NumPy. Every byte of the expression counts, including all its constants and any trained weights. Python, NumPy, the input and the test harness are outside the count.

| Entry | UTF-8 bytes | Output | Same first hit as Foldseek |
|---|---:|---|---:|
| [score.py](score.py) | 3,772 | Ranked pairs of score and target index | 30 of 30 |
| [rank206.py](rank206.py) | 206 | Target indices, nearest first | 2 of 30 |

Each of the 30 queries had 284 candidate domains. Foldseek 11 scored every pair with geometric reranking turned off. The larger expression matched all 8,520 integer scores. No first-place ties occurred in this set. The 206-byte shortcut placed Foldseek's winner in the top five for 5 queries. Its median rank was 41.5. Selecting the nearest chain length alone picked the same winner for 1 query. These are small-sample agreement checks. They do not measure biological accuracy or establish a lower bound on program length.

## How the shortcut works

For each structure the shortcut collects the C-alpha coordinates. It computes the mean squared coordinate difference between residues separated by 2, 3, and so on through 19 positions. This produces 18 numbers per structure. It sorts candidates by the sum of absolute differences from the query's 18 numbers. Many structures have similar averages. The rule skips sequence identity, local alignment and the trained structural encoder, so it cannot return Foldseek scores.

## How the bytes were counted

The [earlier portable program](../golf.pyz) takes 2,763 bytes as a ZIP, versus 18,490,359 bytes in the official [Foldseek 11 Mac download](https://github.com/steineggerlab/foldseek/releases/tag/11-b853a93). The official download includes the full application for two architectures. Our Python program assumes an existing NumPy installation and omits the index, prefilter, geometric reranking and other features described in the [original notes](../README.md).

Unpacked, our Python and binary data total 3,300 bytes. There are 1,706 bytes of code, 968 bytes of unchanged 3Di weights, and 626 bytes of additional constants. The one-expression version replaces file I/O with a supplied array of PDB texts, encodes the binary data in printable base 94 and includes the decoder. The recovered data matched all 1,594 bytes in [golf.bin](../golf.bin). The new source is 3,772 bytes with no trailing newline.

The [life.zip authors](https://github.com/Open-SSI/life.zip/blob/aefa900101bdb5cdbab3d4a86f7c3984f4618551/README.md#protein--marking-the-residues-that-cross-a-membrane) describe a different task, labeling residues in membrane-spanning helices from sequence. Their [early rule](https://github.com/Open-SSI/life.zip/blob/29d2335/rules/protein.py) took 206 bytes, their [intermediate network](https://github.com/Open-SSI/life.zip/blob/c8db73d/rules/protein.py) 11,131 bytes, and their [later network](https://github.com/Open-SSI/life.zip/blob/42eefb8a0093ca97e94ba02d44d1f433da062ace/rules/protein.py) 96,797 bytes. Training data and the teacher model are outside those counts. We used the same method of counting source bytes for our two expressions. The underlying search and annotation tasks have different inputs and outputs.

## Try both entries

Run from the parent directory with Python and NumPy. Only evaluate expressions you trust. Target index zero refers to the first file after the query. The full version breaks ties in input order. The shortcut uses NumPy's default sort.

```sh
python3 - <<'PY'
from pathlib import Path
import numpy as np
names = ['d1hlba_', 'd1q1fa_', 'd1urva_']
x = np.array([Path('demo', n).read_text() for n in names], dtype=object)
for name in ('score', 'rank206'):
    s = Path('life-size', name + '.py').read_bytes()
    print(name, len(s), eval(s, {'np': np, 'x': x}))
PY
```

The three demo files give `[(297, 0), (297, 1)]` and `[1 0]`. Use ordinary single-chain PDB inputs as in the [original program](../README.md). For both entries together, supply at least 20 residues with one C-alpha per residue. The shortcut assumes every record with CA in columns 14–15 is a C-alpha atom. Neither expression validates input.

## Reproduce the comparison

Use the 30 uncompressed query files defined by the fixtures function in [verify.py](../verify.py), the pinned [284-domain SCOP archive](https://github.com/steineggerlab/foldseek-regression/blob/ac2cd1fde9eac1d77cd46c1b6a778e49fe8f325a/data/scop.tar.gz), and the matching Foldseek 11 executable. Run with Python assertions enabled.

```sh
python3 life-size/check.py /path/to/chains /path/to/scop.tar.gz /path/to/foldseek
```

[check.py](check.py) verifies the release and archive digest, runs a separate 900-pair example check and compares the 8,520 scores on the 284 domains. The [recorded output](results.jsonl) includes source hashes and the rank of the reference winner in each shortcut result, with queries sorted by file name. On macOS with NumPy 2.0.2, matrix multiplication emitted numerical warnings. A separate check found finite matrix products and identical encoded letters using NumPy einsum across all 314 structures. See [the speed measurements](../SPEED.md) for the environment.

The source and Foldseek data are provided under [GPLv3](../LICENSE.md). See [pack.py](../pack.py) for the original data sources and conversions.
