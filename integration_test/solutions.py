#!/usr/bin/env python3
"""By hand: a whole build of the solution images, in the Podman of this account. The first takes ten minutes and 8 GB; when
the images are there, two. It removes what is called test_, and leaves the images hero_os_*, which may be yours."""
import json, os, pathlib, subprocess, sys, time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "compatibility_test"))
from service import OURS as BLOOD, call

VAR = pathlib.Path.home() / "hero/var"
FILE, CORE = VAR / "test_sal_core.tgz", "hero_os_core:development"
bad = 0


def ok(what, good, seen=""):
    global bad
    bad += not good
    print("ok     " if good else "WRONG  ", what, "" if good else str(seen)[:1500], flush=True)


def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True)


def op(method, **req):
    ref = call(BLOOD, "container", method, {"req": req})
    while "op_id" in ref:
        i = call(BLOOD, "op", "op_wait", {"req": {"op_id": ref["op_id"], "timeout_ms": 60000}})
        if i.get("state") not in ("running", "queued"):
            log = "\n".join(l["msg"] for l in call(BLOOD, "op", "op_logs", {"req": {"op_id": ref["op_id"]}}).get("lines", []))
            return {"state": i.get("state"), "result": json.loads(i.get("result_json") or "null"), "error": (i.get("error") or {}).get("message", ""), "log": log}
    return {"state": "refused", "error": ref.get("error"), "log": ""}


def build(name):
    return call(BLOOD, "container", "solution_build", {"req": {"services": [], "compile": False, "production": False, "reset": False, "custom": [{"name": name, "services": [], "test_box": True}]}})


def status():
    return call(BLOOD, "container", "solution_status", {"target": {}})


def ends(most):
    end = time.time() + most
    while (status().get("run") or {}).get("active") and time.time() < end:
        time.sleep(2)
    return status()


def box():
    return sh("podman inspect test_sal_core --format '{{.Id}}'; podman exec test_sal_core cat /home/hero/mine").stdout.split()


def has_key(image):
    """How often the key of this Hero for the Forge stands in the image. The key is never shown."""
    key = sh("hlab secrets get FORGE_TOKEN").stdout.strip().splitlines()[-1].strip().encode()
    p, n, last = subprocess.Popen(["podman", "save", image], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL), 0, b""
    while part := p.stdout.read(1 << 22):
        n += (last + part).count(key) - last.count(key)
        last = part[-len(key):]
    return n if len(key) > 20 and p.wait() == 0 else -1


def clean():
    sh("podman rm -f -t 1 test_sal_core default_build_custom_test_sal_two; podman rmi -f hero_export/test_sal_core:latest test_sal_box:development test_sal_two:development")
    for f in (FILE, pathlib.Path(f"{FILE}.sha256")):
        f.unlink(missing_ok=True)


clean()
r = build("test_sal_box")
again = build("test_sal_box")
ok("a build starts, and is not started twice", r.get("active") and again.get("already_running") and again.get("sid") == r.get("sid"), [r, again])
s = ends(1500)
ok("all its jobs are good", (s.get("run") or {}).get("state") == "succeeded", s.get("run"))
ok("the images are there", {CORE, "test_sal_box:development"} <= {i["image"] for i in s.get("images", []) if i["exists"]}, s.get("images"))
for image in (CORE, "test_sal_box:development", "hero_os_builder_complete:development"):
    ok(f"no key for the Forge in {image}", has_key(image) == 0)
t = time.time()
build("test_sal_box")
s = ends(120)
ok("a second build has nothing to do", (s.get("run") or {}).get("state") == "succeeded" and time.time() - t < 60, s.get("run"))

r = op("solution_start", image=CORE, name="test_sal_core", reset=False)
ok("a box of it runs, and its router answers", r["state"] == "succeeded" and "hero_router" in r["result"]["services"], r)
sh("podman exec test_sal_core sh -c 'echo kept > /home/hero/mine'")
was = box()
r = op("solution_start", image=CORE, name="test_sal_core", reset=False)
ok("a second start keeps the box and what is in it", r["state"] == "succeeded" and len(was) == 2 and box() == was, r)
r = op("solution_export", name="test_sal_core", dest=str(FILE), overwrite=False)
ok("it is exported", r["state"] == "succeeded" and FILE.stat().st_size == r["result"]["bytes"], r)
r = op("solution_export", name="test_sal_core", dest=str(FILE), overwrite=False)
ok("not over a file that is there", r["state"] == "failed" and "exists" in r["error"], r)
r = op("solution_import", src=str(FILE))
ok("and imported, with its sum", r["state"] == "succeeded" and "sha256 ok" in r["log"], r)
r = op("solution_start", image=CORE, name="test_sal_core", reset=True)
ok("a reset gives a new one", r["state"] == "succeeded" and len(box()) == 1 and box()[0] != was[0], r)

r = build("test_sal_two")
for _ in range(150):
    if any(j["name"] == "custom_test_sal_two" and j["state"] == "running" for j in (status().get("run") or {}).get("jobs", [])):
        break
    time.sleep(0.4)
time.sleep(2)
gone = call(BLOOD, "container", "solution_forget", {"run_sid": r.get("sid")})
time.sleep(2)
left = sh("podman ps --format '{{.Names}}'; podman images --format '{{.Repository}}'").stdout
ok("a build that is forgotten stops, and what it did in its box too", gone == [r.get("sid")] and "test_sal_two" not in left, [gone, left])
clean()
print("all good" if not bad else f"{bad} WRONG")
sys.exit(bad > 0)
