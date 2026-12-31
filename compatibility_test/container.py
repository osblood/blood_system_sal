#!/usr/bin/env python3
"""container: the same calls to both. What is made is named test_... and has the service in its name, for both use one engine.
It runs from an image that is here already, pulls nothing, and never touches what it did not make."""
import json, pathlib, re, shutil, sys
from service import KNOWN, RUST, both, call, cases, plain

KNOWN["result: unknown"] = "Rust asks its archive in hero_db, which need not run here; ours has its own"
IMAGE = "docker.io/library/ubuntu:24.04"
FOLDER = pathlib.Path.home() / "hero/var/test_blood_system_sal_container"
SHORT = lambda service: "rust" if service == RUST else "blood"


def even(x):
    """A result inside a text as what it is, and the environment in one order: the engine gives it in another each time."""
    if isinstance(x, list):
        return [even(v) for v in x]
    if not isinstance(x, dict):
        return x
    x = {k: json.loads(v) if k == "result_json" and isinstance(v, str) else v for k, v in x.items()}
    return {k: sorted(v) if k == "env" and isinstance(v, list) else even(v) for k, v in x.items()}


def tidy(x, service):
    """Without what an engine gives anew each time."""
    # Only names of our own end so: other images on this machine may have the word inside theirs.
    text = re.sub(rf"_{SHORT(service)}(?=\b|_all)|(?<=container/){SHORT(service)}(?=\.tar)", "_x", json.dumps(even(plain(x)), sort_keys=True, ensure_ascii=False))
    text = re.sub(r"\b[0-9a-f]{64}\b", "<id>", text)
    text = re.sub(r"\b[0-9a-f]{12}\b", "<short>", text)
    text = re.sub(r'"(created|read|cpu_percent|mem_used|mem_percent|net_rx|net_tx|block_read|block_write|ip_address|mountpoint|pids|host_port)": ("[^"]*"|-?[\d.e-]+)', r'"\1": "<n>"', text)
    text = re.sub(r"10\.\d+\.\d+\.\d+", "<ip>", text)
    return json.loads(text)


def one(method, params, change=lambda x: x):
    return lambda: both(lambda s: tidy(change(call(s, "container", method, params)), s))


def on(name, *steps, spec=None, start=True):
    """A container of our own for each service, the steps on it, and it is gone again."""
    def work(service):
        me = f"test_{name}_{SHORT(service)}"
        out = []

        def do(method, params):
            r = call(service, "container", method, params)
            out.append({method: tidy(r, service)})
            return r
        try:
            do("container_create", {"req": {"image": IMAGE, "name": me, "cmd": ["sleep", "60"], "pull": False, "start": start, "init": True, "op": {"wait_ms": 20000}, **(spec or {})}})
            for step in steps:
                step(do, me)
        finally:
            call(service, "container", "container_remove", {"req": {"id": me, "force": True, "volumes": True}})
        return out
    return lambda: both(work)


def then(method, result=None, **params):
    """A step: `ME` is the name of the container, `HERE` the folder of the test. With `result` its result is read too."""
    def step(do, me):
        filled = json.loads(json.dumps(params).replace("ME", me).replace("HERE", str(FOLDER)))
        r = do(method, {"req": filled})
        if result:
            do(result, {"op_id": r.get("op_id", "")})
    return step


def execute(*argv, **more):
    return then("container_exec", "container_exec_result", id="ME", cmd=list(argv), op={"wait_ms": 20000}, **more)


def file_step(method, **params):
    return then(method, f"{method}_result", op={"wait_ms": 60000}, **params)


def volumes(service):
    me = f"test_volume_{SHORT(service)}"
    try:
        made = call(service, "container", "volume_create", {"req": {"name": me, "labels": {"test": "1"}}})
        seen = [v for v in call(service, "container", "volume_list", {"target": {}}) if v["name"] == me]
    finally:
        gone = call(service, "container", "volume_remove", {"req": {"name": me, "force": False}})
    return tidy([made, seen, gone, call(service, "container", "volume_remove", {"req": {"name": me, "force": False}})], service)


