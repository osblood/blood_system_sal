#!/usr/bin/env python3
"""cmd, op, log and config: the same calls to both."""
import sys
from service import both, call, cases, plain


def one(domain, method, params):
    return lambda: [plain(x) for x in both(lambda s: call(s, domain, method, params))]


def run(program, args=(), wait=8000, **more):
    op = {"wait_ms": wait, "title": "test_core", **more.pop("op", {})}
    return {"req": {"program": program, "args": list(args), "op": op, **more}}


def sh(script, **more):
    return run("sh", ["-c", script], **more)


def then(start, *steps):
    """Starts an operation, and does the steps with its id. All answers count."""
    def work(service):
        first = call(service, "cmd", "cmd_exec", start)
        # Without waiting it can run already or not yet: both are right.
        out = [{**first, "state": "<early>"} if first.get("done") is False else first]
        for domain, method, params in steps:
            out.append(call(service, domain, method, params(first.get("op_id", ""))))
        call(service, "op", "op_delete", {"op_id": first.get("op_id", "")})
        return [plain(x) for x in out]
    return lambda: both(work)


by_id = lambda i: {"op_id": i}
wait = ("op", "op_wait", lambda i: {"req": {"op_id": i, "timeout_ms": 9000}})
get = ("op", "op_get", by_id)
result = ("cmd", "cmd_exec_result", by_id)
logs = lambda **more: ("op", "op_logs", lambda i: {"req": {"op_id": i, **more}})
stdin = lambda **more: ("cmd", "cmd_stdin", lambda i: {"req": {"op_id": i, **more}})
signal = lambda s: ("cmd", "cmd_signal", lambda i: {"req": {"op_id": i, "signal": s}})
cancel = ("op", "op_cancel", by_id)
pause = ("cmd", "cmd_exec", lambda i: sh("sleep 0.4"))

