"""Compare the packaged program with a local Foldseek 11 binary. No downloads."""
import argparse
import gzip
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import golf

revision = "b853a934220a12e4a1815dbc7640b88dc9f17c75"
root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("source", type=Path)
parser.add_argument("executable", type=Path)
parser.add_argument("--save-chains", type=Path, help="Copy the 30 example chains to a new directory")
args = parser.parse_args()
src, exe = args.source.resolve(), args.executable.resolve()
assert subprocess.check_output([exe, "version"], text=True).strip() == revision
assert subprocess.check_output(["git", "-C", src, "rev-parse", "HEAD"], text=True).strip() == revision

def fixtures(directory):
    directory.mkdir()
    for p in sorted((src / "example").glob("d*")):
        shutil.copyfile(p, directory / p.name)
    for name in ["1tim", "8tim"]:
        with gzip.open(src / "example" / (name + ".pdb.gz"), "rt") as f:
            rows = [line for line in f if line.startswith("ATOM  ")]
        for chain in "AB":
            (directory / (name + chain)).write_text("".join(l for l in rows if l[21] == chain))
    return sorted(directory.iterdir())

def run(*args):
    subprocess.run([exe, *args, "--threads", "1", "-v", "1"], cwd=work, check=True)

def search(name, *flags):
    run("search", "db", "db", name, name + "_tmp", *flags)
    run("convertalis", "db", "db", name, name + ".tsv", "--format-output", "query,target,bits")
    hits = {}
    for line in (work / (name + ".tsv")).read_text().splitlines():
        q, t, s = line.split()
        assert (q, t) not in hits
        hits[q, t] = int(s)
    return hits

def check_letters(chains):
    names = {k: n for k, n, _ in map(str.split, (work / "db.lookup").read_text().splitlines())}
    encoded = {p.name: golf.E(p) for p in chains}
    assert sorted(names.values()) == sorted(encoded)
    for channel, db in enumerate(["db", "db_ss"]):
        seq = (work / db).read_bytes()
        total = 0
        for k, pos, size in map(str.split, (work / (db + ".index")).read_text().splitlines()):
            ref = seq[int(pos):int(pos) + int(size) - 2].decode().upper()
            actual = "".join("ACDEFGHIKLMNPQRSTVWYX"[i] for i in encoded[names[k]][channel])
            assert actual == ref, (db, names[k], actual, ref)
            total += len(ref)
        assert total == 4776
        print(db, total, "matching letters")

with TemporaryDirectory() as folder:
    work = Path(folder)
    chains = fixtures(work / "chains")
    assert len(chains) == 30
    program = work / "golf.pyz"
    shutil.copyfile(root / "golf.pyz", program)
    with ZipFile(program) as z:
        assert z.namelist() == ["__main__.py", "__main__.bin"]
        for ext in ["py", "bin"]:
            assert z.read("__main__." + ext) == (root / ("golf." + ext)).read_bytes()
    print(program.stat().st_size, "bytes in standalone archive")
    run("createdb", "chains", "db")
    check_letters(chains)
    ref = search("exhaustive", "--exhaustive-search", "1", "--sort-by-structure-bits", "0", "-e", "1000000")
    default = search("standard")
    assert len(ref) == len(chains)**2
    winners = overlap = 0
    for query in chains:
        q = query.name
        # Isolate the CLI from the unpacked program, reference checkout and working directory.
        output = subprocess.check_output([sys.executable, "-E", program, query, *chains],
                                         cwd=work, text=True)
        got = [(Path(p).name, int(s)) for s, p in (l.split(maxsplit=1) for l in output.splitlines())]
        want = sorted(((p.name, ref[q, p.name]) for p in chains), key=lambda h: (-h[1], h[0]))
        assert got == want, (q, [(a,b) for a,b in zip(got, want) if a != b])
        ranked = [t for t, s in got if t != q]
        standard = [t for a, t in default if a == q and t != q]
        winners += ranked[0] == standard[0]
        overlap += len(set(ranked[:5]) & set(standard[:5]))
        if ranked[0] != standard[0]:
            print("Different first result", q, [(t, ref[q,t], default.get((q,t))) for t in ranked[:2]])
    print(len(ref), "matching ordered pair scores including self")
    print("Default Foldseek, excluding self", winners, "/ 30 first hits and", overlap, "/ 150 top-five slots in common")
    if args.save_chains is not None:
        shutil.copytree(work / "chains", args.save_chains)
