#!/usr/bin/env python3
"""The flows that give a machine Heroes in containers, for real: prepare, releases, make, update, remove, and what each does when it
goes wrong. Then how fast they start, sleep and wake. By hand, as root, with Podman and hero_reflex in root's Hero:
    sudo env HOME=/root python3 -I heroes.py [folder with hproc, hrouter, hdb, hindex, hreflex and hlab; default ~/hero/bin of the repo's owner]
hembed comes from ../blood_embedder/target and its models from the repo's owner; without them the part about a shared service is left out.
About two minutes. All of it is in ~/hero/var/test_heroes and called test_*, and goes away again. The setting container.socket is Podman meanwhile."""
import json, os, pathlib, signal, socket, statistics, subprocess, sys, time

HOME, REPO = pathlib.Path(os.environ["HOME"]), pathlib.Path(__file__).resolve().parent.parent
FLOWS, TOP = REPO / "services/hero_system_sal/flows", HOME / "hero/var/test_heroes"
ROOT, SRC, VOLS, IMAGE = f"{TOP}/heroes", f"{TOP}/programs", f"{TOP}/heroes/data", ("localhost/hero_small:1", "localhost/hero_ubuntu:1")
PROGRAMS, ALL = ["hproc", "hrouter", "hdb", "hindex", "hreflex"], ["hero_host_prepare", "hero_release_add", "hero_release_remove", "hero_share", "hero_make", "hero_update", "hero_remove"]
given = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else REPO.parent.parent / "bin"
bad, flow_sids, run_sids = 0, set(), []


def good(what, yes, seen=""):
    global bad
    bad += not yes
    print("ok     " if yes else "WRONG  ", what, "" if yes else str(seen)[:700], flush=True)


def sh(line):
    return subprocess.run(line, shell=True, capture_output=True).stdout.decode(errors="replace").strip()


def call(service, domain, method, **p):
    r = subprocess.run([HOME / "hero/bin/hrouter", "call", service, domain, method, json.dumps(p)], capture_output=True, text=True)
    try:
        return json.loads(r.stdout)
    except ValueError:
        return {"error": (r.stdout + r.stderr)[:1500]}


def box(method, **req):
    return call("hero_system_sal", "container", method, req={"target": {}, **req})


def document(flow):
    """Under a name of its own, so that the one that is imported here stays as it is."""
    return dict(format="hflow", content=(FLOWS / flow / f"{flow}.hflow").read_text().replace(f"flow {flow} ", f"flow test_{flow} ", 1))


def run(flow, **inputs):
    """How it ended, and what was wrong."""
    sid = call("hero_reflex", "define", "flow_import", req=dict(**document(flow), overwrite=True, note=""))["flow_sid"]
    flow_sids.add(sid)
    r = call("hero_reflex", "run", "run_flow", req=dict(flow_sid=sid, inputs=json.dumps({"root": ROOT, **inputs}), label=f"test_{flow}"))
    run_sids.append(r.get("run_sid"))
    while r.get("started"):
        g = call("hero_reflex", "run", "run_get", sid=r["run_sid"])
        if g.get("status") in ("succeeded", "failed", "cancelled", "timeout", "unknown"):
            return g["status"], g.get("failed_step"), g.get("error")
        time.sleep(0.05)
    return "not started", "", r


def done(flow, **inputs):
    r = run(flow, **inputs)
    return r[0] == "succeeded" or print("        ", flow, r)


def failed(step, flow, **inputs):
    """It failed, and where it should: else the test would be content with any fault."""
    r = run(flow, **inputs)
    return r[0] == "failed" and r[1] == step or print("        ", flow, r)


def key(hero): return sh(f"sha256sum {VOLS}/{hero}/var/blood_router/hero_router.sqlite.key").split(" ")[0]
def answers(hero): return sh(f"podman exec hero_{hero} hrouter --health >/dev/null 2>&1; echo $?") == "0"
def release(hero): return os.path.basename(os.readlink(f"{ROOT}/programs/{hero}"))
def store(): return {f.name: f.stat() for f in pathlib.Path(ROOT, "store").iterdir()}
def kept(): return sorted(f.name for f in pathlib.Path(ROOT, "kept").iterdir())
def box_id(hero): return sh(f"podman inspect -f '{{{{.Id}}}}' hero_{hero}")


