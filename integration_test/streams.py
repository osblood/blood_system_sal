#!/usr/bin/env python3
"""The live streams of blood_system_sal, through hero_router, as a screen reads them."""
import json, os, pathlib, shutil, subprocess, sys, threading, time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "compatibility_test"))
from service import OURS as BLOOD, call

VAR = pathlib.Path(os.environ.get("PATH_VAR", pathlib.Path.home() / "hero/var"))
router = VAR / "sockets/local/hero_router/rpc.sock"
bad = 0


class Stream(threading.Thread):
    def __init__(self, path, seconds=20):
        super().__init__(daemon=True)
        self.events = []
        self.curl = subprocess.Popen(["curl", "-sN", "--max-time", str(seconds), "--unix-socket", router, f"http://x/local/{BLOOD}/{path}"], stdout=subprocess.PIPE, text=True)
        self.start()

    def run(self):
        name, data = "", ""
        for line in self.curl.stdout:
            line = line.rstrip("\n")
            if line.startswith("event:"):
                name = line[6:].strip()
            elif line.startswith("data:"):
                data += line[5:].strip()
            elif not line and (name or data):
                self.events.append((name, json.loads(data) if data[:1] == "{" else data))
                name, data = "", ""

    def until(self, good, seconds=6):
        """Waits until `good` holds of the events. False: it never did."""
        end = time.time() + seconds
        while time.time() < end:
            if good(self.events):
                return True
            time.sleep(0.05)
        return False

    def stop(self):
        self.curl.kill()
        self.join(2)


def ok(what, good, seen=""):
    global bad
    bad += not good
    print("ok     " if good else "WRONG  ", what, "" if good else str(seen)[:600])


def named(events, name):
    return [d for n, d in events if n == name]


def paths():
    folder = VAR / "test_blood_system_sal_watch"
    shutil.rmtree(folder, ignore_errors=True)
    (folder / "sub").mkdir(parents=True)
    (folder / "one").write_text("1")
    try:
        s, f = Stream(f"api/path/events?path={folder}"), Stream(f"api/path/events?path={folder}/one")
        ok("path: says when it watches", s.until(lambda e: named(e, "path.watching")) and f.until(lambda e: named(e, "path.watching")), s.events)
        (folder / "sub/new").write_text("x")
        (folder / "one").write_text("22")
        time.sleep(0.4)
        (folder / "sub/new").unlink()
        (folder / "later").mkdir()
        time.sleep(0.4)
        (folder / "later/deep").write_text("y")
        seen = lambda e: {(d["path"][len(str(folder)):], d["kind"]) for d in named(e, "path.change")}
        want = {("/sub/new", "create"), ("/one", "modify"), ("/sub/new", "remove"), ("/later", "create"), ("/later/deep", "create")}
        ok("path: what changed", s.until(lambda e: want <= seen(e)), want - seen(s.events))
        ok("path: only the one file", f.until(lambda e: ("/one", "modify") in seen(e)) and {p for p, _ in seen(f.events)} == {"/one"}, f.events)
        s.stop(), f.stop()
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    for what, path in (("nothing there", f"{folder}/no"), ("not allowed", "/etc/shadow")):
        r = call(BLOOD, "path", "path_watch", {"path": path})
        ok(f"path: {what}", "error" in r, r)


def ops():
    first = call(BLOOD, "cmd", "cmd_exec", {"req": {"program": "sh", "args": ["-c", "sleep 1; for i in 1 2 3; do echo line $i; sleep 0.2; done"], "op": {"title": "test_streams"}}})
    s = Stream(f"api/op/events?op_id={first['op_id']}")
    s.until(lambda e: any("done" in n or "finished" in n or "end" in n for n, _ in e))
    text = json.dumps(s.events)
    ok("op: each line, once and in its order", [text.count(f"line {i}\"") for i in (1, 2, 3)] == [1, 1, 1] and text.index("line 1\"") < text.index("line 3\""), s.events)
    print("       events:", sorted({n for n, _ in s.events}))
    s.stop()
    call(BLOOD, "op", "op_delete", {"op_id": first["op_id"]})


def machine():
    s = Stream("api/system/events")
    ok("system: a sample at once and more after it", s.until(lambda e: len(named(e, "system.stats")) > 2 and named(e, "system.now"), 9), [n for n, _ in s.events])
    s.stop()


if __name__ == "__main__":
    work = {"paths": paths, "ops": ops, "machine": machine}
    all_of_them = [threading.Thread(target=f) for n, f in work.items() if len(sys.argv) < 2 or n in sys.argv[1:]]
    [t.start() for t in all_of_them], [t.join() for t in all_of_them]
    sys.exit(bad > 0)
