#!/usr/bin/env python3
"""Containers for who is not trusted: users of their own, limits that change while they run, memory to swap, subvolumes as a
file. By hand, as root, with Podman: sudo env HOME=/root python3 -I isolation.py. What it makes is called test_sal_* and goes
away again. What stays is the range of ids for `containers` in /etc/subuid and /etc/subgid: a host needs it once.
The setting container.socket is Podman meanwhile, and then what it was. The quotas are tried on a small disk in a file, because they change the format of a whole disk."""
import json, os, pathlib, signal, subprocess, sys, time

HOME = pathlib.Path(os.environ["HOME"])
VAR, NAME, IMG = HOME / "hero/var", "test_sal_box", "docker.io/library/ubuntu:24.04"
PODMAN, DOCKER = "/run/podman/podman.sock", "/var/run/docker.sock"
POD = {}  # the engine of the setting container.socket
vol, rel, snap1, snap2, back, disk, img, tar, f1, f2 = (VAR / f"test_sal_{x}" for x in ("vol", "rel", "snap1", "snap2", "back", "disk", "disk.img", "img.tar", "1.btrfs", "2.btrfs"))
bad = 0


def ok(what, good, seen=""):
    global bad
    bad += not good
    print("ok     " if good else "WRONG  ", what, "" if good else str(seen)[:900], flush=True)


def ask(domain, method, **p):
    r = subprocess.run([HOME / "hero/bin/hrouter", "call", "hero_system_sal", domain, method, json.dumps(p)], capture_output=True, text=True)
    try:
        return json.loads(r.stdout)
    except ValueError:
        return {"error": (r.stdout + r.stderr).strip()}


def op(domain, method, result=None, **req):
    (req["spec"] if "spec" in req else req)["op"] = {"wait_ms": 30000}
    r = ask(domain, method, req=req)
    return ask(domain, result or method + "_result", op_id=r["op_id"]) if r.get("state") == "succeeded" else {"error": r}


def inside(cmd):
    return op("container", "container_exec", target=POD, id=NAME, cmd=["sh", "-c", cmd])


def made(**more):
    spec = dict(target=POD, name=NAME, image=IMG, entrypoint=["sleep"], cmd=["600"], network="none", auto_remove=False, tty=False, privileged=False, start=True, pull=False, memory_bytes=512 << 20, cpus=2,
                cap_add=["NET_ADMIN"], devices=[{"host": "/dev/net/tun"}], mounts=[{"source": str(vol), "target": "/data", "read_only": False, "volume": False}, {"source": str(rel), "target": "/opt/rel", "read_only": True, "volume": False}])
    return op("container", "container_create_isolated", "container_create_result", spec={**spec, **more},
              isolation=dict(own_users=True, no_new_privileges=True, cap_drop=["NET_RAW", "MKNOD"], pids_max=200, memory_low_bytes=64 << 20, swap_bytes=256 << 20, log_max_bytes=1 << 20))


def engine(socket):
    return ask("config", "config_set", req=dict(key="container.socket", value=socket)) if socket else ask("config", "config_reset", key="container.socket")


def clean():
    ask("container", "container_remove", req=dict(target=POD, id=NAME, force=True, volumes=True))
    subprocess.run(["umount", disk], capture_output=True)
    for p in (back / snap1.name, back / snap2.name, back, snap1, snap2, vol):
        if p.exists():
            ask("btrfs", "btrfs_subvolume_delete", path=str(p))
    for p in (img, tar, f1, f2, rel / "f"):
        p.unlink(missing_ok=True)
    for p in (disk, rel):
        p.is_dir() and p.rmdir()


if os.geteuid():
    sys.exit("as root: sudo env HOME=/root python3 -I isolation.py")
