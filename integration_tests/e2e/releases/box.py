#!/usr/bin/env python3
"""Releases in a box: installs, moves, goes back and removes. A file server in this script plays the page where everybody can
download what the farm built, so a build can be broken on purpose. Everything else in the box is real. Runs only in a box."""
import hashlib, http.server, io, json, os, pathlib, socketserver, struct, subprocess, sys, tarfile, threading, time

HOME = pathlib.Path.home()
VAR, BIN = HOME / "hero/var", HOME / "hero/bin"
if not pathlib.Path("/run/.containerenv").exists():
    sys.exit("only in a box")
bad = 0
PORT = 8099


def ok(what, good, seen=""):
    global bad
    bad += not good
    print("ok     " if good else "WRONG  ", what, "" if good else str(seen)[:900], flush=True)


def call(domain, method, params, service="blood_system_sal"):
    r = subprocess.run(["hrouter", "call", service, domain, method, json.dumps(params)], capture_output=True, text=True, timeout=200)
    return {"error": r.stderr.strip()} if r.returncode else json.loads(r.stdout or "null")


def ends(ref):
    while isinstance(ref, dict) and "op_id" in ref:
        i = call("op", "op_wait", {"req": {"op_id": ref["op_id"], "timeout_ms": 60000}})
        if i.get("state") not in ("running", "queued"):
            log = "\n".join(l["msg"] for l in call("op", "op_logs", {"req": {"op_id": ref["op_id"]}}).get("lines", []))
            if i["state"] != "succeeded":
                return {"error": (i.get("error") or {}).get("message", i["state"]), "state": i["state"], "code": (i.get("error") or {}).get("code"), "log": log}
            return {**json.loads(i["result_json"]), "log": log}
    return ref


def drop(data):
    f = VAR / "test_hash"
    f.write_bytes(data)
    ref = call("path", "path_hash", {"req": {"path": str(f), "algo": "blake3"}})
    got = ends(ref)
    f.unlink()
    return next(v for v in got.values() if isinstance(v, str) and len(v) == 64)[:48]


def xxh64(b):
    a, c, d, e, f, m = 0x9E3779B185EBCA87, 0xC2B2AE3D27D4EB4F, 0x165667B19E3779F9, 0x85EBCA77C2B2AE63, 0x27D4EB2F165667C5, 2**64 - 1
    left = lambda x, r: (x << r | x >> 64 - r) & m
    step = lambda v, x: left(v + x * c & m, 31) * a & m
    n, i, h = len(b), 0, f
    if n >= 32:
        v = [a + c & m, c, 0, -a & m]
        while i + 32 <= n:
            v = [step(x, y) for x, y in zip(v, struct.unpack_from("<4Q", b, i))]
            i += 32
        h = sum(left(x, r) for x, r in zip(v, (1, 7, 12, 18))) & m
        for x in v:
            h = (h ^ step(0, x)) * a + e & m
    h = h + n & m
    while i + 8 <= n:
        h = left(h ^ step(0, struct.unpack_from("<Q", b, i)[0]), 27) * a + e & m
        i += 8
    if i + 4 <= n:
        h = left(h ^ struct.unpack_from("<I", b, i)[0] * a & m, 23) * c + d & m
        i += 4
    for x in b[i:]:
        h = left(h ^ x * f & m, 11) * a & m
    h = (h ^ h >> 33) * c & m
    h = (h ^ h >> 29) * d & m
    return h ^ h >> 32


def zstd(data):
    """A frame with its bytes as they are: Python here cannot pack zstd."""
    return bytes.fromhex("28b52ffd") + b"\xa4" + struct.pack("<I", len(data)) + struct.pack("<I", 1 | len(data) << 3)[:3] + data + struct.pack("<I", xxh64(data) & 0xFFFFFFFF)


def program(name, text, needs="", sockets="", end="exec sleep 1000000"):
    info = {"info_version": 4, "repo": {"name": name}, "service": {
        "name": name, "description": f"test {text}", "purpose": ["rpc"], "binaries": [{"name": name}],
        "sockets": [{"name": "rpc", "protocol": ["http"]}] if sockets else [], "dependencies": [{"repo": f"lhumina_code/{needs}"}] if needs else []}}
    return f"#!/bin/sh\n# {text}\nif [ \"$1\" = --info ]; then cat <<'E'\n{json.dumps(info)}\nE\nexit; fi\necho {text}\n{end}\n".encode()


