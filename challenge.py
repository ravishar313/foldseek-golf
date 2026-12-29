"""Check a trusted Python ZIP against the recorded Foldseek 11 scores."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile

REFERENCE = Path(__file__).resolve().parent / "accuracy/hits/scop-raw.tsv.gz"
DIGEST = "8ffa8774e89af61072b4d19ddaf4614dc714007dfcffc79f5307c0af8afa7031"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("program", type=Path, help="Python ZIP to run, e.g. golf.pyz")
    parser.add_argument("archive", type=Path, help="Pinned scop.tar.gz from the README")
    parser.add_argument("--jobs", type=int, default=1, help="Parallel queries")
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    if hashlib.sha256(args.archive.read_bytes()).hexdigest() != DIGEST:
        parser.error("Unexpected SCOP archive. Check the download link in the README.")

    scores = {}
    with gzip.open(REFERENCE, "rt") as rows:
        for line in rows:
            query, target, score = line.split()
            scores.setdefault(query, {})[target] = int(score)
    targets = sorted(scores)
    if len(targets) != 284 or any(sorted(row) != targets for row in scores.values()):
        raise ValueError("Expected a complete 284 by 284 reference table")

    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        app = work / "entry.pyz"
        shutil.copyfile(args.program, app)
        with tarfile.open(args.archive) as archive:
            for member in archive:
                if member.isfile():
                    (work / Path(member.name).name).write_bytes(archive.extractfile(member).read())
        if any(not (work / name).is_file() for name in targets):
            raise ValueError("Missing target file")

        def check(q):
            expected = sorted(scores[q].items(), key=lambda hit: (-hit[1], hit[0]))
            proc = subprocess.run([sys.executable, "-E", app, q, *targets],
                                  cwd=work, capture_output=True, text=True)
            if proc.returncode:
                raise SystemExit(f"{q} failed\n{proc.stderr[-1200:]}")
            rows = [line.split(maxsplit=1) for line in proc.stdout.splitlines()]
            if len(rows) != len(targets):
                raise SystemExit(f"{q} returned {len(rows)} rows, expected {len(targets)}")
            for i, (got, (target, score)) in enumerate(zip(rows, expected), 1):
                if got != [str(score), target]:
                    raise SystemExit(f"{q} rank {i} expected {score} {target}, got {got}")
            return bool(proc.stderr)

        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            warnings = 0
            for i, diagnostic in enumerate(pool.map(check, targets), 1):
                warnings += diagnostic
                if i % 25 == 0:
                    print(f"{i}/{len(targets)} queries checked", flush=True)
        print(f"{app.stat().st_size:,} bytes. All {len(targets)**2:,} scores and ranks matched.")
        if warnings:
            print(f"{warnings} queries wrote to stderr. See the numerical notes in SPEED.md.")


if __name__ == "__main__":
    main()
