# AlpCraft

**Alpine-based Linux for making Minecraft server hosting easier.**

AlpCraft is an early-stage community distro project. The first milestone is a safe, guided way to set up a Minecraft Java server on Alpine Linux; the repository has an experimental ISO prototype, but its live boot/OpenRC behavior is now under stricter verification and it is **not a tested installable release or finished distribution**.

## Current prototype

- A wired-network-first Alpine `mkimage` installer with a minimal package set and no all-hardware firmware bundle. The separate VM-only `linux-virt` ISO now measures **58 MiB** and its current CI test reaches a root shell, verifies OpenRC's `default` runlevel, checks OpenSSL and the modloop service, and confirms the modloop mount in QEMU. It remains untested on your specific VM setup and is not suitable for general physical hardware; the LTS image is still 260 MiB. See [the verified CI run and temporary ISO artifact](https://github.com/Reaccionador2Jeje/AlpCraft/actions/runs/47932534587) and [image build notes](image/README.md).
- An AlpCraft-branded `setup-alpine` entry point that retains and calls Alpine's official installer; staged-image install/restore helpers are in `installer/`.
- First-boot, full-screen block-themed TUI with optional Xfce (including an original AlpCraft voxel wallpaper) and optional first-server setup (prototype; run after stock `setup-alpine` on the installed system).
- Guided setup script for a server JAR you already have.
- OpenRC service definition, matching Alpine's init system.
- Dedicated unprivileged `alpcraft` account and configurable memory limits.
- Explicit EULA confirmation; the script never silently accepts it.
- No bundled Minecraft server JAR, proprietary assets, or unofficial downloads.
- **AlpCraft Virtual** prototype: run Java in a portable Alpine container or Bedrock Dedicated Server in its own Ubuntu container with Docker/Podman instead of installing the AlpCraft distro. Both bind to loopback by default; firewall/router actions are explicit host-side operations. See [virtual runtime guide](virtual/README.md).
- **AlpCraft Companion mod development is paused** while the OS prototype gets priority. Its Java build and Bedrock package checks passed CI; actual game testing remains pending. Bedrock hosting is a separate Ubuntu BDS container, not an Alpine OpenRC service.

## Try the prototype on Alpine Linux

Use a test machine or VM. The setup script installs the Alpine `openjdk21-jre` package, creates `/var/lib/alpcraft`, asks for a local server JAR and memory limits, and registers an OpenRC service. It must be run as root:

```sh
su
sh scripts/setup-server.sh
``` 

Run `su` from the repository directory so the shell stays in the folder containing `scripts/`.

The server JAR must already be on the machine. Get server software only from its official publisher, and review the applicable terms. The setup asks you to type `YES` before writing `eula=true`; do not continue unless you agree to the Minecraft EULA.

After setup, use the AlpCraft commands (service control requires root):

```sh
alpcraft start
alpcraft status
alpcraft logs
alpcraft backup
```

Other available commands: `alpcraft stop` and `alpcraft restart`. Backups are written to `/var/backups/alpcraft/`; keep a copy somewhere off the server too.

Configuration: `/etc/conf.d/alpcraft`  
Server data: `/var/lib/alpcraft`  
Logs: `/var/log/alpcraft/`  
Manager: `/usr/local/bin/alpcraft`

## Project status

The new installer entry point delegates disk installation to Alpine's preserved native script. The latest 58 MiB VM-only image passed a stricter headless-QEMU smoke test: serial login, OpenSSL present, OpenRC at `default`, modloop service started and module filesystem mounted. This verifies live userspace in that CI VM, not booting on the user's particular virtualization setup or installation to disk. Full installation and first reboot in disposable BIOS/UEFI VMs remain unverified. The optional desktop/server wizard remains a post-install step, not a target-disk customization stage. AlpCraft Virtual now has separate Java and Bedrock container prototypes, with explicit host-side network commands; Bedrock uses the current NetherNet TCP 19132 signaling port and outbound UDP. Companion blocks change in-game allowlists, but do not themselves configure the host/router. Neither runtime has yet been tested by joining from an actual game client; this is not a hardened public hosting platform. See [installer replacement notes](docs/INSTALLER_REPLACEMENT.md), [the TUI notes](docs/INSTALLER_TUI.md), [the roadmap](docs/ROADMAP.md), [architecture notes](docs/ARCHITECTURE.md), and [the mod prototype](mod/README.md).

## Contributing

Issues and pull requests are welcome. Test changes in a disposable Alpine VM and include the Alpine release and steps to reproduce. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Name and trademarks

AlpCraft is an independent community project and is not affiliated with, endorsed by, or associated with Mojang or Microsoft. Minecraft is a trademark of Microsoft Corporation. This project does not distribute Minecraft game files or official artwork.
