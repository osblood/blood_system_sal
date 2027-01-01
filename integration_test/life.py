#!/usr/bin/env python3
"""The life of blood_system_sal under hero_proc: what stays over a stop, and what is made of work that was cut off."""
import json, os, pathlib, signal, subprocess, sys, time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "compatibility_test"))
from service import OURS as BLOOD, call

HERO = pathlib.Path.home() / "hero"
BIN = pathlib.Path(os.environ.get("PATH_BIN", HERO / "bin")) / "hsal"
SOCKET = pathlib.Path(os.environ.get("PATH_SOCKETS", HERO / "var/sockets")) / "local" / BLOOD / "rpc_bin.sock"
MARK = f"test_life_{os.getpid()}"
bad = 0


def ok(what, good, seen=""):
    global bad
    bad += not good
    print("ok     " if good else "WRONG  ", what, "" if good else str(seen)[:500])


def hsal(*args):
    return subprocess.run([BIN, *args], capture_output=True, text=True, timeout=40)


def ask(domain, method, params=None):
    """A session of before a restart is no good any more: then once again."""
    for _ in range(40):
        r = call(BLOOD, domain, method, params or {})
        if not (isinstance(r, dict) and any(w in str(r.get("error", "")).lower() for w in ("session", "connect", "not running", "unavailable", "no such file"))):
            break
        time.sleep(0.25)
    return r


def start(script, **op):
    return ask("cmd", "cmd_exec", {"req": {"program": "sh", "args": ["-c", script], "op": {"title": MARK, "tags": [f"mark:{MARK}"], **op}}})["op_id"]


def archive(op_id):
    found = [a for a in ask("op", "op_archive_find", {"q": {"tag": f"mark:{MARK}"}}) if a["op_id"] == op_id]
    return found[0] if found else {}


def until(work, seconds=10):
    end = time.time() + seconds
    while time.time() < end:
        x = work()
        if x:
            return x
        time.sleep(0.2)
    return work()


def alive(mark):
    return subprocess.run(["pgrep", "-f", f"^sleep {mark}$"], capture_output=True, text=True).stdout.split()


def server_pid():
    return json.loads(hsal("--status", "--json").stdout).get("pid") or int(subprocess.run(["pgrep", "-f", f"^{BIN} --server"], capture_output=True, text=True).stdout.split()[0])


kept_before = ask("config", "config_list")
old = next(c for c in kept_before if c["key"] == "op.retention_s")
try:
    kept = start("echo keep this; exit 0", keep=True, wait_ms=5000)
    failed = start("echo broken >&2; exit 3", wait_ms=5000)
    plain = start("true", wait_ms=5000)
    ask("config", "config_set", {"req": {"key": "op.retention_s", "value": "777", "note": MARK}})

    ok("it stops", hsal("--stop").returncode == 0 and not SOCKET.exists())
    ok("--status of a stopped one is 3", hsal("--status").returncode == 3)
    ok("--health of a stopped one is not 0", hsal("--health").returncode != 0)
    ok("it starts", hsal("--start").returncode == 0 and until(SOCKET.exists))

    a = archive(kept)
    ok("a kept operation is there after a restart", a.get("state") == "succeeded" and a.get("reason") == "keep", a)
    logs = ask("op", "op_logs", {"req": {"op_id": kept}})
    ok("and its log", "keep this" in json.dumps(logs), logs)
    ok("one that was not kept is gone", "error" in ask("op", "op_get", {"op_id": plain}))
    ok("a command that ended badly is a result, not an error", archive(failed) == {} , archive(failed))
    now = next(c for c in ask("config", "config_list") if c["key"] == "op.retention_s")
    ok("a setting stays", str(now["value"]) == "777", now)

    # Cut off in the middle, as by the kernel when memory runs out.
    seconds = 7000 + os.getpid() % 1000
    running = start(f"echo begun; exec sleep {seconds}")
    waits = start(f"sleep 0.{seconds}; true")
    ok("the program of the operation runs", until(lambda: alive(seconds)))
    time.sleep(1)
    before = server_pid()
    os.kill(before, signal.SIGKILL)
    ok("hero_proc starts it again", until(lambda: hsal("--health").returncode == 0 and server_pid() != before, 30))
    a = until(lambda: archive(running))
    ok("what was cut off is noted as interrupted", a.get("error_code") == "interrupted" and a.get("reason") == "interrupted", a)
    ok("and its program is stopped", until(lambda: not alive(seconds)), alive(seconds))

    # Stopped in good order while something runs.
    long = start(f"echo begun; exec sleep {seconds + 1}")
    until(lambda: alive(seconds + 1))
    began = time.time()
    hsal("--stop")
    ok("a stop takes its programs with it", not alive(seconds + 1) and time.time() - began < 15, time.time() - began)
    hsal("--start")
    a = until(lambda: archive(long))
    ok("and notes them", a.get("error_code") == "interrupted", a)
finally:
    hsal("--start")
    ask("config", "config_set", {"req": {"key": "op.retention_s", "value": str(old["value"])}}) if old.get("source") != "default" else ask("config", "config_reset", {"key": "op.retention_s"})
    for a in ask("op", "op_archive_find", {"q": {"tag": f"mark:{MARK}"}}):
        ask("op", "op_keep", {"req": {"op_id": a["op_id"], "keep": False}})
    left = ask("op", "op_archive_find", {"q": {"tag": f"mark:{MARK}"}})
    ok("this test leaves nothing", left == [], left)
sys.exit(bad > 0)
