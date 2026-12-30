"""Two folders with the same files, one for each service, below ~/hero/var. A case works in a part of its own, so that cases can run side by side."""
import json, os, pathlib, shutil
from service import RUST, both, call, plain

VAR = pathlib.Path(os.environ.get("PATH_VAR", pathlib.Path.home() / "hero/var"))


class Place:
    """`Place("path")` has its files in $PATH_VAR/test_blood_system_sal_path/{rust_,blood}/<case>: names of one length, for the size of a link."""

    def __init__(self, name):
        self.root = VAR / f"test_blood_system_sal_{name}"

    def clean(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def fill(self, folder):
        """The files of a case. Times are fixed: they are compared too."""
        shutil.rmtree(folder, ignore_errors=True)
        texts = {"one.txt": "one\ntwo needle\nthree\nfour\n", "two.rs": "fn needle() {}\r\n", ".hidden": "needle", "sub/deep/x.rs": "a\nb\nneedle needle\n",
                 "target/out.rs": "needle", ".gitignore": "target\n*.log\n!keep.log\n", "a.log": "needle", "keep.log": "needle", "é ü.txt": "ünï\n", "empty": ""}
        for name, text in texts.items():
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
            (folder / name).write_text(text, newline="")
        (folder / "bin").write_bytes(b"a\0needle\xff")
        os.chmod(folder / "two.rs", 0o750)
        os.symlink("one.txt", folder / "link")
        os.symlink("sub", folder / "folder_link")
        os.symlink("nothing", folder / "lost")
        for i, p in enumerate(sorted(folder.rglob("*"))):
            os.utime(p, (1700000000 + i, 1700000000 + i), follow_symlinks=False)

    def on_both(self, case, work):
        """`work(call, folder)` at both; what it gives is compared, without the name of the folder."""
        def run(service):
            folder = self.root / ("rust_" if service == RUST else "blood") / "".join(c if c.isalnum() else "_" for c in case)
            self.fill(folder)
            answer = work(lambda *a: call(service, *a), folder)
            return plain(json.loads(json.dumps(answer, ensure_ascii=False).replace(str(folder), "<dir>")))
        return both(run)


def tree(folder):
    """What is on the disk, seen by neither of the two."""
    out = {}
    for p in sorted(folder.rglob("*")):
        s = p.lstat()
        out[str(p.relative_to(folder))] = [oct(s.st_mode), os.readlink(p) if p.is_symlink() else p.read_bytes().hex()[:80] if p.is_file() else ""]
    return out
