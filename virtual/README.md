# AlpCraft Virtual — portable Java server runtime (prototype)

This runs the AlpCraft-managed Java server in an Alpine Linux container. You do **not** need to install the AlpCraft distribution; only Docker Engine/Desktop or Podman is needed on a supported Linux/macOS/WSL host. It is a container, not a full hardware-emulated VM. The `virtual` folder keeps the launcher, container recipe and persistent world data together.

## First setup

1. Read the Minecraft EULA at https://aka.ms/MinecraftEULA. Get a server JAR from its official publisher yourself; AlpCraft does not download or include it.
2. From a checkout of this repository, run `python3 virtual/alpcraft-virtual.py init --jar /path/to/your/server.jar`. Read the EULA and type `YES` only if you agree. The JAR is copied to `virtual/data/server.jar` and the EULA acceptance is recorded there. To use AlpCraft's Java mod, use a compatible Fabric server launcher and add `--mod-jar /path/to/alpcraft-companion.jar`; it is staged under `virtual/data/mods/`. A vanilla server JAR will not load a Fabric mod.
3. Run `python3 virtual/alpcraft-virtual.py start`. First run builds a small Alpine image and launches the server with persistent data.
4. By default, the game port is bound to `127.0.0.1:25565/tcp` only. Check with `status`; use `logs` and `stop` as needed.

Persistent world data is under `virtual/data/`. Back it up before changing server versions. Do not delete that directory to upgrade the container image.

## Networking and safety

`network plan java` only prints the plan. The normal launch binds only to `127.0.0.1`, so it is local-only. If you intentionally want LAN/public reachability, launch with `start --bind 0.0.0.0 --confirm-network-exposure`; a separate firewall/router opening still requires exact typed confirmation:

- `python3 virtual/alpcraft-virtual.py network open java --firewall` can add TCP 25565 to an active UFW or firewalld host firewall.
- `python3 virtual/alpcraft-virtual.py network open java --router-upnp` can request a one-hour TCP 25565 mapping from a UPnP-enabled router using the separately installed `upnpc` utility.
- Both flags can be combined, but each prompts separately. Automated close is intentionally disabled because AlpCraft cannot safely know whether a matching rule predated it; remove only the specific rule/mapping in your firewall/router UI. UPnP mappings AlpCraft requests are leased for one hour.

The server container must also be bound to an appropriate host address before other machines can connect. For a pending in-game request, inspect it with `python3 virtual/alpcraft-virtual.py network pending java`. Stop the running container, then recreate it with `python3 virtual/alpcraft-virtual.py start --bind 0.0.0.0 --confirm-network-exposure --recreate`; this requires a second exact confirmation and preserves `virtual/data/`. The host owner can then approve firewall/router changes only while the Java container is running and already bound to a non-loopback address. Requests expire after 15 minutes. Automated close is deliberately disabled so the CLI cannot remove a pre-existing rule; remove an AlpCraft-created rule manually from its firewall/router UI. Loopback-only is deliberately the default. Router/firewall changes are broad reachability changes; use only on systems and networks you administer. UPnP depends on router support, may be disabled, and does not guarantee internet reachability. Docker port publishing can bypass or interact unexpectedly with host firewall tooling (including UFW); treat firewall commands as best-effort and verify actual exposure using the host firewall/router status and an external reachability test. Keep online authentication enabled, and do not treat a successful command as proof of a secure public server.

The Java mod itself does not get direct router or host-firewall privileges. When the Fabric server is launched by AlpCraft Virtual, the Public Beacon writes a fixed request file into the shared data volume. The host owner can inspect it with `python3 virtual/alpcraft-virtual.py network pending java`, then approve selected network changes with `python3 virtual/alpcraft-virtual.py network approve java --firewall --router-upnp`; the CLI asks separately before touching each system. This is a narrow shared-file handoff, not a general network API, and no change happens merely because a player taps a block.

## Limits

- Java server runtime only; the current AlpCraft OpenRC installer/service remains a separate native-Alpine path.
- Bedrock add-on is a separate prototype; this container does not run Bedrock Dedicated Server.
- No arbitrary shell execution, automatic router port discovery, or automatic opening on server start.
- For a public server, review the Minecraft EULA, server software terms, authentication settings, backups, and network exposure yourself.
