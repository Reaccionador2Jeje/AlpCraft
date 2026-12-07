# Building the AlpCraft live installer ISO

The image builder uses Alpine's official `aports/scripts/mkimage.sh` pipeline with a wired-network-first profile: it replaces Alpine's general-purpose package set with `alpine-base`, `alpine-conf`, `dialog`, `dhcpcd`, `network-extras`, and `e2fsprogs`, and overrides the kernel package list to omit the all-hardware `linux-firmware` bundle. The AlpCraft plugin is staged as `mkimg.zz-alpcraft.sh` so Alpine's lexically loaded base/standard plugins cannot overwrite the lean kernel override; the build runs from the plugin directory so mkimage resolves and checks the AlpCraft overlay consistently. CI has regression tests for both conditions. Wireless firmware can be installed on the target system later. Despite the lean general-hardware profile, its latest rebuilt ISO is **272,629,760 bytes (260 MiB)**, so the 200 MiB goal remains unmet; the earlier baseline measured 281,018,368 bytes (about 268 MiB), a reduction of only about 8 MiB. A separate `alpcraftvirt` profile selects Alpine's `linux-virt` kernel for virtual machines. CI measured that ISO at **59,768,832 bytes (57 MiB)**. Its earlier QEMU check only matched the Alpine welcome line; the user reports the ISO does not boot/run OpenRC correctly, so that check was insufficient. A strict serial-console test of the login shell, default OpenRC runlevel and mounted modloop is being added. This profile trades broad physical-device support for a kernel optimized for virtual machines and must not be used as the general-hardware image. Both builds are live installer images, not proof of a completed install to a virtual disk. The older baseline booted in headless QEMU; this current build was blocked by the size gate before QEMU, so it is not yet boot-verified. The official Alpine installer remains at `/sbin/setup-alpine`. AlpCraft's `setup-alpine` is installed at `/usr/local/sbin/setup-alpine` and is put first in the interactive shell `PATH`; use `/sbin/setup-alpine` to bypass the branding layer and reach Alpine directly.

## Build host requirements

Use an Alpine Linux build host with enough free disk space (several GB in the work directory). As root, install the packages from Alpine's custom ISO instructions: `abuild`, `alpine-conf`, `syslinux`, `xorriso`, `squashfs-tools`, `grub`, and `mtools`. The build also uses `git` and `fakeroot`. Create an abuild signing key through Alpine's documented process and set `PACKAGER_PRIVKEY` to the private key path. Do not commit or upload the private key.

## Build in CI

Changes to `image/`, the installer entry point, the serial boot smoke test, or this workflow trigger [the AlpCraft ISO prototype workflow](../.github/workflows/build-iso.yml). It uses a clean Alpine 3.22 container and creates an ephemeral unencrypted signing key only for this test run. The prior QEMU check was too weak: it accepted a kernel/Alpine welcome line without proving that OpenRC and the live root system were usable. The strengthened check logs in through the serial console, verifies the default OpenRC runlevel, checks the modloop service and mount, and only then uploads the ISO plus checksums as a 5-day GitHub Actions artifact. Treat the earlier ISO boot claim as unverified at the userspace level until this stricter run succeeds. The key is not uploaded or reused. A CI artifact is a development build, not a signed release.

## Manual build

From the AlpCraft checkout on that Alpine build host:

```sh
export PACKAGER_PRIVKEY=/root/.abuild/alpine-devel@localhost-*.rsa
ALPINE_VERSION=3.22 ARCH=x86_64 PROFILE=alpcraftvirt OUTDIR="$PWD/out" sh image/build-iso.sh
```

The script checks that it runs on Alpine as root, clones the matching `3.22-stable` aports branch from the Alpine-maintained GitHub mirror unless `APORTS_DIR` is supplied, stages only the AlpCraft profiles into that checkout, and calls `mkimage.sh` with the matching official `v3.22/main` and `v3.22/community` repositories. `PROFILE=alpcraftvirt` builds the 57 MiB VM-only image; omit it or use `PROFILE=alpcraft` for the broader LTS hardware profile (currently 260 MiB). It uses the GitHub mirror because the official GitLab host returned an HTTP 418 from the clean CI builder. `ALPINE_VERSION`, `ALPINE_BRANCH`, `ARCH`, `APORTS_DIR`, `WORKDIR`, and `OUTDIR` can be overridden. The image output and checksum are written to `OUTDIR`.

This currently builds a **live installer ISO prototype**, not an installed AlpCraft server system. It provides the branded `setup-alpine` command in the live shell. The installation itself remains Alpine's native installation. Optional Xfce/server configuration is not yet persisted into the installed target. Do not distribute the ISO until it has booted and completed installation tests in disposable UEFI and BIOS VMs.