def web(name, health):
    """A service with a socket that says how it is."""
    return f"""exec python3 - <<'P'
import http.server, os, socketserver
p = os.path.expanduser('~/hero/var/sockets/local/{name}/rpc.sock')
os.makedirs(os.path.dirname(p), exist_ok=True)
if os.path.exists(p): os.unlink(p)
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(s):
        b = b'{{"protocol":"http"}}'
        s.send_response({health}); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b)
    def address_string(s): return ''
    def log_message(s, *a): pass
class S(socketserver.ThreadingMixIn, socketserver.UnixStreamServer): pass
S(p, H).serve_forever()
P"""


class Farm(http.server.BaseHTTPRequestHandler):
    builds, files, waits, asked = {}, {}, set(), []

    def do_GET(s):
        path, _, _ = s.path.partition("?")
        p = path.strip("/").split("/")
        s.asked.append(s.path)
        if p[0] == "api":
            b = s.builds.get(p[4])
            return s.give(200, b["manifest"].encode()) if b else s.give(404, b"no such repo")
        if p[0] not in ("packed", "ui") or p[1] != "lhumina_code" or p[2] not in s.builds:
            return s.give(404, f"cannot resolve {p[1]}/{p[2]}@{p[3]}".encode())
        b = s.builds[p[2]]
        if p[2] in s.waits:
            return s.give(202, b"building", {"x-hero-flow": "f1"})
        if p[0] == "ui":
            return s.file(b, b["pages"].get(p[4]), "gzip")
        if p[4] != "linux-x86_64":
            return s.give(404, b"not found in build")
        if len(p) == 5:
            return s.give(200, "".join(f"{n} 1\n" for n in b["programs"]).encode())
        s.file(b, b["programs"].get(p[5]), "zstd")

    def file(s, b, got, packing):
        if not got:
            return s.give(404, b"not found in build")
        h = {"x-hero-drop": got, "x-hero-packing": packing, "x-hero-commit": b["commit"]}
        same = s.headers.get("If-None-Match", "").strip('"') == got
        s.give(304 if same else 200, b"" if same else s.files[got], h)

    def give(s, status, body, headers={}):
        s.send_response(status)
        for k, v in {**headers, **({} if status == 304 else {"Content-Length": str(len(body))})}.items():
            s.send_header(k, v)
        s.end_headers()
        s.wfile.write(body)

    def log_message(s, *a):
        pass


def keep(data):
    d = drop(data)
    Farm.files[d] = data
    return d


def build(repo, commit, programs, page="", needs=""):
    m = f'name = "{repo}"\n[[services]]\nname = "{repo}"\npurpose = ["rpc"]\n' + "".join(f'[[services.binaries]]\nname = "{n}"\n' for n in programs)
    m += f'[[services.dependencies]]\nrepo = "lhumina_code/{needs}"\n' if needs else ""
    pages = {}
    if page:
        m += f'[[services]]\nname = "{repo}_ui"\npath = "crates/{repo}_ui"\npurpose = ["webui"]\n[[services.dioxuswidgets]]\nname = "ui"\n'
        out = io.BytesIO()
        with tarfile.open(fileobj=out, mode="w:gz") as t:
            h = tarfile.TarInfo("public/index.html")
            h.size = len(page)
            t.addfile(h, io.BytesIO(page.encode()))
        pages = {f"{repo}_ui": keep(out.getvalue())}
    Farm.builds[repo] = {"commit": commit * 40, "manifest": m, "programs": {n: keep(zstd(d)) for n, d in programs.items()}, "pages": pages}


def record(repo):
    f = VAR / f"install/records/{repo}.toml"
    return f.read_text() if f.exists() else ""


def runs(name):
    """The first line of what runs now, by its process."""
    s = call("jobs", "service_status_full", {"sid": name}, "hero_proc")
    return s.get("state", s) if isinstance(s, dict) else s


