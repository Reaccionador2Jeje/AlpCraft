# AlpCraft Companion for Bedrock

This is a Bedrock behavior/resource add-on, not a Java Fabric mod. It adds the three AlpCraft control blocks and native Bedrock allowlist controls. The Public Beacon turns the allowlist off; this makes the game server unfiltered, but does not itself publish the host to the internet or change a firewall/router.

For portable Bedrock hosting without installing the AlpCraft distro, use `virtual/alpcraft-bedrock.py` with the official Bedrock Dedicated Server Linux ZIP that you download yourself. It runs BDS in its own Ubuntu 22.04 container (Ubuntu is the only officially supported Linux distribution for BDS) and stages/enables these packs for the default AlpCraft world. Do not use the Java container or Java's TCP 25565 for Bedrock.

For current Bedrock NetherNet servers, **TCP 19132** is the connection/signaling port. Gameplay uses outbound UDP; the official current guide says a fixed UDP port range generally should not be set or forwarded for ordinary home networks. The runtime sets `transport=nethernet` and publishes TCP 19132. A restrictive network can require an explicitly configured UDP allocation range; that is not auto-opened by AlpCraft and must be configured on both BDS and the network deliberately.

- **Friends on the same LAN:** bind the server to the host's LAN address (not loopback), allow TCP 19132 on the host firewall, then give friends that host's private LAN IP and port 19132. Keep the router untouched.
- **Friends over the internet / public server:** bind beyond loopback, allow inbound TCP 19132 through the host firewall, and forward router TCP 19132 to the host's reserved LAN IP. The network must also allow outbound UDP and its return traffic. Then share the public IP and port 19132. UPnP is optional and only works if the router supports/allows it; it does not bypass CGNAT or ISP filtering.

The add-on starts with the allowlist enabled. Add each friend's exact Xbox Gamertag from the server console (`allowlist add "Gamertag"`) or use the Private Anchor. Use Public Beacon only when you deliberately intend anyone who can reach the server to attempt entry. Keep `online-mode=true`; grant operator only to people you trust. Friends must be on a Bedrock client version compatible with the BDS version.

The Microsoft guide says BDS does not use Java's `eula.txt`; AlpCraft asks for explicit confirmation of the applicable Minecraft license terms and records that confirmation separately. The runtime uses the user-supplied official server ZIP and does not download or redistribute it.

This is still a prototype: successful build/pack checks are not a full in-game/BDS interoperability test. See `virtual/README.md` for commands and network safeguards.
