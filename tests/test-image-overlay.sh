#!/bin/sh
set -eu

repo=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
tmpdir=$(mktemp -d)
trap 'rm -rf "$tmpdir"' EXIT HUP INT TERM
(
  cd "$tmpdir"
  ALPCRAFT_SOURCE_DIR="$repo" sh "$repo/image/genapkovl-alpcraft.sh" testhost
  [ -s testhost.apkovl.tar.gz ]
  tar -tzf testhost.apkovl.tar.gz > files.txt
  grep -q 'usr/local/sbin/setup-alpine' files.txt
  grep -q 'etc/profile.d/alpcraft-path.sh' files.txt
  grep -q 'etc/apk/world' files.txt
  tar -xzf testhost.apkovl.tar.gz
  grep -q '^openssl$' etc/apk/world
  grep -q 'AlpCraft full-screen installer' etc/motd
  grep -q 'native installer remains available directly' etc/motd
  [ -x usr/local/sbin/setup-alpine ]
)

# Exercise the profile function without needing mkimage or network access.
ALPCRAFT_SOURCE_DIR="$repo" sh -ec '
  checksum() { cat >/dev/null; printf "test-checksum"; }
  apk() { printf "%s\\n" fake-package; }
  build_section() { [ "$1" = kernel ] || exit 1; case "$*" in *linux-firmware*) exit 1 ;; esac; }
  profile_base() { apks="alpine-base"; kernel_cmdline="modules=loop quiet"; kernel_flavors=lts; kernel_addons=""; modloop_addons=""; initfs_features="base"; }
  ARCH=x86_64
  . "$1/image/mkimg.alpcraft.sh"
  profile_alpcraft
  section_kernels
  case "$apks" in *alpine-conf*dialog*) ;; *) exit 1;; esac
  [ "$apks" = "alpine-base alpine-conf dialog dhcpcd network-extras e2fsprogs openssl" ] || exit 1
  [ "$hostname" = alpcraft ]
  [ "$arch" = x86_64 ]
  [ "$image_name" = alpcraft ]
  [ "$output_format" = iso ]
  case "$kernel_cmdline" in *console=ttyS0,115200n8*) ;; *) exit 1 ;; esac
  [ "$apkovl" = genapkovl-alpcraft.sh ]
' sh "$repo"

# Simulate mkimage's lexical plugin loading order. The AlpCraft profile must load
# after Alpine's base/standard plugins so our lean kernel section wins.
plugin_dir="$tmpdir/plugins"
mkdir -p "$plugin_dir"
cp "$repo/image/mkimg.alpcraft.sh" "$plugin_dir/mkimg.zz-alpcraft.sh"
cat > "$plugin_dir/mkimg.base.sh" <<'EOF_BASE_PLUGIN'
profile_base() {
  apks='alpine-base apk-cron busybox chrony dhcpcd doas e2fsprogs kbd-bkeymaps network-extras openntpd openssl openssh tzdata wget tiny-cloud-alpine'
  kernel_flavors='lts'
  kernel_addons=''
  modloop_addons=''
  initfs_features='base'
  kernel_cmdline='quiet'
}
section_kernels() {
  _pkgs="linux-$kernel_flavors linux-firmware wireless-regdb $modloop_addons"
  build_section kernel "$ARCH" "$kernel_flavors" test-id $_pkgs
}
EOF_BASE_PLUGIN
ALPCRAFT_SOURCE_DIR="$repo" PLUGIN_DIR="$plugin_dir" TRACE_FILE="$tmpdir/plugin-trace" sh -ec '
  checksum() { cat >/dev/null; printf test-id; }
  apk() { printf "%s\n" "$*"; }
  build_section() {
    printf "%s\n" "$*" >> "$TRACE_FILE"
    case "$*" in *linux-firmware*) echo "linux-firmware leaked into the minimal kernel profile" >&2; exit 1;; esac
  }
  for plugin in "$PLUGIN_DIR"/mkimg.*.sh; do . "$plugin"; done
  profile_alpcraft
  section_kernels
  grep -q "alpine-base alpine-conf dialog dhcpcd network-extras e2fsprogs openssl" <<EOF_APKS
$apks
EOF_APKS
  grep -q "linux-lts wireless-regdb" "$TRACE_FILE"
  if grep -q linux-firmware "$TRACE_FILE"; then exit 1; fi
  profile_alpcraftvirt
  [ "$kernel_flavors" = virt ]
  [ "$image_name" = alpcraft-virt ]
  section_kernels
  grep -q "linux-virt wireless-regdb" "$TRACE_FILE"
  if grep -q linux-firmware "$TRACE_FILE"; then exit 1; fi
' 

# The ISO builder must copy its profile under a lexically-last plugin name and
# invoke mkimage with the plugin directory as its working directory.
grep -q 'mkimg.zz-alpcraft.sh' "$repo/image/build-iso.sh"
if grep -q 'scripts/mkimg.alpcraft.sh' "$repo/image/build-iso.sh"; then
  echo 'ISO builder still references the stale AlpCraft plugin path.' >&2
  exit 1
fi
grep -Fq "cd \"\$APORTS_DIR/scripts\"" "$repo/image/build-iso.sh"

echo 'AlpCraft image profile, plugin order, and live overlay checks passed.'
