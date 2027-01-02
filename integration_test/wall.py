#!/usr/bin/env python3
"""The wall around the networks of containers that are not trusted: from inside such a container we try to get out to this machine,
a machine beside it, and a neighbour. Each way is tried without the wall first, else a closed one would prove nothing.
By hand, as root, with Podman: sudo env HOME=/root python3 -I wall.py. Half a minute. What it makes is called test_* and goes away
again. The setting container.socket is Podman meanwhile. A wall that was here comes back as it was; it is down for a moment, so not on a machine that houses others."""
import json, os, pathlib, re, signal, socket, subprocess, sys, threading, time

HOME, IMG, PODMAN = pathlib.Path(os.environ["HOME"]), "docker.io/library/ubuntu:24.04", {}
BOXES, LAN, PORT = ["test_wall_open", "test_wall_a", "test_wall_b"], "test_wall_lan", 18112
bad = 0


def ok(what, good, seen=""):
    global bad
    bad += not good
    print("ok     " if good else "WRONG  ", what, "" if good else str(seen)[:900], flush=True)


def sh(line):
    return subprocess.run(line, shell=True, capture_output=True, text=True).stdout.strip()


def ask(method, domain="container", **p):
    r = subprocess.run([HOME / "hero/bin/hrouter", "call", "hero_system_sal", domain, method, json.dumps(p)], capture_output=True, text=True)
    try:
        return json.loads(r.stdout)
    except ValueError:
        return {"error": (r.stdout + r.stderr).strip()}


def box(name, network, ports=()):
    spec = dict(target=PODMAN, name=name, image=IMG, entrypoint=["sleep"], cmd=["600"], network=network, auto_remove=False, tty=False, privileged=False, start=True, pull=False,
                cap_add=["NET_ADMIN"], op={"wait_ms": 30000}, ports=[dict(container_port=PORT, host_port=p) for p in ports])
    r = ask("container_create_isolated", req=dict(spec=spec, isolation=dict(own_users=True, no_new_privileges=True, dns=["1.1.1.1", "8.8.8.8"])))
    subprocess.run(["podman", "exec", "-d", name, "perl", "-MIO::Socket", "-e", f"$s=IO::Socket::INET->new(LocalPort=>{PORT},Listen=>9,ReuseAddr=>1);while($c=$s->accept){{close $c}}"], capture_output=True)
    return r


def opens(where, goals):
    """Which of the goals answer, all asked at once. `where` begins the command: inside a container, or on the other machine."""
    each = "; ".join(f"(timeout 3 bash -c 'exec 3<>/dev/tcp/{h}/{p}' 2>/dev/null && echo {n}) &" for n, (h, p) in goals.items()).replace("&;", "&")
    return set(subprocess.run([*where, "bash", "-c", each + " wait"], capture_output=True, text=True).stdout.split())


def inside(name): return ["podman", "exec", name]
def address(name, what="IPAddress"): return sh(f"podman inspect -f '{{{{range .NetworkSettings.Networks}}}}{{{{.{what}}}}}{{{{end}}}}' {name}")
def firewall(): return re.sub(r"packets \d+ bytes \d+", "", sh("nft list ruleset"))


def goals(name):
    bridge = sh(f"podman network inspect -f '{{{{.NetworkInterface}}}}' {name}")
    local = sh(f"ip -6 -br addr show dev {bridge} | grep -o 'fe80[^/]*'")
    return dict(internet=("1.1.1.1", 443), gateway=(address(name, "Gateway"), PORT), public=(MINE, PORT), ipv6=(f"{local}%eth0", PORT), lan=("10.77.77.2", PORT), neighbour=(address("test_wall_b"), PORT), published=(MINE, PORT + 1))


def clean():
    sh(f"podman rm -f -i -t 0 {' '.join(BOXES)}; for n in {' '.join(BOXES)}; do podman network rm $n; done; ip netns pids {LAN} | xargs -r kill; ip netns del {LAN}; ip link del test_wall0")


def serve():
    s = socket.create_server(("::", PORT), family=socket.AF_INET6, dualstack_ipv6=True)
    while True:
        s.accept()[0].close()


if os.geteuid():
    sys.exit("as root: sudo env HOME=/root python3 -I wall.py")
signal.signal(signal.SIGTERM, lambda *_: sys.exit("stopped"))  # so that what was made goes away then too
MINE = sh("ip -4 route get 1.1.1.1 | grep -o 'src [0-9.]*'").split()[1]
before = ask("network_wall_status")
if sh("podman network ls -q --filter label=hero.wall"):
    sys.exit("there are walled networks here, and this test takes the wall down for a moment")
