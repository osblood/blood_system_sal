#!/usr/bin/env bash
# The installed program as a real service, under hero_proc and with the real hero_router.
# First: make run. It adds one note with a name of its own, and takes it away again.
set -euo pipefail
name=blood_system_sal
bin=${PATH_BIN:-$HOME/hero/bin}/$name
socket=${PATH_SOCKETS:-$HOME/hero/var/sockets}/local/$name/rpc_bin.sock
fail() { echo "WRONG: $*" >&2; exit 1; }
code() { local c=0; "$bin" "$@" >/dev/null 2>&1 || c=$?; echo $c; }

[ "$(code --status)" = 0 ] || fail "it does not run: make run"
[ "$(code --nonsense)" = 2 ] || fail "a wrong command is not 2"
text="test_ note $$"
sid=$("$bin" add "$text")
trap '"$bin" delete "$sid" >/dev/null 2>&1 || true' EXIT
"$bin" pin "$sid" >/dev/null
[ "$(code add '')" = 1 ] || fail "an empty note was taken"

"$bin" --restart >/dev/null
"$bin" list | grep -qF "$sid  * $text" || fail "the note is gone after a restart"

"$bin" --stop >/dev/null
[ ! -e "$socket" ] || fail "a stopped server left its socket"
[ "$(code --status)" = 3 ] || fail "--status of a stopped service is not 3"
"$bin" --start >/dev/null
"$bin" delete "$sid" >/dev/null
echo "all good"
