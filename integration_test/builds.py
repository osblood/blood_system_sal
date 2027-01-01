#!/usr/bin/env python3
"""Real builds of a small Rust repo that this test makes, through the service. The repo and all that came of it go away again."""
import json, pathlib, shutil, subprocess, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "compatibility_test"))
from service import OURS as BLOOD, call

HERO = pathlib.Path.home() / "hero"
ROOT = HERO / "code/test_sal_build"
bad = 0


def ok(what, good, seen=""):
    global bad
    bad += not good
    print("ok     " if good else "WRONG  ", what, "" if good else str(seen)[:900])


def git(*a):
    subprocess.run(["git", "-C", ROOT, "-c", "user.name=test", "-c", "user.email=test@test.invalid", *a], check=True, capture_output=True)


def build(**more):
    ref = call(BLOOD, "build", "build_run", {"input": {"repo": str(ROOT / "src"), "packages": ["test_sal_build"], **more}})
    while "op_id" in ref:
        i = call(BLOOD, "op", "op_wait", {"req": {"op_id": ref["op_id"], "timeout_ms": 60000}})
        if i.get("state") not in ("running", "queued"):
            break
    else:
        return "", ref
    if i["state"] != "succeeded":
        return ref["op_id"], {"error": i["error"]["message"], "code": i["error"]["code"]}
    return ref["op_id"], call(BLOOD, "build", "build_run_result", {"op_id": ref["op_id"]})


def away():
    shutil.rmtree(ROOT, ignore_errors=True)
    shutil.rmtree(HERO / "var/build/lhumina_code__test_sal_build", ignore_errors=True)
    for f in (HERO / "build/bins").glob("test_sal_*"):
        f.unlink()


away()
try:
    (ROOT / "src").mkdir(parents=True)
    (ROOT / "Cargo.toml").write_text('[package]\nname = "test_sal_build"\nversion = "0.1.0"\nedition = "2024"\n[[bin]]\nname = "test_sal_one"\npath = "src/one.rs"\n[[bin]]\nname = "test_sal_two"\npath = "src/two.rs"\n')
    (ROOT / "Cargo.lock").write_text('version = 4\n\n[[package]]\nname = "test_sal_build"\nversion = "0.1.0"\n')
    for n in ("one", "two"):
        (ROOT / f"src/{n}.rs").write_text(f'fn main() {{ println!("{n}") }}\n')
    subprocess.run(["git", "init", "-q", "-b", "development", ROOT], check=True)
    git("remote", "add", "origin", "https://forge.ourworld.tf/lhumina_code/test_sal_build.git")
    git("add", "-A")
    git("commit", "-qm", "one")

    op, r = build(dry_run=True)
    ok("a plan makes no report", r.get("reports") == [], r)
    op, r = build()
    rep = (r.get("reports") or [{}])[0]
    ok("both programs are built", sorted((t["name"], t["outcome"]) for t in rep.get("targets", [])) == [("test_sal_one", "built"), ("test_sal_two", "built")] and rep["outcome"] == "ok", r)
    ok("the answer knows the build and the repo", (r.get("id"), r.get("repo"), rep.get("branch"), r.get("reused")) == (op, str(ROOT), "development", False), r)
    got = call(BLOOD, "build", "build_artifacts_fetch", {"input": {"id": op, "dest_dir": str(ROOT / "out")}})
    said = [subprocess.run([g["path"]], capture_output=True, text=True).stdout.strip() for g in got] if isinstance(got, list) else got
    ok("they can be fetched, and run", sorted(said) == ["one", "two"], got)
    s = call(BLOOD, "build", "build_status", {"id": op})
    ok("its state", (s.get("state"), s.get("repo"), s.get("commit")) == ("succeeded", str(ROOT), rep.get("commit")), s)
    shutil.rmtree(ROOT / "out")

    op, r = build(bins=["test_sal_one", "test_sal_two"], force=True)
    ok("two that are named", len(r.get("reports", [])) == 1 and len(r["reports"][0]["targets"]) == 2, r)
    (ROOT / "src/two.rs").write_text("fn main() { oops }\n")
    op, r = build()
    ok("one that does not compile", r.get("code") == "process_failed" and "test_sal_two" in r.get("error", ""), r)
    log = "\n".join(call(BLOOD, "build", "build_logs", {"input": {"id": op}}).get("lines", []))
    ok("its log has the words of the compiler", "cannot find value `oops`" in log, log[-800:])
    op, r = build(packages=["test_none"])
    ok("a package that is not there", r.get("code") == "process_failed", r)
finally:
    away()
sys.exit(bad > 0)