was = next(c for c in ask("config_list", "config") if c["key"] == "container.socket")
try:
    ask("config_set", "config", req=dict(key="container.socket", value="/run/podman/podman.sock"))
    clean()
    ask("network_wall_remove", target=PODMAN)
    first = firewall()
    w = ask("network_wall_status")
    ok("without a wall the status says so", w.get("up") is False and w.get("at_boot") is False, w)
    r = ask("network_create_walled", req=dict(target=PODMAN, name="test_wall_a"))
    ok("and no network is made that would be open", "wall is not up" in str(r.get("error")), r)
    ok("a port or a network that is none is refused", all("error" in ask("network_wall_set", req=q) for q in (dict(allow_tcp=[0]), dict(allow_tcp=[], closed=["1.2.3.4; drop"]))) and firewall() == first)
    w = ask("network_wall_set", req=dict(allow_tcp=[]))
    ok("the wall is up, also after the next start", w.get("up") and w.get("at_boot") and w["allow_tcp"] == [], w)
    with_wall = firewall()
    ok("all other rules of the firewall are as they were", re.sub(r"table inet hero_wall \{.*?\n\}", "", with_wall, flags=re.S).split() == first.split(), with_wall)

    sh(f"""ip netns add {LAN}; ip link add test_wall0 type veth peer name eth0 netns {LAN}; ip addr add 10.77.77.1/24 dev test_wall0; ip link set test_wall0 up
        ip netns exec {LAN} sh -c 'ip addr add 10.77.77.2/24 dev eth0; ip link set eth0 up; ip route add default via 10.77.77.1'""")
    beside = subprocess.Popen(["ip", "netns", "exec", LAN, "python3", "-I", "-c", f"import socket\ns=socket.create_server(('',{PORT}))\nwhile 1: s.accept()[0].close()"])
    threading.Thread(target=serve, daemon=True).start()
    sh("podman network create test_wall_open")
    nets = [ask("network_create_walled", req=dict(target=PODMAN, name=n, labels={"test": "1"})) for n in BOXES[1:]]
    ok("two walled networks, each of its own", all("error" not in n for n in nets) and nets[0]["subnets"] != nets[1]["subnets"], nets)
    made = [box("test_wall_open", "test_wall_open"), box("test_wall_a", "test_wall_a"), box("test_wall_b", "test_wall_b", [PORT + 1])]
    ok("a container in each", all(m.get("state") == "succeeded" for m in made), made)
    time.sleep(0.5)

    free, walled = goals("test_wall_open"), goals("test_wall_a")
    # The neighbour is behind the wall itself, so the way to it is tried with the wall down.
    ok("one without a wall reaches this machine and the one beside it", opens(inside("test_wall_open"), free) >= {"internet", "gateway", "public", "ipv6", "lan"}, free)
    sh("nft delete table inet hero_wall")
    seen = opens(inside("test_wall_a"), walled)
    ok("with the wall down all seven ways are open, so the test can see", seen == set(walled), seen)
    ok("and the status says that it is down", ask("network_wall_status").get("up") is False)
    sh("systemctl restart hero-wall.service")
    ok("the service of the next start puts it up", ask("network_wall_status").get("up") is True, sh("systemctl status hero-wall.service"))
    seen = opens(inside("test_wall_a"), walled)
    ok("behind the wall only the internet is left", seen == {"internet"}, seen)
    ok("names are found", sh("podman exec test_wall_a getent hosts example.com") != "")
    ok("it counts what it stopped", ask("network_wall_status").get("dropped", 0) >= 6)
    ok("this machine still reaches what is behind it", opens([], dict(x=(address("test_wall_b"), PORT))) == {"x"})
    on_lan = ["ip", "netns", "exec", LAN]
    # By the count of our own rule: where Docker is too, it stops what comes in for Podman, with a wall or without.
    outside = lambda: int(re.search(r'packets (\d+) .*"hero: from outside"', sh("nft list table inet hero_wall")).group(1))
    zero = outside()
    opens(on_lan, dict(published=("10.77.77.1", PORT + 1)))
    one = outside()
    straight = opens(on_lan, dict(straight=(address("test_wall_b"), PORT)))
    ok("from outside the wall lets only a published port in", one == zero and not straight and outside() > one, (zero, one, outside(), straight))

    w = ask("network_wall_set", req=dict(allow_tcp=[PORT], closed=["1.1.1.0/24"]))
    seen = opens(inside("test_wall_a"), {**walled, "other": ("8.8.8.8", 443)})
    ok("one port of this machine opened, at the gateway only, and a net closed, at once", seen == {"gateway", "other"}, (w, seen))
    ask("network_wall_set", req=dict(allow_tcp=[]))

    # It has NET_ADMIN, so it may take the address of the neighbour.
    theirs, gate = address("test_wall_b"), address("test_wall_a", "Gateway")
    sh(f"podman exec test_wall_a true; nsenter -n -t $(podman inspect -f '{{{{.State.Pid}}}}' test_wall_a) sh -c 'ip addr add {theirs}/32 dev eth0; ip route replace default via {gate} src {theirs}'")
    stopped = ask("network_wall_status")["dropped"]
    seen = opens(inside("test_wall_a"), {k: v for k, v in walled.items() if k != "neighbour"})  # that one is itself now
    ok("with the address of its neighbour it gets nowhere", seen == set() and ask("network_wall_status")["dropped"] > stopped, seen)
    ok("and the neighbour notices nothing", "internet" in opens(inside("test_wall_b"), dict(internet=("1.1.1.1", 443))))

    r = ask("network_wall_remove", target=PODMAN)
    ok("it does not come down while somebody is behind it", "test_wall_a" in str(r.get("error")) and ask("network_wall_status")["up"], r)
    clean()
    ok("then it does, and leaves nothing", ask("network_wall_remove", target=PODMAN) is True and ask("network_wall_remove", target=PODMAN) is False and "hero_wall" not in firewall()
       and not [p for p in ("/etc/hero_wall.nft", "/etc/hero_wall.nft.new", "/etc/systemd/system/hero-wall.service", "/etc/systemd/system/multi-user.target.wants/hero-wall.service") if os.path.lexists(p)])
finally:
    clean()
    ask("network_wall_remove", target=PODMAN)
    if before.get("up"):
        ok("the wall that was here is back", ask("network_wall_set", req=dict(allow_tcp=before["allow_tcp"], closed=before["closed"])).get("up"))
    ask("config_set", "config", req=dict(key="container.socket", value=json.loads(was["value"]) if was["value"].startswith('"') else was["value"])) if was["overridden"] else ask("config_reset", "config", key="container.socket")
    ok("nothing is left", not sh("podman ps -aq --filter name=test_wall; podman network ls -q --filter name=test_wall; ip netns list | grep test_wall; ip link show test_wall0 2>/dev/null"))
sys.exit(bad > 0)
