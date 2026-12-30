#!/usr/bin/env python3
"""path: the same calls to both, each in a folder of its own, and what is on the disk after that."""
import os, sys
from files import Place, tree
from service import cases

place = Place("path")
NEW = {"accessed", "created", "modified"}


def req(folder, value):
    """`@x` is a path in the folder of the case."""
    if isinstance(value, str):
        return f"{folder}/{value[1:]}" if value.startswith("@") else value
    if isinstance(value, list):
        return [req(folder, v) for v in value]
    return {k: req(folder, v) for k, v in value.items()} if isinstance(value, dict) else value


def no_new_times(x):
    """Who made or read a file a moment ago gets another time each run."""
    if isinstance(x, list):
        return [no_new_times(v) for v in x]
    if isinstance(x, dict):
        return {k: no_new_times(v) for k, v in x.items() if k not in ("accessed", "created") and not (k == "modified" and "20" in str(v) and not str(v).startswith("2023"))}
    return x


def do(*calls, sort="", disk=True):
    """Calls of `path`: (method, req) or (method, name of the parameter, value). An operation is waited for, and its result asked."""
    def work(call, folder):
        out = []
        for method, r in calls:
            r = req(folder, r)
            if method in OPS:
                r = {**r, "op": {"wait_ms": 20000, "title": "test_path"}}
            got = call("path", "path_" + method, r if method == "exists" else {"req": r})
            if method in OPS and "op_id" in got:
                result = call("path", f"path_{method}_result", {"op_id": got["op_id"]})
                call("op", "op_delete", {"op_id": got["op_id"]})
                got = {"state": got["state"], "error": got.get("error"), "result": result}
                for k in ("matches", "entries"):
                    if isinstance(result, dict) and sort and k in result:
                        result[k].sort(key=lambda m: (m["path"], m.get("line_no", 0)))
            out.append(no_new_times(got))
        return [out, tree(folder) if disk else None]
    return work


OPS = {"copy", "move", "remove", "find", "grep", "hash", "du"}
look = lambda **m: do(("find", {"root": "@", **m}), sort="path", disk=False)
grep = lambda **m: do(("grep", {"root": "@", "pattern": "needle", **m}), sort="path", disk=False)

