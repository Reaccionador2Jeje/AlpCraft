# Prototype architecture

The current prototype installs onto an existing Alpine Linux system. It is not an image builder.

- `scripts/setup-server.sh` installs the Java runtime through `apk`, creates a dedicated service account, installs a user-provided server JAR, writes an explicit EULA choice, and installs the `alpcraft` command-line manager.
- `conf/alpcraft.conf.example` documents the service configuration.
- `openrc/alpcraft` runs the Java process through OpenRC as the unprivileged service account.
- Persistent world and configuration files live under `/var/lib/alpcraft`; logs go to `/var/log/alpcraft`.

The next design step is to separate server lifecycle management from the base OS build. Network exposure should remain an operator decision; this prototype does not open ports or configure a firewall.
