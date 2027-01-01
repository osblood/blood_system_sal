#!/usr/bin/env python3
"""Subvolumes and snapshots, on the disk of this Hero when that is btrfs. They go away again. Not the quotas: those are of the whole disk."""
import os, pathlib, subprocess, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "compatibility_test"))
from service import OURS as BLOOD, call

VAR = pathlib.Path.home() / "hero/var"
one, two, three = (VAR / f"test_sal_{x}" for x in ("one", "two", "three"))
bad = 0


def ok(what, good, seen=""):
    global bad
    bad += not good
    print("ok     " if good else "WRONG  ", what, "" if good else str(seen)[:900])


def ask(method, **p):
    return call(BLOOD, "btrfs", method, p)


if subprocess.run(["stat", "-fc", "%T", VAR], capture_output=True, text=True).stdout.strip() != "btrfs":
    sys.exit(print("left out: ~/hero/var is not on btrfs"))
for p in (three, two, one):
    if p.exists():
        ask("btrfs_subvolume_delete", path=str(p))
r = ask("btrfs_subvolume_create", path=str(one))
ok("one is made, also deep below the mount point", r.get("path") == str(one) and one.is_dir(), r)
(one / "f").write_text("first")
r = ask("btrfs_snapshot", req={"source": str(one), "dest": str(two)})
(one / "f").write_text("second")
ok("a snapshot keeps what was there", "error" not in r and (two / "f").read_text() == "first", r)
r = ask("btrfs_snapshot", req={"source": str(one), "dest": str(three), "readonly": True})
ok("one that is only to be read", "error" not in r and not os.access(three, os.W_OK), r)
r = ask("btrfs_snapshot", req={"source": str(one), "dest": str(two)})
ok("not over one that is there", "error" in r and (two / "f").read_text() == "first", r)
r = ask("btrfs_subvolume_info", path=str(one))
ok("it is known", r.get("path") == str(one) and r.get("uuid"), r)
r = str(ask("btrfs_subvolume_list", path=str(VAR)))
ok("all three are in the list", all(p.name in r for p in (one, two, three)), r)
for p in (three, two, one):
    r = ask("btrfs_subvolume_delete", path=str(p))
    ok(f"{p.name} is taken away", r is True and not p.exists(), r)
sys.exit(bad > 0)
