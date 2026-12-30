#!/usr/bin/env python3
"""How fast both are, on the same work, one after the other, each several times. Run it on a quiet machine and with a release
build (make release). It prints a table: the middle time of each, in milliseconds. What it makes is named test_ and goes away."""
import os, pathlib, shutil, statistics, sys, time
from service import BLOOD, RUST, call

ROOT = pathlib.Path(os.environ.get("PATH_VAR", pathlib.Path.home() / "hero/var")) / "test_blood_system_sal_speed"
WAIT = {"wait_ms": 60000, "title": "test_speed"}


def tree():
    shutil.rmtree(ROOT, ignore_errors=True)
    (ROOT / "tree").mkdir(parents=True)
    (ROOT / "one").mkdir()
    for d in range(50):
        (ROOT / f"tree/d{d}").mkdir()
        for f in range(60):
            (ROOT / f"tree/d{d}/f{f}.txt").write_text(f"line of {d} {f}\n" * 60 + ("needle\n" if f == 7 else ""))
    with open(ROOT / "one/large", "wb") as f:
        for _ in range(256):
            f.write(os.urandom(1 << 20))


def go(service, domain, method, req):
    r = call(service, domain, method, {"req": {**req, "op": WAIT}})
    if "error" in r or r.get("state") != "succeeded":
        raise SystemExit(f"{service} {method}: {r}")
    call(service, "op", "op_delete", {"op_id": r["op_id"]})


T = str(ROOT)
out = lambda s, end: f"{T}/{s}.{end}"
WORK = {
    "one small call (path_exists)": (15, lambda s: call(s, "path", "path_exists", {"path": T})),
    "all processes (process_list)": (9, lambda s: call(s, "process", "process_list", {"filter": {}})),
    "a command (true)": (15, lambda s: go(s, "cmd", "cmd_exec", {"program": "true"})),
    "find in 3000 files": (9, lambda s: go(s, "path", "path_find", {"root": T + "/tree", "name_glob": ["*7.txt"], "include_hidden": False, "respect_gitignore": False, "follow_symlinks": False})),
    "search in 3000 files": (9, lambda s: go(s, "path", "path_grep", {"root": T + "/tree", "pattern": "need.e", "fixed_string": False, "case_insensitive": False, "respect_gitignore": False, "include_hidden": False, "binary": False})),
    "sha256 of 256 MB": (5, lambda s: go(s, "path", "path_hash", {"path": T + "/one/large", "algo": "sha256"})),
    "tar.gz of 3000 files": (5, lambda s: go(s, "archive", "archive_create", {"root": T + "/tree", "dest": out(s, "tar.gz"), "format": "auto", "overwrite": True})),
    "tar.zst of 256 MB": (3, lambda s: go(s, "archive", "archive_create", {"root": T + "/one", "dest": out(s, "tar.zst"), "format": "auto", "overwrite": True})),
}


def main():
    tree()
    try:
        print(f"{'':34}{'Rust':>9}{'Blood':>9}")
        for what, (times, work) in WORK.items():
            if len(sys.argv) > 1 and not any(a in what for a in sys.argv[1:]):
                continue
            took = {RUST: [], BLOOD: []}
            for i in range(times + 1):
                for s in (RUST, BLOOD) if i % 2 else (BLOOD, RUST):
                    begun = time.perf_counter()
                    r = work(s)
                    if isinstance(r, dict) and "error" in r:
                        raise SystemExit(f"{s} {what}: {r}")
                    if i:  # the first is to warm up
                        took[s].append((time.perf_counter() - begun) * 1000)
            print(f"{what:34}{statistics.median(took[RUST]):9.1f}{statistics.median(took[BLOOD]):9.1f}")
    finally:
        shutil.rmtree(ROOT, ignore_errors=True)


main()
