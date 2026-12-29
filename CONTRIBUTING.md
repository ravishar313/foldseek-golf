# Can you beat 2,763 bytes?

The first target is **under 2,500 bytes**. A smaller entry that preserves the scores is welcome at any size.

## What counts

- Submit one Python ZIP application with its source and reproducible packing instructions. Its score is the exact file length in bytes, including metadata, code, weights and constants.
- Python’s standard library and NumPy are available. The only other inputs are the query and target PDB files. Keep everything else in the ZIP. No network, external programs, sidecar data or precomputed answers.
- Support the [same input assumptions](README.md#what-fits). Accept a query path followed by target paths. Print one integer score, a space and the supplied target path per line. Sort by decreasing score, then increasing path.
- Match Foldseek 11’s raw `bits` scores with `--exhaustive-search 1 --sort-by-structure-bits 0 -e 1000000`. Filenames and test cases can change. A lookup table keyed to this benchmark defeats the purpose.

## Run the checker

Only run a ZIP whose code you trust. The checker executes it locally. From the repository root, with Python and NumPy installed, download the pinned [regression archive](https://github.com/steineggerlab/foldseek-regression/blob/ac2cd1fde9eac1d77cd46c1b6a778e49fe8f325a/data/scop.tar.gz) and run the test.

```sh
curl -fL https://raw.githubusercontent.com/steineggerlab/foldseek-regression/ac2cd1fde9eac1d77cd46c1b6a778e49fe8f325a/data/scop.tar.gz -o scop.tar.gz
python3 challenge.py golf.pyz scop.tar.gz --jobs 4
```

[The checker](challenge.py) verifies the archive digest, copies the candidate ZIP and inputs to a temporary directory and runs one command per query. It compares every ordered pair, including self matches, against the [reference table](accuracy/hits/scop-raw.tsv.gz). Replace `golf.pyz` with the candidate path to try another entry. Omit `--jobs` for serial execution.

## Submit a smaller entry

Open a pull request with the source, build command, ZIP size, Python and NumPy versions, and checker output. Explain what saved bytes. Keep approximate algorithms in a separate comparison and report how retrieval quality changes.
