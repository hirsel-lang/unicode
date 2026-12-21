#!/usr/bin/env python3
"""Matched before/after benchmark for grapheme iteration and cell width.

    width_bench.py fixtures OUT --corpora HL/bench/core-std   write the input groups
    width_bench.py arms OUT --base REV                         build the three arms
    width_bench.py measure ARMS FIXTURES [--samples 7]         interleaved timing, JSON rows

The method follows Hirsel's bench/core-std/unicode_bench.py (Verification): the input
classes come from its unicode_corpora.py (UNICODE.md section 4), each arm calls one
operation once per input file so per-call setup counts, each sample is one process that
times only its loop (DONE ns), arms run interleaved in rotating order, every raw sample is
kept, and results are checked outside the timed region. All arms must report the same
checksum for the same op and group, and ASCII groups must also match an independent
Python oracle.

Arms: `base` is the library at REV (no fast path, iteration only), `nofast` is this tree
with the ASCII fast path removed, and `head` is this tree.
"""
import argparse
import json
import platform
import shutil
import statistics
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CLASSES = ("ascii", "cjk", "emoji", "zwj", "markup", "alternating", "combining")
SIZES = ("32", "1k", "64k")
FAST_PATH = '''    if lead < 0x80 && lead != 0x0d {
        let next_at = start + 1
        if next_at == list.len(raw) || raw[next_at] < 0x80 {
            return next_at
        }
    }
'''
CELLS = "ucd.cells(text, Narrow, 4)"
FOLD_PRIME = 0x100000001B3
M64 = (1 << 64) - 1


def hirsel():
    return shutil.which("hirsel") or sys.exit("hirsel is not on PATH")