def networks(service):
    me = f"test_network_{SHORT(service)}"
    try:
        made = call(service, "container", "network_create", {"req": {"name": me, "internal": True, "labels": {"test": "1"}}})
        seen = [v for v in call(service, "container", "network_list", {"target": {}}) if v["name"] == me]
    finally:
        gone = call(service, "container", "network_remove", {"req": {"name": me}})
    return re.sub(r"\d+\.\d+\.\d+\.\d+/(16|24)", r"<net>/\1", json.dumps(tidy([made, seen, gone, call(service, "container", "network_remove", {"req": {"name": me}})], service)))


def images(service):
    """An image of our own: made from a container, renamed, saved, loaded, imported, built, and gone again."""
    who = SHORT(service)
    me, repo = f"test_image_{who}", f"localhost/test_image_{who}"
    out = []

    def do(method, params):
        r = call(service, "container", method, params)
        out.append({method: tidy(r, service)})
        return r

    def work(method, **req):
        r = do(method, {"req": {"op": {"wait_ms": 30000}, **req}})
        do("%s_result" % method, {"op_id": r.get("op_id", "")})
    try:
        do("container_create", {"req": {"image": IMAGE, "name": me, "cmd": ["true"], "pull": False, "op": {"wait_ms": 20000}}})
        do("container_commit", {"req": {"id": me, "repo": repo, "tag": "a", "message": "test", "changes": ["ENV T=1", "CMD [\"id\"]"], "pause": False}})
        do("image_inspect", {"req": {"image": f"{repo}:a"}})
        do("image_tag", {"req": {"image": f"{repo}:a", "repo": repo, "tag": "b"}})
        do("image_list", {"req": {"reference": repo}})
        work("image_save", images=[f"{repo}:a"], dest=f"{FOLDER}/{who}.tar")
        do("image_remove", {"req": {"image": f"{repo}:b"}})
        work("image_load", src=f"{FOLDER}/{who}.tar")
        work("image_import", src=f"{FOLDER}/root.tar", repo=repo, tag="c", changes=["CMD [\"x\"]"], message="hi")
        work("image_build", context=f"{FOLDER}/context", tags=[f"{repo}:d"], labels={"l": "1"}, build_args={"A": "7"})
        do("image_inspect", {"req": {"image": f"{repo}:d"}})
    finally:
        call(service, "container", "container_remove", {"req": {"id": me, "force": True}})
        for t in "abcd":
            out.append(re.sub(r"<id>", "", json.dumps(tidy(call(service, "container", "image_remove", {"req": {"image": f"{repo}:{t}", "force": True}}), service)))[:60])
    return json.loads(re.sub(r'"(size_bytes|bytes)": \d+', r'"\1": "<n>"', json.dumps(out)))


def clone(service):
    who = SHORT(service)
    a, b = f"test_source_{who}", f"test_clone_{who}"
    out = []
    try:
        call(service, "container", "container_create", {"req": {"image": IMAGE, "name": a, "cmd": ["sleep", "60"], "pull": False, "start": True, "init": True, "labels": {"k": "v"}, "ports": [{"container_port": 80}], "op": {"wait_ms": 20000}}})
        call(service, "container", "container_exec", {"req": {"id": a, "cmd": ["sh", "-c", "echo mine > /root/x"], "op": {"wait_ms": 20000}}})
        r = call(service, "container", "container_clone", {"req": {"id": a, "name": b, "start": True, "pause": False, "op": {"wait_ms": 60000}}})
        out += [r, call(service, "container", "container_clone_result", {"op_id": r.get("op_id", "")})]
        out.append(call(service, "container", "container_inspect", {"req": {"id": b}}))
        e = call(service, "container", "container_exec", {"req": {"id": b, "cmd": ["cat", "/root/x"], "op": {"wait_ms": 20000}}})
        out.append(call(service, "container", "container_exec_result", {"op_id": e.get("op_id", "")}))
        r = call(service, "container", "container_clone", {"req": {"id": a, "name": b, "op": {"wait_ms": 60000}}})
        out.append(r)
    finally:
        for c in (a, b):
            call(service, "container", "container_remove", {"req": {"id": c, "force": True}})
        call(service, "container", "image_remove", {"req": {"image": f"hero_clone/{b}:latest", "force": True}})
    return tidy(out, service)


