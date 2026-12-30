#!/usr/bin/env python3
"""archive: the same calls to both; each unpacks what the other packed; and archives as an enemy makes them."""
import io, os, shutil, sys, tarfile, zipfile
from files import Place, tree
from service import BLOOD, RUST, call, cases

op = {"wait_ms": 20000, "title": "test_archive"}
place = Place("archive")
KINDS = {"tar": "t.tar", "tar_gz": "t.tar.gz", "tar_zst": "t.tar.zst", "zip": "t.zip"}


def run(do, method, **req):
    first = do("archive", method, {"req": {**req, "op": op}})
    if "op_id" not in first:
        return first
    return [first["state"], do("archive", f"{method}_result", {"op_id": first["op_id"]})]


def pack(do, root, dest, format="auto", **more):
    return run(do, "archive_create", dest=str(dest), root=str(root), format=format, **{"overwrite": False, **more})


def unpack(do, src, dest, format="auto", **more):
    return run(do, "archive_extract", src=str(src), dest=str(dest), format=format, **{"overwrite": False, **more})


def members(do, src, **more):
    x = do("archive", "archive_list", {"req": {"src": str(src), "format": "auto", **more}})
    # A folder in a tar file has a slash or not, by who packed it.
    return x if "error" in x else sorted(({**e, "path": e["path"].rstrip("/")} for e in x), key=lambda e: e["path"])


def beside(folder):
    """The files of the case are in `folder`; what is made of them stands beside it, for the archive must not hold itself."""
    side = folder.with_name(folder.name + "_side")
    side.mkdir(exist_ok=True)
    return side


def whole(name):
    def work(do, folder):
        side = beside(folder)
        made = pack(do, folder, side / name)
        # Zip has no times that Rust would tell.
        listed = members(do, side / name)
        return [made, listed, members(do, side / name, limit=3) and 3, unpack(do, side / name, side / "out"), tree_without_times(side / "out")]
    return work


def tree_without_times(folder):
    return tree(folder) if folder.exists() else {}


def crossed(name):
    """What the other one packed."""
    def work(do, folder):
        me = BLOOD if folder.parent.name == "blood" else RUST
        side = beside(folder)
        pack(lambda *a: call(RUST if me == BLOOD else BLOOD, *a), folder, side / name)
        return [members(do, side / name), unpack(do, side / name, side / "out"), tree(side / "out")]
    return work


def tar_of(*entries, mode="w:gz"):
    b = io.BytesIO()
    with tarfile.open(fileobj=b, mode=mode, format=tarfile.PAX_FORMAT) as t:
        for name, kind, value in entries:
            i = tarfile.TarInfo("x")
            i.name, i.mtime, i.mode = name, 1700000000, 0o755 if kind == "dir" else 0o644
            i.type = {"file": tarfile.REGTYPE, "dir": tarfile.DIRTYPE, "link": tarfile.SYMTYPE, "hard": tarfile.LNKTYPE, "pipe": tarfile.FIFOTYPE}[kind]
            if kind == "file":
                i.size = len(value)
            else:
                i.linkname = value
            t.addfile(i, io.BytesIO(value) if kind == "file" else None)
    return b.getvalue()


def zip_of(*entries):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for name, mode, value in entries:
            i = zipfile.ZipInfo(name)
            i.create_system, i.external_attr, i.compress_type = 3, mode << 16, zipfile.ZIP_DEFLATED if len(value) > 20 else zipfile.ZIP_STORED
            z.writestr(i, value)
    return b.getvalue()


def evil(data, name="e.tar.gz", before=lambda out: None, **more):
    def work(do, folder):
        side = beside(folder)
        shutil.rmtree(side)
        side.mkdir()
        (side / name).write_bytes(data)
        before(side / "out")
        return [unpack(do, side / name, side / "out", **more), tree(side)]
    return work


def there(out):
    out.mkdir()
    (out / "a").write_text("mine")
    os.symlink("/tmp", out / "away")


