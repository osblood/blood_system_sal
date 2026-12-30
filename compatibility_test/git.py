#!/usr/bin/env python3
"""git: the same calls to both, each on its own copy of the same repository, made here in ~/hero/var/test_blood_system_sal_git.
After the calls of a case also the repositories are compared: references, index, files, logs and settings."""
import hashlib, json, os, pathlib, re, shutil, subprocess, sys
import service
from service import RUST, both, call, cases, plain

BASE = pathlib.Path.home() / "hero/var/test_blood_system_sal_git"
NOW = 1767000000
ENV = {**os.environ, "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "Test One", "GIT_AUTHOR_EMAIL": "one@test.invalid", "GIT_COMMITTER_NAME": "Test Two",
       "GIT_COMMITTER_EMAIL": "two@test.invalid", "GIT_CONFIG_GLOBAL": "/dev/null", "LC_ALL": "C"}

service.KNOWN.update({
    "grep: pattern=(": "the words of another regex library; the code is the same",
    "branch_rename main": "the words of git in the logs; the library of Rust loses the line of HEAD",
    "worktree held": "the same refusal, but Rust has then changed the files and the index already; ours refuses first",
    "push refused by a hook": "the library of Rust runs no hook of a remote on the same machine; git does",
    "op_fetch_result unknown": "Rust cannot read its archive while hero_db does not run, ours has its own",
    "fetch refused by nobody": "the words of another program: git and curl",
})


def git(where, *args, at=None, ok=True, stdin=None):
    env = ENV if at is None else {**ENV, "GIT_AUTHOR_DATE": f"{at} +0100", "GIT_COMMITTER_DATE": f"{at} +0100"}
    r = subprocess.run(["git", "-c", "protocol.file.allow=always", *args], cwd=where, env=env, capture_output=True, input=stdin)
    if ok and r.returncode:
        raise SystemExit(f"git {args}: {r.stderr.decode()}")
    return r.stdout.decode(errors="replace")


def put(where, name, text, mode=0o644):
    p = pathlib.Path(where) / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(text if isinstance(text, bytes) else text.encode())
    p.chmod(mode)


LINES = "".join(f"line {i}\n" for i in range(1, 31))


def template():
    """A repository with branches, a merge, tags, a note, and a remote that is ahead."""
    shutil.rmtree(BASE, ignore_errors=True)
    t = BASE / "template"
    r = t / "repo"
    r.mkdir(parents=True)
    clock = [1700000000]

    def commit(message, where=r):
        clock[0] += 100
        git(where, "add", "-A")
        git(where, "commit", "-q", "--allow-empty", "-m", message, at=clock[0])

    git(r, "init", "-q", "-b", "main")
    for k, v in (("user.name", "Test Repo"), ("user.email", "repo@test.invalid"), ("test.x", "y")):
        git(r, "config", k, v)
    put(r, "a.txt", LINES)
    put(r, "dir/c.txt", "c\n")
    put(r, "dir/deep/d.md", "# d\n\ntext\n")
    put(r, "sp ace.txt", "with a space\n")
    put(r, "é.txt", "accent\n")
    put(r, "run.sh", "#!/bin/sh\necho hi\n", 0o755)
    put(r, "bin.dat", bytes(range(256)))
    put(r, ".gitignore", "*.log\nout/\n")
    os.symlink("a.txt", r / "link")
    commit("first commit\n\nWith a body\nof two lines.\n\nSigned-off-by: Test <t@test.invalid>")
    git(r, "tag", "-a", "v1.0", "-m", "version one\n\nmore", at=clock[0])
    put(r, "b.txt", "b\n")
    commit("add b")
    git(r, "checkout", "-q", "-b", "feature")
    put(r, "a.txt", LINES.replace("line 3\n", "line three\n"))
    commit("feature: change a")
    put(r, "feature.txt", "f\n")
    commit("feature: add a file")
    git(r, "checkout", "-q", "main")
    put(r, "a.txt", LINES.replace("line 28\n", "line twenty-eight\n"))
    commit("main: change a")
    git(r, "checkout", "-q", "-b", "clash", "HEAD~1")
    put(r, "a.txt", LINES.replace("line 28\n", "line 28 is other\n"))
    put(r, "b.txt", "b of clash\n")
    commit("clash: change a and b")
    git(r, "checkout", "-q", "-b", "merged", "main")
    git(r, "merge", "-q", "--no-ff", "-m", "Merge feature", "feature", at=clock[0] + 50)
    git(r, "checkout", "-q", "main")
    git(r, "tag", "v1.10")
    git(r, "tag", "v1.9", "HEAD~1")
    git(r, "notes", "add", "-m", "a note", "HEAD", at=clock[0])
    git(t, "init", "-q", "--bare", "-b", "main", "remote.git")
    git(r, "remote", "add", "origin", "@remote@")
    git(r, "push", "-q", str(t / "remote.git"), "main", "feature", "refs/tags/v1.0")
    git(r, "update-ref", "refs/remotes/origin/main", "main")
    git(r, "update-ref", "refs/remotes/origin/feature", "feature")
    git(r, "config", "branch.main.remote", "origin")
    git(r, "config", "branch.main.merge", "refs/heads/main")
    # What the remote got since.
    git(t, "clone", "-q", "remote.git", "other")
    o = t / "other"
    put(o, "remote.txt", "from the remote\n")
    commit("remote: add a file", o)
    git(o, "tag", "-a", "r1", "-m", "tag at the remote", at=clock[0])
    git(o, "push", "-q", "origin", "main", "r1")
    git(o, "push", "-q", "origin", "main~1:refs/heads/only_there")
    shutil.rmtree(o)
    return set(git(r, "cat-file", "--batch-all-objects", "--batch-check=%(objectname)").split()) | set(git(t / "remote.git", "cat-file", "--batch-all-objects", "--batch-check=%(objectname)").split())


KNOWN_IDS = set()


def copy(name, service_name):
    d = BASE / ("rust" if service_name == RUST else "blood") / (re.sub(r"\W+", "_", name)[:40] + hashlib.sha1(name.encode()).hexdigest()[:6])
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(BASE / "template", d, symlinks=True)
    config = d / "repo/.git/config"
    config.write_text(config.read_text().replace("@remote@", str(d / "remote.git")))
    git(d / "repo", "update-index", "-q", "--refresh", ok=False)
    return d


def timeless(text, d):
    text = text.replace(str(d), "<dir>")
    text = re.sub(r"\b17[6-9]\d{7}\b", lambda m: "7" if int(m[0]) > NOW else m[0], text)
    text = re.sub(r"pack-[0-9a-f]{40}", "pack-<id>", text)  # Each program packs in its own way.
    text = re.sub(r"Checkpoint-Id: \S+", "Checkpoint-Id: <id>", text)
    return re.sub(r"lease-[0-9a-f-]+", "<lease>", re.sub(r"pid \d+", "pid <n>", text))


def names_of_new(d):
    """For each object made in the test a name from what is in it, for with the time also the id differs."""
    names = {}
    for repo in [p for p in (d / "repo", d / "remote.git", d / "clone") if p.exists()]:
        kinds = dict(l.split() for l in git(repo, "cat-file", "--batch-all-objects", "--batch-check=%(objectname) %(objecttype)", ok=False).splitlines())
        new = {i for i, k in kinds.items() if k in ("commit", "tag") and i not in KNOWN_IDS}

        def name(i):
            if i in names or i not in new:
                return names.get(i, i)
            text = git(repo, "cat-file", "-p", i)
            # The commit of a note names the program that made it.
            text = re.sub(r"\n\nNotes (added|removed) by .*\n?$", r"\n\n\1", text) if text.rpartition("\n\n")[2].startswith("Notes ") else text
            head, _, words = text.partition("\n\n")
            head = re.sub(r"[0-9a-f]{40}", lambda m: name(m[0]), head)
            names[i] = "new_" + hashlib.sha1(timeless(head + "\n\n" + words, d).encode()).hexdigest()[:12]
            return names[i]
        for i in new:
            name(i)
    return names