def alone(hero):
    """Behind the wall: the internet answers, and not this machine: its SSH is open to all others."""
    way = lambda host, port: sh(f"podman exec hero_{hero} timeout 3 bash -c 'exec 3<>/dev/tcp/{host}/{port}' 2>/dev/null; echo $?") == "0"
    gate = sh(f"podman inspect -f '{{{{range .NetworkSettings.Networks}}}}{{{{.Gateway}}}}{{{{end}}}}' hero_{hero}")
    return way("1.1.1.1", 443) and not way(gate, 22)


def over_mycelium(hero):
    """Ms until the router of root's Hero reached that of this one by its key, as a proxy would, and the answer. At most 30 s."""
    inside = json.loads(sh(f"podman exec hero_{hero} hrouter call hero_router mycelium node_status '{{}}'") or "{}")
    began, seen = time.time(), inside
    while inside.get("node_pubkey") and time.time() - began < 30:
        seen = call("hero_router", "mycelium", "net_test", req=dict(destination=inside["node_pubkey"], payload_bytes=64))
        if seen.get("reachable"):
            return round(1000 * (time.time() - began)), seen
        time.sleep(0.2)
    return None, seen


def clean():
    sh("podman ps -a --format '{{.Names}}' | grep -E '^hero_(test_|template_test_|shared_)' | xargs -r podman rm -f -t 0")
    sh("podman network ls --format '{{.Name}}' | grep -E '^hero_(test|shared)_' | xargs -r podman network rm")
    sh(f"rm -rf {TOP}")


def first_answer(hero):
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(10)
        s.connect(f"{ROOT}/run/{hero}/local/hero_router/rpc.sock")
        s.sendall(b"GET /health HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n")
        return b"200" in s.recv(200)


def ms(work):
    t = time.time()
    work()
    return round(1000 * (time.time() - t))