ALL = {
    "run: output and code": one("cmd", "cmd_exec", sh("echo a; echo b >&2; exit 4")),
    "run: codes that are good": one("cmd", "cmd_exec", sh("exit 4", ok_exit_codes=[0, 4])),
    "run: merged": one("cmd", "cmd_exec", sh("echo a; sleep 0.1; echo b >&2", merge_stderr=True)),
    "run: input": one("cmd", "cmd_exec", run("cat", stdin="é\nx")),
    "run: input as base64": one("cmd", "cmd_exec", run("cat", stdin_base64="aGk=")),
    "run: wrong base64": one("cmd", "cmd_exec", run("cat", stdin_base64="***")),
    "run: two inputs": one("cmd", "cmd_exec", run("cat", stdin="a", stdin_base64="aGk=")),
    "run: no program": one("cmd", "cmd_exec", run(" ")),
    "run: unknown program": one("cmd", "cmd_exec", run("no_such_program_x")),
    "run: not a program": one("cmd", "cmd_exec", run("/etc/passwd")),
    "run: folder": one("cmd", "cmd_exec", run("pwd", cwd="$PATH_CODE")),
    "run: folder that is not there": one("cmd", "cmd_exec", run("pwd", cwd="~/no_such_folder_x")),
    "run: folder outside": one("cmd", "cmd_exec", run("pwd", cwd="/etc")),
    "run: unknown variable": one("cmd", "cmd_exec", run("pwd", cwd="$NOPE/x")),
    "run: environment": one("cmd", "cmd_exec", sh("echo $A-$HOME", env={"A": "1"})),
    "run: empty environment": one("cmd", "cmd_exec", run("/usr/bin/env", env={"B": "2"}, env_clear=True)),
    "run: arguments are only text": one("cmd", "cmd_exec", run("echo", ["$HOME", "*", "a;b", "it's"])),
    "run: output cut": one("cmd", "cmd_exec", run("head", ["-c", "5000", "/dev/zero"], max_output_bytes=10)),
    "run: killed": one("cmd", "cmd_exec", sh("kill -9 $$")),
    "run: time limit 0": one("cmd", "cmd_exec", sh("true", timeout_ms=0)),
    "run: time limit too high": one("cmd", "cmd_exec", sh("true", timeout_ms=99999999999)),
    "run: time limit": then(sh("sleep 20", timeout_ms=300), wait, result, logs()),
    "run: not waited for": then(sh("sleep 0.3", wait=0), result, wait, result),
    "which": one("cmd", "cmd_which", {"program": "sh"}),
    "which: none": one("cmd", "cmd_which", {"program": "no_such_program_x"}),
    "which: nothing": one("cmd", "cmd_which", {"program": ""}),
    "stdin: given in parts": then(run("cat", wait=0, keep_stdin_open=True), pause, stdin(data="one\n"), stdin(data="two\n", close=True), wait),
    "stdin: closed": then(run("sleep", ["2"], wait=0), pause, stdin(data="x"), cancel, wait),
    "signal": then(sh("trap 'echo got; exit 5' USR1; while :; do sleep 0.05; done", wait=0), pause, signal("usr1"), wait),
    "signal: probe": then(run("sleep", ["2"], wait=0), pause, signal("probe"), cancel, wait),
    "signal: over": then(run("true"), signal("term")),
    "signal: unknown": one("cmd", "cmd_signal", {"req": {"op_id": "op_x", "signal": "term"}}),
    "cancel": then(run("sleep", ["20"], wait=0), pause, cancel, wait, result, logs()),
    "op: get": then(run("true"), get),
    "op: get unknown": one("op", "op_get", {"op_id": "op_none"}),
    "op: wait unknown": one("op", "op_wait", {"req": {"op_id": "op_none", "timeout_ms": 1}}),
    "op: cancel unknown": one("op", "op_cancel", {"op_id": "op_none"}),
    "op: delete unknown": one("op", "op_delete", {"op_id": "op_none"}),
    "op: delete running": then(run("sleep", ["1"], wait=0), ("op", "op_delete", by_id), wait),
    "op: logs in pages": then(sh("for i in 1 2 3 4 5; do echo $i; done"), logs(limit=2), logs(from_seq=2, limit=2), logs(from_seq=100)),
    "op: logs of one stream": then(sh("echo a; sleep 0.1; echo b >&2"), logs(streams=["stderr"]), logs(min_level="warning"), logs(grep="^[ab]$")),
    "op: logs, wrong pattern": then(run("true"), logs(grep="(")),
    "op: colours go": then(sh("printf '\\033[31mred\\033[0m\\n'"), logs(streams=["stdout"])),
    "op: kept": then(run("true", op={"keep": True}), get, ("op", "op_keep", lambda i: {"req": {"op_id": i, "keep": False}}), get),
    "op: tags": then(run("true", op={"tags": ["test_a", "test_b"]}), get),
    "op: list by tag": then(run("true", op={"tags": ["test_only_one"]}), ("op", "op_list", lambda i: {"filter": {"tag": "test_only_one"}})),
    "op: archive unknown": one("op", "op_archive_get", {"sid": "zzzz"}),
    "config: unknown key": one("config", "config_set", {"req": {"key": "no.key", "value": "1"}}),
    "config: too low": one("config", "config_set", {"req": {"key": "op.retention_s", "value": "1"}}),
    "config: too high": one("config", "config_set", {"req": {"key": "op.retention_s", "value": "99999999"}}),
    "config: no number": one("config", "config_set", {"req": {"key": "op.retention_s", "value": "x"}}),
    "config: no level": one("config", "config_set", {"req": {"key": "log.level", "value": "loud"}}),
    "config: built-in denial": one("config", "config_set", {"req": {"key": "path.deny", "value": "/x"}}),
    "config: list": one("config", "config_list", {}),
    "config: get": one("config", "config_get", {}),
    "log: written": one("log", "log_write", {"req": {"level": "info", "msg": "test_ line\nof two", "src": "test.core", "tags": ["test_run:1"], "fields": {"b": "x y", "a": "1"}}}),
    "log: too low": one("log", "log_write", {"req": {"level": "trace", "msg": "test_ no"}}),
    "log: wrong source": one("log", "log_write", {"req": {"level": "info", "msg": "x", "src": "sal.x"}}),
    "log: wrong tag": one("log", "log_write", {"req": {"level": "info", "msg": "x", "tags": ["op:1"]}}),
    "log: nothing": one("log", "log_write", {"req": {"level": "info", "msg": " "}}),
    "log: level": one("log", "log_level_get", {}),
}

if __name__ == "__main__":
    sys.exit(cases(ALL, sys.argv[1:]))
