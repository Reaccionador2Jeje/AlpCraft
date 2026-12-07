# Alpine aports mkimage profile for the AlpCraft live installer.
# Loaded by aports/scripts/mkimage.sh after profile_standard is defined.
# Override Alpine's base kernel-section function to omit the all-hardware
# linux-firmware bundle from the installer ISO. This is a wired-network-first
# installer; firmware can be installed on the target system when needed.
section_kernels() {
  local _f _a _pkgs id
  for _f in $kernel_flavors; do
    _pkgs="linux-$_f wireless-regdb $modloop_addons"
    for _a in $kernel_addons; do
      _pkgs="$_pkgs $_a-$_f"
    done
    # Alpine mkimage expects a whitespace-separated package list here.
    # shellcheck disable=SC2086
    id=$( (echo "$initfs_features::$_hostkeys"; apk fetch --root "$APKROOT" --simulate alpine-base $_pkgs | sort) | checksum)
    # shellcheck disable=SC2086
    build_section kernel "$ARCH" "$_f" "$id" $_pkgs
  done
}

profile_alpcraft() {
  profile_base
  # The ISO is a network installer; wired NIC support keeps the live image lean.
  kernel_addons=""
  # Replace, rather than append to, profile_base's general-purpose package set.
  # Keep only what the wired network installer needs while booted.
  apks="alpine-base alpine-conf dialog dhcpcd network-extras e2fsprogs openssl"
  title="AlpCraft"
  desc="Alpine-based Minecraft server host installer. The live image includes an AlpCraft-branded, full-screen entry point and delegates disk installation to Alpine's native installer."
  profile_abbrev="alpcraft"
  arch="x86_64"
  image_name="alpcraft"
  image_ext="iso"
  output_format="iso"
  hostname="alpcraft"
  # Include a serial console so headless CI can verify the live kernel booted.
  kernel_cmdline="$kernel_cmdline console=ttyS0,115200n8"
  : "${ALPCRAFT_SOURCE_DIR:?Set ALPCRAFT_SOURCE_DIR to the AlpCraft checkout before building}"
  apkovl="genapkovl-alpcraft.sh"
}

# Tiny image for VM-only installations/tests. linux-virt omits broad physical
# hardware drivers; never treat it as the default ISO for general computers.
profile_alpcraftvirt() {
  profile_alpcraft
  kernel_flavors="virt"
  image_name="alpcraft-virt"
  profile_abbrev="alpcraft-virt"
  desc="VM-oriented minimal AlpCraft installer using Alpine's linux-virt kernel. Not intended for general physical hardware."
}
