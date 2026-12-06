# Replacing Alpine's installer safely

## Current implementation

`installer/setup-alpine` is an AlpCraft-branded, full-screen entry point. It adds a welcome/safety screen, then delegates to Alpine's own installer with every original argument unchanged. Alpine continues to handle keyboard, network, root password, timezone, user, SSH, disk selection, encryption, partitioning, bootloader, and its final erase confirmation. If the operator cancels the AlpCraft screen, no disk operation runs.

The ISO profile exposes the wrapper at `/usr/local/sbin/setup-alpine` and prepends that directory in interactive-shell startup; the untouched Alpine command remains `/sbin/setup-alpine` for direct recovery. The separate `installer/install-wrapper.sh STAGED_ROOT` helper is a more invasive route for image builders: it preserves the packaged `/sbin/setup-alpine` as `/sbin/setup-alpine.alpine` and installs the AlpCraft entry point at `/sbin/setup-alpine`. It refuses to guess if the official installer is missing. `installer/restore-alpine-installer.sh STAGED_ROOT` restores the preserved command. These staging scripts are for an image build root, **not for an existing user's running operating system**.

## Image integration

The future image build must:

1. Start from an Alpine image/root filesystem that includes `alpine-conf` and its official setup scripts.
2. Include `dialog`, the AlpCraft first-boot wizard and manager, the service definition, and the original AlpCraft SVG wallpaper.
3. Run `installer/install-wrapper.sh` against the staged root filesystem before producing the ISO/image.
4. Set an explicit one-shot first-boot mechanism in the image build, with safe retry/cancel behaviour; don't run it from the temporary installer shell.
5. Boot-test the image in UEFI and BIOS VMs, verify the official installer is preserved and callable, exercise cancel paths, and test an installation to a disposable virtual disk before publishing.

The current wrapper does **not** yet create a custom ISO, add extra controls to Alpine's partitioner, or automatically invoke the Xfce/server wizard in the installed target. Those need an image-level first-boot design and full VM tests. The optional setup wizard currently runs after Alpine is installed and booted. This limitation is intentional: the stock `setup-alpine` process hands disk setup to `setup-disk`, which formats, installs and unmounts the target before returning. Blindly installing extras into the live environment would not reliably configure the system on disk.

## Safety contract

- Never erase or partition disks from AlpCraft's welcome screen.
- Keep Alpine's own disk selection and destructive-operation confirmation in the flow.
- Preserve the official installer as `setup-alpine.alpine` in the image and keep a restore script.
- Don't silently choose a disk, encryption mode, root password, or accept the Minecraft EULA.
- Do not label the wrapper a complete independent installer or release ISO until the image integration and VM tests above pass.
