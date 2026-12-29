# How often does the first hit belong to the same SCOPe superfamily?

On 29 December 2026 (IST) I compared the existing 2,763-byte ZIP, the 3,772-byte single expression, the 206-byte shortcut and [Foldseek 11](https://github.com/steineggerlab/foldseek/releases/tag/11-b853a93). The main program was close on this test. The data cannot establish equal performance on new collections.

| Method | First hit correct | At least one correct hit in the first five |
|---|---:|---:|
| Default Foldseek | 152/178 (85.4%) | 164/178 (92.1%) |
| Golfed program | 149/178 (83.7%) | 164/178 (92.1%) |
| 206-byte shortcut | 26/178 (14.6%) | 62/178 (34.8%) |

## How the test works

I fixed the success rule before viewing the comparisons. I used each of the 284 [public regression domains](https://github.com/steineggerlab/foldseek-regression/blob/ac2cd1fde9eac1d77cd46c1b6a778e49fe8f325a/data/scop.tar.gz) once as a query against all 284 domains. The independent reference was the superfamily ID in the [SCOPe 2.08 stable classification](https://zenodo.org/records/5829561). Of the 284 domains, 253 had an exact domain identifier in that release. I excluded the 31 unmatched identifiers from the evaluation on both sides. Some older domains have since been split. I removed targets from the same four-character PDB entry as the query, including other domains from that entry. These exclusions apply to ranked outputs, after searching the full database.

Of the 253 labeled queries, 178 had at least one eligible relative in the database. Those 178 span 63 superfamilies and 169 PDB entries. A hit counts when its SCOPe superfamily equals the query's. A search returning no eligible hit counts as a miss. This happened once for default Foldseek. The test only covers queries with a known relative. It cannot assess rejection when no relative exists, statistical significance, large databases or alignment quality. The programs were frozen before this test, but these domains had already appeared as timing targets. This small regression set differs from [the full published Foldseek benchmark](https://www.nature.com/articles/s41587-023-01773-0).

Both main programs succeeded at rank one on 147 queries and missed on 24. Default Foldseek alone succeeded on five and the golfed version alone on two. The difference was −1.7 percentage points for the golfed version. An exploratory paired 95% bootstrap interval was −5.3 to +1.2 points, from 20,000 samples of whole superfamilies with replacement, seed 284. This describes sampling variability within this collection. It does not prove equivalence. At rank five, the programs agreed on 162 successes and each had two additional successes.

## What changed the first result?

All five extra wins for default Foldseek were queries where the correct hit ranked second in the golfed program. On d1ec7a1, our program preferred d1b5ta_ with 247 points over d1kkoa1 with 224. Foldseek's geometric reranking reversed the order, giving 135 to d1kkoa1 and 111 to d1b5ta_. Only d1kkoa1 belongs to the query's superfamily. The same geometric check hurt one query, d2bdea1. Filtering removed the best correct candidate for d1tjla2.

I ran two additional controls. Default filtering with geometric reranking disabled gave 148 correct first hits. Exhaustive scoring with the significance cutoff relaxed and geometric reranking enabled gave 153. The seven first-hit differences were unrelated to ties. The main program uses alphabetical filename order for equal scores. On d1phza1, two of three equally scoring candidates were correct but the alphabetically first candidate was wrong. Counting any correct candidate tied at the top would add one golfed success. Default Foldseek uses its emitted order.

## Agreement checks

The independent labels answer a different question from reproducing a score. The main program matched all 80,656 raw integer scores in the 284-by-284 run and all 8,520 on the separate 30-by-284 inputs, including self scores in the square run. The reference used exhaustive search, the threshold set to 1,000,000, and geometric reranking off. I verified the source and data against the unchanged ZIP. The single expression also gave identical scores and order for all 50,552 pairs from the 178 evaluated queries against 284 targets. A separate numerical check on the 314 structures showed that NumPy matrix multiplication warnings produced no nonfinite products and that an independent einsum evaluation returned identical letters. See the [original numerical checks](../SPEED.md).

Without applying the SCOPe label filter and excluding same-PDB hits, default Foldseek returned a candidate on 279 of 284 queries. Our first hit matched its first hit on 222, and our first five included its first hit on 271. Among the additional 30 queries, the figures were 18 and 25, respectively. Agreement between tools can be lower than their success at finding a member of the right superfamily.

## Reproduce

The [per-query table](queries.tsv) gives the first candidate and rank of the first correct hit for each method. Zero indicates no correct hit, and a dash indicates no eligible candidate was returned. The [summary](summary.json) lists scores in the order golfed, default and 206-byte. The [scoring script](run.py) uses the original program with precomputed encodings and seven local workers. The [report script](report.py) checks the label file digest and uses the stored rankings. All scores in the hits directory were measured locally. Repeating the six reference searches gave identical scores and within-query ordering.

The report can be recomputed from the included rankings and the public file dir.cla.scope.2.08-stable.txt. To repeat the searches, use the same 30 example inputs described in [the original verification](../verify.py), the pinned SCOP archive and a fresh output directory. Run with assertions enabled. The report writes queries.tsv in the parent directory of the supplied rankings.

```sh
python3 accuracy/report.py accuracy/hits /path/to/dir.cla.scope.2.08-stable.txt
mkdir -p /tmp/accuracy-repeat
python3 accuracy/run.py /path/to/foldseek /path/to/chains /path/to/scop.tar.gz /tmp/accuracy-repeat/hits
python3 accuracy/report.py /tmp/accuracy-repeat/hits /path/to/dir.cla.scope.2.08-stable.txt
```
