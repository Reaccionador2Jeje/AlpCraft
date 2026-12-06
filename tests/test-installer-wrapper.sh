#!/bin/sh
set -eu

repo=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
tmpdir=$(mktemp -d)
trap 'rm -rf "$tmpdir"' EXIT HUP INT TERM
mkdir -p "$tmpdir/root/sbin" "$tmpdir/bin"
cat > "$tmpdir/root/sbin/setup-alpine" <<'EOF_NATIVE_ORIGINAL'
#!/bin/sh
printf 'native:%s\n' "$*" >>"$TRACE_FILE"
EOF_NATIVE_ORIGINAL
chmod 0755 "$tmpdir/root/sbin/setup-alpine"

# Stage the wrapper, then prove the original Alpine command is still preserved.
sh "$repo/installer/install-wrapper.sh" "$tmpdir/root"
[ -x "$tmpdir/root/sbin/setup-alpine" ]
[ -x "$tmpdir/root/sbin/setup-alpine.alpine" ]

cat > "$tmpdir/bin/dialog" <<'EOF_DIALOG'
#!/bin/sh
[ "${DIALOG_RESULT:-0}" -eq 0 ]
EOF_DIALOG
cat > "$tmpdir/bin/fake-native-installer" <<'EOF_NATIVE'
#!/bin/sh
printf 'called\n' >>"$TRACE_FILE"
printf '<%s>\n' "$@" >>"$TRACE_FILE"
EOF_NATIVE
chmod 0755 "$tmpdir/bin/dialog" "$tmpdir/bin/fake-native-installer"

TRACE_FILE="$tmpdir/calls" ALPCRAFT_TEST_MODE=1 ALPCRAFT_DIALOG="$tmpdir/bin/dialog" \
  ALPCRAFT_BASE_INSTALLER="$tmpdir/bin/fake-native-installer" \
  sh "$repo/installer/setup-alpine" -q -f "$tmpdir/answers" >/dev/null
[ "$(sed -n '1p' "$tmpdir/calls")" = called ]
[ "$(sed -n '2p' "$tmpdir/calls")" = '<-q>' ]
[ "$(sed -n '3p' "$tmpdir/calls")" = "<-f>" ]
[ "$(sed -n '4p' "$tmpdir/calls")" = "<$tmpdir/answers>" ]

# Cancel must stop before invoking the native installer.
cat > "$tmpdir/bin/dialog" <<'EOF_CANCEL'
#!/bin/sh
exit 1
EOF_CANCEL
TRACE_FILE="$tmpdir/should-not-run" ALPCRAFT_TEST_MODE=1 \
  ALPCRAFT_DIALOG="$tmpdir/bin/dialog" ALPCRAFT_BASE_INSTALLER="$tmpdir/bin/fake-native-installer" \
  sh "$repo/installer/setup-alpine" >/dev/null
[ ! -e "$tmpdir/should-not-run" ] || { echo 'Cancelled install unexpectedly invoked Alpine.' >&2; exit 1; }

# Restore helper brings back the original command byte-for-byte executable.
sh "$repo/installer/restore-alpine-installer.sh" "$tmpdir/root"
[ -x "$tmpdir/root/sbin/setup-alpine" ]
[ ! -e "$tmpdir/root/sbin/setup-alpine.alpine" ]
TRACE_FILE="$tmpdir/restored" "$tmpdir/root/sbin/setup-alpine" >/dev/null
[ "$(cat "$tmpdir/restored")" = 'native:' ]

echo 'Installer delegation, cancellation, staging, and restore checks passed.'