def says(name):
    """Which version runs: the last that it wrote."""
    lines = call("jobs", "service_logs", {"req": {"sid": name, "lines": 20}}, "hero_proc")
    known = [l for l in lines if isinstance(l, str)] if isinstance(lines, list) else [str(lines)]
    words = [w for l in known for w in l.split() if w.startswith("v") and w[1:].isdigit()]
    return words[-1] if words else known


def text(name):
    f = BIN / name
    return f.read_text().split("\n")[1][2:] if f.exists() else ""


def install(repo, **more):
    return ends(call("install", "release_install", {"req": {"repo": repo, **more}}))


def update(repo):
    return ends(call("install", "release_update", {"req": {"repo": repo}}))


def update_all():
    return ends(call("install", "release_update_all", {"req": {}}))


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


threading.Thread(target=Server(("127.0.0.1", PORT), Farm).serve_forever, daemon=True).start()
for k in ("HERO_BUILD_FARM_URL", "FORGE_URL"):
    r = call("secrets", "secret_set", {"data": {"key": k, "value": f"http://127.0.0.1:{PORT}", "description": "test", "tags": []}}, "hero_router")
    if isinstance(r, dict) and "error" in r:
        ok(f"setting {k}", False, r)

def single():
    """One repo: installed, moved, broken, repaired."""
    r = install("test_a")
    ok("no build anywhere is said", "error" in r and "test_a" in r["error"], r)

    build("test_a", "a", {"test_a": program("test_a", "v1")}, page="one")
    r = install("test_a")
    ok("install: runs", [s["outcome"] for s in r.get("services", [])] == ["updated"] and runs("test_a") == "running", (r, runs("test_a")))
    ok("install: the files and the record", (text("test_a"), (VAR / "www/test_a/ui/index.html").exists(), "a" * 40 in record("test_a")) == ("v1", True, True), (record("test_a"), r.get("log")))
    r = call("install", "release_check", {"req": {"repo": "test_a"}})
    ok("check: nothing newer", r.get("newer") is False, r)
    r = install("test_a")
    ok("install again: nothing changes", r.get("changed") is False and [s["outcome"] for s in r["services"]] == ["unchanged"], r)

    build("test_a", "b", {"test_a": program("test_a", "v2")}, page="two")
    r = call("install", "release_check", {"req": {"repo": "test_a"}})
    ok("check: newer", r.get("newer") is True and r["latest"] == "b" * 40, r)
    r = update("test_a")
    ok("update: moved, and the new one runs", r.get("moved") is True and says("test_a") == "v2" and (VAR / "www/test_a/ui/index.html").read_text() == "two", (r, says("test_a")))
    r = update("test_a")
    ok("update again: nothing", r.get("moved") is False, r)

    build("test_a", "c", {"test_a": program("test_a", "v3", end="exit 1")})
    r = update("test_a")
    ok("a broken build: the old one is back", "rolled back to" in r.get("error", "") and text("test_a") == "v2" and runs("test_a") == "running" and says("test_a") == "v2", (r, text("test_a"), says("test_a")))
    ok("a broken build: page and record too", (VAR / "www/test_a/ui/index.html").read_text() == "two" and "b" * 40 in record("test_a"), record("test_a"))
    ok("a broken build: written down", "failed: " in (VAR / "lab/update.log").read_text(), "")

    build("test_a", "b", {"test_a": program("test_a", "v2")}, page="two")
    (BIN / "test_a").unlink()
    r = install("test_a")
    ok("a file that is gone comes back", text("test_a") == "v2" and runs("test_a") == "running", r)


