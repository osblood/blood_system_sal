#!/usr/bin/env python3
"""system: what both say of this machine. Numbers that move are compared by their kind, and the large ones by their size."""
import re, sys
from files import Place
from service import KNOWN, both, call, cases, plain


def one(method, params, change=lambda x: x):
    return lambda: [change(plain(x)) for x in both(lambda s: call(s, "system", method, params))]


def shape(x):
    """The fields and their kinds. Of a list the fields that any of its rows has."""
    if isinstance(x, dict):
        return {k: shape(v) for k, v in x.items()}
    if isinstance(x, list):
        out = {}
        for y in x:
            if not isinstance(y, dict):
                return [type(y).__name__]
            out.update({k: "any" for k in y})
        return [sorted(out)]
    return "number" if isinstance(x, (int, float)) and not isinstance(x, bool) else type(x).__name__


def near(a, unit):
    return round(a / unit)


def disks(x):
    return sorted(({**d, "free": 0, "available": 0} for d in x), key=str)


MOVES = {"at", "uptime_ms", "cpu_percent", "load1", "load5", "load15", "disk_read_rate", "disk_write_rate", "history_ms", "processes", "top_cpu", "top_memory", "services", "attention", "cores"}


def now(x):
    """What stands still by its value, the rest by its fields, and sizes to within a gigabyte."""
    G = 1 << 30
    out = {k: v for k, v in x.items() if k not in MOVES}
    out["moves"] = shape({k: x.get(k) for k in MOVES - {"attention"}})
    out["cores"] = len(x["cores"])
    out["uptime"] = near(x["uptime_ms"], 60000)
    out["memory"] = {k: v if k in ("total", "swap_total", "pressure") else near(v or 0, 4 * G) for k, v in x["memory"].items()}
    out["network"] = shape(x["network"])
    out["volumes"] = [{**v, "available": near(v["available"], 50 * G), "used": near(v["used"], 50 * G), "percent": near(v["percent"], 5)} for v in x["volumes"]]
    out["sensors"] = {"gpu": shape(x["sensors"].get("gpu")), "missing": x["sensors"]["missing"], "temperatures": sorted(t["label"] for t in x["sensors"]["temperatures"])}
    out["services"] = sorted(s["name"] for s in x["services"])
    return out


def space(x):
    """Each folder with what it is. Both measured at another time, so without sizes, and without the growth, which needs an earlier measurement."""
    return [[v["mount"] for v in x["volumes"]], [[p["entry"]["path"], p["entry"]["kind"], p["entry"]["regenerable"]] for p in x["places"]]]


OWN = re.compile(r"sal|^(PWD|OLDPWD|SHLVL|_|INVOCATION_ID|JOURNAL_STREAM)$|^HERO_PROC_", re.I)


def env(x):
    """All but what hero_proc gives to each service for itself."""
    return sorted((e["key"], e["value"]) for e in x if not OWN.search(e["key"]) and "sal" not in e["value"])


KNOWN.update({k: "Rust cannot read its archive while hero_db does not run, ours has its own" for k in ("free: no result", "benchmark: no result")})
place = Place("system")


def refused(name, make):
    """A folder of a test that is no cache: nobody may take it away."""
    def work(do, folder):
        path = make(folder)
        return [do("system", "system_free", {"req": {"path": str(path)}}), (folder / "one.txt").exists(), (folder / "sub").exists()]
    return lambda: place.on_both(name, work)


ALL = {
    "info": one("system_info", {}, lambda x: {**x, "uptime_s": near(x.get("uptime_s", 0), 60)}),
    "stats": one("system_stats", {}, shape),
    "disks": one("system_disks", {}, disks),
    "paths": one("system_paths", {}),
    "env": one("system_env", {}, env),
    "now": one("system_now", {}, now),
    "history": one("system_history", {"req": {}}, shape),
    "history: 5 points": one("system_history", {"req": {"points": 5}}, lambda x: [len(x) <= 5, shape(x)]),
    "space": one("system_space", {}, space),
    "probe": one("host_probe", {"req": {}}),
    **{f"probe: ssh {a}": one("host_probe", {"req": {"ssh": a}}) for a in ("@h", "root@", "h:x", "h:0", "[fe80::1", "[a]b")},
    "free: files": refused("free files", lambda f: f / "sub"),
    "free: a file": refused("free file", lambda f: f / "one.txt"),
    "free: a link": refused("free link", lambda f: f / "folder_link"),
    "free: nothing there": refused("free none", lambda f: f / "test_none"),
    "free: not absolute": one("system_free", {"req": {"path": "test_none"}}),
    "free: no result": one("system_free_result", {"op_id": "op_test_none"}),
    "benchmark: no result": one("system_benchmark_result", {"op_id": "op_test_none"}),
    "benchmark: no threads": one("system_benchmark", {"req": {"sections": ["cpu"], "cpu_threads": 0}}),
}
try:
    code = cases(ALL, sys.argv[1:])
finally:
    place.clean()
sys.exit(code)
