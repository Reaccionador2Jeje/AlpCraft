import { system } from "@minecraft/server";

function registerAccessComponent(registry, id, command, successMessage) {
  registry.registerCustomComponent(id, {
    onPlayerInteract(event) {
      const player = event.player;
      if (!player) return;
      try {
        // Bedrock checks the interacting player's command permission. This
        // prevents a normal member from changing the dedicated server allowlist.
        player.runCommand(command);
        player.sendMessage(`§a${successMessage}`);
      } catch (error) {
        player.sendMessage("§cAlpCraft controls require Bedrock Dedicated Server operator permission.");
      }
    }
  });
}

system.beforeEvents.startup.subscribe(({ blockComponentRegistry }) => {
  registerAccessComponent(
    blockComponentRegistry,
    "alpcraft:private_anchor",
    "allowlist on",
    "Private access enabled: only allowlisted players can join."
  );
  registerAccessComponent(
    blockComponentRegistry,
    "alpcraft:public_beacon",
    "allowlist off",
    "Allowlist disabled. Anyone able to reach this server may try to join; host/router TCP 19132 still needs setup."
  );
  blockComponentRegistry.registerCustomComponent("alpcraft:command_console", {
    onPlayerInteract(event) {
      const player = event.player;
      if (!player) return;
      player.sendMessage("§bAlpCraft Bedrock server controls:");
      player.sendMessage("§f/allowlist on   §7private mode");
      player.sendMessage("§f/allowlist off  §7public mode");
      player.sendMessage("§f/allowlist add <Gamertag>");
      player.sendMessage("§f/allowlist remove <Gamertag>");
      player.sendMessage("§f/function alpcraft/kit  §7gives the free block set (cheats/operator required)");
      player.sendMessage("§6Internet play also needs host/router TCP 19132; gameplay uses outbound UDP. On the host: alpcraft-virtual network open bedrock --firewall --router-upnp");
    }
  });
});