def nameless(x, d, names):
    x = json.loads(json.dumps(x, ensure_ascii=False).replace(str(d), "<dir>"))
    text = json.dumps(plain(x), sort_keys=True, ensure_ascii=False)
    for i, n in names.items():
        text = text.replace(i, n)
    for i, n in names.items():
        text = re.sub(rf"\b{i[:7]}\b", n[:9], text)
    return json.loads(timeless(text, d))


def in_own_way(out):
    """What git writes in another way than the library of the Rust service, in every repository. No method answers with it, except
    reflog, whose words of a fetch, a rename or a clone are then those of git. All else is compared."""
    for name, r in out["after"].items():
        logs = {k: v for k, v in r["logs"].items() if v}  # The library makes an empty log when it only looks for one.
        if name in ("clone", "tree"):  # git names the clone; it logs no branch of the remote, but the HEAD of a new work tree.
            logs = {}
        for k, lines in logs.items():
            for l in lines:
                l[2] = re.sub(r"^(fetch \S+): (fast-forward|storing head|storing tag|forced-update)$", r"\1", l[2])
                l[2] = re.sub(r"^Branch: renamed", "branch: renamed", l[2])
                if k.startswith("logs/refs/notes"):  # The library gives no words.
                    l[2] = ""
        r["logs"] = logs
        r["config"] = [c for c in r["config"] if c != "lfs.repositoryformatversion=0"]  # git-lfs notes its version.
    for a in out["answers"]:  # An operation may have begun already.
        if isinstance(a, dict) and a.get("state") in ("queued", "running"):
            a["state"] = "queued"
    return out


