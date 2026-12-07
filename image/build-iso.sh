#!/bin/sh
# Build an AlpCraft ISO using Alpine's official aports mkimage pipeline.
set -eu

fail() { printf 'AlpCraft image build: %s\n' "$*" >&2; exit 1; }
repo_root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
ALPINE_VERSION=${ALPINE_VERSION:-3.22}
ALPINE_BRANCH=${ALPINE_BRANCH:-"${ALPINE_VERSION#v}-stable"}
ARCH=${ARCH:-x86_64}
OUTDIR=${OUTDIR:-"$repo_root/out"}
WORKDIR=${WORKDIR:-}
APORTS_DIR=${APORTS_DIR:-}
PROFILE=${PROFILE:-alpcraft}
case "$PROFILE" in
  alpcraft|alpcraftvirt) ;;
  *) fail "Unsupported AlpCraft image profile: $PROFILE" ;;
esac

case "$ALPINE_VERSION" in
  *[!A-Za-z0-9._-]*|'') fail "Invalid ALPINE_VERSION: $ALPINE_VERSION" ;;
esac
case "$ALPINE_BRANCH" in
  *[!A-Za-z0-9._-]*|'') fail "Invalid ALPINE_BRANCH: $ALPINE_BRANCH" ;;
esac
case "$ARCH" in
  x86_64|x86|aarch64|armv7|ppc64le|s390x|loongarch64|riscv64) ;;
  *) fail "Unsupported image architecture: $ARCH" ;;
esac

[ "$(id -u)" -eq 0 ] || fail "Run on Alpine Linux as root; the official mkimage process needs package and image tools."
[ -r /etc/alpine-release ] || fail "Use an Alpine Linux build host."
for tool in apk git fakeroot abuild-sign xorriso mksquashfs openssl; do
  command -v "$tool" >/dev/null 2>&1 || fail "Missing build tool '$tool'. Install Alpine packages from the official mkimage guide (abuild, alpine-conf, syslinux, xorriso, squashfs-tools, grub, mtools)."
done
[ -n "${PACKAGER_PRIVKEY:-}" ] && [ -r "$PACKAGER_PRIVKEY" ] || fail "Set PACKAGER_PRIVKEY to an existing abuild signing key; do not generate or publish a key blindly."

cleanup_workdir=no
if [ -z "$WORKDIR" ]; then
  WORKDIR=$(mktemp -d -t alpcraft-mkimage.XXXXXX)
  cleanup_workdir=yes
fi
mkdir -p "$WORKDIR" "$OUTDIR"
cleanup() { [ "$cleanup_workdir" = no ] || rm -rf "$WORKDIR"; }
trap cleanup EXIT HUP INT TERM

if [ -z "$APORTS_DIR" ]; then
  APORTS_DIR="$WORKDIR/aports"
  git clone --depth 1 --branch "$ALPINE_BRANCH" \
    https://github.com/alpinelinux/aports.git "$APORTS_DIR"
fi
[ -x "$APORTS_DIR/scripts/mkimage.sh" ] || fail "APORTS_DIR must contain Alpine's scripts/mkimage.sh."
# Normalize paths because the mkimage invocation runs from the plugins directory.
APORTS_DIR=$(CDPATH='' cd -- "$APORTS_DIR" && pwd)
OUTDIR=$(CDPATH='' cd -- "$OUTDIR" && pwd)
WORKDIR=$(CDPATH='' cd -- "$WORKDIR" && pwd)

# Alpine loads mkimg plugins in lexical order; load the AlpCraft overrides last,
# otherwise mkimg.base.sh re-adds linux-firmware and defeats the lean profile.
cp "$repo_root/image/mkimg.alpcraft.sh" "$APORTS_DIR/scripts/mkimg.zz-alpcraft.sh"
cp "$repo_root/image/genapkovl-alpcraft.sh" "$APORTS_DIR/scripts/genapkovl-alpcraft.sh"
chmod 0644 "$APORTS_DIR/scripts/mkimg.zz-alpcraft.sh"
chmod 0755 "$APORTS_DIR/scripts/genapkovl-alpcraft.sh"
export ALPCRAFT_SOURCE_DIR="$repo_root"

repository_base="https://dl-cdn.alpinelinux.org/alpine/v${ALPINE_VERSION#v}"
# Keep the original mkimage profile and native setup-alpine package intact.
# This profile adds AlpCraft's full-screen entry point as /usr/local/sbin/setup-alpine.
# Run from the plugin directory: mkimg.base.sh resolves apkovl by checking both
# $PWD/$apkovl and the plugin script directory. This also makes the overlay
# checksum and execution use the same checked-in generator.
(
  cd "$APORTS_DIR/scripts"
  sh ./mkimage.sh \
    --tag "$ALPINE_VERSION" \
    --arch "$ARCH" \
    --profile "$PROFILE" \
    --outdir "$OUTDIR" \
    --workdir "$WORKDIR/cache" \
    --repository "$repository_base/main" \
    --repository "$repository_base/community" \
    --checksum
)

printf '\nISO build finished. Inspect the image and test it in disposable UEFI and BIOS VMs before distributing.\n'
printf 'Output directory: %s\n' "$OUTDIR"
