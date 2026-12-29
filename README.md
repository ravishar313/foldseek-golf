# Foldseek Golf

**How much of a protein structure search fits in 2,763 bytes?** A Python ZIP that reads PDB coordinates, computes Foldseek’s 3Di structural alphabet and ranks other proteins. The trained weights and scoring tables are inside. You supply Python and NumPy.

On 284 domains, the program matched **80,656 of 80,656** raw Foldseek 11 alignment scores before geometric reranking. [Can you get it under 2,500 bytes?](CONTRIBUTING.md)

<p align="center">
  <a href="https://github.com/ravishar313/foldseek-golf/raw/refs/heads/main/media/foldseek-golf.mp4"><img src="media/preview.gif" width="420" alt="Two distant residues meet in 3D. Their geometry becomes a letter. The program compares two strings and ranks 1NAZ first."></a>
  <br>
  <a href="https://github.com/ravishar313/foldseek-golf/raw/refs/heads/main/media/foldseek-golf.mp4">31-second explainer</a> · <a href="media/foldseek-golf.srt">Subtitles</a> · <a href="golf.py">Source</a> · <a href="https://github.com/ravishar313/foldseek-golf/raw/refs/heads/main/golf.pyz">Download the ZIP app</a>
</p>

## Try the search

```sh
git clone https://github.com/ravishar313/foldseek-golf.git
cd foldseek-golf
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install numpy
python3 golf.pyz demo/d1urva_ demo/d3boma_ demo/d2w72b_ demo/d1naza_
```

```text
458 demo/d1naza_
405 demo/d2w72b_
381 demo/d3boma_
```

The first file is the query. These are the three highest-scoring candidates from the 29 in the video. Higher scores rank first, with ties broken by the supplied path. The ZIP runs offline and never calls Foldseek.

## What fits

1. **Encode the fold.** [`E`](golf.py) finds a spatial neighbor for each interior residue. A small neural network turns the pair’s geometry into one of 20 structural letters. In 1URV, residues 23 and 150 are 127 positions apart along the chain, yet their Cα atoms are only 4.9 Å apart.
2. **Align two sequences at once.** `F` combines amino acid scores and 3Di scores, corrects for local composition and finds a high-scoring local alignment with affine gap penalties.
3. **Rank candidates.** `score` subtracts the score for the reversed query from the forward score. The overlay in the animation illustrates the result. This program never fits the coordinates to calculate a score.

Use small, single-chain, single-model PDB files with ordered `ATOM` records, at least four residues, standard amino acids or UNK, one conformation and complete N, CA and C coordinates. Missing CB coordinates are estimated. Unsupported inputs can give silent errors. This implementation scans every target, uses quadratic memory and omits indexing, prefiltering, E-values, traceback, geometric reranking and complex search. For large searches, use [Foldseek](https://github.com/steineggerlab/foldseek).

## How close is it?

Raw score agreement and retrieval accuracy measure different things. For a concrete example, run `python3 golf.pyz demo/d1hlba_ demo/d1q1fa_ demo/d1urva_`. Both hits score 297. Default Foldseek applies a geometric check and ranks 1URV above 1Q1F.

| Measured on the same inputs | Golfed program | Default Foldseek 11 |
| --- | ---: | ---: |
| Same superfamily in the first hit | 149/178 (83.7%) | 152/178 (85.4%) |
| Same superfamily among the first five | 164/178 (92.1%) | 164/178 (92.1%) |
| One query against 30 files | 0.33 s | 0.69 s |
| One query against 284 files | 1.93 s | 0.73 s |

The [accuracy test](accuracy/README.md) used 178 eligible queries in 63 SCOPe superfamilies and excluded hits from the same PDB entry. The two programs succeeded on different subsets. This small regression set cannot establish equal accuracy on new databases.

The [single-query timings](SPEED.md) are medians of five runs on one Apple M5 Pro, including startup and file loading. Default Foldseek also filters and reranks. With prepared inputs and the same exhaustive scoring settings, single-threaded Foldseek processed 8,520 pairs **54× faster**.

## Count the bytes

The entire [`golf.pyz`](golf.pyz) file counts, including ZIP metadata. Before compression it contains 1,706 bytes of [Python](golf.py) and 1,594 bytes of [data](golf.bin). The data includes 968 bytes of unchanged neural network parameters, 84 bytes of background scores, 80 bytes of centroids and 462 bytes of substitution tables. Python, NumPy, inputs, tests and build tools are outside the count.

The [Foldseek 11 Mac download](https://github.com/steineggerlab/foldseek/releases/tag/11-b853a93) is 18,490,359 bytes, about 6,692 times the ZIP size. It bundles native code for Intel and Apple silicon and the full search suite. This comparison measures the two downloads only. For a source-only comparison, see the [3,772-byte NumPy expression and the 206-byte approximation](life-size/README.md).

## Reproduce the result

Follow the [challenge instructions](CONTRIBUTING.md) to check a ZIP against all 80,656 recorded scores without installing Foldseek. To verify against the original software, use a matching [Foldseek 11 binary](https://github.com/steineggerlab/foldseek/releases/tag/11-b853a93) and the pinned source.

```sh
git clone --depth 1 --branch 11-b853a93 https://github.com/steineggerlab/foldseek.git foldseek-src
python3 verify.py foldseek-src /path/to/foldseek --save-chains chains
```

This checks 4,776 structural letters, 4,776 amino acid letters and 900 scores. The optional `--save-chains` directory must be new. It supplies the queries for the [larger benchmark](accuracy/README.md). Run `python3 pack.py foldseek-src` in a disposable copy to rebuild the data and ZIP. Compressed size can vary by zlib version.

Tested with CPython 3.9.6 and NumPy 2.0.2. The [numerical notes](SPEED.md#checks-and-limitations) cover matrix multiplication warnings observed on macOS. The published ZIP has SHA-256 `75f145941b460c6c5920b2dacd59356eec38c191e6b1e45abf74c9a932276f21`.

## Credits

This independent code-golf experiment follows [van Kempen et al.](https://www.nature.com/articles/s41587-023-01773-0) and [Foldseek 11](https://github.com/steineggerlab/foldseek/tree/b853a934220a12e4a1815dbc7640b88dc9f17c75). The encoder weights, centroids, scoring tables and unmodified demo coordinates come from that release. [`pack.py`](pack.py) shows the conversions. See the [GPLv3 license](LICENSE.md) and the [MMseqs2 notice](licenses/MMseqs2.md).

Inspired by [Open-SSI’s life.zip](https://github.com/Open-SSI/life.zip) and [Yibo Wen](https://x.com/yibo_02).