def flows():
    valid = [call("hero_reflex", "check", "check_document", req=dict(**document(f), save=False, store=False)) for f in ALL]
    good("hero_reflex finds no fault in the flows", all(v.get("valid") for v in valid), [v.get("diagnostics", v) for v in valid if not v.get("valid")])
    good("the machine is ready, also when asked twice", done("hero_host_prepare") and done("hero_host_prepare"))
    good("a release without its programs leaves nothing", failed("linked", "hero_release_add", release="test_0", source=f"{TOP}/nowhere") and not sh(f"find {ROOT}/releases {ROOT}/templates {ROOT}/store -mindepth 1"))
    good("a release", done("hero_release_add", release="test_1", source=SRC))
    # The second has another hreflex, and a program that the first does not have. The third has a router that does not run.
    sh(f"mkdir {SRC}2; cp {SRC}/* {SRC}2/; cp {given}/hlab {SRC}2/; printf x >> {SRC}2/hreflex")
    good("a second, with a program more", done("hero_release_add", release="test_2", source=f"{SRC}2", programs=PROGRAMS[1:] + ["hlab"]))
    have = store()
    good("the store has each program once: five, and the two that are new", len(have) == 7 and all(oct(x.st_mode)[-3:] == "555" for x in have.values()), have)
    good("four are in both releases, and all in one at least", sorted(x.st_nlink for x in have.values()) == [2, 2, 2, 3, 3, 3, 3], have)
    seen = sh(f"cd {ROOT}/templates/test_1 && find . -type f")
    good("a template has the list of services and no key", seen == "./var/hero_proc.db", seen)
    good("a release does not change any more", failed("free", "hero_release_add", release="test_1", source=SRC))
    good("nothing half made is left", not sh(f"find {ROOT} -name '*_new' -o -name '*.half'"))
    sh(f"cp -rl {ROOT}/releases/test_2 {ROOT}/releases/test_3; rm {ROOT}/releases/test_3/hrouter; printf '#!/bin/sh\nexit 1\n' > {ROOT}/releases/test_3/hrouter; chmod 755 {ROOT}/releases/test_3/hrouter")
    good("a Hero", done("hero_make", name="test_a", release="test_1", image=IMAGE[1], read_only=False) and answers("test_a"))
    good("it reaches the internet and not this machine", alone("test_a"))
    good("it may not touch its network, and has no tun", sh("podman exec hero_test_a sh -c 'test -e /dev/net/tun || ip link add test0 type dummy' 2>/dev/null; echo $?") != "0")
    far = over_mycelium("test_a")
    good("and another router reaches it over mycelium, by its key", far[0] is not None, far)
    box("container_pause", id="hero_test_a")
    time.sleep(20)
    box("container_unpause", id="hero_test_a")
    again = over_mycelium("test_a")
    good("also after 20 s of sleep", again[0] is not None, again)
    print("note    ms until it was reached: new", far, "woken", again, flush=True)
    mine, first = key("test_a"), box_id("test_a")
    pathlib.Path(VOLS, "test_a/var/test_note").write_text("mine")
    same = lambda: len(mine) == 64 and key("test_a") == mine and pathlib.Path(VOLS, "test_a/var/test_note").read_text() == "mine" and answers("test_a")
    good("a second of that name fails, and the first does not notice", failed("programs", "hero_make", name="test_a", release="test_1") and same() and box_id("test_a") == first)
    good("to a release that is not here: nothing happens", failed("there", "hero_update", name="test_a", release="test_9") and same() and box_id("test_a") == first)
    good("to the release that it has: nothing happens", failed("now", "hero_update", name="test_a", release="test_1") and same())
    t = time.time()
    good("updated in place: key, data and container stay", done("hero_update", name="test_a", release="test_2") and same() and release("test_a") == "test_2" and box_id("test_a") == first and alone("test_a"))
    print("note    ms for an update with a clean stop:", round(1000 * (time.time() - t)), flush=True)
    good("it runs the new programs, and the one that is new", sh("podman exec hero_test_a sh -c 'tail -c1 /proc/$(pidof hreflex)/exe; hlab --health >/dev/null && echo y'") == "xy")
    good("hproc stopped cleanly", "killed" not in sh("podman logs hero_test_a 2>&1") and not kept())
    pathlib.Path(ROOT, "kept/test_a_before").mkdir()
    good("what an update left that was cut off is not touched", failed("clear", "hero_update", name="test_a", release="test_1") and same() and kept() == ["test_a_before"])
    pathlib.Path(ROOT, "kept/test_a_before").rmdir()
    os.mkfifo(f"{VOLS}/test_a/var/test_pipe")
    good("no copy possible: it goes on as it was", failed("before", "hero_update", name="test_a", release="test_1") and same() and release("test_a") == "test_2" and not kept())
    os.remove(f"{VOLS}/test_a/var/test_pipe")
    good("a broken release: back on the old one by itself", failed("started", "hero_update", name="test_a", release="test_3") and same() and release("test_a") == "test_2" and not kept())
    good("a release that a Hero runs stays", failed("heroes", "hero_release_remove", release="test_2") and answers("test_a"))
    good("one that nobody runs goes, and from the store only what no other has", done("hero_release_remove", release="test_1") and len(store()) == 6 and not pathlib.Path(ROOT, "releases/test_1").exists() and not pathlib.Path(ROOT, "templates/test_1").exists(), store())
    good("taken away, and its data is kept", done("hero_remove", name="test_a") and kept() == ["test_a_last"] and not box_id("test_a") and not sh("podman network ls -q --filter name=hero_test_a") and not pathlib.Path(VOLS, "test_a").exists())
    good("and back again on that data, with its key", done("hero_make", name="test_a", release="test_2", data=f"{ROOT}/kept/test_a_last") and same() and not kept())
    good("data that does not work goes back where it was", done("hero_remove", name="test_a") and failed("up", "hero_make", name="test_a", release="test_3", data=f"{ROOT}/kept/test_a_last") and kept() == ["test_a_last"] and not pathlib.Path(ROOT, "programs/test_a").is_symlink())
    good("and is still whole", done("hero_make", name="test_a", release="test_2", data=f"{ROOT}/kept/test_a_last") and same())
    good("taken away with its data", done("hero_remove", name="test_a", keep=False) and not kept() and not pathlib.Path(VOLS, "test_a").exists())
    good("one that is not there cannot be taken away", failed("there", "hero_remove", name="test_a"))


