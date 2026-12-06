#!/bin/sh
set -eu

output=$(sh ./scripts/alpcraft help)
printf '%s\n' "$output" | grep -q 'start       Start the server'
printf '%s\n' "$output" | grep -q 'backup      Create a compressed backup'

if sh ./scripts/alpcraft unknown >/dev/null 2>&1; then
  echo 'Expected an unknown command to fail.' >&2
  exit 1
fi
if sh ./scripts/alpcraft help extra >/dev/null 2>&1; then
  echo 'Expected extra help arguments to fail.' >&2
  exit 1
fi

echo 'CLI help and invalid-command checks passed.'
