#!/usr/bin/env bash
# hsal in the place of hero_system_sal, and back. Of `hlab make take-over` and `make take-over`, which build it first.
#   place.sh take    puts target/hsal there. A Rust program is kept. Again later: installs a new version
#   place.sh give    puts the kept Rust program back. Its own files were never touched
# hsal itself serves as hero_system_sal: no program of the old name is left. For another user: sudo env HOME=/root PATH_BIN=/root/hero/bin scripts/place.sh take
set -uo pipefail
cd "$(dirname "$0")/.."
name=hsal
bin=${PATH_BIN:-$HOME/hero/bin}
kept=$HOME/hero/var/hero_system_sal_rust
in_place=$HOME/hero/var/blood_system_sal/in_place

take() {
    test -x target/$name || { echo "target/$name is not there: build it first" >&2; exit 1; }
    mkdir -p -m 700 "$kept" "$HOME/hero/var/blood_system_sal" || exit 1
    # Out under its own name, before the note gives it the other one.
    if [ ! -e "$in_place" ] && [ -x "$bin/$name" ]; then "$bin/$name" --stop; "$bin/$name" --delete || exit 1; fi
    # The program of the old name goes out, and is kept.
    if [ -x "$bin/hero_system_sal" ]; then
        "$bin/hero_system_sal" --stop || exit 1
        "$bin/hero_system_sal" --delete || exit 1
        if "$bin/hero_system_sal" --info 2>&1 | grep -q blood_system_sal; then mv -f "$bin/hero_system_sal" "$kept/hero_system_sal_blood" || exit 1
        else mv -f "$bin/hero_system_sal" "$kept/hero_system_sal" || exit 1; fi
    elif [ -e "$in_place" ] && [ -x "$bin/$name" ]; then "$bin/$name" --stop || exit 1; fi
    touch "$in_place" || exit 1
    cp target/$name "$bin/$name.new" && mv -f "$bin/$name.new" "$bin/$name" || exit 1
    rm -f "$HOME/hero/var/sockets/local/hero_system_sal/rpc.sock"
    "$bin/$name" --start
}

give() {
    test -x "$kept/hero_system_sal" || { echo "no Rust program is kept in $kept" >&2; exit 1; }
    "$bin/$name" --stop; "$bin/$name" --delete || exit 1
    rm -f "$in_place"
    cp -p "$kept/hero_system_sal" "$bin/hero_system_sal.new" && mv -f "$bin/hero_system_sal.new" "$bin/hero_system_sal" || exit 1
    "$bin/hero_system_sal" --start
}

case ${1:-} in take|give) "$1" ;; *) sed -n '2,5p' "$0" >&2; exit 2 ;; esac
