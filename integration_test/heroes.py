#!/usr/bin/env python3
"""The flows that give a machine Heroes in containers, for real: prepare, release, make, update, remove, and what each does when it
goes wrong. Then how fast they start, sleep and wake. By hand, as root, with Podman and hero_reflex in root's Hero:
    sudo env HOME=/root python3 -I heroes.py [folder with hproc, hrouter, hdb, hindex and hreflex; default ~/hero/bin of the repo's owner]
About two minutes. All of it is in ~/hero/var/test_heroes and called test_*, and goes away again. The setting container.socket is Podman meanwhile."""
import json, os, pathlib, signal, socket, statistics, subprocess, sys, time

HOME, REPO = pathlib.Path(os.environ["HOME"]), pathlib.Path(__file__).resolve().parent.parent
FLOWS, TOP = REPO / "services/hero_system_sal/flows", HOME / "hero/var/test_heroes"
ROOT, SRC, VOLS, IMAGE = f"{TOP}/heroes", f"{TOP}/programs", f"{TOP}/heroes/volumes", "localhost/hero_box:1"
PROGRAMS, ALL = ["hproc", "hrouter", "hdb", "hindex", "hreflex"], ["hero_host_prepare", "hero_release_add", "hero_make", "hero_update", "hero_remove"]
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
def release(hero): return sh(f"podman inspect -f '{{{{index .Config.Labels \"hero.release\"}}}}' hero_{hero}")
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
    sh("podman ps -a --format '{{.Names}}' | grep -E '^hero_(test_|template_test_)' | xargs -r podman rm -f -t 0")
    sh("podman network ls --format '{{.Name}}' | grep '^hero_test_' | xargs -r podman network rm")
    sh(f"for v in {ROOT}/volumes/* {ROOT}/snapshots/* {ROOT}/templates/*; do btrfs subvolume delete $v; done; rm -rf {TOP}")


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
    good("a release without its programs leaves nothing", failed("copied", "hero_release_add", release="test_0", source=f"{TOP}/nowhere") and not sh(f"find {ROOT}/releases {ROOT}/templates -mindepth 1"))
    good("two releases", all([done("hero_release_add", release=r, source=SRC) for r in ("test_1", "test_2")]))
    seen = sh(f"cd {ROOT}/templates/test_1 && find . -type f")
    good("a template has the list of services and no key", seen == "./var/hero_proc.db", seen)
    good("a release does not change any more", failed("dir", "hero_release_add", release="test_1", source=SRC))
    # The third has a router that does not run.
    sh(f"cp -r {ROOT}/releases/test_2 {ROOT}/releases/test_3; printf '#!/bin/sh\\nexit 1\\n' > {ROOT}/releases/test_3/hrouter")
    good("a Hero", done("hero_make", name="test_a", release="test_1") and answers("test_a"))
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
    good("a second of that name fails, and the first does not notice", failed("volume", "hero_make", name="test_a", release="test_1") and same() and box_id("test_a") == first)
    good("to a release that is not here: nothing happens", failed("there", "hero_update", name="test_a", release="test_9", release_now="test_1") and same() and box_id("test_a") == first)
    good("updated in place: key and data stay", done("hero_update", name="test_a", release="test_2", release_now="test_1") and same() and release("test_a") == "test_2" and alone("test_a"))
    good("no snapshot possible: it goes on as it was", failed("before", "hero_update", name="test_a", release="test_2", release_now="test_2") and same())
    good("a broken release: back on the old one by itself", failed("new", "hero_update", name="test_a", release="test_3", release_now="test_2") and same() and release("test_a") == "test_2")
    good("taken away, with a last snapshot", done("hero_remove", name="test_a") and sh(f"ls {ROOT}/snapshots | grep last") == "test_a_last" and not box_id("test_a") and not sh("podman network ls -q --filter name=hero_test_a") and not pathlib.Path(VOLS, "test_a").exists())
    good("one that is not there cannot be taken away", failed("there", "hero_remove", name="test_a"))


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
had_image = bool(sh(f"podman image exists {IMAGE} && echo yes"))
try:
    clean()
    sh(f"mkdir -p {SRC}; cp {' '.join(str(given / p) for p in PROGRAMS)} {SRC}/")
    flows()
    speed()
finally:
    clean()
    for sid in filter(None, run_sids):
        call("hero_reflex", "run", "run_remove", run_sid=sid)
    gone = [call("hero_reflex", "define", "flow_remove", flow_sid=sid) for sid in flow_sids]
    good("the flows are out of hero_reflex again", all(g is True for g in gone), gone)
    call("hero_system_sal", "container", "network_wall_set", req=dict(allow_tcp=wall["allow_tcp"], closed=wall["closed"])) if wall["up"] else call("hero_system_sal", "container", "network_wall_remove", target={})
    had_image or sh(f"podman rmi {IMAGE}")
    call("hero_system_sal", "config", "config_set", req=dict(key="container.socket", value=json.loads(was["value"]) if was["value"].startswith('"') else was["value"])) if was["overridden"] else call("hero_system_sal", "config", "config_reset", key="container.socket")
    good("nothing is left", not TOP.exists() and not sh("podman ps -a --format '{{.Names}}' | grep -E '^hero_(test_|template_test_)'"))
sys.exit(bad > 0)
