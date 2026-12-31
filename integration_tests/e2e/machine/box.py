#!/usr/bin/env python3
"""What changes a whole machine, in a box where we are root: packages, accounts and the name of the service. Runs only in a box."""
import json, os, pathlib, pwd, subprocess, sys, time

HOME = pathlib.Path.home()
VAR = HOME / "hero/var"
if not pathlib.Path("/run/.containerenv").exists():
    sys.exit("only in a box")
bad = 0


def ok(what, good, seen=""):
    global bad
    bad += not good
    print("ok     " if good else "WRONG  ", what, "" if good else str(seen)[:1500], flush=True)


def call(domain, method, params, service="blood_system_sal"):
    r = subprocess.run(["hrouter", "call", service, domain, method, json.dumps(params)], capture_output=True, text=True, timeout=300)
    return {"error": r.stderr.strip()} if r.returncode else json.loads(r.stdout or "null")


def ends(ref):
    """The result of an operation; of one that failed its error and its lines."""
    while isinstance(ref, dict) and "op_id" in ref:
        i = call("op", "op_wait", {"req": {"op_id": ref["op_id"], "timeout_ms": 60000}})
        if i.get("state") not in ("running", "queued"):
            if i["state"] == "succeeded":
                return json.loads(i["result_json"])
            log = call("op", "op_logs", {"req": {"op_id": ref["op_id"]}}).get("lines", [])
            return {"error": (i.get("error") or {}).get("message", i["state"]), "log": [l["msg"] for l in log][-12:]}
    return ref


def sh(cmd):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()


def packages():
    ok("the package manager", call("package", "package_manager", {}).get("name") == "apt", call("package", "package_manager", {}))
    r = ends(call("package", "package_update", {"op": {}}))
    ok("the index is brought up to date", r is True, r)
    r = ends(call("package", "package_install", {"req": {"names": ["tree"]}}))
    ok("a package is installed", isinstance(r, dict) and r.get("changed") == ["tree"] and sh("tree --version")[0] == 0, r)
    ok("it is known as installed", call("package", "package_is_installed", {"name": "tree"}) is True)
    r = ends(call("package", "package_install", {"req": {"names": ["tree"]}}))
    ok("again changes nothing", isinstance(r, dict) and r.get("unchanged") == ["tree"], r)
    r = ends(call("package", "package_upgrade", {"req": {"names": ["tree"]}}))
    ok("an upgrade of one that is new", isinstance(r, dict) and "error" not in r, r)
    r = ends(call("package", "package_remove", {"req": {"names": ["tree"]}}))
    ok("it is removed", isinstance(r, dict) and r.get("changed") == ["tree"] and sh("which tree")[0] != 0, r)
    r = ends(call("package", "package_install", {"req": {"names": ["test-no-such-package"]}}))
    ok("one that nobody has is a failure", isinstance(r, dict) and ("error" in r or r.get("failed") == ["test-no-such-package"]), r)


