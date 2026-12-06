#!/bin/sh
set -eu

# Run inside an Alpine container with a pseudo-terminal. The fake dialog cancels
# at the first screen so the test never alters the machine under test.
tmpdir=$(mktemp -d)
trap 'rm -rf "$tmpdir"' EXIT HUP INT TERM
cat > "$tmpdir/dialog" <<'EOF_DIALOG'
#!/bin/sh
exit 1
EOF_DIALOG
chmod 0700 "$tmpdir/dialog"

output=$(ALPCRAFT_TEST_MODE=1 ALPCRAFT_DIALOG="$tmpdir/dialog" sh ./scripts/setup-alpcraft)
printf '%s\n' "$output" | grep -q 'Setup cancelled; no optional features were changed.'
echo 'Full-screen setup cancellation check passed.'
