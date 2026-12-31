#!/usr/bin/env python3
"""guest, build, and the methods of container and log that the other files leave out: only what reads, and what is refused or
cannot be found. Not here, for it would change what is not ours: prune, solution_forget, config_reset_all, log_level_set,
engine_deploy on this box."""
import sys
from service import KNOWN, both, call, cases, plain

KNOWN.update({w: "Rust asks its archive in hero_db, which need not run here; ours has its own" for w in (
    "build: result of none", "build: status of none", "build: logs of none", "build: artifacts of none", "build: fetch of none", "guest: op of none", "solution: result of none")})
WAIT = {"wait_ms": 20000, "title": "test_rest"}


def one(domain, method, params, change=lambda x: x):
    return lambda: [plain(change(x)) for x in both(lambda s: call(s, domain, method, params))]


def long(domain, method, **req):
    """An operation that cannot do what is asked: its answer, its result and what it wrote."""
    def work(service):
        first = call(service, domain, method, {"req": {**req, "op": WAIT}})
        by = {"op_id": first.get("op_id", "")}
        out = [first, call(service, domain, method + "_result", by), call(service, "op", "op_logs", {"req": by})] if by["op_id"] else [first]
        if by["op_id"]:
            call(service, "op", "op_delete", by)
        return plain(out)
    return lambda: both(work)


def kinds(x):
    """Numbers that move by their kind."""
    return {k: type(v).__name__ for k, v in x.items()} if isinstance(x, dict) and "error" not in x else x


GUEST = {"name": "hero_w_00000000", "image": "hero_os_minimal:test_none", "hostname": "", "token": "test_token", "bus_peer": "", "autoupdate": False, "memory_bytes": 0, "cpus": 0}
guest = lambda **more: one("guest", "guest_create", {"req": {**GUEST, **more}})
NONE = "op_test_none"
build = lambda **more: one("container", "solution_build", {"req": {"services": [], "compile": False, "production": False, "reset": False, **more}})

ALL = {
    "guest: engine": one("guest", "guest_engine_info", {}),
    "guest: create": guest(),
    "guest: wrong name": guest(name="test_guest"),
    "guest: wrong image": guest(image="ubuntu"),
    "guest: wrong host": guest(hostname="A_b"),
    "guest: wrong token": guest(token="a b"),
    "guest: wrong peer": guest(bus_peer="http://x"),
    "guest: too much memory": guest(memory_bytes=2 ** 40),
    "guest: too many cpus": guest(cpus=99),
    "guest: look": one("guest", "guest_inspect", {"req": {"name": "hero_w_00000000"}}),
    "guest: start of none": one("guest", "guest_start", {"req": {"name": "hero_w_00000000"}}),
    "guest: remove of none": one("guest", "guest_remove", {"req": {"name": "hero_w_00000000", "volume": False}}),
    "guest: op of none": one("guest", "guest_op_get", {"op_id": NONE}),
    "guest: wait of none": one("guest", "guest_op_wait", {"req": {"op_id": NONE, "timeout_ms": 10}}),
    "build: result of none": one("build", "build_run_result", {"op_id": NONE}),
    "build: status of none": one("build", "build_status", {"id": NONE}),
    "build: logs of none": one("build", "build_logs", {"input": {"id": NONE}}),
    "build: artifacts of none": one("build", "build_artifacts", {"id": NONE}),
    "build: fetch of none": one("build", "build_artifacts_fetch", {"input": {"id": NONE, "dest_dir": "$PATH_VAR/test_none"}}),
    "build: fetch to a place outside": one("build", "build_artifacts_fetch", {"input": {"id": NONE, "dest_dir": "/etc/x"}}),
    "build: a repo outside": one("build", "build_run", {"input": {"repo": "/etc"}}),
    "build: no repo there": one("build", "build_run", {"input": {"repo": "$PATH_VAR/test_none"}}),
    "engine: deploy to a wrong host": long("container", "engine_deploy", ssh="a b;c", engine="docker", install=False, user_group=False),
    "engine: close of none": one("container", "engine_forward_close", {"name": "test_none"}),
    "engine: close with a wrong name": one("container", "engine_forward_close", {"name": "../x"}),
    "engine: forwards": one("container", "engine_forward_list", {}),
    "raw: none": one("container", "container_inspect_raw", {"req": {"id": "test_none"}}),
    "pull: wrong name": long("container", "image_pull", image="A b"),
    "pull: nothing": long("container", "image_pull", image=" "),
    "push: none": long("container", "image_push", image="localhost/test_none:1"),
    "solution: status": one("container", "solution_status", {"target": {}}),
    "solution: wrong name": long("container", "solution_start", image="ubuntu:24.04", name="a/b", reset=False),
    "solution: no image": long("container", "solution_start", image="test_none:1", name="test_none", reset=False),
    "solution: not one": long("container", "solution_start", image="docker.io/library/ubuntu:24.04", name="test_none", reset=False),
    "solution: export nothing": long("container", "solution_export", overwrite=False),
    "solution: export both": long("container", "solution_export", name="test_none", image="test_none:1", overwrite=False),
    "solution: export of none": long("container", "solution_export", name="test_none", dest="$PATH_VAR/test_none.tgz", overwrite=False),
    "solution: import of none": long("container", "solution_import", src="$PATH_VAR/test_none.tgz"),
    "solution: import from outside": long("container", "solution_import", src="/etc/x.tgz"),
    "solution: result of none": one("container", "solution_start_result", {"op_id": NONE}),
    "solution: services": one("container", "solution_services", {"refresh": False}),
    # Only what both are known to refuse: what is not refused begins a build.
    "solution: build of a wrong service": build(services=["x;rm"]),
    "solution: build with a name of its own": build(custom=[{"name": "hero_os_core", "services": []}]),
    "solution: build on a wrong base": build(custom=[{"name": "x", "base": "builder", "services": []}]),
    "solution: build of a wrong org": build(custom=[{"name": "x", "services": ["a/b/c"]}]),
    "solution: build of two orgs": build(custom=[{"name": "a", "services": ["x_org/l"]}, {"name": "b", "services": ["y_org/l"]}]),
    "solution: build with a wrong push": build(push="docker.io/My Org"),
    "log: last lines": one("log", "log_tail", {"req": {"lines": 3}}, lambda x: [sorted(set(l) & {"at", "level", "msg", "src"}) for l in x] if isinstance(x, list) else x),
    "log: level": one("log", "log_level_get", {}),
    "log: search": one("log", "log_search", {"req": {"src_prefix": "test_none"}}),
    "op: numbers": one("op", "op_stats", {}, kinds),
}

if __name__ == "__main__":
    sys.exit(cases(ALL, sys.argv[1:]))
