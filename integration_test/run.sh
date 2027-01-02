#!/usr/bin/env bash
# Our own service, installed and under hero_proc, through the real hero_router. First: make run. It only touches
# hsal, under the name that it has here: hero_system_sal after make take-over, never a Rust one. Parts may be named: run.sh commands manual streams locks builds subvolumes life. By hand: solutions.py, and as root isolation.py, wall.py and heroes.py
set -uo pipefail
cd "$(dirname "$0")"
bin=${PATH_BIN:-$HOME/hero/bin}/hsal
bad=0
code() { local c=0; "$bin" "$@" >/dev/null 2>&1 || c=$?; echo $c; }
is() { if [ "$2" = "$3" ]; then echo "ok      $1"; else echo "WRONG   $1: $2, not $3"; bad=1; fi; }

commands() {
    is "it runs" "$(code --status)" 0
    is "it is well" "$(code --health)" 0
    is "a wrong command" "$(code --nonsense)" 2
    is "who it is" "$(code --version)" 0
    is "without arguments it shows its help" "$("$bin" | grep -c -- --server)" 1
    is "its schemas are in it" "$("$bin" --meta | python3 -c 'import json,sys; print("path" in json.dumps(json.load(sys.stdin)))')" True
}

parts=("$@"); [ $# -gt 0 ] || parts=(commands manual streams locks builds subvolumes life)
for p in "${parts[@]}"; do
    echo "== $p"
    case $p in commands) commands ;; *) python3 "$p.py" || bad=1 ;; esac
done
[ $bad = 0 ] && echo "all good" || echo "something is WRONG"
exit $bad
