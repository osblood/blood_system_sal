#!/usr/bin/env bash
# The same calls to the Rust hero_system_sal and to this one, and compares each answer. Both must run: first make run.
# Of the Rust one it only reads, or makes things named test_ that it takes away again. Parts may be named: run.sh path net
set -uo pipefail
cd "$(dirname "$0")"
out=../target/compat; mkdir -p "$out"
parts=("$@")
if [ $# -eq 0 ]; then for f in *.py; do case $f in service.py|files.py|speed.py) ;; *) parts+=("${f%.py}") ;; esac; done; fi
bad=0
# Four at a time: they do not depend on each other, and more would only make each of them slower.
printf '%s\n' "${parts[@]}" | xargs -P 4 -I{} sh -c 'python3 {}.py >'"$out"'/{}.txt 2>&1; echo $? >'"$out"'/{}.code'
for p in "${parts[@]}"; do
    code=$(cat "$out/$p.code")
    echo "$p: $(tail -1 "$out/$p.txt")"
    [ "$code" = 0 ] || { bad=1; grep -vE '^(ok|same|known)' "$out/$p.txt" | head -40; }
done
exit $bad
