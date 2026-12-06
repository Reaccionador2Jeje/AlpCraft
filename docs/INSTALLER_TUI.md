# AlpCraft full-screen setup

`scripts/setup-alpcraft` is an **early first-boot wizard** for a real, already-installed Alpine system. It uses `dialog` for a full-screen, original block-themed TUI and leaves the Alpine base minimal unless the operator selects optional features.

## Current options

- **Xfce desktop (optional):** delegates package and service setup to Alpine's supported `setup-desktop xfce` helper. A regular non-root user must already exist. AlpCraft adds an original voxel-landscape wallpaper and seeds Xfce defaults for new and existing regular users; the screen login is configured by Alpine. Reboot after the wizard finishes.
- **First Java server (optional):** asks for a JAR already present on the machine and initial/maximum heap values. Before setup, it explicitly asks the operator to agree to the Minecraft EULA. AlpCraft does not download game files, open ports, or bundle Minecraft artwork.
- **Cancel / choose neither:** leaves the system unchanged and minimal.

This wizard must run as root on the installed Alpine system, after the normal `setup-alpine` installation and first boot. This avoids accidentally installing desktop/server packages into a temporary live environment instead of the target disk.

## Prototype invocation

From a checkout on the installed system:

```sh
su
sh scripts/setup-alpcraft
```

For a future AlpCraft image, install `scripts/setup-alpcraft` as `/usr/local/sbin/setup-alpcraft`, and install `scripts/setup-server.sh`, `scripts/alpcraft`, `openrc/alpcraft`, and `assets/alpcraft-voxel.svg` under `/usr/local/lib/alpcraft/` (keep the SVG in an `assets/` subdirectory; the server helper and wallpaper are found there by the wizard). The final image should launch the wizard once on first boot, not replace Alpine's `/sbin/setup-alpine` implementation.

## Not implemented yet

The wizard is not integrated into a custom ISO, not automatically invoked by stock `setup-alpine`, and has not been tested through a complete disk installation. Image-build integration, one-time first-boot state, and VM testing are separate milestones. Xfce receives a custom AlpCraft wallpaper/default; a complete desktop theme and a reliable auto-started one-time first-boot flow are still future work.
