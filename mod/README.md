# AlpCraft Companion (prototype)

A server-side Fabric mod companion for AlpCraft. It adds an in-world control suite and operator commands for switching a Java server between invited-friends access and open-whitelist access.

## First playable slice

- **AlpCraft Command Console**: right-click for the operator command cheat sheet.
- **Private Access Anchor**: enables Minecraft's native whitelist.
- **Public Access Beacon**: disables the whitelist; the block warns that anyone who can reach the server may try to join.
- **Operator commands**: `/alpcraft private`, `/alpcraft public`, `/alpcraft network request`, `/alpcraft invite <player>`, `/alpcraft revoke <player>`, `/alpcraft invites`, and `/alpcraft kit <player>` to grant the three control blocks without crafting.
- On AlpCraft Virtual, when the server is a compatible Fabric launcher with this mod installed, public mode writes a fixed Java TCP 25565 request into the shared data directory; the host owner can inspect it with `network pending` and apply selected changes only via `network approve java --firewall --router-upnp`, with separate typed confirmations. The request expires after 15 minutes and approval is rejected unless the server container is running with a non-loopback bind. This does not give the game mod router credentials or host privileges.
- The three blocks are listed in Java's Functional creative tab at no crafting cost. Operators can also use `/alpcraft kit <player>` to give the suite directly.
- Every control action and command requires operator permission level 2. Invite and revoke delegate to Minecraft's own whitelist commands rather than maintaining a second access-control list.
- Original small voxel-style block textures are included; the project does not use Minecraft's official artwork.

This is an initial functional prototype, not yet a polished menu or complete server-management suite. The Java edition targets **Minecraft Java 1.21.1**, Fabric Loader, Fabric API, and Java 21. Install it on the server; players do not need the mod to join. The separate Bedrock add-on targets Bedrock 1.21.80+ and is a behavior/resource pack, not a Java mod; Bedrock's official dedicated server is not yet integrated into AlpCraft's Alpine host service.

## Build

```sh
sh gradlew build
```

The distributable JAR is created under `build/libs/`. A CI workflow builds the mod on Java 21. The first build must pass before treating the JAR as tested or distributing it.

## Important network boundary

The mod controls Minecraft's whitelist only. **Public mode does not publish the server to the internet.** Router/firewall changes and process lifecycle belong to the host supervisor, not the game mod. The new [AlpCraft Virtual host CLI](../virtual/README.md) can run the Java server without installing the AlpCraft distro and can request selected firewall/UPnP changes after local confirmation. Private mode is the recommended default; keep online authentication enabled on any server reachable by other people.

The current handoff is a fixed request file in the Virtual runtime's shared `/data` volume—not a general authenticated network API. It supports only the Java port profile and only works when using AlpCraft Virtual. Native AlpCraft installations and Bedrock still require their host-side setup; extending the control plane safely is future work. In-game block use never silently changes router or host-firewall state.

## Project independence

AlpCraft Companion is an independent community project, not affiliated with Mojang or Microsoft. Minecraft is a trademark of Microsoft Corporation. No game files are distributed here.
