#!/bin/sh
# Install the AlpCraft entry point into a staged Alpine root filesystem.
set -eu

fail() { printf 'install-wrapper: %s\n' "$*" >&2; exit 1; }
[ "$#" -eq 1 ] || fail "Usage: install-wrapper.sh STAGED_ROOT"
root=${1%/}
[ -n "$root" ] || root=/
[ -d "$root/sbin" ] || fail "Not an Alpine root filesystem: missing $root/sbin"
source_dir=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
source_wrapper="$source_dir/setup-alpine"
[ -r "$source_wrapper" ] || fail "Missing AlpCraft setup-alpine wrapper."

native="$root/sbin/setup-alpine"
backup="$root/sbin/setup-alpine.alpine"
if [ -e "$native" ] && [ ! -e "$backup" ]; then
  cp -p "$native" "$backup"
elif [ ! -e "$backup" ]; then
  fail "Cannot find Alpine's official installer at $native to preserve it."
fi

install -m 0755 "$source_wrapper" "$native"
printf 'Installed AlpCraft installer at %s; preserved native Alpine installer at %s.\n' "$native" "$backup"
