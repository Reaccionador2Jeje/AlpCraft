# Roadmap

## Milestone 0 — repository foundation (in progress)

- [x] Create public project repository and document scope.
- [x] Add an Alpine/OpenRC server setup prototype.
- [x] Add CI syntax/lint checks and an Alpine EULA-refusal test.
- [ ] Validate a complete accepted-EULA installation in a clean Alpine VM.

## Milestone 1 — usable server appliance

- [ ] Guided first-boot setup with clear networking and storage choices.
- [ ] Safe controls for starting, stopping, updating, backups, and restoring a server.
- [ ] Resource and disk-space checks before starting a server.
- [ ] Document secure remote administration, firewall choices, and supported architectures.

## Milestone 2 — friendly management interface

- [ ] Evaluate a small local web UI or terminal UI with authentication and a minimal attack surface.
- [ ] Support multiple isolated server instances and clear per-server resource limits.
- [ ] Make software/version choices transparent and let the operator supply trusted server artifacts.

## Milestone 3 — distribution images

- [ ] Choose a reproducible Alpine image-build approach and supported release/architectures.
- [ ] Build and test a minimal bootable image in CI.
- [ ] Publish checksums, signatures, upgrade guidance, and recovery instructions.

Milestones are goals, not promises; no ISO or release artifact exists yet.
