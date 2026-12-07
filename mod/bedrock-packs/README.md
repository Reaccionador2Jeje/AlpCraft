# AlpCraft Companion for Bedrock (add-on prototype)

This is a separate Bedrock behavior/resource pack, **not a Fabric JAR**. It adds the same three original AlpCraft blocks to the Creative inventory without recipes; this requires the add-on to be enabled on the Bedrock world/server. For a no-crafting grant on a cheats-enabled world, `/function alpcraft/kit` gives the full set to the command executor. The Private Anchor and Public Beacon run Bedrock Dedicated Server's native `/allowlist on` and `/allowlist off` commands when an operator interacts with them; the Console displays the allowlist invite/revoke commands.

Target: Bedrock 1.21.80+ with behavior packs and the stable `@minecraft/server` 2.0.0 scripting module. This pack is a prototype and still needs an in-game Bedrock Dedicated Server test; do not treat JSON validation as proof the pack loads or that every hosting setup supports Script API.

On Bedrock Dedicated Server, install and enable both packs for the world. The allowlist controls entry to that Bedrock server; public mode does not configure firewall/router ports or make the server reachable from the internet. The official BDS runtime is a separate server from the Java server used by AlpCraft's current OpenRC manager, so unified Bedrock hosting in AlpCraft remains future integration work.

Build the importable pack with `sh build-addon.sh`; the `.mcaddon` is created under `build/`.
