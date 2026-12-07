# Roadmap

## Milestone 0 — repository foundation (in progress)

- [x] Create public project repository and document scope.
- [x] Add an Alpine/OpenRC server setup prototype.
- [x] Add CI syntax/lint checks and an Alpine EULA-refusal test.
- [ ] Validate a complete accepted-EULA installation in a clean Alpine VM.

## Milestone 1 — usable server appliance

- [x] Prototype full-screen first-boot TUI with optional Xfce and optional first-server configuration.
- [x] Prototype AlpCraft-branded setup-alpine entry point with preserved native installer and restore helper.
- [x] Add a minimal Alpine aports mkimage ISO profile, live-system overlay generator, and kernel override that actually omits linux-firmware.
- [ ] Reduce the general-hardware LTS ISO below 200 MiB without sacrificing essential device support; current build is 260 MiB.
- [x] Build a separate `linux-virt` VM-only ISO under 200 MiB and verify BIOS/QEMU boot; it is not suitable for general physical hardware.
- [ ] Complete a disk installation and first reboot from the VM-only ISO in a disposable VM; its current QEMU job verifies live boot only.
- [x] Add clean-container CI that builds with an ephemeral key and uploads a short-lived ISO artifact.
- [x] Boot the baseline ISO prototype to Linux in headless QEMU.
- [ ] Verify the lean under-200-MiB ISO build and validate UEFI/BIOS installation in disposable VMs.
- [ ] Integrate post-install wizard into the installed target and invoke it once on first boot.
- [ ] VM-test a full stock `setup-alpine` installation followed by the AlpCraft wizard.
- [ ] Guided first-boot setup with clear networking and storage choices.
- [ ] Safe controls for starting, stopping, updating, backups, and restoring a server.
- [ ] Resource and disk-space checks before starting a server.
- [ ] Document secure remote administration, firewall choices, and supported architectures.

## Milestone 2 — friendly management interface

- [x] Prototype AlpCraft Virtual as an Alpine container so a Java server can run without installing the AlpCraft distro.
- [x] Add opt-in host firewall and UPnP port actions behind an operator-run CLI with exact typed confirmation.
- [x] Let the Java mod stage a fixed Java TCP 25565 request in AlpCraft Virtual's shared data volume; host approval remains separate and local.
- [ ] Extend host approval beyond the narrow shared-volume handoff; no general network API or native-distro integration yet.
- [ ] Test port rules across Docker/Podman, UFW/firewalld, and supported routers; document limitations.
- [ ] Evaluate a small local web UI or terminal UI with authentication and a minimal attack surface.
- [ ] Support multiple isolated server instances and clear per-server resource limits.
- [ ] Make software/version choices transparent and let the operator supply trusted server artifacts.

## Milestone 3 — distribution images

- [ ] Choose a reproducible Alpine image-build approach and supported release/architectures.
- [ ] Build and test a minimal bootable image in CI.
- [ ] Publish checksums, signatures, upgrade guidance, and recovery instructions.

## AlpCraft Companion mod (prototype) — PAUSED

Development is paused at the user's request while priority shifts to testing and improving the AlpCraft operating system. Do not treat unchecked mod validation tasks as actively in progress.

- [x] Prototype a server-side Fabric 1.21.1 mod with original AlpCraft control blocks, creative inventory entries, and an operator kit command.
- [x] Prototype a separate Bedrock behavior/resource add-on with matching Creative blocks and native allowlist controls.
- [x] Add Java operator-only private/public whitelist controls and friend invite/revoke commands.
- [x] Pass the Java Fabric/Gradle CI build and static Bedrock pack/package validation.
- [ ] Validate the Bedrock pack in a game/BDS and test interactions on disposable servers.
- [ ] Add a guided in-game configuration screen and clearer server status.
- [x] Keep host lifecycle and network exposure explicit: in-game requests are fixed to Java TCP 25565 and require an out-of-game host approval; no silent router/firewall change.
- [x] Prototype separate Ubuntu-container Bedrock Dedicated Server runtime from a user-supplied official ZIP, install/activate companion packs, and add current NetherNet TCP 19132 host/router rules (outbound UDP remains the normal default).
- [ ] Verify Bedrock Dedicated Server startup/add-on interactions in-game and test LAN/internet joining across supported clients.

Milestones are goals, not promises. There is no tested public release ISO or mod JAR yet.