def run(**spec):
    def work(service):
        me = f"test_run_{SHORT(service)}"
        try:
            r = call(service, "container", "container_run", {"req": {"spec": {"image": IMAGE, "name": me, "pull": False, "op": {"wait_ms": 25000}, **spec}, "wait": True}})
            logs = call(service, "op", "op_logs", {"req": {"op_id": r.get("op_id", "")}})
            return tidy([r, call(service, "container", "container_run_result", {"op_id": r.get("op_id", "")}), logs], service)
        finally:
            call(service, "container", "container_remove", {"req": {"id": me, "force": True}})
    return lambda: both(work)


refused = lambda **spec: one("container_create", {"req": {"image": IMAGE, "pull": False, "op": {"wait_ms": 20000}, **spec}})
ID = {"req": {"id": "test_none"}}
BY_SIZE = lambda x: sorted(x, key=lambda i: i["id"]) if isinstance(x, list) else x

ALL = {
    "engine": one("engine_info", {"target": {}}),
    "engine: a socket that is refused": one("engine_info", {"target": {"socket": "/etc/x.sock"}}),
    "engine: no socket there": one("engine_info", {"target": {"socket": "$PATH_VAR/no_such.sock"}}),
    "engine: not a unix socket": one("engine_info", {"target": {"socket": "tcp://h:2375"}}),
    "engine: a host that is not known": one("engine_info", {"target": {"ssh": "root@10.9.9.9"}}),
    "engine: a bad address": one("engine_info", {"target": {"ssh": "host:x"}}),
    "forwards": one("engine_forward_list", {}),
    "images": one("image_list", {"req": {}}, BY_SIZE),
    "images: all": one("image_list", {"req": {"all": True}}, BY_SIZE),
    "images: by name": one("image_list", {"req": {"reference": "ubuntu"}}),
    "image": one("image_inspect", {"req": {"image": IMAGE}}),
    "image: raw": one("image_inspect_raw", {"req": {"image": IMAGE}}),
    "image: none": one("image_inspect", {"req": {"image": "test_none"}}),
    "image: a bad name": one("image_inspect", {"req": {"image": "../x"}}),
    "networks": one("network_list", {"target": {}}),
    **{f"{m}: none": one(f"container_{m}", ID) for m in ("inspect", "inspect_raw", "stats", "logs", "start", "stop", "restart", "kill", "pause", "unpause", "remove")},
    "kill: probe": one("container_kill", {"req": {"id": "test_none", "signal": "probe"}}),
    "remove: an image that is not there": one("image_remove", {"req": {"image": "test_none"}}),
    "tag: an image that is not there": one("image_tag", {"req": {"image": "test_none", "repo": "test_x"}}),
    "create: no image": refused(image=""),
    "create: an image that is not there": refused(image="localhost/test_none:1"),
    "create: a bad device": refused(devices=[{"host": "/etc/passwd"}]),
    "create: bad rights of a device": refused(devices=[{"host": "/dev/null", "permissions": "x"}]),
    "create: a bad capability": refused(cap_add=["NET-ADMIN"]),
    "create: a folder outside": refused(mounts=[{"source": "/etc", "target": "/x"}]),
    "exec: a time that is too long": one("container_exec", {"req": {"id": "test_none", "cmd": ["true"], "timeout_ms": 99999999999}}),
    "exec: no container": one("container_exec", {"req": {"id": "test_none", "cmd": ["true"], "op": {"wait_ms": 20000}}}),
    "export: a path outside": one("container_export", {"req": {"id": "test_none", "dest": "/etc/x.tar"}}),
    "export: no container": one("container_export", {"req": {"id": "test_none", "dest": f"{FOLDER}/none.tar", "op": {"wait_ms": 20000}}}),
    "clone: no container": one("container_clone", {"req": {"id": "test_none", "name": "test_none2"}}),
    "save: nothing": one("image_save", {"req": {"images": [], "dest": f"{FOLDER}/none.tar", "op": {"wait_ms": 20000}}}),
    "load: no file": one("image_load", {"req": {"src": f"{FOLDER}/none.tar", "op": {"wait_ms": 20000}}}),
    "build: no tag": one("image_build", {"req": {"context": f"{FOLDER}/context", "tags": [], "op": {"wait_ms": 20000}}}),
    "build: no folder": one("image_build", {"req": {"context": f"{FOLDER}/none", "tags": ["test_x"], "op": {"wait_ms": 20000}}}),
    "result: unknown": one("container_run_result", {"op_id": "op_none"}),
    "life": on("life", then("container_inspect", id="ME"), then("container_start", id="ME"), then("container_pause", id="ME"), then("container_unpause", id="ME"), then("container_restart", id="ME", timeout_ms=1000),
               then("container_kill", id="ME", signal="term"), then("container_stop", id="ME", timeout_ms=1000), then("container_stop", id="ME"), then("container_remove", id="ME"), then("container_inspect", id="ME")),
    "created with much": on("much", then("container_inspect", id="ME"), start=False, spec={"env": {"A": "1", "B": "é"}, "labels": {"x.y": "z"}, "workdir": "/tmp", "user": "1000", "hostname": "h1", "memory_bytes": 67108864, "restart": "no",
                            "ports": [{"container_port": 80, "host_ip": "127.0.0.1"}, {"container_port": 53, "proto": "udp"}], "mounts": [{"source": str(FOLDER), "target": "/data", "read_only": True}]}),
    "stats": on("stats", then("container_stats", id="ME")),
    "stats: not running": on("stats2", then("container_stats", id="ME"), start=False),
    "list": on("list", lambda do, me: do("container_list", {"req": {"name": me}}), lambda do, me: do("container_list", {"req": {"all": True, "label": "test_no_such"}})),
    "logs": on("logs", lambda do, me: do("container_inspect", {"req": {"id": me}}), then("container_logs", id="ME"), then("container_logs", id="ME", tail=1), spec={"cmd": ["sh", "-c", "echo one; echo two; echo bad >&2; sleep 30"]}),
    "logs: with a terminal": on("tty", execute("true"), then("container_logs", id="ME"), spec={"tty": True, "cmd": ["sh", "-c", "echo one; sleep 30"]}),
    "exec": on("exec", execute("sh", "-c", "echo out; echo err >&2; exit 3"), execute("env", env={"T": "é"}, workdir="/tmp", user="1000"), execute("no_such_program"), execute(),
               then("container_exec", id="ME", cmd=["sleep", "9"], timeout_ms=700, op={"wait_ms": 20000})),
    "files": on("files", execute("sh", "-c", "mkdir /d && echo hi > /d/f && ln -s f /d/l"), file_step("container_archive_get", id="ME", path="/d", dest="HERE/ME.tar"),
                file_step("container_archive_get", id="ME", path="/d", dest="HERE/ME.tar"), file_step("container_archive_get", id="ME", path="d", dest="HERE/ME2.tar"),
                file_step("container_archive_put", id="ME", dir="/opt", src="HERE/ME.tar"), execute("cat", "/opt/d/l"), file_step("container_archive_put", id="ME", dir="/none", src="HERE/ME.tar"),
                file_step("container_export", id="ME", dest="HERE/sub/ME_all.tar"),
                lambda do, me: (FOLDER / "sub" / f"{me}_all.tar").unlink()),
    "run": run(cmd=["sh", "-c", "echo a; echo b >&2; exit 4"]),
    "run: gone after": run(cmd=["echo", "x"], auto_remove=True),
    "run: a program that is not there": run(cmd=["no_such_program"]),
    "volumes": lambda: both(volumes),
    "networks: made": lambda: both(networks),
    "own images": lambda: both(images),
    "clone": lambda: both(clone),
}

if __name__ == "__main__":
    import subprocess
    shutil.rmtree(FOLDER, ignore_errors=True)
    (FOLDER / "context/deep").mkdir(parents=True)
    (FOLDER / "context/Dockerfile").write_text(f"FROM {IMAGE}\nARG A\nCOPY deep /deep\nENV GOT=$A\n")
    (FOLDER / "context/deep/file").write_text("x" * 700)
    subprocess.run(["tar", "-C", FOLDER / "context", "-cf", FOLDER / "root.tar", "deep"], check=True)
    try:
        code = cases(ALL, sys.argv[1:], at_once=3)
    finally:
        shutil.rmtree(FOLDER, ignore_errors=True)
    sys.exit(code)
