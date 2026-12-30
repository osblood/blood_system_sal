#!/usr/bin/env python3
"""install: reads and refusals at both, and downloads that fail before anything is placed. No tool, release or program is installed:
the farm of those cases is a small server in this test, on 127.0.0.1."""
import sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from files import Place, tree
from service import KNOWN, RUST, both, call, cases, plain


def one(method, params, change=lambda x: x):
    return lambda: [change(plain(x)) for x in both(lambda s: call(s, "install", method, params))]


class Farm(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        name = self.path.split("?")[0].rsplit("/", 1)[1]
        status, headers = {
            "test_404": (404, {}), "test_422": (422, {}), "test_500": (500, {}), "test_no_drop": (200, {}),
            "test_plain": (200, {"X-Hero-Drop": "a" * 48}), "test_wrong": (200, {"X-Hero-Drop": "a" * 48, "X-Hero-Packing": "zstd"}),
        }.get(name, (404, {}))
        body = b"said by the test"
        self.send_response(status)
        for k, v in {"Content-Length": str(len(body)), **headers}.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)


farm = ThreadingHTTPServer(("127.0.0.1", 0), Farm)
threading.Thread(target=farm.serve_forever, daemon=True).start()
AT = f"http://127.0.0.1:{farm.server_port}"
place = Place("install")


def fetch(binary, url=AT):
    """Each of them fails, and leaves the folder as it was."""
    def work(do, folder):
        req = {"repo": "test_owner/test_repo", "binary": binary, "platform": "linux-musl-x86_64", "dest_dir": str(folder), "farm_url": url, "op": {"wait_ms": 30000, "title": "test_install"}}
        first = do("install", "release_place", {"req": req})
        if "op_id" not in first:
            return first
        return [first["state"], do("install", "release_place_result", {"op_id": first["op_id"]}), tree(folder)]
    return lambda: place.on_both(f"fetch {binary} {url == AT}", work)


def refused(**more):
    """`dest_dir` does not exist, and no farm has this repo."""
    req = {"repo": "test_owner/test_repo", "binary": "test_none", "platform": "linux-musl-x86_64", "dest_dir": str(place.root / "none"), "farm_url": AT, "op": {"wait_ms": 30000, "title": "test_install"}, **more}

    def work(service):
        first = call(service, "install", "release_place", {"req": req})
        return [plain(first), plain(call(service, "install", "release_place_result", {"op_id": first["op_id"]}))] if "op_id" in first else plain(first)
    return lambda: both(work)


def policy(service):
    """Of a repo that does not exist, another one for each. `auto` takes the setting away again."""
    repo = "test_sal_policy_" + ("rust_" if service == RUST else "blood")
    get = lambda: call(service, "install", "release_policy_get", {"repo": repo})
    put = lambda p: call(service, "install", "release_policy_set", {"req": {"repo": repo, "policy": p}})
    try:
        out = [get(), put("manual"), get()]
    finally:
        last = put("auto")
    return [{**x, "repo": "<repo>"} for x in (*out, last, get())]


CORE = ("hero_lab", "hero_proc", "hero_router", "hero_reflex", "hero_system_sal")
ALL = {
    "list": one("install_list", {}),
    **{f"status: {t}": one("install_status", {"name": t}) for t in ("base", "rust", "sccache", "dioxus", "musl_cross")},
    "latest: hero_navigator": one("release_latest", {"req": {"repo": "hero_navigator"}}),
    "latest: with its owner": one("release_latest", {"req": {"repo": "lhumina_code/hero_reflex.git", "channel": "development"}}),
    "latest: nobody": one("release_latest", {"req": {"repo": "test_no_such"}}),
    "latest: no channel": one("release_latest", {"req": {"repo": "hero_navigator", "channel": "test_no_such"}}),
    "latest: empty": one("release_latest", {"req": {"repo": " "}}),
    "check: hero_navigator": one("release_check", {"req": {"repo": "hero_navigator"}}),
    "check: nobody": one("release_check", {"req": {"repo": "test_no_such"}}),
    "check: empty": one("release_check", {"req": {"repo": ""}}),
    "policy: both ways": lambda: both(policy),
    "policy: hero_navigator": one("release_policy_get", {"repo": "hero_navigator"}),
    **{f"core: check {r}": one("release_check", {"req": {"repo": r}}) for r in CORE},
    "core: policy": one("release_policy_get", {"repo": "lhumina_code/hero_router"}),
    "install: empty": one("release_install", {"req": {"repo": "  "}}),
    "update: empty": one("release_update", {"req": {"repo": ""}}),
    "remove: empty": one("release_remove", {"repo": ""}),
    **{f"{m}: no result": one(f"{m}_result", {"op_id": "op_test_none"}) for m in ("install_run", "release_install", "release_update", "release_update_all", "release_place")},
    **{f"place: {n}": fetch(n) for n in ("test_404", "test_422", "test_500", "test_no_drop", "test_plain", "test_wrong")},
    "place: no farm there": fetch("test_none", "http://127.0.0.1:1"),
    "place: no repo": refused(repo=""),
    "place: no owner": refused(repo="test_repo"),
    "place: a wrong owner": refused(repo="-test/test_repo"),
    "place: a wrong name": refused(binary="../test_none"),
    "place: a wrong channel": refused(channel="test none"),
    "place: a wrong platform": refused(platform="test/none"),
    "place: a wrong farm": refused(farm_url="ftp://test"),
    "place: not absolute": refused(dest_dir="test_none"),
    "place: a wrong folder": refused(dest_dir=str(place.root / "a b")),
    "place: a wrong host": refused(ssh="@h"),
}
KNOWN.update({k: "Rust cannot read its archive while hero_db does not run, ours has its own" for k in ALL if k.endswith(": no result")})
KNOWN["place: no farm there"] = "ours downloads with curl, which says it in its own words"
try:
    code = cases(ALL, sys.argv[1:])
finally:
    place.clean()
sys.exit(code)
