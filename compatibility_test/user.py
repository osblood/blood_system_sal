#!/usr/bin/env python3
"""user: the same calls to both. Only what reads, what is refused, and repairs that are not done: no account, right, limit or
network is ever changed here, and nothing in this file may become a call that would."""
import sys
from service import KNOWN, both, call, cases, plain

KNOWN["result: unknown"] = "Rust asks its archive in hero_db, which need not run here; ours has its own"


def one(method, params):
    return lambda: [plain(x) for x in both(lambda s: call(s, "user", method, params))]


def refused(method, params):
    """An operation that ends by itself: its answer, its result, and what it wrote."""
    def work(service):
        params["req"]["op"] = {"wait_ms": 20000, "title": "test_user"}
        first = call(service, "user", method, params)
        by_id = {"op_id": first.get("op_id", "")}
        out = [first, call(service, "user", method + "_result", by_id), call(service, "op", "op_logs", {"req": by_id})]
        call(service, "op", "op_delete", by_id)
        return [plain(x) for x in out]
    return lambda: both(work)


def create(name, **more):
    return refused("user_create", {"req": {"name": name, **more}})


ME = "builder"
WRONG = {"empty": "", "a digit first": "1a", "capitals": "Test", "a folder up": "../x", "a dot": "a.b", "two lines": "a\nroot:x", "quotes": 'a"\\\t', "33 letters": "a" * 33, "not ascii": "é"}

ALL = {
    "current": one("user_current", {}),
    "accounts": one("user_os_list", {}),
    "groups": one("user_os_groups", {}),
    "Hero users": one("user_list", {}),
    "info": one("user_info", {"name": ME}),
    "info: none": one("user_info", {"name": "test_none"}),
    "info: root": one("user_info", {"name": "root"}),
    "host": one("user_host_verify", {}),
    **{f"name: {k}": one("user_info", {"name": v}) for k, v in WRONG.items()},
    **{f"{m}: wrong name": one(m, {"req": {"name": "A b"}}) for m in ["user_create", "user_delete", "user_reset", "user_limits_set"]},
    "repair: wrong name": one("user_repair", {"req": {"name": "A b", "dry_run": True}}),
    "repair: name and all": one("user_repair", {"req": {"name": ME, "all": True, "dry_run": True}}),
    "repair: nothing": one("user_repair", {"req": {"dry_run": True}}),
    "repair: all, not done": refused("user_repair", {"req": {"all": True, "dry_run": True}}),
    "repair: one, not done": refused("user_repair", {"req": {"name": ME, "dry_run": True}}),
    "repair: none": refused("user_repair", {"req": {"name": "test_none", "dry_run": True}}),
    "repair: root": refused("user_repair", {"req": {"name": "root", "dry_run": True}}),
    "create: root": create("root"),
    "create: a system account": create("daemon"),
    "create: the account of the SAL": create(ME),
    "create: wrong memory": create("root", memory="8X"),
    "create: wrong cpu": create("root", cpu="8"),
    "create: cpu of two lines": create("root", cpu="100%\nMemoryMax=infinity"),
    "reset: root": refused("user_reset", {"req": {"name": "root"}}),
    "reset: a system account": refused("user_reset", {"req": {"name": "daemon"}}),
    "delete: none": refused("user_delete", {"req": {"name": "test_none"}}),
    "delete: root": refused("user_delete", {"req": {"name": "root"}}),
    "limits: nothing": one("user_limits_set", {"req": {"name": ME}}),
    "limits: none": one("user_limits_set", {"req": {"name": "test_none", "memory": "2G"}}),
    "limits: wrong memory": one("user_limits_set", {"req": {"name": "test_none", "memory": "2X"}}),
    "limits: too much memory": one("user_limits_set", {"req": {"name": "test_none", "memory": "99999999999G"}}),
    "limits: wrong cpu": one("user_limits_set", {"req": {"name": "test_none", "cpu": "0%"}}),
    "result: unknown": one("user_create_result", {"op_id": "op_none"}),
}

if __name__ == "__main__":
    sys.exit(cases(ALL, sys.argv[1:]))