def group():
    """Two repos of which one needs the other."""
    build("test_a", "b", {"test_a": program("test_a", "v2")}, page="two")
    install("test_a")
    build("test_b", "1", {"test_b": program("test_b", "v1", needs="test_a", sockets="y", end=web("test_b", 200))}, needs="test_a")
    r = install("test_b")
    ok("a service with a socket and a need", runs("test_b") == "running" and "error" not in r, r)

    build("test_a", "d", {"test_a": program("test_a", "v4")}, page="four")
    build("test_b", "2", {"test_b": program("test_b", "v2", needs="test_a", sockets="y", end=web("test_b", 500))}, needs="test_a")
    r = update_all()
    ok("all: one of two does not work, both go back", (text("test_a"), text("test_b"), len(r.get("failed", []))) == ("v2", "v1", 1), (text("test_a"), text("test_b"), r))
    ok("all: both run as before", (runs("test_a"), runs("test_b"), says("test_a")) == ("running", "running", "v2"), (runs("test_a"), runs("test_b"), says("test_a")))
    build("test_b", "3", {"test_b": program("test_b", "v3", needs="test_a", sockets="y", end=web("test_b", 200))}, needs="test_a")
    r = update_all()
    ok("all: both moved", (text("test_a"), text("test_b"), r.get("failed"), [x["moved"] for x in r.get("repos", [])]) == ("v4", "v3", [], [True, True]), r)


def rest():
    """By hand, cancelled, by report, removed."""
    build("test_a", "b", {"test_a": program("test_a", "v2")}, page="two")
    install("test_a")
    build("test_b", "1", {"test_b": program("test_b", "v1", needs="test_a", sockets="y", end=web("test_b", 200))}, needs="test_a")
    r = install("test_b")
    ok("a service with a socket and a need", runs("test_b") == "running" and "error" not in r, r)

    build("test_a", "e", {"test_a": program("test_a", "v5")}, page="five")
    call("install", "release_policy_set", {"req": {"repo": "test_a", "policy": "manual"}})
    r = update_all()
    p = call("install", "release_policy_get", {"repo": "test_a"})
    ok("manual: not moved, but said", text("test_a") == "v2" and "e" * 12 in json.dumps(p), (p, r))
    r = install("test_a", start=False)
    ok("only placed: the old one still runs", (text("test_a"), says("test_a")) == ("v5", "v2"), (r, says("test_a")))
    r = update("test_a")
    ok("then update starts it", says("test_a") == "v5", (r, says("test_a")))

    Farm.waits.add("test_a")
    ref = call("install", "release_update", {"req": {"repo": "test_a"}})
    time.sleep(3)
    call("op", "op_cancel", {"op_id": ref["op_id"]})
    r = ends(ref)
    ok("cancelled while the farm builds", r.get("state") == "cancelled" and text("test_a") == "v5", r)
    Farm.waits.clear()

    one = program("test_a", "v6")
    packed = zstd(one)
    report = f'id = "test/6"\nplatform = "linux-x86_64"\nql = "development"\nbuild_nr = 6\n[source]\nrepo = "lhumina_code/test_a"\ncommit = "{"f" * 40}"\n[[files]]\nname = "test_a"\nkind = "bin"\npacked = "{drop(packed)}"\npacked_size = {len(packed)}\nsize = {len(one)}\nsha256 = "{hashlib.sha256(one).hexdigest()}"\n'.encode()
    for d in (packed, report):
        (VAR / "install/store" / drop(d)).write_bytes(d)
    r = install("test_b", report=drop(report))
    ok("a report of another repo is refused", "not of test_b" in r.get("error", ""), r)
    r = install("test_a", report=drop(report))
    ok("a build by its report", says("test_a") == "v6" and drop(report) in record("test_a"), (r, says("test_a")))

    r = call("install", "release_remove", {"repo": "test_a"})
    ok("remove: not while another needs it", "is required by test_b" in str(r.get("error")), r)
    r = call("install", "release_remove", {"repo": "test_b"})
    ok("remove: the other", r.get("services") == ["test_b"] and not (BIN / "test_b").exists(), r)
    r = call("install", "release_remove", {"repo": "test_a"})
    left = [str(p) for p in [*BIN.glob("test_a*"), *(VAR / "www").glob("test_a*")]]
    ok("remove: nothing is left", r.get("services") == ["test_a"] and not left and not record("test_a") and "error" in call("jobs", "service_get", {"sid": "test_a"}, "hero_proc"), (r, left))
    r = call("install", "release_remove", {"repo": "test_a"})
    ok("remove: not twice", "no install record" in str(r.get("error")), r)
    r = call("install", "release_update", {"req": {"repo": "hero_router"}})
    ok("the core is refused", "error" in r, r)


{"single": single, "group": group, "rest": rest}[sys.argv[1]]()
print(f"{bad} wrong")
sys.exit(bad > 0)
