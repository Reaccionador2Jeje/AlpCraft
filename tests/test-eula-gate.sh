#!/bin/sh
set -eu

# Runs inside a disposable Alpine container as root. This exercises the refusal
# path only, before package installation or writes to /etc and /var.
tmp_jar=/tmp/alpcraft-test-server.jar
: > "$tmp_jar"
trap 'rm -f "$tmp_jar"' EXIT

if printf '%s\n' "$tmp_jar" 2G 1G NO | sh ./scripts/setup-server.sh; then
  echo 'Expected setup to stop when the EULA is declined.' >&2
  exit 1
fi

[ ! -e /etc/conf.d/alpcraft ] || { echo 'Unexpected config created.' >&2; exit 1; }
[ ! -e /var/lib/alpcraft/eula.txt ] || { echo 'EULA file created despite refusal.' >&2; exit 1; }
echo 'EULA refusal gate passed.'
