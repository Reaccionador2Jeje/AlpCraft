# Alpine aports mkimage profile for the AlpCraft live installer.
# Loaded by aports/scripts/mkimage.sh after profile_standard is defined.
profile_alpcraft() {
  profile_base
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
  apks="$apks alpine-conf dialog"
  : "${ALPCRAFT_SOURCE_DIR:?Set ALPCRAFT_SOURCE_DIR to the AlpCraft checkout before building}"
  apkovl="genapkovl-alpcraft.sh"
}
