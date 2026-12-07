# AlpCraft Companion (prototype)

A server-side Fabric mod companion for AlpCraft. It adds an in-world control suite and operator commands for switching a Java server between invited-friends access and open-whitelist access.

## First playable slice

- **AlpCraft Command Console**: right-click for the operator command cheat sheet.
- **Private Access Anchor**: enables Minecraft's native whitelist.
- **Public Access Beacon**: disables the whitelist; the block warns that anyone who can reach the server may try to join.
- **Operator commands**: `/alpcraft private`, `/alpcraft public`, `/alpcraft invite <player>`, `/alpcraft revoke <player>`, `/alpcraft invites`, and `/alpcraft kit <player>` to grant the three control blocks without crafting.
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

The mod controls Minecraft's whitelist only. **Public mode does not publish the server to the internet, configure a router, open a firewall port, or create a DNS address.** Those are host/network tasks and should be configured deliberately. Private mode is the recommended default for playing with friends; invite each account by name. Keep online authentication enabled on any server reachable by other people.

The running mod also cannot start or stop its own server process. Use AlpCraft's host-side `alpcraft start|stop|restart` controls for process lifecycle. Planned follow-ups include a guided in-game status/setup screen and additional safe controls, while host networking and lifecycle remain explicit host-side actions.

## Project independence

AlpCraft Companion is an independent community project, not affiliated with Mojang or Microsoft. Minecraft is a trademark of Microsoft Corporation. No game files are distributed here.