def fixtures(out, corpora):
    sys.path[:0] = [str(corpora)]
    import unicode_corpora  # noqa: E402  Verification's generator, used read-only

    groups = {}
    valid = unicode_corpora.valid_groups()
    for kind in CLASSES:
        for size in SIZES:
            groups[f"{kind}-{size}"] = valid[f"v-{kind}-{size}"]
    # Pathological: one base followed by a long run of combining marks, a single cluster.
    for size, n in (("32", 32), ("1k", 1024), ("64k", 65536)):
        run = ("a" + "\u0301" * ((n - 1) // 2)).encode()
        groups[f"combining-run-{size}"] = [run] * 4
    groups["source"] = [data for _, data in unicode_corpora.source_files(corpora.parents[1])]
    for name, files in groups.items():
        d = out / name
        d.mkdir(parents=True, exist_ok=True)
        names = []
        for i, data in enumerate(files):
            data.decode("utf-8")
            (d / f"{i:04}.txt").write_bytes(data)
            names.append(f"{i:04}.txt")
        (d / "list.txt").write_text("\n".join(names) + "\n")
    print(f"wrote {len(groups)} groups to {out}")


def build_arm(out, name, tree, cells):
    h = hirsel()
    work = out / name
    work.mkdir(parents=True, exist_ok=True)
    packed = subprocess.run([h, "pack", str(tree), "--output", str(work / "unicode.hpkg")],
                            check=True, capture_output=True, text=True).stdout.split()
    digest = packed[2]
    hcfg = (HERE / "consumer/hirsel.hdata.in").read_text().replace("@UNICODE_ROOT@", digest)
    (work / "hirsel.hdata").write_text(hcfg)
    main = (HERE / "consumer/main.hirsel").read_text().replace("@CELLS@", cells)
    (work / "main.hirsel").write_text(main)
    subprocess.run([h, "lock", str(work)], check=True, capture_output=True)
    subprocess.run([h, "build", str(work), "--frozen", "--release", "-o", str(work / "bench")],
                   check=True)
    return digest


def arms(out, base):
    out.mkdir(parents=True, exist_ok=True)
    trees = out / "trees"
    shutil.rmtree(trees, ignore_errors=True)
    for name, rev in (("base", base), ("head", "HEAD")):
        dest = trees / name
        dest.mkdir(parents=True)
        archive = subprocess.run(["git", "-C", str(ROOT), "archive", rev],
                                 check=True, capture_output=True).stdout
        subprocess.run(["tar", "-x", "-C", str(dest)], input=archive, check=True)
    nofast = trees / "nofast"
    shutil.copytree(trees / "head", nofast)
    grapheme = nofast / "text/grapheme.hirsel"
    source = grapheme.read_text()
    if FAST_PATH not in source:
        sys.exit("fast path block not found in text/grapheme.hirsel")
    grapheme.write_text(source.replace(FAST_PATH, ""))
    meta = {"base": base, "head": subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"],
                                                 check=True, capture_output=True, text=True).stdout.strip()}
    for name, cells in (("base", "0"), ("nofast", CELLS), ("head", CELLS)):
        meta[f"{name}_root"] = build_arm(out, name, trees / name, cells)
    (out / "arms.json").write_text(json.dumps(meta, indent=1) + "\n")
    print(json.dumps(meta, indent=1))


def fold(h, x):
    return ((h ^ x) * FOLD_PRIME) & M64


def ascii_oracle(op, texts, iters):
    """Independent answers for ASCII-only inputs: every byte is its own cluster except
    CR LF, printable bytes take one cell, a tab advances to the next multiple of 4 and other
    controls take 0."""
    checksum = 0
    for _ in range(iters):
        for t in texts:
            if op == "iter":
                h, at = 0, 0
                while at < len(t):
                    hi = at + (2 if t[at:at + 2] == b"\r\n" else 1)
                    h = fold(h, (at << 20) | hi)
                    at = hi
                x = h
            else:
                col = 0
                for b in t:
                    if b == 9:
                        col += 4 - col % 4
                    elif 0x20 <= b < 0x7F:
                        col += 1
                x = col
            checksum = fold(checksum, x)
    return checksum


def run_one(arm_dir, fixtures_dir, op, group, iters):
    out = subprocess.run([str(arm_dir / "bench"), op, group, str(iters)], cwd=fixtures_dir,
                         check=True, capture_output=True, text=True).stdout.split()
    if len(out) != 6 or out[0] != "DONE" or out[2] != "RESULT" or int(out[3]) != iters:
        raise SystemExit(f"{arm_dir.name} {op} {group}: malformed output {out}")
    return int(out[1]), int(out[4]), int(out[5])


def measure(arms_dir, fixtures_dir, samples, target_bytes):
    meta = json.loads((arms_dir / "arms.json").read_text())
    rows = []
    groups = sorted(p.name for p in fixtures_dir.iterdir() if (p / "list.txt").exists())
    for group in groups:
        names = (fixtures_dir / group / "list.txt").read_text().split()
        texts = [(fixtures_dir / group / n).read_bytes() for n in names]
        size = sum(len(t) for t in texts)
        iters = max(1, target_bytes // max(1, size))
        for op in ("iter", "cells"):
            names_ = ["base", "nofast", "head"] if op == "iter" else ["nofast", "head"]
            raw = {a: [] for a in names_}
            sums = {}
            for s in range(samples + 1):  # sample 0 is the warmup, not scored
                order = names_[s % len(names_):] + names_[:s % len(names_)]
                for a in order:
                    ns, nbytes, checksum = run_one(arms_dir / a, fixtures_dir, op, group, iters)
                    if nbytes != size:
                        raise SystemExit(f"{a} {group}: read {nbytes} bytes, expected {size}")
                    if sums.setdefault(a, checksum) != checksum:
                        raise SystemExit(f"{a} {op} {group}: checksum changed between samples")
                    if s:
                        raw[a].append(ns)
            if len(set(sums.values())) != 1:
                raise SystemExit(f"{op} {group}: arms disagree {sums}")
            if all(b < 0x80 for t in texts for b in t):
                expected = ascii_oracle(op, texts, iters)
                if next(iter(sums.values())) != expected:
                    raise SystemExit(f"{op} {group}: oracle {expected} != arms {sums}")
            per = {a: statistics.median(v) / (iters * len(texts)) for a, v in raw.items()}
            rows.append({"group": group, "op": op, "inputs": len(texts), "bytes": size,
                         "iters": iters, "ns_per_call_median": per,
                         "bytes_per_ns": {a: size / (statistics.median(v) / iters) for a, v in raw.items()},
                         "raw_ns": raw})
    report = {"arms": meta, "host": platform.node(), "machine": platform.machine(),
              "cpu": cpu_model(), "samples": samples, "rows": rows}
    print(json.dumps(report, indent=1))


def cpu_model():
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fixtures")
    f.add_argument("out", type=Path)
    f.add_argument("--corpora", type=Path, required=True)
    a = sub.add_parser("arms")
    a.add_argument("out", type=Path)
    a.add_argument("--base", required=True)
    m = sub.add_parser("measure")
    m.add_argument("arms", type=Path)
    m.add_argument("fixtures", type=Path)
    m.add_argument("--samples", type=int, default=7)
    m.add_argument("--target-bytes", type=int, default=8 << 20)
    args = p.parse_args()
    if args.cmd == "fixtures":
        fixtures(args.out.resolve(), args.corpora.resolve())
    elif args.cmd == "arms":
        arms(args.out.resolve(), args.base)
    else:
        measure(args.arms.resolve(), args.fixtures.resolve(), args.samples, args.target_bytes)


if __name__ == "__main__":
    main()
