#!/usr/bin/env python3
"""package: reads, searches and refusals at both. Nothing is installed or removed: each name in a refusal starts with `test_`, so
that not even a service that would take it could find a package."""
import sys
from service import KNOWN, both, call, cases, plain


def one(method, params, change=lambda x: x):
    return lambda: [change(plain(x)) for x in both(lambda s: call(s, "package", method, params))]


def change(names, **more):
    return {"req": {"names": names, **more}}


ALL = {
    "manager": one("package_manager", {}),
    "list": one("package_list", {}),
    "search: one name": one("package_search", {"query": "ripgrep"}),
    "search: many": one("package_search", {"query": "zstd"}),
    "search: nothing": one("package_search", {"query": "test_no_such_package"}),
    "search: empty": one("package_search", {"query": "  "}),
    "search: an option": one("package_search", {"query": "-y"}),
    "installed: yes": one("package_is_installed", {"name": "bash"}),
    "installed: no": one("package_is_installed", {"name": "test-no-such-package"}),
    "installed: an option": one("package_is_installed", {"name": "-y"}),
    **{f"{m}: no result": one(f"package_{m}_result", {"op_id": "op_test_none"}) for m in ("install", "remove", "update", "upgrade")},
    **{f"{m}: no names": one(f"package_{m}", change([])) for m in ("install", "remove")},
    **{f"{m}: {n}": one(f"package_{m}", change([n])) for m in ("install", "remove", "upgrade") for n in ("test_no-", "-test_no", "./test_no.deb", "test_no=1.2", "extra/test_no")},
    **{f"{m}: ssh {a}": one(f"package_{m}", change(["test_no"], ssh=a)) for m in ("install", "remove", "upgrade") for a in ("@h", "root@", "h:x", "[fe80::1")},
}
KNOWN.update({k: "Rust cannot read its archive while hero_db does not run, ours has its own" for k in ALL if k.endswith(": no result")})
sys.exit(cases(ALL, sys.argv[1:]))