def shared():
    """One embedder for two Heroes, which cannot do more than ask it."""
    program, models = REPO.parent / "blood_embedder/target/hembed", REPO.parent.parent / "var/blood_embedder/models"
    if not program.exists() or not models.exists():
        return print("left out: a shared service; hembed or its models are not here")
    sh(f"mkdir -p {SRC}4 {ROOT}/data/shared_blood_embedder/var/blood_embedder; cp {SRC}/hproc {SRC}/hrouter {program} {SRC}4/; cp -a --reflink=auto {models} {ROOT}/data/shared_blood_embedder/var/blood_embedder/; chown -R 0:0 {ROOT}/data/shared_blood_embedder")
    good("a release with the shared service", done("hero_release_add", release="test_4", source=f"{SRC}4", programs=["hrouter", "hembed"]))
    good("no Hero with a shared service that is not there", failed("shared_up", "hero_make", name="test_s1", release="test_2", shared=["blood_embedder"]) and not pathlib.Path(VOLS, "test_s1").exists())
    good("the service runs, once", done("hero_share", release="test_4"))
    good("two Heroes that share it", all([done("hero_make", name=h, release="test_2", shared=["blood_embedder"], image=i) for h, i in (("test_s1", IMAGE[1]), ("test_s2", IMAGE[0]))]))
    can = lambda h, path: sh(f"podman exec hero_{h} curl -s -o {path} file:///etc/passwd; echo $?") == "0"
    good("both can write their data and /tmp, and nothing of the system", all(can(h, p) for h in ("test_s1", "test_s2") for p in ("/root/hero/x", "/tmp/x")) and not any(can(h, p) for h in ("test_s1", "test_s2") for p in ("/usr/bin/x", "/etc/x", "/root/x", "/opt/hero/bin/x")))
    good("the small base has no shell", sh("podman exec hero_test_s2 sh -c true 2>/dev/null; echo $?") != "0" and sh("podman exec hero_test_s1 sh -c true; echo $?") == "0")
    ask = lambda h, domain, method, p: json.loads(sh(f"podman exec hero_{h} hrouter call blood_embedder {domain} {method} '{json.dumps(p)}' 2>/dev/null") or "{}")
    vector = lambda h: (ask(h, "embed", "embed", {"request": {"texts": ["one for all"]}}).get("embeddings") or [{}])[0].get("values", [])
    a, b = vector("test_s1"), vector("test_s2")
    good("both get the same vector, through their own router", len(a) == 384 and a == b, (a[:3], b[:3]))
    good("nobody is its admin", "status" not in ask("test_s1", "admin", "status", {}) and ask("test_s1", "admin", "health", {}).get("status") == "ok", ask("test_s1", "admin", "status", {}))
    place = "/root/hero/var/sockets/local/blood_embedder"
    good("nobody can take its socket away or put another there", sh(f"podman exec hero_test_s1 sh -c 'rm -f {place}/rpc_bin.sock; touch {place}/x; mv {place} {place}2' 2>/dev/null; ls {ROOT}/shared/blood_embedder") == "rpc_bin.sock" and vector("test_s2") == b)
    one = box_id("shared_blood_embedder")
    good("a new version of it: the Heroes find it at the same place", done("hero_share", release="test_4") and box_id("shared_blood_embedder") != one and vector("test_s1") == a and vector("test_s2") == b)
    sh(f"cp -rl {ROOT}/releases/test_4 {ROOT}/releases/test_5; rm {ROOT}/releases/test_5/hembed; printf '#!/bin/sh\nexit 1\n' > {ROOT}/releases/test_5/hembed; chmod 755 {ROOT}/releases/test_5/hembed")
    good("one that does not work: the one of before comes back", failed("new", "hero_share", release="test_5") and release("shared_blood_embedder") == "test_4" and vector("test_s1") == a)
    good("an update of a Hero keeps it", done("hero_release_add", release="test_6", source=SRC) and done("hero_update", name="test_s1", release="test_6") and vector("test_s1") == a)
    good("its release stays while it runs", failed("heroes", "hero_release_remove", release="test_4"))
    u = box("container_usage", all=False, name="hero_shared_blood_embedder")[0]
    print("note    MB of the shared service: its own", round(u["anon_bytes"] / 1e6), "files", round(u["file_bytes"] / 1e6), flush=True)
    good("all three can be taken away", all([done("hero_remove", name=h, keep=False) for h in ("test_s1", "test_s2", "shared_blood_embedder")]) and not box_id("shared_blood_embedder"))