long = "l/" * 60 + "n" * 90
ALL = {
    **{f"whole: {k}": whole(n) for k, n in KINDS.items()},
    **{f"crossed: {k}": crossed(n) for k, n in KINDS.items()},
    "some of it": lambda do, d: [pack(do, d, beside(d) / "t.tar", include=["*.rs"], exclude=["target"]), members(do, beside(d) / "t.tar")],
    "not some": lambda do, d: [pack(do, d, beside(d) / "t.zip", exclude=["*.log", "sub/deep", ".*"]), members(do, beside(d) / "t.zip")],
    "named format": lambda do, d: [pack(do, d, beside(d) / "t.x", format="tar_gz"), len(members(do, beside(d) / "t.x")), len(members(do, beside(d) / "t.x", format="tar_gz"))],
    "no format": lambda do, d: [pack(do, d, beside(d) / "t.x"), members(do, d / "one.txt"), members(do, d / "no")],
    "is there": lambda do, d: [pack(do, d / "sub", beside(d) / "t.tar"), pack(do, d / "sub", beside(d) / "t.tar"), pack(do, d / "sub", beside(d) / "t.tar", overwrite=True)],
    "in itself": lambda do, d: [pack(do, d, d / "t.tar"), pack(do, d, d / "t.tar", exclude=["t.tar"])],
    "not a folder": lambda do, d: [pack(do, d / "one.txt", beside(d) / "t.tar"), pack(do, d / "no", beside(d) / "t.tar")],
    "refused": lambda do, d: [pack(do, "/etc/ssh", beside(d) / "t.tar"), pack(do, d, "/etc/t.tar"), unpack(do, d / "one.txt", "/etc")],
    "damaged": lambda do, d: [(beside(d) / "t.tar.gz").write_bytes(b"\x1f\x8b\x08\0no"), unpack(do, beside(d) / "t.tar.gz", beside(d) / "out")[0]],
    "strip": evil(tar_of(("top", "dir", ""), ("top/a", "file", b"1"), ("top/s/b", "file", b"2"), ("other", "file", b"3")), strip_components=1),
    "strip zip": evil(zip_of(("top/a", 0o100600, b"1"), ("top/s/b", 0o100755, b"2" * 90)), "e.zip", strip_components=1),
    "exists": evil(tar_of(("a", "file", b"new")), before=there),
    "over": evil(tar_of(("a", "file", b"new")), before=there, overwrite=True),
    "over a folder": evil(tar_of(("a", "file", b"new")), before=lambda o: (o / "a").mkdir(parents=True), overwrite=True),
    "up": evil(tar_of(("../a", "file", b"x"))),
    "up zip": evil(zip_of(("../a", 0o100600, b"x")), "e.zip"),
    "absolute": evil(tar_of(("/a", "file", b"x"))),
    "link out": evil(tar_of(("l", "link", "../x"))),
    "link out zip": evil(zip_of(("l", 0o120777, "/etc/passwd")), "e.zip"),
    "link in": evil(tar_of(("d/f", "file", b"x"), ("d/l", "link", "f"), ("l", "link", "d/../d/f"))),
    "through a link": evil(tar_of(("l", "link", "d"), ("l/f", "file", b"x"))),
    "links together": evil(tar_of(("d", "dir", ""), ("d/up", "link", ".."), ("x", "link", "d/up/.."))),
    "through one that is there": evil(tar_of(("away/f", "file", b"x")), before=there, overwrite=True),
    "hard link": evil(tar_of(("f", "file", b"x"), ("d/h", "hard", "f"))),
    "hard link to nothing": evil(tar_of(("h", "hard", "no"))),
    "hard link out": evil(tar_of(("h", "hard", "../../one.txt"))),
    "pipe": evil(tar_of(("p", "pipe", ""), ("f", "file", b"x"))),
    "devices, listed": lambda do, d: [(beside(d) / "p.tar").write_bytes(tar_of(("p", "pipe", ""), (long, "file", b"x" * 600), ("q", "pipe", ""), ("f", "file", b"y"), mode="w")), members(do, beside(d) / "p.tar")],
    "long name": evil(tar_of((long, "file", b"x"))),
}

if __name__ == "__main__":
    place.clean()
    try:
        code = cases({k: (lambda k=k, w=w: place.on_both(k, lambda do, d: [w(do, d)])) for k, w in ALL.items()}, sys.argv[1:], at_once=4)
    finally:
        place.clean()
    sys.exit(code)
