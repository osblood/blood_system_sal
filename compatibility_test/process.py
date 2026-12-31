#!/usr/bin/env python3
"""process: the same questions to both, about processes that this test starts itself."""
import os, re, signal, subprocess, sys, time
from service import both, call, cases, plain


def one(method, params, change=lambda x: x):
    return lambda: [change(call(s, "process", method, params)) for s in ("hero_system_sal", "blood_system_sal")]


def on(script, work):
    """Each of the two gets a family of its own: a shell with a child. The numbers in the answers become names."""
    def run(service):
        p = subprocess.Popen(["bash", "-c", script, "test_sal"], start_new_session=True, stdout=subprocess.DEVNULL)
        time.sleep(0.4)
        kids = [int(x) for x in subprocess.run(["pgrep", "-P", str(p.pid)], capture_output=True, text=True).stdout.split()]
        try:
            out = [plain(x) for x in work(lambda method, params: call(service, "process", method, params), p, kids)]
        finally:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):  # macOS says the second of a group that only waits to be asked
                pass
            p.wait()
        text = repr(out)
        for i, k in enumerate(kids):
            text = re.sub(rf"\b{k}\b", f"kid{i}", text)
        return re.sub(rf"\b{p.pid}\b", "me", text)
    return lambda: both(run)


def info(x):
    """What cannot be the same at two moments, and what we say and Rust does not."""
    if isinstance(x, list):
        return [info(y) for y in x]
    return {k: v for k, v in x.items() if k not in ("cpu_percent", "threads", "rss_bytes", "virt_bytes", "started_at", "user", "uid")} if "pid" in x else x


op = {"wait_ms": 9000, "title": "test_process"}
done = lambda do, first, result: [first.get("state"), do(result, {"op_id": first["op_id"]}) if "op_id" in first else first]
FAMILY = "sleep 60 & sleep 61 & wait"
DEAF = "trap '' TERM; while true; do sleep 0.1; done"


def killed(**req):
    return lambda do, p, kids: done(do, do("process_kill", {"req": {**{k: v(p) if callable(v) else v for k, v in req.items()}, "op": op}}), "process_kill_result")


def sort_result(work):
    def f(do, p, kids):
        state, r = work(do, p, kids)
        return [state, {k: sorted(v) for k, v in r.items()} if "killed" in r else r]
    return f


ALL = {
    "get: this test": lambda: both(lambda s: info(call(s, "process", "process_get", {"pid": os.getpid()}))),
    "get: 1": one("process_get", {"pid": 1}, info),
    "get: gone": one("process_get", {"pid": 4194304}),
    "get: 0": one("process_get", {"pid": 0}),
    "list: of a parent": on(FAMILY, lambda do, p, kids: info(do("process_list", {"filter": {"parent_pid": p.pid}}))),
    "list: by its command": on(FAMILY, lambda do, p, kids: info(do("process_list", {"filter": {"cmd_regex": "^sleep 6[01]$", "parent_pid": p.pid}}))),
    "list: wrong pattern": one("process_list", {"filter": {"name_regex": "("}}, lambda x: x["error"][:12]),
    "list: nobody": one("process_list", {"filter": {"name_regex": "^test_nobody$"}}),
    "tree: of one": on(FAMILY, lambda do, p, kids: [[info(n["info"]), n["children"]] for n in do("process_tree", {"pid": p.pid})]),
    "tree: gone": one("process_tree", {"pid": 4194304}),
    "signal: probe": on(FAMILY, lambda do, p, kids: [do("process_signal", {"req": {"pid": p.pid, "signal": "probe", "tree": False}})]),
    "signal: tree": on(FAMILY, lambda do, p, kids: [do("process_signal", {"req": {"pid": p.pid, "signal": "probe", "tree": True}})]),
    "signal: stop and go on": on(FAMILY, lambda do, p, kids: [do("process_signal", {"req": {"pid": kids[0], "signal": "stop", "tree": False}}), info(do("process_get", {"pid": kids[0]})), do("process_signal", {"req": {"pid": kids[0], "signal": "cont", "tree": False}})]),
    "signal: 1": one("process_signal", {"req": {"pid": 1, "signal": "probe", "tree": False}}),
    "signal: all below 1": one("process_signal", {"req": {"pid": 1, "signal": "probe", "tree": True}}, lambda x: x["error"][:12]),
    "signal: gone": one("process_signal", {"req": {"pid": 4194304, "signal": "probe", "tree": False}}),
    "kill: a tree": on(FAMILY, sort_result(killed(pid=lambda p: p.pid, tree=True))),
    "kill: one that is deaf": on(DEAF, sort_result(killed(pid=lambda p: p.pid, tree=False, grace_ms=300))),
    "kill: gone": lambda: both(lambda s: done(lambda m, q: call(s, "process", m, q), call(s, "process", "process_kill", {"req": {"pid": 4194304, "tree": False, "op": op}}), "process_kill_result")),
    "kill: no name fits": lambda: both(lambda s: done(lambda m, q: call(s, "process", m, q), call(s, "process", "process_kill", {"req": {"name_regex": "^test_nobody$", "tree": False, "op": op}}), "process_kill_result")),
    "kill: 1": one("process_kill", {"req": {"pid": 1, "tree": False}}),
    "kill: neither": one("process_kill", {"req": {"tree": False}}),
    "kill: both": one("process_kill", {"req": {"pid": 5, "name_regex": "x", "tree": False}}),
    "wait: ends": on("sleep 1", lambda do, p, kids: done(do, do("process_wait_exit", {"req": {"pid": p.pid, "timeout_ms": 5000, "op": op}}), "process_wait_exit_result")),
    "wait: too long": on(FAMILY, lambda do, p, kids: done(do, do("process_wait_exit", {"req": {"pid": p.pid, "timeout_ms": 300, "op": op}}), "process_wait_exit_result")),
    "wait: gone": lambda: both(lambda s: done(lambda m, q: call(s, "process", m, q), call(s, "process", "process_wait_exit", {"req": {"pid": 4194304, "timeout_ms": 0, "op": op}}), "process_wait_exit_result")),
    "sockets: of a process": on("exec python3 -c \"import socket,time\ns=socket.create_server(('127.0.0.1',0)); u=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); u.bind(('127.0.0.1',0)); time.sleep(60)\"",
                                lambda do, p, kids: [[x["proto"], x["local"].split(":")[0], x.get("state"), x["process"], x["pid"]] for x in do("process_sockets", {"pid": p.pid})]),
    "port: of the router": one("process_by_port", {"port": 9988}, lambda x: sorted({(s["proto"], s["local"], s.get("process", "")) for s in x if s.get("state") == "LISTEN"})),
    "port: nobody": one("process_by_port", {"port": 1}),
    "socket: of hero_proc": one("process_by_socket", {"path": "~/hero/var/sockets/local/hero_proc/rpc_bin.sock"}, lambda x: sorted({(s["local"], s.get("process", "")) for s in x if s["state"] == "LISTEN"})),
    "socket: refused": one("process_by_socket", {"path": "/etc/shadow"}),
}

if __name__ == "__main__":
    sys.exit(cases(ALL, sys.argv[1:]))