signal.signal(signal.SIGTERM, lambda *_: sys.exit("stopped"))  # so that what was made goes away then too
was = next(c for c in ask("config", "config_list") if c["key"] == "container.socket")
try:
    if not subprocess.run(["podman", "image", "exists", IMG]).returncode == 0:
        engine(DOCKER)
        r = op("container", "image_save", images=["ubuntu:24.04"], dest=str(tar), overwrite=True)
        ok("an image comes from Docker", "error" not in r, r)
    ok("Docker cannot give a container users of its own, and it says so", "only Podman" in str((engine(DOCKER), ask("container", "engine_ids_prepare", target=POD))[1]))
    r = engine(PODMAN)
    ok("Podman is the engine now", ask("container", "engine_info", target=POD).get("kind") == "podman", r)
    if tar.exists():
        r = op("container", "image_load", src=str(tar))
        ok("and goes to Podman", "error" not in r, r)
    clean()
    first = ask("container", "engine_ids_prepare", target=POD)
    ok("the host has ids for containers", first in (True, False), first)
    ok("asked again it changes nothing", ask("container", "engine_ids_prepare", target=POD) is False)
    ask("btrfs", "btrfs_subvolume_create", path=str(vol))
    vol.chmod(0o700), (vol / "f").write_text("first"), rel.mkdir(), (rel / "f").write_text("program")
    for what, more in (("privileged", dict(privileged=True)), ("on the host network", dict(network="host"))):
        r = made(**more)
        ok(f"not when it is {what}", "error" in r, r)
    t = time.time()
    r = made()
    ok(f"made and started in {1000 * (time.time() - t):.0f} ms, with two calls through the router", "error" not in r, r)
    r = inside("id -u; cat /data/f; cat /opt/rel/f; echo new >/data/new; echo x >/opt/rel/x || echo closed; mknod /tmp/d b 7 0 || echo nodev; echo 1 >/proc/sys/kernel/panic || echo nokernel; cat /proc/self/uid_map")
    out = r.get("stdout", "")
    ok("it is root there, and its volume is its own", out.startswith("0\nfirstprogram"), r)
    ok("but not of the release, the devices and the kernel", all(x in out for x in ("closed", "nodev", "nokernel")), r)
    ok("root there is a user without rights here", int(out.split()[-2]) >= 1 << 31, r)
    ok("what it writes belongs to root on the disk, so a snapshot fits every container", (vol / "new").stat().st_uid == 0)
    r = inside("exec 3<>/dev/net/tun && echo tun")
    ok("it has a TUN device for its network", "tun" in r.get("stdout", ""), r)
    use = lambda: ask("container", "container_usage", req=dict(target=POD, all=False, name=NAME))[0]
    u = use()
    ok("the kernel has its limits", (u["memory_max"], u["swap_max"], u["pids_max"], u["memory_low"], u["cpus"]) == (512 << 20, 256 << 20, 200, 64 << 20, 2), u)
    r = ask("container", "container_limits_set", req=dict(target=POD, id=NAME, memory_bytes=1 << 30, swap_bytes=1 << 30, cpus=1.5, pids_max=300))
    ok("they change while it runs", (r.get("memory_max"), r.get("swap_max"), r.get("cpus"), r.get("pids_max")) == (1 << 30, 1 << 30, 1.5, 300), r)
    ask("container", "container_restart", req=dict(target=POD, id=NAME, timeout_ms=1000))
    u = use()
    print("note    after a restart the limits are", "the new ones" if u["memory_max"] == 1 << 30 else "those it was made with: set them again", flush=True)
    inside("head -c 50M /dev/urandom >/dev/shm/x")
    b = use()
    ask("container", "container_pause", req=dict(target=POD, id=NAME))
    t = time.time()
    r = ask("container", "container_reclaim", req=dict(target=POD, id=NAME))
    ok(f"paused, its memory goes to swap: {b['memory_bytes'] >> 20} to {r.get('memory_bytes', 0) >> 20} MB in {1000 * (time.time() - t):.0f} ms", r.get("paused") and r["memory_bytes"] < b["memory_bytes"] // 2, r)
    ask("container", "container_unpause", req=dict(target=POD, id=NAME))
    ok("and it goes on", inside("echo well").get("stdout") == "well\n" and not use()["paused"])

    for s in (snap1, snap2):
        ask("btrfs", "btrfs_snapshot", req=dict(source=str(vol), dest=str(s), readonly=True))
        (vol / "later").write_text("later")
    a = op("btrfs", "btrfs_send", source=str(snap1), dest=str(f1), overwrite=False)
    b = op("btrfs", "btrfs_send", source=str(snap2), parent=str(snap1), dest=str(f2), overwrite=False)
    ok("a snapshot and a difference go to files", a.get("bytes") == f1.stat().st_size and b.get("bytes", 0) > 0, (a, b))
    ok("not over a file that is there", "error" in op("btrfs", "btrfs_send", source=str(snap1), dest=str(f1), overwrite=False))
    ok("one that can be written is refused, and leaves no file", "error" in op("btrfs", "btrfs_send", source=str(vol), dest=str(tar), overwrite=True) and not tar.with_name(tar.name + ".part").exists())
    ask("btrfs", "btrfs_subvolume_create", path=str(back))
    r1, r2 = op("btrfs", "btrfs_receive", src=str(f1), dir=str(back)), op("btrfs", "btrfs_receive", src=str(f2), dir=str(back))
    ok("they come back as they were", r2.get("path") == str(back / snap2.name) and (back / snap2.name / "later").exists() and not (back / snap1.name / "later").exists(), (r1, r2))

    subprocess.run(f"truncate -s 300M {img} && mkfs.btrfs -q {img} && mkdir {disk} && mount -o loop {img} {disk}", shell=True, check=True)
    r = ask("btrfs", "btrfs_quota_enable_simple", path=str(disk))
    ask("btrfs", "btrfs_subvolume_create", path=str(disk / "a"))
    q = ask("btrfs", "btrfs_quota_limit", req=dict(path=str(disk / "a"), max_bytes=20 << 20))
    w = subprocess.run(["dd", "if=/dev/urandom", f"of={disk}/a/x", "bs=1M", "count=40", "conv=fsync"], capture_output=True, text=True)
    ok("a subvolume stops at its quota", r is True and "quota" in w.stderr.lower(), (r, q, w.stderr))
finally:
    clean()
    gone = ask("container", "container_list", req=dict(target=POD, all=True, name=NAME)) == []
    engine(json.loads(was["value"]) if was["value"].startswith('"') else was["value"])
    left = [p.name for p in VAR.glob("test_sal_*")]
    ok("nothing is left", not left and gone, left)
sys.exit(bad > 0)