STATE = ["MERGE_HEAD", "MERGE_MSG", "MERGE_MODE", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply", "shallow"]


def look(d):
    """All that a caller can see later of what happened."""
    out = {}
    for repo in [p for p in (d / "repo", d / "clone", d / "remote.git", d / "made", d / "tree") if p.exists()]:
        g = lambda *a: git(repo, *a, ok=False).splitlines()
        dot = pathlib.Path((g("rev-parse", "--absolute-git-dir") or ["/nowhere"])[0])
        logs = {}
        for p in sorted((dot / "logs").rglob("*")) if (dot / "logs").exists() else []:
            if p.is_file():
                logs[str(p.relative_to(dot))] = [l.split(" ", 2)[:2] + [l.partition("\t")[2]] for l in p.read_text(errors="replace").splitlines()]
        files = {}
        if repo.name != "remote.git" and not (repo / "HEAD").exists():
            for p in sorted(repo.rglob("*")):
                rel = str(p.relative_to(repo))
                if rel.split("/")[0] == ".git":
                    continue
                files[rel] = os.readlink(p) if p.is_symlink() else oct(p.stat().st_mode & 0o111) + hashlib.sha1(p.read_bytes()).hexdigest()[:10] if p.is_file() else "folder"
        out[repo.name] = {
            "head": (dot / "HEAD").read_text() if dot.exists() else "", "refs": g("for-each-ref", "--format=%(refname) %(objectname) %(symref)"), "index": g("ls-files", "-s"),
            "status": g("status", "--porcelain=v1", "--untracked-files=all"), "config": sorted(g("config", "--local", "--list")), "logs": logs, "files": files,
            "state": {s: (dot / s).read_text() if (dot / s).is_file() else "folder" for s in STATE if (dot / s).exists()},
        }
    return out


def filled(x, d, had):
    if callable(x):
        return filled(x(had), d, had)
    if isinstance(x, dict):
        return {k: filled(v, d, had) for k, v in x.items()}
    if isinstance(x, list):
        return [filled(v, d, had) for v in x]
    return x.replace("{D}", str(d)) if isinstance(x, str) else x


def case(name, prep, *steps):
    def work(service_name):
        d = copy(name, service_name)
        if prep:
            prep(d / "repo")
        had = []
        for method, given in steps:
            if method == "do":
                given(d / "repo")
                continue
            given = filled(given, d, had)
            if method.endswith("_result") or method == "lock_release":
                params = given
            elif method in ("repo_init", "repo_discover", "repo_clone", "op_repo_clone", "ls_remote"):
                params = {"input": given}
            elif method in PLAIN:
                params = {"input": {"path": str(d / "repo"), **given}}
            else:
                params = {"input": {"at": {"path": str(d / "repo")}, **given}}
            had.append(call(service_name, "git", method, params))
        names = names_of_new(d)
        out = nameless({"answers": had, "after": look(d)}, d, names)
        return in_own_way(out)
    ALL[name] = lambda: both(work)


PLAIN = ("repo_probe", "status_fingerprint", "tag_list", "stash_list", "worktree_list", "remote_list", "lfs_verify", "submodule_list")
ALL = {}


def reads(prefix, method, *inputs, prep=None):
    for i, given in enumerate(inputs):
        label = ", ".join(f"{k}={v}" for k, v in given.items() if k != "at")[:90] or "plain"
        case(f"{prefix}: {label}" if label not in ("",) else prefix, prep, (method, given))


def id_of(rev):
    return lambda had: git(BASE / "template/repo", "rev-parse", rev).strip()


def dirty(r):
    """Every kind of open change."""
    put(r, "a.txt", LINES.replace("line 5\n", "line five\nand more\n"))
    put(r, "new.txt", "new\n")
    put(r, "newdir/x.txt", "x\n")
    put(r, "skip.log", "log\n")
    put(r, "staged.txt", "staged\n")
    put(r, "dir/c.txt", "c changed\n")
    git(r, "add", "staged.txt", "dir/c.txt")
    put(r, "dir/c.txt", "c changed again\n")
    (r / "b.txt").unlink()
    git(r, "mv", "sp ace.txt", "moved.txt")


def unborn(r):
    shutil.rmtree(r)
    r.mkdir()
    git(r, "init", "-q", "-b", "main")
    git(r, "config", "user.name", "Test Repo")
    git(r, "config", "user.email", "repo@test.invalid")
    put(r, "x.txt", "x\n")


def clashing(r):
    git(r, "merge", "-q", "clash", ok=False)


def detached(r):
    git(r, "checkout", "-q", "--detach", "HEAD~1")


ONE = {"name": "Given", "email": "given@test.invalid", "time": 1700005000, "offset": 60}
at = lambda path: {"at": {"path": path}}

# Reads.
for how, prep in (("", None), (" dirty", dirty), (" unborn", unborn), (" clashing", clashing), (" detached", detached)):
    reads(f"repo_probe{how}", "repo_probe", {}, prep=prep)
    reads(f"status{how}", "status", {}, {"untracked": "all", "ignored": "all"}, {"untracked": "no", "renames": False}, {"line_counts": True}, {"paths": ["dir"]}, {"limit": 1}, {"fingerprint": True}, {"scope": {"exclude": ["*.txt"]}}, prep=prep)
    reads(f"status_fingerprint{how}", "status_fingerprint", {}, prep=prep)
    reads(f"index_list{how}", "index_list", {}, {"paths": ["dir"]}, prep=prep)
    reads(f"diff{how}", "diff", {}, {"to": {"kind": "index"}}, {"from": {"kind": "rev", "rev": "HEAD"}, "include_untracked": True}, {"format": "numstat"}, {"format": "shortstat"}, {"format": "name_status", "renames": True, "from": {"kind": "rev", "rev": "HEAD"}, "to": {"kind": "index"}}, prep=prep)
    reads(f"diff_files{how}", "diff_files", {}, {"from": {"kind": "rev", "rev": "HEAD"}, "line_counts": True, "renames": True, "include_untracked": True}, prep=prep)
    reads(f"branch_list{how}", "branch_list", {}, prep=prep)
    reads(f"rev_parse{how}", "rev_parse", {"rev": "HEAD"}, prep=prep)
    reads(f"log{how}", "log", {}, prep=prep)
    reads(f"reflog{how}", "reflog", {}, prep=prep)
    reads(f"tree_from_worktree{how}", "tree_from_worktree", {}, {"scope": {"below": "dir"}}, {"base": "HEAD"}, prep=prep)
reads("repo_probe", "repo_probe", {"path": "{D}/repo/dir"}, {"path": "{D}/remote.git"}, {"path": "{D}"}, {"path": "relative"}, {"path": "{D}/repo/../repo"}, {"path": "{D}/repo", "git_dir": "{D}/repo/.git"}, {"path": "{D}/repo", "git_dir": "{D}/none"}, {"path": ""})
reads("repo_discover", "repo_discover", {"root": "{D}"}, {"root": "{D}", "pattern": "rem*"}, {"root": "{D}", "max_depth": 1}, {"root": "{D}/none"}, {"root": "x"})
reads("diff", "diff", {"from": {"kind": "rev", "rev": "HEAD~1"}, "to": {"kind": "rev", "rev": "HEAD"}}, {"from": {"kind": "rev", "rev": "HEAD~1"}, "to": {"kind": "rev", "rev": "HEAD"}, "context": 0}, {"from": {"kind": "rev", "rev": "merged~3"}, "to": {"kind": "rev", "rev": "merged"}, "paths": ["a.txt"]},
      {"from": {"kind": "empty"}, "to": {"kind": "rev", "rev": "HEAD"}, "format": "name_only"}, {"from": {"kind": "empty"}, "to": {"kind": "rev", "rev": "v1.0"}}, {"from": {"kind": "rev"}}, {"from": {"kind": "rev", "rev": "nope"}}, {"from": {"kind": "rev", "rev": "-x"}},
      {"from": {"kind": "file", "file": "{D}/repo/a.txt"}, "to": {"kind": "file", "file": "{D}/repo/b.txt"}}, {"from": {"kind": "file"}}, {"from": {"kind": "rev", "rev": "clash"}, "to": {"kind": "rev", "rev": "main"}, "format": "numstat", "patience": True, "ignore_whitespace": True})
reads("diff dirty", "diff", {"stage": ["new.txt", "a.txt"]}, {"stage": ["new.txt"], "format": "name_status"}, {"scope": {"below": "dir"}}, {"from": {"kind": "rev", "rev": "HEAD"}, "ignore_whitespace": True, "include_untracked": True, "format": "name_only"}, prep=dirty)
reads("log", "log", {"range": "merged"}, {"range": "merged", "graph": True}, {"all": True, "graph": True}, {"range": "main..feature"}, {"range": "main...feature"}, {"range": "merged", "first_parent": True}, {"range": "merged", "no_merges": True}, {"range": "merged", "reverse": True, "limit": 2}, {"limit": 1},
      {"range": "merged", "with_files": True}, {"grep": "ADD"}, {"grep": "add"}, {"paths": ["a.txt"], "range": "merged"}, {"paths": ["dir"]}, {"since": 1700000250}, {"until": 1700000250}, {"range": "nope"}, {"range": "a..nope"}, {"all": True, "exclude": ["feature"]}, {"range": "-x"})
reads("rev_parse", "rev_parse", *({"rev": r} for r in ("main", "v1.0", "v1.0^{}", "HEAD~1", "HEAD:a.txt", "HEAD^{tree}", "nope", "", "-x", "origin/main", "main@{0}", "feature^", "HEAD~99", "a b")))
reads("rev_count", "rev_count", *({"range": r} for r in ("main", "main..feature", "main...feature", "nope", "", "HEAD")))
reads("merge_base", "merge_base", {"a": "main", "b": "feature"}, {"a": "main", "b": "nope"}, {"a": "", "b": "main"}, {"a": "main", "b": "refs/notes/commits"})
reads("is_ancestor", "is_ancestor", {"ancestor": "v1.0", "descendant": "main"}, {"ancestor": "feature", "descendant": "main"}, {"ancestor": "main", "descendant": "main"}, {"ancestor": "nope", "descendant": "main"})
reads("describe", "describe", {}, {"tags": True}, {"rev": "feature"}, {"rev": "feature", "tags": True}, {"always": True, "rev": "feature"}, {"rev": "nope"}, {"rev": "v1.0"})
reads("blame", "blame", {"file": "a.txt"}, {"file": "a.txt", "start": 27, "end": 29}, {"file": "a.txt", "rev": "merged"}, {"file": "none"}, {"file": "a.txt", "start": 40, "end": 50}, {"file": "a.txt", "rev": "nope"})
reads("blame dirty", "blame", {"file": "a.txt"}, {"file": "staged.txt"}, {"file": "new.txt"}, prep=dirty)
reads("cherry", "cherry", {"upstream": "main", "head": "feature"}, {"upstream": "feature"}, {"upstream": "nope"}, {"upstream": "main"}, {"upstream": "main", "upstream_cap": 1})
reads("reflog", "reflog", {"refname": "refs/heads/main"}, {"refname": "main"}, {"refname": "nope"})
reads("branch_list", "branch_list", {"kind": "remote"}, {"kind": "all"}, {"contains": "feature"}, {"kind": "all", "exclude": ["feat*"]}, {"contains": "nope"}, {"exclude": ["clash", "origin"], "kind": "all"})
reads("ref_list", "ref_list", {}, {"prefix": "refs/tags/"}, {"prefix": "refs/heads/m"}, {"prefix": "nope"}, {"prefix": "refs/remotes"})
reads("symbolic_ref", "symbolic_ref", {"name": "HEAD"}, {"name": "refs/heads/main"}, {"name": "nope"}, {"name": ""})
reads("tag_list", "tag_list", {})
reads("remote_list", "remote_list", {})
reads("stash_list", "stash_list", {})
reads("worktree_list", "worktree_list", {}, {"path": "{D}/remote.git"})
reads("submodule_list", "submodule_list", {})
reads("submodule_status", "submodule_status", {}, {"paths": ["none"]})
reads("commit_get", "commit_get", *({"rev": r} for r in ("HEAD", "v1.0", "merged", "nope", "HEAD:a.txt", "refs/notes/commits", "")))
reads("blob_get", "blob_get", *({"rev": "HEAD", "path": p} for p in ("a.txt", "bin.dat", "none", "dir", "link", "/a.txt", "dir/deep/d.md", "é.txt", "")), {"rev": "nope", "path": "a.txt"}, {"rev": "HEAD:dir", "path": "c.txt"})
reads("tree_list", "tree_list", {"rev": "HEAD"}, {"rev": "HEAD", "recursive": True}, {"rev": "HEAD", "path": "dir"}, {"rev": "HEAD", "path": "dir/"}, {"rev": "HEAD", "path": "a.txt"}, {"rev": "HEAD", "path": "none"}, {"rev": "nope"})
reads("tree_of", "tree_of", {"rev": "HEAD"}, {"rev": "HEAD", "path": "dir/deep"}, {"rev": "HEAD", "path": "a.txt"}, {"rev": "HEAD", "path": "none"}, {"rev": "nope"})
reads("tree_from_worktree", "tree_from_worktree", {"base": "nope"}, {"scope": {"exclude": ["["]}}, {"scope": {"below": "../x"}})
reads("object_hash", "object_hash", {"path": "a.txt"}, {"path": "{D}/repo/link"}, {"path": "none"}, {"path": "dir"})
reads("object_read", "object_read", *({"spec": s} for s in ("HEAD", "HEAD:a.txt", "HEAD:bin.dat", "HEAD^{tree}", "v1.0", "nope", "")))
reads("signature_get", "signature_get", {"rev": "HEAD"}, {"rev": "nope"}, {"rev": "v1.0"})
reads("config_get", "config_get", {"key": "user.name"}, {"key": "user.name", "scope": "local"}, {"key": "remote.origin.url"}, {"key": "core.bare"}, {"key": "user"}, {"key": "remote.origin.proxy"}, {"key": "user.none"}, {"key": "branch.main.merge", "scope": "local"})
reads("note_get", "note_get", {"rev": "HEAD"}, {"rev": "HEAD~1"}, {"rev": "nope"}, {"rev": "HEAD", "notes_ref": "other"})
reads("note_list", "note_list", {}, {"notes_ref": "commits"}, {"notes_ref": "other"})
reads("grep", "grep", {"pattern": "line 2"}, {"pattern": "LINE 1$", "ignore_case": True}, {"pattern": "c", "paths": ["dir"]}, {"pattern": "line", "max_matches": 2}, {"pattern": "("}, {"pattern": "", "max_matches": 1}, {"pattern": "text", "rev": "v1.0"})
reads("ls_remote", "ls_remote", {"url": "{D}/remote.git"}, {"url": "{D}/remote.git", "patterns": ["main"]}, {"url": "file://{D}/remote.git", "patterns": ["refs/heads/only_there"]}, {"url": "{D}/none"}, {"url": ""}, {"url": "-x"}, {"url": "ext::sh"})
reads("lfs_verify", "lfs_verify", {}, {"path": "{D}/remote.git"})
reads("merge_preview", "merge_preview", {"ours": "main", "theirs": "feature"}, {"ours": "main", "theirs": "clash"}, {"ours": "main", "theirs": "clash", "take": "ours"}, {"ours": "main", "theirs": "clash", "take": "theirs"}, {"ours": "main", "theirs": "clash", "resolutions": [{"path": "a.txt", "content": "mine\n"}]},
      {"ours": "main", "theirs": "feature", "pick": True}, {"ours": "", "theirs": "feature"}, {"ours": "main", "theirs": "nope"})
for m in ("status", "log", "branch_list", "index_list", "diff"):
    reads(f"{m} elsewhere", m, at("{D}"), at("{D}/remote.git"), at("/no/such/path"))


def changes():
    c = case
    # Making and settings.
    for i, given in enumerate(({}, {"bare": True}, {"initial_branch": "x/y"}, {"initial_branch": "a b"}, {"config": [{"key": "user.name", "value": "N"}], "exclude": "*.o\n", "description": "words"}, {"config": [{"key": "core.editor", "value": "x"}]}, {"alternates": "{D}/repo/.git/objects"})):
        c(f"repo_init {i}", None, ("repo_init", {"path": "{D}/made", **given}))
    c("repo_init again", None, ("repo_init", {"path": "{D}/repo", "initial_branch": "other"}))
    c("repo_init git_dir", None, ("repo_init", {"path": "{D}/made", "git_dir": "{D}/apart.git"}))
    for i, given in enumerate(({}, {"dry_run": False}, {"directories": True, "dry_run": False}, {"ignored": True, "directories": True, "dry_run": False}, {"ignored": True})):
        c(f"repo_clean {i}", dirty, ("repo_clean", given))
    c("config_set", None, ("config_set", {"key": "user.name", "value": "Other"}), ("config_set", {"key": "remote.origin.fetch", "value": "+refs/x/*:refs/y/*", "add": True}), ("config_set", {"key": "user.email"}), ("config_set", {"key": "user.none"}), ("config_set", {"key": "core.x", "value": "1"}), ("config_set", {"key": "remote.origin.fetch", "value": "one"}))
    c("remote", None, ("remote_set", {"name": "second", "url": "{D}/remote.git"}), ("remote_set", {"name": "origin", "url": "https://bob:secret@x.invalid/o/r"}), ("remote_list", {}), ("remote_remove", {"name": "second"}), ("remote_remove", {"name": "none"}), ("remote_set", {"name": "a b", "url": "/x"}), ("remote_set", {"name": "x..y", "url": "/x"}))
    c("remote_remove origin", None, ("remote_remove", {"name": "origin"}))
    # Index.
    for i, given in enumerate(({"all": True}, {"update": True}, {"paths": ["new.txt", "b.txt"]}, {"paths": ["newdir"]}, {"paths": ["none"]}, {"paths": ["skip.log"]}, {}, {"all": True, "scope": {"exclude": ["new*"]}}, {"paths": ["{D}/repo/a.txt"]}, {"paths": ["."]}, {"all": True, "paths": ["dir"]})):
        c(f"index_add {i}", dirty, ("index_add", given))
    c("index_add clashing", clashing, ("index_add", {"paths": ["a.txt"]}))
    for i, given in enumerate(({}, {"paths": ["staged.txt"]}, {"paths": ["dir"]}, {"paths": ["none"]})):
        c(f"index_reset {i}", dirty, ("index_reset", given))
    c("index_reset unborn", unborn, ("index_add", {"all": True}), ("index_reset", {}))
    for i, given in enumerate(({"paths": ["a.txt"]}, {"paths": ["b.txt", "dir"]}, {"source": "HEAD", "paths": ["dir/c.txt"]}, {"source": "feature", "paths": ["a.txt", "feature.txt"]}, {"source": "feature", "worktree_only": True}, {"source": "HEAD", "delete_missing": True}, {"paths": ["none"]}, {"source": "nope", "paths": ["a.txt"]}, {})):
        c(f"checkout_paths {i}", dirty, ("checkout_paths", given))
    patch = "diff --git a/b.txt b/b.txt\n--- a/b.txt\n+++ b/b.txt\n@@ -1 +1,2 @@\n b\n+more\ndiff --git a/n.txt b/n.txt\nnew file mode 100644\n--- /dev/null\n+++ b/n.txt\n@@ -0,0 +1 @@\n+n\n"
    for i, given in enumerate(({"patch": patch}, {"patch": patch, "check": True}, {"patch": patch, "target": "index"}, {"patch": patch, "target": "both"}, {"patch": patch, "within": ["dir"]}, {"patch": patch, "within": ["b.txt", "n.txt"]}, {"patch": ""}, {"patch": "words\n"}, {"patch": patch.replace(" b\n", " z\n")},
                               {"patch": "--- a/b.txt\n+++ b/b.txt\n@@ -1,7 +1,9 @@\n b\n+more\n", "recount": True}, {"patch": "--- a/b.txt\n+++ b/b.txt\n@@ -1 +1,2 @@\n b\n+more\n"}, {"patch": patch.replace("+1,2", "+1,5")}, {"patch": patch[:-1]}, {"patch": patch.replace("n.txt", "../n.txt")}, {"patch": patch.replace("b.txt", "none.txt")})):
        c(f"patch_apply {i}", None, ("patch_apply", given))
    c("patch_apply reverse", None, ("patch_apply", {"patch": patch, "target": "both"}), ("patch_apply", {"patch": patch, "target": "both", "reverse": True}))
    # Commits.
    for i, given in enumerate(({"message": "m"}, {"message": "m", "stage": "all"}, {"message": "m\n\n\n\nbody  \n", "stage": "tracked"}, {"message": "m", "stage": "only", "paths": ["a.txt"]}, {"message": "m", "stage": "only", "paths": ["b.txt", "new.txt"]}, {"message": "m", "stage": "only", "paths": ["newdir"]}, {"message": ""}, {"message": "m", "amend": True}, {"message": "", "amend": True},
                               {"message": "m", "author": ONE, "committer": ONE}, {"message": "m", "rewrite": [{"path": "a.txt", "base64": "aGkK"}]}, {"message": "m", "rewrite": [{"path": "a.txt", "base64": "?"}]}, {"message": "m", "stage": "all", "scope": {"exclude": ["new*"]}}, {"message": "m", "stage": "only", "paths": ["none"]}, {"message": "m", "stage": "all", "paths": ["dir"]})):
        c(f"commit_create {i}", dirty, ("commit_create", given))
        c(f"commit_build {i}", dirty, ("commit_build", given))
    c("commit_create clean", None, ("commit_create", {"message": "m"}), ("commit_create", {"message": "m", "allow_empty": True}))
    c("commit_create unborn", unborn, ("commit_create", {"message": "first", "stage": "all"}))
    c("commit_create nobody", lambda r: [git(r, "config", "--unset", k) for k in ("user.name", "user.email")] and None, ("commit_create", {"message": "m", "allow_empty": True, "fallback": ONE}))
    c("commit_create clashing", clashing, ("commit_create", {"message": "m"}))
    c("commit_create detached", detached, ("commit_create", {"message": "m", "allow_empty": True}))
    c("commit_write", dirty, ("commit_build", {"message": "m", "author": ONE, "committer": ONE}), ("commit_write", {"draft": lambda h: h[0].get("draft"), "signature": "-----BEGIN SSH SIGNATURE-----\nabc\n-----END SSH SIGNATURE-----\n", "reflog": "words"}), ("signature_get", {"rev": "HEAD"}), ("commit_write", {"draft": lambda h: h[0].get("draft")}))
    c("commit_write header", dirty, ("commit_build", {"message": "m"}), ("commit_write", {"draft": lambda h: h[0].get("draft"), "signature": "x", "header": "a b"}))
    c("commit_tree", None, ("commit_tree", {"tree": id_of("HEAD^{tree}"), "parents": [id_of("HEAD")], "message": "m", "author": ONE, "committer": ONE}), ("commit_tree", {"tree": id_of("HEAD:dir"), "message": "m\n\n", "author": ONE, "committer": ONE}), ("commit_tree", {"tree": "HEAD", "message": "m"}), ("commit_tree", {"tree": id_of("HEAD"), "message": "m"}),
      ("commit_tree", {"tree": id_of("HEAD^{tree}"), "parents": ["nope"], "message": "m"}), ("commit_tree", {"tree": id_of("HEAD^{tree}"), "message": "m"}), ("commit_tree", {"tree": id_of("HEAD^{tree}"), "message": ""}), ("commit_tree", {"tree": "f" * 40, "message": "m"}))
    # Branches, tags and references.
    c("branch_create", None, ("branch_create", {"name": "n1"}), ("branch_create", {"name": "n1"}), ("branch_create", {"name": "n1", "start": "HEAD~1", "force": True}), ("branch_create", {"name": "n2", "start": "origin/main", "upstream": "origin/main"}), ("branch_create", {"name": "a..b"}), ("branch_create", {"name": "n3", "start": "nope"}), ("branch_create", {"name": "main", "force": True}), ("branch_create", {"name": "n4", "upstream": "nope"}), ("branch_create", {"name": ""}))
    c("branch_delete", None, ("branch_delete", {"name": "feature"}), ("branch_delete", {"name": "clash"}), ("branch_delete", {"name": "clash", "force": True}), ("branch_delete", {"name": "main"}), ("branch_delete", {"name": "none"}), ("branch_delete", {"name": "merged", "force": True}))
    c("branch_rename", None, ("branch_rename", {"name": "merged", "new_name": "trunk"}), ("branch_rename", {"name": "feature", "new_name": "clash"}), ("branch_rename", {"name": "none", "new_name": "x"}), ("branch_rename", {"name": "clash", "new_name": "a..b"}))
    c("branch_rename main", None, ("branch_rename", {"name": "main", "new_name": "trunk"}), ("repo_probe", {}))
    c("branch_set_upstream", None, ("branch_set_upstream", {"name": "feature", "upstream": "origin/feature"}), ("branch_set_upstream", {"name": "main"}), ("branch_set_upstream", {"name": "main", "upstream": "origin/none"}), ("branch_set_upstream", {"name": "none", "upstream": "origin/main"}), ("branch_set_upstream", {"name": "clash", "upstream": "main"}))
    for i, given in enumerate(({"target": "feature"}, {"target": "HEAD~1"}, {"target": "v1.0"}, {"target": "n", "create": True}, {"target": "n", "create": True, "start": "feature"}, {"target": "main", "create": True}, {"target": "nope"}, {"target": "feature", "detach": True}, {"target": "feature", "force": True}, {"target": "origin/feature"}, {"target": "a.txt"}, {"target": "clash", "create": True, "force": True})):
        c(f"checkout {i}", None, ("checkout", given))
        c(f"checkout dirty {i}", dirty, ("checkout", given))
    c("checkout tracking", lambda r: git(r, "branch", "-q", "-D", "feature"), ("checkout", {"target": "feature"}))
    c("ref_set", None, ("ref_set", {"name": "refs/x/a", "target": "HEAD"}), ("ref_set", {"name": "refs/x/a", "target": "HEAD~1", "absent": True}), ("ref_set", {"name": "refs/x/a", "target": "HEAD~1", "old": "f" * 40}), ("ref_set", {"name": "refs/x/a", "target": "HEAD~1", "old": "HEAD"}), ("ref_set", {"name": "refs/heads/main", "target": "HEAD~1", "message": "words"}), ("ref_set", {"name": "bad name", "target": "HEAD"}),
      ("ref_set", {"name": "refs/x/b", "target": "nope"}), ("ref_set", {"name": "x", "target": "HEAD"}), ("ref_set", {"name": "refs/x/b", "target": "HEAD", "old": "a", "absent": True}))
    c("ref_delete", None, ("ref_delete", {"name": "refs/tags/v1.9"}), ("ref_delete", {"name": "refs/tags/v1.9"}), ("ref_delete", {"name": "refs/tags/v1.10", "old": "f" * 40}), ("ref_delete", {"name": "x"}))
    c("symbolic_ref", None, ("symbolic_ref", {"name": "refs/x/head", "target": "refs/heads/main"}), ("symbolic_ref", {"name": "refs/x/head"}), ("symbolic_ref", {"name": "HEAD", "target": "refs/heads/feature"}), ("symbolic_ref", {"name": "refs/x/head", "target": "main"}))
    c("tag", None, ("tag_create", {"name": "t1"}), ("tag_create", {"name": "t2", "message": "words\n\nmore", "target": "feature"}), ("tag_create", {"name": "t1"}), ("tag_create", {"name": "t1", "target": "HEAD~1", "force": True}), ("tag_create", {"name": "a..b"}), ("tag_create", {"name": "t3", "target": "nope"}), ("tag_delete", {"name": "t2"}), ("tag_delete", {"name": "none"}), ("tag_list", {}))
    c("note", None, ("note_set", {"rev": "HEAD~1", "text": "words"}), ("note_set", {"rev": "HEAD", "text": "words"}), ("note_set", {"rev": "HEAD", "text": "words\nmore\n", "force": True}), ("note_get", {"rev": "HEAD"}), ("note_set", {"rev": "HEAD", "text": "x", "notes_ref": "other", "author": ONE}), ("note_remove", {"rev": "HEAD"}), ("note_remove", {"rev": "feature"}), ("note_list", {}), ("note_set", {"rev": "nope", "text": "x"}))
    # Merges.
    for i, given in enumerate(({"rev": "feature"}, {"rev": "feature", "ff": "only"}, {"rev": "feature", "ff": "never", "message": "words"}, {"rev": "clash"}, {"rev": "clash", "take": "ours"}, {"rev": "clash", "take": "theirs"}, {"rev": "clash", "keep_ours": True}, {"rev": "feature", "no_commit": True}, {"rev": "feature", "draft": True}, {"rev": "v1.0"}, {"rev": "merged"}, {"rev": "merged", "ff": "never"}, {"rev": "nope"},
                               {"rev": "clash", "resolutions": [{"path": "a.txt", "content": "mine\n"}]}, {"rev": "clash", "draft": True}, {"rev": "feature", "author": ONE}, {"rev": "merged", "no_commit": True}, {"rev": "merged", "draft": True}, {"rev": "refs/notes/commits"})):
        c(f"merge {i}", None, ("merge", given))
        c(f"merge dirty {i}", dirty, ("merge", given))
    mend = lambda r: put(r, "a.txt", "mended\n")
    c("merge_control continue", clashing, ("merge_control", {"action": "continue"}), ("do", mend), ("merge_control", {"action": "continue"}), ("merge_control", {"action": "continue", "stage_all": True}), ("merge_control", {"action": "continue"}))
    c("merge_control message", clashing, ("do", mend), ("merge_control", {"action": "continue", "stage_all": True, "message": "words", "author": ONE}))
    c("merge_control abort", clashing, ("merge_control", {"action": "abort"}), ("merge_control", {"action": "abort"}))
    c("merge_control resolve", clashing, ("merge_control", {"action": "resolve"}), ("merge_control", {"action": "resolve", "paths": ["a.txt"], "side": "theirs"}), ("merge_control", {"action": "resolve", "paths": ["b.txt"], "side": "ours"}), ("merge_control", {"action": "continue"}))
    c("merge then continue", None, ("merge", {"rev": "clash", "keep_ours": True}), ("merge", {"rev": "feature"}), ("merge", {"rev": "clash"}), ("commit_create", {"message": "x", "stage": "all"}))
    for i, given in enumerate(({"rev": "feature"}, {"rev": "feature~1", "message": "words"}, {"rev": "clash"}, {"rev": "clash", "take": "theirs"}, {"rev": "merged"}, {"rev": "merged", "mainline": 1}, {"rev": "feature", "no_commit": True}, {"rev": "feature", "draft": True}, {"rev": "HEAD"}, {"rev": "nope"}, {"rev": "feature", "committer": ONE}, {"rev": "v1.0"}, {"rev": "HEAD~1"})):
        c(f"cherry_pick {i}", None, ("cherry_pick", given))
        c(f"revert {i}", None, ("revert", given))
    c("cherry_pick dirty", dirty, ("cherry_pick", {"rev": "feature"}), ("cherry_pick", {"rev": "feature~1"}))
    c("cherry_pick continue", None, ("cherry_pick", {"rev": "clash"}), ("status", {}), ("do", mend), ("merge_control", {"action": "continue", "stage_all": True}))
    c("cherry_pick abort", None, ("cherry_pick", {"rev": "clash"}), ("merge_control", {"action": "abort"}))
    on = lambda b: lambda r: git(r, "checkout", "-q", b)
    # The second one makes the same commits with a new time. Within one second that would be the same id, and no line in the log.
    c("rebase", on("feature"), ("rebase", {"onto": "main"}), ("do", lambda r: __import__("time").sleep(1.1)), ("rebase", {"onto": "main"}))
    c("rebase clash", on("clash"), ("rebase", {"onto": "main"}), ("merge_control", {"action": "abort"}))
    c("rebase clash continue", on("clash"), ("rebase", {"onto": "main"}), ("do", mend), ("merge_control", {"action": "continue", "stage_all": True}))
    c("rebase forward", None, ("rebase", {"onto": "merged"}), ("rebase", {"onto": "nope"}))
    c("rebase dirty", dirty, ("rebase", {"onto": "feature"}))
    c("rebase_replay", on("feature"), ("rebase_replay", {"onto": "main"}), ("rebase_replay", {"onto": "main"}))
    c("rebase_replay clash", on("clash"), ("rebase_replay", {"onto": "main"}), ("rebase_replay", {"onto": "nope"}))
    for i, given in enumerate(({}, {"mode": "soft", "target": "HEAD~1"}, {"mode": "mixed", "target": "HEAD~1"}, {"mode": "hard", "target": "HEAD~1"}, {"mode": "hard"}, {"target": "nope"}, {"target": "v1.0", "mode": "hard"}, {"target": "-x"})):
        c(f"reset {i}", dirty, ("reset", given))
    c("reset clashing", clashing, ("reset", {"mode": "hard"}))
    c("reset clashing soft", clashing, ("reset", {"mode": "soft"}))
    # Put aside.
    for i, given in enumerate(({}, {"message": "words"}, {"untracked": True}, {"keep_index": True}, {"scope": {"below": "dir"}}, {"scope": {"exclude": ["a.txt"]}, "untracked": True, "message": "part"}, {"scope": {"exclude": ["a.txt"]}, "keep_index": True}, {"author": ONE}, {"scope": {"below": "none"}})):
        c(f"stash_push {i}", dirty, ("stash_push", given), ("stash_list", {}))
        c(f"stash_apply {i}", dirty, ("stash_push", given), ("stash_apply", {"pop": True}), ("stash_list", {}))
    c("stash_push clean", None, ("stash_push", {}), ("stash_apply", {}), ("stash_drop", {}), ("stash_drop", {"all": True}))
    c("stash_push unborn", unborn, ("stash_push", {}))
    c("stash_apply over", dirty, ("stash_push", {}), ("do", lambda r: put(r, "a.txt", "other\n")), ("stash_apply", {}), ("stash_drop", {"index": 3}), ("stash_drop", {}))
    c("stash_apply clash", dirty, ("stash_push", {}), ("checkout", {"target": "HEAD~1"}), ("do", lambda r: (put(r, "a.txt", LINES.replace("line 5\n", "line 5 here\n")), git(r, "commit", "-qam", "x", at=1700009000))), ("stash_apply", {"pop": True}), ("stash_list", {}))
    c("stash_apply untracked there", dirty, ("stash_push", {"untracked": True}), ("do", lambda r: put(r, "new.txt", "there\n")), ("stash_apply", {}))
    # Work trees.
    c("worktree", None, ("worktree_add", {"path": "{D}/tree", "branch": "feature"}), ("worktree_list", {}), ("branch_delete", {"name": "feature", "force": True}), ("worktree_add", {"path": "{D}/t2", "branch": "feature"}), ("worktree_add", {"path": "{D}/tree", "branch": "clash"}), ("worktree_add", {"path": "{D}/tree"}), ("repo_probe", {"path": "{D}/tree"}), ("fetch", {"refspecs": ["+refs/heads/*:refs/heads/*"]}))
    c("worktree held", None, ("worktree_add", {"path": "{D}/tree", "branch": "feature"}), ("checkout", {"target": "feature"}))
    c("worktree new", None, ("worktree_add", {"path": "{D}/tree", "branch": "n", "create": True, "start": "HEAD~1"}), ("worktree_add", {"path": "{D}/t2", "branch": "n", "create": True}), ("worktree_add", {"path": "{D}/t2", "branch": "nope"}), ("worktree_add", {"path": "{D}/t2", "start": "nope"}), ("worktree_add", {"path": "x"}), ("worktree_add", {"path": "{D}/t2", "branch": "main"}))
    c("worktree detached", None, ("worktree_add", {"path": "{D}/tree", "start": "feature"}), ("worktree_list", {}), ("worktree_remove", {"path": "{D}/tree"}), ("worktree_list", {}), ("worktree_remove", {"path": "{D}/tree"}))
    c("worktree remove", None, ("worktree_add", {"path": "{D}/tree", "branch": "feature"}), ("do", lambda r: put(r.parent / "tree", "new.txt", "x")), ("worktree_remove", {"path": "{D}/tree"}), ("worktree_remove", {"path": "{D}/tree", "force": True}), ("worktree_prune", {}))
    c("worktree prune", None, ("worktree_add", {"path": "{D}/tree", "branch": "feature"}), ("do", lambda r: shutil.rmtree(r.parent / "tree")), ("worktree_list", {}), ("worktree_prune", {}), ("worktree_list", {}))
    # Copies and archives.
    for i, given in enumerate(({}, {"message": "words\n\n", "anchor": "refs/checkpoints/test"}, {"scope": {"below": "dir"}}, {"anchor": "refs/heads/x"}, {"scope": {"exclude": ["new*", "*.txt"]}})):
        c(f"snapshot_capture {i}", dirty, ("snapshot_capture", given))
    c("snapshot_restore", None, ("do", lambda r: (put(r, "a.txt", "changed\n"), (r / "link").unlink(), (r / "run.sh").chmod(0o644), shutil.rmtree(r / "dir"))), ("snapshot_restore", {"rev": "HEAD"}), ("snapshot_restore", {"rev": "HEAD"}), ("snapshot_restore", {"rev": "nope"}))
    c("snapshot_restore part", dirty, ("snapshot_restore", {"rev": "HEAD", "scope": {"below": "dir"}}))
    c("snapshot_restore folder", None, ("do", lambda r: ((r / "b.txt").unlink(), (r / "b.txt").mkdir(), put(r, "a.txt", "x"))), ("snapshot_restore", {"rev": "HEAD"}))
    c("snapshot_restore file", None, ("do", lambda r: (shutil.rmtree(r / "dir"), put(r, "dir", "x"))), ("snapshot_restore", {"rev": "HEAD"}))
    sums = lambda r: put(r.parent, "made/sums", "\n".join(f"{p.name} {hashlib.sha1(p.read_bytes()).hexdigest()}" for p in sorted(r.parent.glob("*.tar"))))
    c("archive", None, ("archive", {"rev": "HEAD", "out": "{D}/x.tar"}), ("archive", {"rev": "HEAD", "out": "{D}/y.tar", "subdir": "dir"}), ("archive", {"rev": "HEAD^{tree}", "out": "{D}/z.tar"}), ("archive", {"rev": "HEAD", "out": "{D}/made", "format": "dir"}), ("do", sums), ("archive", {"rev": "nope", "out": "{D}/q.tar"}), ("archive", {"rev": "HEAD", "out": "x"}), ("archive", {"rev": "HEAD", "out": "{D}/none/x.tar"}))
    c("archive subdir", None, ("archive", {"rev": "HEAD", "out": "{D}/made", "format": "dir", "subdir": "dir/deep"}))
    c("gc", None, ("gc", {"dry_run": True}), ("gc", {"dry_run": True, "prune_loose": True}))
    c("gc packed", lambda r: git(r, "gc", "-q"), ("gc", {}))
    # Remotes.
    for i, given in enumerate(({}, {"bare": True}, {"branch": "feature"}, {"branch": "v1.0"}, {"branch": "none"}, {"depth": 1}, {"branch": "a b"})):
        c(f"repo_clone {i}", None, ("repo_clone", {"url": "{D}/remote.git", "path": "{D}/clone", **given}))
    c("repo_clone file", None, ("repo_clone", {"url": "file://{D}/remote.git", "path": "{D}/clone", "depth": 1}))
    c("repo_clone over", None, ("repo_clone", {"url": "{D}/remote.git", "path": "{D}/repo"}), ("repo_clone", {"url": "{D}/none", "path": "{D}/clone"}), ("repo_clone", {"url": "", "path": "{D}/clone"}), ("repo_clone", {"url": "{D}/remote.git", "path": "clone"}))
    c("repo_clone commit", None, ("repo_clone", {"url": "{D}/remote.git", "path": "{D}/clone", "branch": id_of("main~1")}))
    for i, given in enumerate(({}, {"remote": "origin", "prune": True}, {"all": True}, {"remote": "none"}, {"refspecs": ["refs/heads/main"]}, {"refspecs": ["+refs/heads/only_there:refs/x/there"]}, {"refspecs": ["refs/heads/none"]}, {"refspecs": ["refs/heads/main:refs/heads/main"]}, {"remote": "a b"}, {"depth": 1})):
        c(f"fetch {i}", lambda r: git(r, "update-ref", "refs/remotes/origin/gone", "HEAD"), ("fetch", given), ("fetch", given))
    for i, given in enumerate(({}, {"rebase": True}, {"ff": "only"}, {"ff": "never"}, {"branch": "feature"}, {"branch": "none"}, {"remote": "none"}, {"draft": True})):
        c(f"pull {i}", None, ("pull", given), ("pull", given))
        c(f"pull ahead {i}", lambda r: (put(r, "mine.txt", "x\n"), git(r, "add", "-A"), git(r, "commit", "-qm", "mine", at=1700009000)), ("pull", given))
    c("pull detached", detached, ("pull", {}))
    c("pull dirty", lambda r: put(r, "remote.txt", "mine\n"), ("pull", {}))
    c("pull no upstream", on("clash"), ("pull", {}))
    mine = lambda r: (put(r, "mine.txt", "x\n"), git(r, "add", "-A"), git(r, "commit", "-qm", "mine", at=1700009000))
    for i, given in enumerate(({}, {"force": True}, {"branch": "clash"}, {"branch": "clash", "set_upstream": True}, {"branch": "none"}, {"delete": "feature"}, {"delete": "none"}, {"tag": "v1.10"}, {"all_tags": True}, {"tag": "v1.10", "all_tags": True}, {"tag": "none"}, {"refspecs": ["refs/heads/main:refs/heads/copy"]}, {"refspecs": ["HEAD:refs/heads/copy2"]}, {"refspecs": ["nope:refs/heads/x"]},
                               {"source": "HEAD"}, {"source": "HEAD", "branch": "feature"}, {"source": "merged", "branch": "feature"}, {"source": "nope", "branch": "feature"}, {"source": "HEAD", "branch": "none"}, {"force_with_lease": True}, {"remote": "none"}, {"branch": "merged", "follow_tags": True}, {"branch": "main", "force": True, "follow_tags": True}, {"refspecs": ["refs/heads/clash", "refs/heads/main"]})):
        c(f"push {i}", mine, ("push", given))
    c("push detached", detached, ("push", {}))
    c("push again", on("clash"), ("push", {}), ("push", {}))
    c("push lease", mine, ("fetch", {}), ("push", {"force_with_lease": True}), ("push", {"force_with_lease": True}))
    c("push other upstream", on("clash"), ("branch_set_upstream", {"name": "clash", "upstream": "origin/main"}), ("push", {}))
    hook = lambda r: (mine(r), put(r.parent / "remote.git", "hooks/pre-receive", "#!/bin/sh\necho the hook says no\nexit 1\n", 0o755))
    c("push refused by a hook", hook, ("push", {"branch": "clash"}))
    # Operations.
    done = lambda kind, given: ((f"op_{kind}", given), ("do", lambda r: __import__("time").sleep(3)), (f"op_{kind}_result", lambda h: {"op_id": h[0].get("op_id", "")}))
    c("op_repo_clone", None, *done("repo_clone", {"url": "{D}/remote.git", "path": "{D}/clone"}))
    c("op_fetch", None, *done("fetch", {}))
    c("op_pull", None, *done("pull", {}))
    c("op_push", None, *done("push", {"branch": "clash"}))
    c("op_push refused", mine, *done("push", {}))
    c("op refused", None, ("op_repo_clone", {"url": "", "path": "{D}/x"}), ("op_repo_clone", {"url": "/x", "path": "x"}), ("op_fetch", {"at": {"path": "{D}"}}))
    c("op_fetch_result unknown", None, ("op_fetch_result", {"op_id": "op_nope"}))
    # The lock.
    c("lock", None, ("lock_acquire", {"ttl_ms": 20000}), ("lock_acquire", {"wait_ms": 100}), ("tag_create", {"name": "t", "lease": lambda h: h[0].get("lease", "")}), ("tag_create", {"name": "t", "lease": "lease-x"}), ("lock_release", lambda h: {"lease": h[0].get("lease", "")}), ("lock_release", lambda h: {"lease": h[0].get("lease", "")}), ("tag_create", {"name": "t2"}))
    # Submodules and large files.
    def with_module(r):
        git(r, "submodule", "add", "-q", "../remote.git", "mod")  # relative, for both copies must be the same
        git(r, "commit", "-qm", "module", at=1700009000)
    c("submodule", with_module, ("submodule_list", {}), ("submodule_status", {}), ("status", {}), ("do", lambda r: put(r / "mod", "b.txt", "changed\n")), ("submodule_status", {}), ("submodule_status", {"paths": ["none"]}), ("submodule_sync", {}), ("submodule_update", {}))
    c("submodule fresh", with_module, ("do", lambda r: git(r, "submodule", "deinit", "-f", "mod")), ("submodule_status", {}), ("submodule_update", {}), ("submodule_status", {}))
    c("lfs none", None, ("lfs_pull", {}), ("lfs_verify", {}))
    pointer = "version https://git-lfs.github.com/spec/v1\noid sha256:4d7a214614ab2935c943f9e0ff69d22eadbb8f32b1258daaa5e2ca24d17e2393\nsize 12\n"
    def with_pointer(r):
        put(r, ".gitattributes", "*.big filter=lfs diff=lfs merge=lfs -text\n")
        put(r, "x.big", pointer)
        git(r, "-c", "filter.lfs.clean=cat", "-c", "filter.lfs.process=", "add", ".gitattributes", "x.big")
        git(r, "-c", "filter.lfs.clean=cat", "-c", "filter.lfs.process=", "commit", "-qm", "large", at=1700009000)
    c("lfs pointer", with_pointer, ("lfs_verify", {}), ("status", {}))
    def with_raw(r):
        put(r, ".gitattributes", "*.big filter=lfs diff=lfs merge=lfs -text\n")
        put(r, "x.big", "raw content\n")
        git(r, "-c", "filter.lfs.clean=cat", "-c", "filter.lfs.process=", "add", ".gitattributes", "x.big")
        git(r, "-c", "filter.lfs.clean=cat", "-c", "filter.lfs.process=", "commit", "-qm", "large", at=1700009000)
    c("lfs raw", with_raw, ("lfs_verify", {}))
    c("lfs add", with_pointer, ("do", lambda r: put(r, "y.big", "hello large\n")), ("commit_create", {"message": "m", "stage": "all"}), ("do", lambda r: put(r, "y.big", git(r, "cat-file", "-p", "HEAD:y.big"))), ("lfs_pull", {"paths": ["y.big"]}), ("blob_get", {"rev": "HEAD", "path": "y.big"}))

    c("lfs from the remote", with_pointer, ("do", lambda r: put(r, "y.big", "hello large\n")), ("commit_create", {"message": "m", "stage": "all"}), ("do", lambda r: shutil.copytree(r / ".git/lfs/objects", r.parent / "remote.git/lfs/objects")),
      ("do", lambda r: (shutil.rmtree(r / ".git/lfs"), put(r, "y.big", git(r, "cat-file", "-p", "HEAD:y.big")))), ("lfs_pull", {"fetch_only": True}), ("lfs_pull", {"paths": ["y.big"]}), ("status", {}), ("lfs_verify", {}))
    # More where HEAD is on no branch.
    for i, step in enumerate((("merge", {"rev": "main"}), ("merge", {"rev": "feature", "ff": "never"}), ("merge", {"rev": "clash"}), ("cherry_pick", {"rev": "feature"}), ("revert", {"rev": "HEAD"}), ("rebase", {"onto": "feature"}), ("reset", {"target": "v1.0", "mode": "hard"}), ("commit_create", {"message": "m", "amend": True}), ("branch_create", {"name": "here"}), ("stash_push", {}), ("push", {"source": "HEAD", "branch": "feature"}))):
        c(f"detached {i}", detached, step)
        c(f"detached dirty {i}", lambda r: (detached(r), put(r, "a.txt", "changed\n")), step)
    # A file in conflict between others, with a name that git would quote.
    def torn(r):
        git(r, "checkout", "-q", "-b", "left")
        for n in ("c d.txt", "é.txt", "zz.txt"):
            put(r, n, "left\n")
        git(r, "add", "-A"), git(r, "commit", "-qm", "left", at=1700009000), git(r, "checkout", "-q", "main")
        for n in ("c d.txt", "é.txt", "zz.txt", "bb.txt"):
            put(r, n, "right\n")
        git(r, "add", "-A"), git(r, "commit", "-qm", "right", at=1700009000), git(r, "merge", "-q", "left", ok=False)
        put(r, "aa.txt", "new\n"), put(r, "b.txt", "changed\n")
    c("torn", torn, ("status", {"line_counts": True}), ("diff", {}), ("diff", {"include_untracked": True}), ("diff", {"to": {"kind": "index"}}), ("diff", {"from": {"kind": "index"}}), ("diff", {"paths": ["zz.txt"]}), ("diff_files", {"line_counts": True}), ("diff", {"format": "numstat", "scope": {"exclude": ["zz*"]}}), ("status_fingerprint", {}))
    # The store made smaller. How many bytes a pack has is up to the program.
    c("gc for real", lambda r: put(r, ".git/x", git(r, "hash-object", "-w", "--stdin", stdin=b"nobody knows me\n")), ("gc", {}), ("gc", {"prune_loose": True}), ("gc", {"prune_loose": True}))
    # A password in an address is in no answer. Nobody listens at this port.
    c("fetch refused by nobody", None, ("remote_set", {"name": "far", "url": "http://bob:test_secret@127.0.0.1:1/o/r"}), ("fetch", {"remote": "far"}), ("ls_remote", {"url": "http://bob:test_secret@127.0.0.1:1/o/r"}))


changes()

if __name__ == "__main__":
    KNOWN_IDS = template()
    try:
        code = cases(ALL, sys.argv[1:])
    finally:
        if "KEEP" not in os.environ:
            shutil.rmtree(BASE, ignore_errors=True)
    sys.exit(code)
