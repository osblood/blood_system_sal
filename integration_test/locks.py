#!/usr/bin/env python3
"""An operation that is deleted the moment it ends gives back its lock and its slot: 400 times, on one path, four at once."""
import os, pathlib, sys, threading

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "compatibility_test"))
from service import OURS as BLOOD, call

late = []


def work(n):
    path = f"$PATH_VAR/test_blood_system_sal_locks_{os.getpid()}_{n}"
    for i in range(100):
        r = call(BLOOD, "path", "path_remove", {"req": {"path": path, "recursive": True, "missing_ok": True, "op": {"wait_ms": 5000, "title": "test_locks"}}})
        if not r.get("done"):
            late.append((n, i, r))
            call(BLOOD, "op", "op_cancel", {"op_id": r["op_id"]})
            return
        call(BLOOD, "op", "op_delete", {"op_id": r["op_id"]})


all_of_them = [threading.Thread(target=work, args=(n,)) for n in range(4)]
[t.start() for t in all_of_them], [t.join() for t in all_of_them]
empty = [l for l in call(BLOOD, "log", "log_tail", {"req": {"lines": 1000, "src_prefix": "sal.op"}}) if not l["msg"]]
print("WRONG  " if empty else "ok     ", "each has its line in the log", len(empty) or "")
print("WRONG  " if late else "ok     ", "deleted at once, and nothing stays locked", late[:2] or "")
sys.exit(bool(late or empty))
