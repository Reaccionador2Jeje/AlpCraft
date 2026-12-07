#!/bin/sh -e
# Generate the AlpCraft live-system overlay consumed by Alpine mkimage.
HOSTNAME=${1:-alpcraft}
: "${ALPCRAFT_SOURCE_DIR:?Set ALPCRAFT_SOURCE_DIR to the AlpCraft checkout}"
source_dir=$ALPCRAFT_SOURCE_DIR
[ -r "$source_dir/installer/setup-alpine" ] || { echo 'Missing AlpCraft installer source.' >&2; exit 1; }

tmp=$(mktemp -d)
cleanup() { rm -rf "$tmp"; }
trap cleanup EXIT HUP INT TERM

makefile() {
  perms=$1 filename=$2
  mkdir -p "$(dirname "$filename")"
  cat > "$filename"
  chmod "$perms" "$filename"
}
rc_add() {
  mkdir -p "$tmp/etc/runlevels/$2"
  ln -sf "/etc/init.d/$1" "$tmp/etc/runlevels/$2/$1"
}

# Keep the standard Alpine live image boot services and DHCP networking.
makefile 0644 "$tmp/etc/hostname" <<EOF_HOST
$HOSTNAME
EOF_HOST
makefile 0644 "$tmp/etc/network/interfaces" <<'EOF_NETWORK'
auto lo
iface lo inet loopback

auto eth0
iface eth0 inet dhcp
EOF_NETWORK
makefile 0644 "$tmp/etc/apk/world" <<'EOF_WORLD'
alpine-base
alpine-conf
dialog
openssl
EOF_WORLD

rc_add devfs sysinit
rc_add dmesg sysinit
rc_add mdev sysinit
rc_add hwdrivers sysinit
rc_add modloop sysinit
rc_add hwclock boot
rc_add modules boot
rc_add sysctl boot
rc_add hostname boot
rc_add bootmisc boot
rc_add syslog boot
rc_add networking boot
rc_add seedrng boot
rc_add mount-ro shutdown
rc_add killprocs shutdown
rc_add savecache shutdown

# The AlpCraft command takes precedence in interactive shells; the packaged
# Alpine installer remains intact at /sbin/setup-alpine for direct recovery.
install -D -m 0755 "$source_dir/installer/setup-alpine" "$tmp/usr/local/sbin/setup-alpine"
makefile 0644 "$tmp/etc/profile.d/alpcraft-path.sh" <<'EOF_PATH'
# Prefer AlpCraft's welcome screen for the standard interactive command.
case ":$PATH:" in
  *:/usr/local/sbin:*) ;;
  *) PATH="/usr/local/sbin:$PATH" ;;
esac
export PATH
EOF_PATH
makefile 0644 "$tmp/etc/motd" <<'EOF_MOTD'
[###] ALPCRAFT // LIVE INSTALLER
Run setup-alpine for the AlpCraft full-screen installer.
The Alpine native installer remains available directly as /sbin/setup-alpine.
EOF_MOTD

tar -czf "$HOSTNAME.apkovl.tar.gz" -C "$tmp" .
