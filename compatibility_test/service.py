"""The two services of a comparison, and calls to them through hero_router. RUST is the hero_system_sal of this Hero, in use by
others: there we only read, run harmless commands, and change what a test made itself, always named `test_...`."""
import json, pathlib, re, subprocess, time
from concurrent.futures import ThreadPoolExecutor

repo = pathlib.Path(__file__).resolve().parent.parent
caller = repo.parent / "blood_router/target/hrouter"
RUST, BLOOD = "hero_system_sal", "blood_system_sal"
# The name that hsal answers to here: after `make take-over` it is that of the Rust one. For tests of hsal alone.
OURS = RUST if (pathlib.Path.home() / "hero/var/blood_system_sal/in_place").exists() else BLOOD
bad = 0

# What we do in another way on purpose. More of each is in the manual, "Blood and Rust".
KNOWN = {
    "engine: deploy to a wrong host": "the hint names the supervisor hproc, as it is called now",
    "run: input": "Rust adds a line end that the program did not write; ours gives the bytes as they came",
    "run: input as base64": "the same line end",
    "run: wrong base64": "ours does not name the place of the wrong character",
    "op: get unknown": "Rust cannot read its archive while hero_db does not run, ours has its own",
    "op: delete unknown": "the same: hero_db",
    "op: archive unknown": "the same: hero_db",
    "get: half": "the words for a download that breaks off",
    "chown": "Rust names the error twice: EPERM and its words",
    "find: through links": "Rust says twice which file it is",
    "grep: no such place": "Rust finds nothing where nothing is; ours says that the place does not exist",
    "grep: wrong pattern": "the words of another regex library; the code is the same",
    "op: logs, wrong pattern": "the words of another regex library; the code is the same",
}


def call(service, domain, method, params, timeout=90):
    """The answer, or {"error": ...}."""
    r = subprocess.run([caller, "call", service, domain, method, json.dumps(params)], capture_output=True, text=True, timeout=timeout)
    return {"error": r.stderr.strip()} if r.returncode else json.loads(r.stdout or "null")


def both(work):
    """The same work at both, at the same time."""
    with ThreadPoolExecutor(2) as pool:
        return list(pool.map(work, [RUST, BLOOD]))


OP = re.compile(r"op_[a-z0-9]{10}")
VARIES = r'"(created_at|started_at|finished_at|expires_at|at|pid|duration_ms|archive_sid|buffer_bytes)": ("[^"]*"|[\d.]+)'


def without_archive(x):
    """Rust writes its archive to hero_db, which need not run here: integration_test looks at ours."""
    if isinstance(x, list):
        return [without_archive(y) for y in x]
    if isinstance(x, dict):
        x = {k: without_archive(v) for k, v in x.items() if k not in ("archived", "archive_sid")}
        if str((x.get("progress") or {}).get("step", "")).startswith("archive pending"):
            del x["progress"]
    return x


def plain(x):
    """Without what differs by nature: ids, times, process numbers and the name of the service."""
    if isinstance(x, dict) and isinstance(x.get("result_json"), str):
        x = {**x, "result_json": json.loads(x["result_json"])}
    text = json.dumps(without_archive(x), sort_keys=True, ensure_ascii=False)
    text = OP.sub("<op>", re.sub(VARIES, r'"\1": "<n>"', text))
    text = re.sub(r"\b\d+ ?ms\b", "<n>ms", re.sub(r"process group \d+", "process group <n>", text))
    # Rust adds the number of the system to its words.
    text = re.sub(r" \(os error \d+\)", "", text)
    return json.loads(text.replace("blood_system_sal", "hero_system_sal"))


def same(what, answers):
    global bad
    rust, blood = answers
    ok = rust == blood
    if not ok and what in KNOWN:
        return print("known  ", f"{what}: {KNOWN[what]}")
    bad += not ok
    print("same   " if ok else "DIFFERS", what)
    if not ok:
        for line in list(differences(rust, blood))[:12]:
            print("    " + line)


def differences(a, b, at=""):
    """Each place where two answers differ."""
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted({*a, *b}):
            yield from differences(a.get(k, "(none)"), b.get(k, "(none)"), f"{at}.{k}")
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            yield from differences(x, y, f"{at}[{i}]")
    elif a != b:
        yield f"{at}\n        rust  {json.dumps(a, ensure_ascii=False)[:400]}\n        blood {json.dumps(b, ensure_ascii=False)[:400]}"


def cases(all_of_them, picked, at_once=6):
    """Runs the cases side by side. A difference counts when it is there three times: on a busy machine one of the two is late now and then."""
    began = time.time()
    names = [c for c in all_of_them if not picked or any(p in c for p in picked)]

    def answers(name):
        for _ in range(3):
            a = all_of_them[name]()
            if a[0] == a[1] or name in KNOWN:
                break
        return a

    with ThreadPoolExecutor(at_once) as pool:
        for name, a in zip(names, pool.map(answers, names)):
            same(name, a)
    print(f"{len(names)} cases, {bad} differ, {time.time() - began:.0f} s")
    return int(bad > 0)