def accounts():
    r = ends(call("package", "package_install", {"req": {"names": ["sudo", "openssh-client"], "update_index": True}}))
    ok("what accounts need is installed", isinstance(r, dict) and "error" not in r, r)
    r = ends(call("user", "user_host_bootstrap", {"op": {}}))
    ok("the box is made ready for accounts", isinstance(r, dict) and "error" not in r, r)
    print("        ", json.dumps(r)[:600])
    key = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIJ4bQ1m0mTn3bq2yqJH0mUqzqfC0dXG8n6oQ2n0aTEST test@test.invalid"
    # The slice that systemd makes on a real machine, for the first number that is free: a limit is then told to the kernel.
    top = pathlib.Path("/sys/fs/cgroup")
    (top / "test_rest").mkdir(exist_ok=True)
    for pid in (top / "cgroup.procs").read_text().split():
        try:
            (top / "test_rest/cgroup.procs").write_text(pid)
        except OSError:
            pass  # it ended, or is of the kernel
    uid = max(p.pw_uid for p in pwd.getpwall() if p.pw_uid < 60000) + 1
    slices = top / f"user.slice/user-{uid}.slice"
    slices.mkdir(parents=True, exist_ok=True)
    for d in (top, top / "user.slice"):
        (d / "cgroup.subtree_control").write_text("+memory +cpu")
    new = {"name": "test_sal", "sudo": True, "password": "test-Secret-1", "ssh_pub": [key], "no_forge_keys": True, "memory": "512M", "cpu": "50%", "mycelium": False, "reset": False}
    ref = call("user", "user_create", {"req": new})
    r = ends(ref)
    print("        ", json.dumps(r)[:900])
    there = sh("id test_sal")[0] == 0
    ok("an account is made", there and isinstance(r, dict) and r.get("name") == "test_sal", r)
    if not there:
        return
    home = pathlib.Path(pwd.getpwnam("test_sal").pw_dir)
    ok("its key lets it in", key.split()[1] in (home / ".ssh/authorized_keys").read_text())
    ok("only it can read its keys", (home / ".ssh/authorized_keys").stat().st_mode & 0o77 == 0 and (home / ".ssh").stat().st_uid == pwd.getpwnam("test_sal").pw_uid)
    ok("it may use sudo", pathlib.Path("/etc/sudoers.d/test_sal").exists() and pathlib.Path("/etc/sudoers.d/test_sal").stat().st_mode & 0o777 == 0o440)
    said = json.dumps(call("op", "op_logs", {"req": {"op_id": ref.get("op_id", "")}}))
    ok("the password is not in the log", "test-Secret-1" not in said and "lines" in said, said)
    i = call("user", "user_info", {"name": "test_sal"})
    ok("its limits stand", i.get("memory_limit") == str(512 * 2**20) and (slices / "memory.max").read_text().strip() == str(512 * 2**20), i)
    ok("systemd is told both", "50%" in pathlib.Path(f"/etc/systemd/system/user-{uid}.slice.d/cpu.conf").read_text() and str(512 * 2**20) in pathlib.Path(f"/etc/systemd/system/user-{uid}.slice.d/memory.conf").read_text())
    i = call("user", "user_limits_set", {"req": {"name": "test_sal", "memory": "1G"}})
    ok("a limit is changed", i.get("memory_limit") == str(2**30), i)
    r = ends(call("user", "user_create", {"req": {**new, "ssh_pub": []}}))
    ok("again changes the one that is there, and its keys stay", isinstance(r, dict) and r.get("uid") == uid and key.split()[1] in (home / ".ssh/authorized_keys").read_text(), r)
    (home / "hero").mkdir()
    os.chown(home / "hero", uid, uid)
    (home / ".bashrc").write_text("# mine\n")
    r = ends(call("user", "user_repair", {"req": {"name": "test_sal", "all": False, "dry_run": False}}))
    ok("a repair keeps what is its own", isinstance(r, list) and "# mine" in (home / ".bashrc").read_text() and not r[0].get("failed"), r)
    (home / "test_file").write_text("x")
    r = ends(call("user", "user_reset", {"req": {"name": "test_sal"}}))
    ok("a reset gives a new account", sh("id test_sal")[0] == 0 and not (home / "test_file").exists() and isinstance(r, dict) and "error" not in r, r)
    r = ends(call("user", "user_delete", {"req": {"name": "test_sal"}}))
    ok("it is taken away with all that it had", r is True and sh("id test_sal")[0] != 0 and not home.exists() and not pathlib.Path("/etc/sudoers.d/test_sal").exists(), r)
    r = ends(call("user", "user_delete", {"req": {"name": "root"}}))
    ok("root is never taken away", isinstance(r, dict) and "error" in r and sh("id root")[0] == 0, r)


def old_name():
    """The steps of `make swap` on a Hero without a Rust hero_system_sal."""
    ok("first under its own name", isinstance(call("system", "system_info", {}), dict) and "error" not in call("system", "system_info", {}))
    ok("and not under the old one", "error" in call("system", "system_info", {}, "hero_system_sal"))
    ok("it goes out", sh("hsal --stop && hsal --delete")[0] == 0)
    (VAR / "blood_system_sal/in_place").touch()
    for word in ("--start", "--restart"):
        c, said = sh("hsal " + word)
        ok("hsal " + word, c == 0, said)
        for _ in range(50):
            r = call("system", "system_info", {}, "hero_system_sal")
            if "error" not in r: break
            time.sleep(0.2)
        ok("it answers as hero_system_sal", "error" not in r, r)
    ok("not under its own name any more", "error" in call("system", "system_info", {}))
    ok("its socket has the old name", (VAR / "sockets/local/hero_system_sal/rpc_bin.sock").is_socket() and not (VAR / "sockets/local/blood_system_sal/rpc_bin.sock").exists())
    ok("hero_proc knows it as hsal, once", sh("hproc service list | grep -c hsal")[1] == "1" and "hero_system_sal" not in sh("hproc service list")[1], sh("hproc service list"))
    ok("status and health", sh("hsal --status")[0] == 0 and sh("hsal --health")[0] == 0, sh("hsal --health"))
    ok("the flows are listed", "system_health_and_cleanup" in sh("hsal flow list")[1])


PARTS = {"packages": packages, "accounts": accounts, "old_name": old_name}
for name in sys.argv[1:] or PARTS:
    PARTS[name]()
print("all good" if not bad else f"{bad} WRONG")
sys.exit(bad > 0)
