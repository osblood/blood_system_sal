#!/usr/bin/env python3
"""btrfs: the same calls to both. Only what reads, and changes at places that are not there: no subvolume, snapshot or quota
is ever made, changed or removed here."""
import sys
from service import KNOWN, both, call, cases, plain

KNOWN.update({w: "Rust asks the btrfs tools, which only know a mount point; ours asks the kernel, so it works for any folder" for w in ("btrfs_quota_list: home", "btrfs_quota_list: a file")})


def one(method, params):
    return lambda: [plain(x) for x in both(lambda s: call(s, "btrfs", method, params))]


NONE, IN_NONE = "~/test_btrfs_none", "~/test_btrfs_none/x"
BY_PATH = ["btrfs_usage", "btrfs_subvolume_list", "btrfs_subvolume_info", "btrfs_quota_list"]
CHANGES = ["btrfs_subvolume_create", "btrfs_subvolume_delete", "btrfs_quota_enable"]


def snapshot(source, dest, **more):
    return one("btrfs_snapshot", {"req": {"source": source, "dest": dest, **more}})


ALL = {
    "mounts": one("btrfs_mounts", {}),
    **{f"{m}: home": one(m, {"path": "~"}) for m in BY_PATH},
    **{f"{m}: a file": one(m, {"path": "$PATH_CODE/blood_system_sal/Makefile"}) for m in BY_PATH},
    **{f"{m}: not there": one(m, {"path": NONE}) for m in BY_PATH},
    **{f"{m}: outside": one(m, {"path": "/etc"}) for m in BY_PATH + CHANGES},
    **{f"{m}: no path": one(m, {"path": ""}) for m in BY_PATH + CHANGES},
    **{f"{m}: folder not there": one(m, {"path": IN_NONE}) for m in CHANGES},
    "create: there already": one("btrfs_subvolume_create", {"path": "$PATH_CODE"}),
    "snapshot: there already": snapshot("~", "$PATH_CODE"),
    "snapshot: folder not there": snapshot(NONE, IN_NONE, readonly=True),
    "snapshot: from outside": snapshot("/etc", IN_NONE),
    "snapshot: to outside": snapshot("~", "/etc/test_x"),
    "limit: not there": one("btrfs_quota_limit", {"req": {"path": NONE, "max_bytes": 1000}}),
    "limit: none, not there": one("btrfs_quota_limit", {"req": {"path": NONE}}),
    "limit: outside": one("btrfs_quota_limit", {"req": {"path": "/etc", "max_bytes": 1000}}),
}

if __name__ == "__main__":
    sys.exit(cases(ALL, sys.argv[1:]))
