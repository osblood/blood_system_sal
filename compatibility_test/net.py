#!/usr/bin/env python3
"""net: the same calls to both. What they ask on the web is a small server in this test, on 127.0.0.1 at a port of its own."""
import gzip, hashlib, io, socket, sys, tarfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from files import Place, tree
from service import both, call, cases, plain

box = io.BytesIO()
with tarfile.open(fileobj=box, mode="w:gz") as t:
    for name, data in (("a/one.txt", b"one"), ("two.txt", b"two")):
        i = tarfile.TarInfo(name); i.size = len(data); i.mode = 0o640; i.mtime = 1700000000
        t.addfile(i, io.BytesIO(data))
PACKED = box.getvalue()
LARGE = bytes(range(256)) * 12000
tries, number = {}, [0]


class Web(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def say(self, status, body=b"", **headers):
        self.send_response(status)
        for k, v in {"Content-Length": str(len(body)), **headers}.items():
            self.send_header(k.replace("_", "-"), v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def any(self):
        path = self.path.split("?")[0]
        self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if path == "/moved":
            return self.say(302, Location="/echo")
        if path == "/round":
            return self.say(302, Location="/round")
        if path == "/echo":
            return self.say(200, f"{self.command} {self.path} token={self.headers.get('X-Token')} agent={self.headers.get('User-Agent')}".encode())
        if path == "/long":
            return self.say(200, "é".encode() * 4000)
        if path == "/slow":
            time.sleep(3)
            return self.say(200, b"late")
        if path.startswith("/later/"):
            tries[path] = tries.get(path, 0) + 1
            return self.say(200 if tries[path] > 2 else 503, b"x")
        if path == "/large.bin":
            return self.say(200, LARGE)
        if path in ("/box.tar.gz", "/box"):
            return self.say(200, PACKED)
        if path == "/half":
            self.say(200, b"half", Content_Length="100")
            self.close_connection = True
            return
        if path.startswith("/status/"):
            return self.say(int(path[8:]), b"said")
        self.say(404, b"nothing here")

    do_GET = do_POST = do_HEAD = do_PUT = do_DELETE = any


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        """Who has read enough goes away: that is no error."""


web = Server(("127.0.0.1", 0), Web)
threading.Thread(target=web.serve_forever, daemon=True).start()
AT = f"http://127.0.0.1:{web.server_port}"
place = Place("net")
op = {"wait_ms": 20000, "title": "test_net"}


def one(method, params, change=lambda x: x):
    return lambda: [change(plain(x)) for x in both(lambda s: call(s, "net", method, params))]


def check(path, change=lambda x: x, **more):
    return one("net_http_check", {"req": {"url": AT + path, **more}}, lambda x: change({k: v for k, v in x.items() if k != "latency_ms"}))


def failed(x):
    """The words are of another library."""
    return {**x, "error": bool(x.get("error"))}


def wait(path, timeout, own=False):
    def work(service):
        first = call(service, "net", "net_http_wait", {"req": {"check": {"url": AT + path + (service if own else "")}, "timeout_ms": timeout, "interval_ms": 100, "op": op}})
        r = call(service, "net", "net_http_wait_result", {"op_id": first["op_id"]})
        return [first["state"], r.get("status"), str(r.get("error", "")).split(":")[0]]
    return lambda: both(work)


def get(path, **more):
    """Into a folder of its own, for each of the two."""
    def work(do, folder):
        req = {"url": AT + path, "dest": str(folder / more.get("to", "got")), "extract": False, "overwrite": False, **{k: v for k, v in more.items() if k != "to"}, "op": op}
        first = do("net", "net_download", {"req": req})
        r = do("net", "net_download_result", {"op_id": first["op_id"]}) if "op_id" in first else first
        return [first.get("state"), r, tree(folder)]
    number[0] += 1
    case = f"get{number[0]}"
    return lambda: place.on_both(case, work)


def links_out(x):
    """Rust leaves out the addresses of the link itself; the contract has a word for them."""
    return [{**i, "addrs": sorted((a for a in i["addrs"] if a["scope"] != "link"), key=str), "rx_bytes": 0, "tx_bytes": 0} for i in x]


used = socket.create_server(("127.0.0.1", 0))
SUM = hashlib.sha256(LARGE).hexdigest()
ALL = {
    "interfaces": one("net_interfaces", {}, links_out),
    "routes": one("net_routes", {}),
    "listeners": one("net_listeners", {}, lambda x: sorted({(s["proto"], s["local"]) for s in x if s["proto"] == "tcp"})),
    "port: free": one("net_port_free", {"port": 1024 + 59}),
    "port: used": one("net_port_free", {"port": used.getsockname()[1]}),
    "port: of root only": one("net_port_free", {"port": 81}),
    "port: too large": one("net_port_free", {"port": 70000}),
    "resolve: localhost": one("net_resolve", {"name": "localhost"}),
    "resolve: an address": one("net_resolve", {"name": "::1"}),
    "resolve: nobody": one("net_resolve", {"name": "nobody.invalid"}, lambda x: x["error"][:44]),
    "tcp: open": one("net_tcp_check", {"req": {"host": "127.0.0.1", "port": used.getsockname()[1]}}, lambda x: x["open"]),
    "tcp: closed": one("net_tcp_check", {"req": {"host": "127.0.0.1", "port": 1}}),
    "tcp: nobody": one("net_tcp_check", {"req": {"host": "nobody.invalid", "port": 1}}, lambda x: [x["open"], x["error"][:8]]),
    "tcp: no answer": one("net_tcp_check", {"req": {"host": "192.0.2.1", "port": 1, "timeout_ms": 300}}),
    "http: good": check("/echo?a=b%20c"),
    "http: header and method": check("/echo", method="post", headers={"X-Token": 'a "quoted" \\ one'}),
    "http: moved": check("/moved"),
    "http: round and round": check("/round", failed),
    "http: head": check("/echo", method="HEAD"),
    "http: 404": check("/none"),
    "http: 404 is right": check("/none", expect_status=[404]),
    "http: 200 is wrong": check("/echo", expect_status=[204]),
    "http: long": check("/long"),
    "http: slow": check("/slow", failed, timeout_ms=300),
    "http: nobody": one("net_http_check", {"req": {"url": "http://127.0.0.1:1/"}}, failed),
    "http: no address": one("net_http_check", {"req": {"url": "file:///etc/hosts"}}, failed),
    "wait: good after a while": wait("/later/", 8000, own=True),
    "wait: never": wait("/status/503", 600),
    "get: a file": get("/large.bin"),
    "get: into a new folder": get("/large.bin", to="x/y/z"),
    "get: its sum": get("/large.bin", sha256=SUM.upper()),
    "get: another sum": get("/large.bin", sha256="00" * 32),
    "get: too small": get("/box", min_size=100000),
    "get: 404": get("/none"),
    "get: 403": get("/status/403"),
    "get: 500": get("/status/500"),
    "get: 400": get("/status/400"),
    "get: half": get("/half"),
    "get: no web": lambda: both(lambda s: call(s, "net", "net_download", {"req": {"url": "ftp://x/y", "dest": "~/test_x", "extract": False, "overwrite": False}})),
    "get: is there": lambda: both(lambda s: call(s, "net", "net_download", {"req": {"url": AT + "/echo", "dest": "~/hero", "extract": False, "overwrite": False}})),
    "get: not there": lambda: both(lambda s: call(s, "net", "net_download", {"req": {"url": AT + "/echo", "dest": "/etc/test_x", "extract": False, "overwrite": False}})),
    "get: unpacked": get("/box.tar.gz", extract=True),
    "get: unpacked, by what is in it": get("/box", extract=True),
    "get: unpacked, no archive": get("/large.bin", extract=True),
    "mycelium: status": one("net_mycelium_status", {}),
    "mycelium: peers": one("net_mycelium_peers", {}, lambda x: x["error"][:36] if isinstance(x, dict) else x),
}

if __name__ == "__main__":
    try:
        code = cases(ALL, sys.argv[1:])
    finally:
        place.clean()
    sys.exit(code)
