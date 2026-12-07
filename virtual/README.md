# AlpCraft Virtual — portable Java and Bedrock runtimes

Run Minecraft servers without installing the AlpCraft Linux distribution. Docker or Podman is required. Java runs in an Alpine container; Bedrock Dedicated Server runs in its own Ubuntu 22.04 container because Ubuntu is the only officially supported Linux distribution for BDS. These are containers, not full hardware-emulated VMs.

## Java edition

1. Read the Minecraft EULA and obtain a compatible server JAR yourself. For the AlpCraft Java mod, use a compatible Fabric server launcher.
2. Stage it with `python3 virtual/alpcraft-virtual.py init --jar /path/to/server.jar`. Add `--mod-jar /path/to/alpcraft-companion.jar` to install the Fabric mod. The tool asks you to type `YES` after reviewing the EULA. Vanilla JARs do not load Fabric mods.
3. Run `python3 virtual/alpcraft-virtual.py start`; default bind is `127.0.0.1:25565/tcp`. Use `status`, `logs`, and `stop` to manage it.

## Bedrock Edition

1. Download the official Linux Bedrock Dedicated Server ZIP yourself from [Minecraft's server download page](https://www.minecraft.net/en-us/download/server/bedrock). The current BDS Linux build is for Ubuntu x86-64; this container does not support ARM binaries.
2. Run `python3 virtual/alpcraft-bedrock.py init --zip /path/to/official-bedrock-server.zip`. Review and accept the applicable license terms by typing `YES`. AlpCraft stages only the ZIP you supplied; it does not download or redistribute the proprietary BDS binary. It installs the Bedrock behavior/resource packs and activates them for the default world.
3. Run `python3 virtual/alpcraft-bedrock.py start`. Default bind is `127.0.0.1:19132/tcp`. Manage it with `status`, `logs`, `console`, and `stop`. In `console`, bootstrap a trusted admin with `allowlist add "YourGamertag"`, then `op "YourGamertag"`; log in from a compatible Bedrock client and use `/allowlist add "FriendGamertag"` for each friend. If the Gamertag has spaces, keep the quotes. The allowlist must include you too when it is enabled.

BDS is a separate container from Java: it has separate world/config data and needs its own start/stop commands. The default server config uses `transport=nethernet`, `online-mode=true`, and `allow-list=true`. BDS does **not** use Java's `eula.txt`; AlpCraft records the owner's explicit license confirmation separately.

## Playing together: LAN, invited friends, or public

- **Same Wi-Fi/LAN:** stop the server and deliberately recreate it bound to the host's private LAN IP (for example `192.168.1.25`, replaced with the actual host address). Allow only TCP 19132 through the host firewall. Give friends that private IP and port 19132. No router port-forward is needed for players on the same LAN.
- **Friends outside your home / internet server:** the host must be bound beyond loopback, the host firewall and router must allow/forward the needed traffic, and the host needs a publicly reachable address. For current Bedrock `nethernet`, the server uses **TCP 19132** for the connection/signaling handshake; gameplay uses outbound UDP and return traffic. [Minecraft's current setup guide](https://help.minecraft.net/hc/en-us/articles/49914677714957-How-to-Set-Up-a-Minecraft-Bedrock-Edition-Server) says not to set or forward a fixed UDP range for ordinary home networks. For restrictive NAT/firewall setups, configure `server-udp-ports` and the matching rules deliberately; AlpCraft does not guess or open a UDP range.
- **Private vs public access:** the allowlist is separate from network reachability. Keep it on and add friends by exact Xbox Gamertag for a private server. The Bedrock Private Anchor runs `/allowlist on`; Public Beacon runs `/allowlist off`. Public mode lets any player who can reach the address attempt to join; it does not create a router mapping. Keep `online-mode=true` and grant operator only to people you trust.

To deliberately bind Bedrock only on your host's private LAN address (replace this sample with that address), stop the container and run:

```sh
python3 virtual/alpcraft-bedrock.py start --bind 192.168.1.25 --confirm-network-exposure --recreate
```

The command requires a separate `RECREATE alpcraft-bedrock` confirmation and preserves `virtual/bedrock/data/`. For LAN-only access, do not configure the router. If the host firewall is active and you administer it, run:

```sh
python3 virtual/alpcraft-virtual.py network open bedrock --firewall
```

For internet access, first bind to all host IPv4 interfaces (after stopping the container), using `python3 virtual/alpcraft-bedrock.py start --bind 0.0.0.0 --confirm-network-exposure --recreate`. Then forward **TCP 19132** from the router to the host's reserved/private LAN IP and either configure that rule yourself or request a UPnP mapping with separate host approval:

```sh
python3 virtual/alpcraft-virtual.py network open bedrock --firewall --router-upnp
```

The command only works while the Bedrock container is running and published beyond loopback. Each requested system asks for exact confirmation. UPnP is optional, depends on the router, and this prototype does not automatically remove mappings later. Don't open a port on networks you don't administer. If your ISP uses CGNAT or blocks inbound connections, router forwarding may not work; a public IPv4/VPS or appropriately configured relay may be needed.

Java uses **TCP 25565**, not Bedrock's port. `network plan java|bedrock` only prints a plan. Java public mode can stage a fixed request for the host owner; Bedrock blocks cannot access the host filesystem, so its host networking must be explicitly run from the host CLI. No Minecraft interaction silently changes the host firewall or router.

## Network safeguards and limitations

- Host binds are loopback-only by default; public/LAN binding requires an explicit option and confirmation.
- Host firewall support is best-effort for active UFW or firewalld. Docker publishing can interact with firewall rules, including UFW; verify the actual host firewall state and test reachability from another network. A successful CLI command is not proof that the server is reachable from the internet.
- Only the fixed Java TCP 25565 and Bedrock TCP 19132 profiles are supported automatically. A restrictive Bedrock UDP allocation range needs manual configuration on the server and network.
- Automatic close is disabled so AlpCraft cannot remove a rule that may predate it. Remove only the AlpCraft-created firewall/router mapping using the host/router UI.
- Bedrock pack installation and container packaging are CI/static checks, not proof of a real BDS launch or in-game compatibility. Test in a disposable world and back it up before updates.
- The BDS download is proprietary and licensed by its publisher; the user supplies the official ZIP. The runtime does not update itself; back up `virtual/bedrock/data/` and install a new supported server package deliberately.