def speed():
    heroes = [f"test_n{i}" for i in range(5)]
    made = [ms(lambda: done("hero_make", name=h, release="test_2")) for h in heroes]
    good("five Heroes, each with a key of its own", len({key(h) for h in heroes}) == 5 and all(answers(h) for h in heroes))
    time.sleep(2)
    use = lambda what: round(statistics.median(u[what] for u in box("container_usage", all=False, name="hero_test_n")) / 1e6, 1)
    print("note    ms to make one:", made, flush=True)
    awake = use("memory_bytes")
    pause = [ms(lambda: box("container_pause", id=f"hero_{h}")) for h in heroes]
    out = [ms(lambda: box("container_reclaim", id=f"hero_{h}")) for h in heroes]
    good("asleep it takes less than a third", use("memory_bytes") < awake / 3, (awake, use("memory_bytes")))
    print(f"note    MB each: awake {awake}, asleep {use('memory_bytes')} and {use('swap_bytes')} in swap. ms: pause {pause}, out to swap {out}", flush=True)
    wake = [ms(lambda: (box("container_unpause", id=f"hero_{h}"), first_answer(h))) for h in heroes]
    good("and it wakes at once", max(wake) < 1000 and all(answers(h) for h in heroes), wake)
    print("note    ms from the call to wake until its router answered:", wake, flush=True)


if os.geteuid():
    sys.exit("as root: sudo env HOME=/root python3 -I heroes.py")
signal.signal(signal.SIGTERM, lambda *_: sys.exit("stopped"))  # so that what was made goes away then too
was = next(c for c in call("hero_system_sal", "config", "config_list") if c["key"] == "container.socket")
wall = call("hero_system_sal", "container", "network_wall_status")
had_images = [i for i in IMAGE if sh(f"podman image exists {i} && echo yes")]
try:
    clean()
    sh(f"mkdir -p {SRC}; cp {' '.join(str(given / p) for p in PROGRAMS)} {SRC}/")
    flows()
    shared()
    speed()
finally:
    clean()
    for sid in filter(None, run_sids):
        call("hero_reflex", "run", "run_remove", run_sid=sid)
    gone = [call("hero_reflex", "define", "flow_remove", flow_sid=sid) for sid in flow_sids]
    good("the flows are out of hero_reflex again", all(g is True for g in gone), gone)
    call("hero_system_sal", "container", "network_wall_set", req=dict(allow_tcp=wall["allow_tcp"], closed=wall["closed"])) if wall["up"] else call("hero_system_sal", "container", "network_wall_remove", target={})
    for i in IMAGE:
        i in had_images or sh(f"podman rmi {i}")
    call("hero_system_sal", "config", "config_set", req=dict(key="container.socket", value=json.loads(was["value"]) if was["value"].startswith('"') else was["value"])) if was["overridden"] else call("hero_system_sal", "config", "config_reset", key="container.socket")
    good("nothing is left", not TOP.exists() and not sh("podman ps -a --format '{{.Names}}' | grep -E '^hero_(test_|template_test_)'"))
sys.exit(bad > 0)
