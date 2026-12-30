#!/usr/bin/env python3
"""Every call that the manual and the README show, just as it stands there, in order. A setting that one of them changes is set back by the next."""
import json, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
bad = 0
for page in [ROOT / "README.md", *sorted((ROOT / "docs/blood_system_sal_manual").glob("*.md"))]:
    for line in re.findall(r"^hero_router call .*$", page.read_text(), re.M):
        if '"op_..."' in line:  # An id that the reader fills in.
            continue
        r = subprocess.run(["bash", "-c", line], capture_output=True, text=True, timeout=70)
        said = json.loads(r.stdout) if r.returncode == 0 and r.stdout.strip() else {}
        good = r.returncode == 0 and (not isinstance(said, dict) or said.get("state", "succeeded") == "succeeded" and not isinstance(said.get("error"), str))
        bad += not good
        print("ok     " if good else "WRONG  ", page.name, " ".join(line.split()[3:5]), "" if good else (r.stderr or r.stdout)[:300])
sys.exit(bad > 0)