ALL = {
    "exists": do(*[("exists", {"path": p}) for p in ("@one.txt", "@no", "@lost", "@sub", "/etc/passwd", "", "$NOPE/x", "~/.ssh/config")], disk=False),
    "stat": do(*[("stat", {"path": "@" + p}) for p in ("one.txt", "two.rs", "link", "sub", "lost", "folder_link", "no", ".hidden", "")], disk=False),
    "stat: follow": do(*[("stat", {"path": "@" + p, "follow_symlinks": True}) for p in ("link", "folder_link", "lost", "folder_link/deep")], disk=False),
    "stat: outside": do(("stat", {"path": "/etc/passwd"}), ("stat", {"path": "/etc/shadow", "follow_symlinks": True}), disk=False),
    "list": do(("list", {"path": "@"}), ("list", {"path": "@", "include_hidden": True}), ("list", {"path": "@folder_link"}), disk=False),
    "list: order": do(*[("list", {"path": "@", "sort": s, "descending": d, "include_hidden": True}) for s in ("name", "size", "modified", "kind") for d in (False, True)], disk=False),
    "list: pages": do(*[("list", {"path": "@", "offset": o, "limit": l}) for o, l in ((0, 2), (2, 3), (100, 5), (0, 0))], disk=False),
    "list: not a folder": do(("list", {"path": "@one.txt"}), ("list", {"path": "@no"}), disk=False),
    "resolve": do(*[("resolve", {"path": p}) for p in ("@link", "@folder_link/deep/../x", "@./sub/..", "~/hero", "$PATH_VAR", "$$", "hero")], disk=False),
    "resolve: must exist": do(("resolve", {"path": "@no", "must_exist": True}), ("resolve", {"path": "@link", "must_exist": True}), ("resolve", {"path": "/etc/passwd", "must_exist": True}), disk=False),
    "read": do(("read", {"path": "@one.txt"}), ("read", {"path": "@one.txt", "offset": 4, "length": 3}), ("read", {"path": "@one.txt", "offset": 999}), ("read", {"path": "@empty"}), ("read", {"path": "@link"}), disk=False),
    "read: binary": do(("read", {"path": "@bin"}), ("read", {"path": "@bin", "encoding": "base64"}), ("read", {"path": "@é ü.txt", "offset": 1, "length": 1}), disk=False),
    "read: refused": do(("read", {"path": "@sub"}), ("read", {"path": "@no"}), ("read", {"path": "@one.txt", "length": 10**12}), ("read", {"path": "/etc/passwd"}), ("read", {"path": "~/.ssh/id"}), disk=False),
    "write": do(("write", {"path": "@new", "data": "é", "mode": "create_new"}), ("write", {"path": "@new", "data": "2", "mode": "create_new"}), ("write", {"path": "@new", "data": "+", "mode": "append"}), ("write", {"path": "@two.rs", "data": "x", "mode": "overwrite"})),
    "write: atomic": do(("write", {"path": "@two.rs", "data": "x", "mode": "overwrite", "atomic": True}), ("write", {"path": "@fresh", "data": "x", "mode": "overwrite", "atomic": True})),
    "write: rights and base64": do(("write", {"path": "@w", "data": "AP8=", "encoding": "base64", "mode": "overwrite", "perm": 0o600}), ("write", {"path": "@w", "data": "a", "mode": "append", "perm": 0o644})),
    "write: folders": do(("write", {"path": "@a/b/c", "data": "x", "mode": "overwrite"}), ("write", {"path": "@a/b/c", "data": "x", "mode": "overwrite", "parents": True}), ("write", {"path": "@sub", "data": "x", "mode": "overwrite"})),
    "write: through a link": do(("write", {"path": "@link", "data": "new", "mode": "overwrite"}), ("write", {"path": "@lost", "data": "made", "mode": "overwrite"})),
    "write: outside": do(("write", {"path": "/etc/test_sal", "data": "x", "mode": "overwrite"}), ("write", {"path": "/test_sal", "data": "x", "mode": "overwrite"})),
    "touch": do(("touch", {"path": "@t"}), ("touch", {"path": "@one.txt"}), ("touch", {"path": "@q/w/e"}), ("touch", {"path": "@q/w/e", "parents": True})),
    "mkdir": do(("mkdir", {"path": "@m"}), ("mkdir", {"path": "@m"}), ("mkdir", {"path": "@m", "parents": True}), ("mkdir", {"path": "@x/y"}), ("mkdir", {"path": "@x/y", "parents": True, "perm": 0o700}), ("mkdir", {"path": "@one.txt", "parents": True})),
    "symlink": do(("symlink", {"target": "one.txt", "link": "@l"}), ("symlink", {"target": "two.rs", "link": "@l"}), ("symlink", {"target": "two.rs", "link": "@l", "replace": True}), ("symlink", {"target": "x", "link": "@sub", "replace": True}), ("symlink", {"target": "@sub", "link": "@abs"})),
    "symlink: outside": do(("symlink", {"target": "/etc/passwd", "link": "@l"}), ("symlink", {"target": "../../../../../../../../etc", "link": "@l"})),
    "chmod": do(("chmod", {"path": "@one.txt", "mode": 0o600}), ("chmod", {"path": "@link", "mode": 0o777}), ("chmod", {"path": "@sub", "mode": 0o755, "recursive": True}), ("chmod", {"path": "@no", "mode": 0o755}), ("chmod", {"path": "@one.txt", "mode": 0o170644})),
    "chown": do(("chown", {"path": "@one.txt"}), ("chown", {"path": "@one.txt", "owner": "test_nobody_here"}), ("chown", {"path": "@one.txt", "group": "test_nobody_here"}), ("chown", {"path": "@sub", "owner": str(os.getuid()), "recursive": True}), ("chown", {"path": "@one.txt", "owner": "root"})),
    "copy: file": do(("copy", {"src": "@one.txt", "dest": "@c"}), ("copy", {"src": "@one.txt", "dest": "@c"}), ("copy", {"src": "@two.rs", "dest": "@c", "overwrite": True}), ("copy", {"src": "@one.txt", "dest": "@sub"}), ("copy", {"src": "@no", "dest": "@c"})),
    "copy: tree": do(("copy", {"src": "@", "dest": "@../copied_tree"}), ("copy", {"src": "@sub", "dest": "@s2", "recursive": True, "preserve": True}), ("copy", {"src": "@sub", "dest": "@s2", "recursive": True}), ("copy", {"src": "@sub", "dest": "@s2", "recursive": True, "overwrite": True})),
    "copy: excluded": do(("mkdir", {"path": "@big"}), ("move", {"src": "@target", "dest": "@big/target"}), ("copy", {"src": "@sub", "dest": "@big/sub", "recursive": True}), ("copy", {"src": "@big", "dest": "@out", "recursive": True, "exclude": ["target", "*.rs"]}), ("copy", {"src": "@big", "dest": "@out2", "recursive": True, "exclude": ["[a"]})),
    "copy: into itself": do(("copy", {"src": "@sub", "dest": "@sub/deep/again", "recursive": True})),
    "copy: links": do(("copy", {"src": "@link", "dest": "@l2"}), ("copy", {"src": "@one.txt", "dest": "@link", "overwrite": True})),
    "move": do(("move", {"src": "@one.txt", "dest": "@moved"}), ("move", {"src": "@two.rs", "dest": "@moved"}), ("move", {"src": "@two.rs", "dest": "@moved", "overwrite": True}), ("move", {"src": "@moved", "dest": "@sub"}), ("move", {"src": "@sub", "dest": "@s2"}), ("move", {"src": "@no", "dest": "@s2"})),
    "move: folders": do(("move", {"src": "@sub", "dest": "@target"}), ("move", {"src": "@sub", "dest": "@target", "overwrite": True}), ("move", {"src": "@link", "dest": "@l2"})),
    "remove": do(("remove", {"path": "@one.txt"}), ("remove", {"path": "@one.txt"}), ("remove", {"path": "@one.txt", "missing_ok": True}), ("remove", {"path": "@sub"}), ("remove", {"path": "@sub", "recursive": True}), ("remove", {"path": "@folder_link", "recursive": True})),
    "remove: refused": do(("remove", {"path": "/etc/test_sal", "recursive": True}), ("remove", {"path": "/", "recursive": False}), ("remove", {"path": "~/.ssh/test_sal"})),
    "find": look(),
    "find: hidden": look(include_hidden=True),
    "find: names": look(name_glob=["*.rs", "o*"]),
    "find: name by regex": look(name_regex="^[ot]"),
    "find: path by regex": look(path_regex="deep/"),
    "find: kinds": do(*[("find", {"root": "@", "kind": k}) for k in ("dir", "symlink", "file")], sort="path", disk=False),
    "find: depth": do(("find", {"root": "@", "max_depth": 1}), ("find", {"root": "@", "min_depth": 2}), ("find", {"root": "@", "max_depth": 0}), sort="path", disk=False),
    "find: size": look(min_size=5, max_size=16),
    "find: time": look(modified_after="2023-11-14T22:13:25Z", modified_before="2023-11-14T22:13:30Z"),
    "find: what git ignores": look(respect_gitignore=True),
    "find: excluded": look(exclude=["target", "*.log"]),
    "find: through links": look(follow_symlinks=True),
    "find: to a file": do(("find", {"root": "@", "name_glob": ["one*"], "output_path": "@found"})),
    "find: wrong": do(("find", {"root": "@one.txt"}), ("find", {"root": "@", "name_glob": ["{a"]}), ("find", {"root": "@no"}), disk=False),
    "grep": grep(),
    "grep: hidden and binary": grep(include_hidden=True, binary=True),
    "grep: context": grep(context=1),
    "grep: any case": grep(pattern="NEEDLE", case_insensitive=True),
    "grep: literal": grep(pattern="needle()", fixed_string=True),
    "grep: names": grep(name_glob=["*.txt"]),
    "grep: what git ignores": grep(respect_gitignore=True),
    "grep: one file": do(("grep", {"root": "@one.txt", "pattern": "^t"}), disk=False),
    "grep: regex": grep(pattern=r"\bn\w+e\b.*\("),
    "grep: no such place": do(("grep", {"root": "@no", "pattern": "x"}), disk=False),
    "grep: wrong pattern": grep(pattern="(a"),
    "hash": do(*[("hash", {"path": p, "algo": a}) for a in ("blake3", "sha256", "sha512", "md5") for p in ("@one.txt", "@empty")], disk=False),
    "hash: refused": do(("hash", {"path": "@no", "algo": "md5"}), ("hash", {"path": "@sub", "algo": "md5"}), disk=False),
    "du": do(("du", {"path": "@"}), ("du", {"path": "@", "max_depth": 0}), ("du", {"path": "@", "max_depth": 5}), ("du", {"path": "@one.txt"}), sort="path", disk=False),
}

if __name__ == "__main__":
    place.clean()
    try:
        code = cases({k: (lambda k=k, w=w: place.on_both(k, w)) for k, w in ALL.items()}, sys.argv[1:], at_once=4)
    finally:
        place.clean()
    sys.exit(code)
