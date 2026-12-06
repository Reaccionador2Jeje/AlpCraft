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
  grep -q 'AlpCraft full-screen installer' etc/motd
  grep -q 'native installer remains available directly' etc/motd
  [ -x usr/local/sbin/setup-alpine ]
)

# Exercise the profile function without needing mkimage or network access.
ALPCRAFT_SOURCE_DIR="$repo" sh -ec '
  profile_base() { apks="alpine-base"; kernel_cmdline="modules=loop quiet"; }
  . "$1/image/mkimg.alpcraft.sh"
  profile_alpcraft
  case "$apks" in *alpine-conf*dialog*) ;; *) exit 1;; esac
  [ "$hostname" = alpcraft ]
  [ "$arch" = x86_64 ]
  [ "$image_name" = alpcraft ]
  [ "$output_format" = iso ]
  case "$kernel_cmdline" in *console=ttyS0,115200n8*) ;; *) exit 1 ;; esac
  [ "$apkovl" = genapkovl-alpcraft.sh ]
' sh "$repo"

echo 'AlpCraft image profile and live overlay checks passed.'
