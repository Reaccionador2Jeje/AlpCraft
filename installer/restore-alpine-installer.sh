#!/bin/sh
# Restore the preserved Alpine installer in a staged image root.
set -eu
fail() { printf 'restore-alpine-installer: %s\n' "$*" >&2; exit 1; }
[ "$#" -eq 1 ] || fail "Usage: restore-alpine-installer.sh STAGED_ROOT"
root=${1%/}
[ -n "$root" ] || root=/
backup="$root/sbin/setup-alpine.alpine"
native="$root/sbin/setup-alpine"
[ -r "$backup" ] || fail "No preserved Alpine installer found at $backup"
install -m 0755 "$backup" "$native"
rm -f "$backup"
printf 'Restored Alpine installer at %s.\n' "$native"
