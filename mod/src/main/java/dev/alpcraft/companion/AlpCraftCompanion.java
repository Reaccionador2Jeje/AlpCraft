package dev.alpcraft.companion;

import com.mojang.brigadier.arguments.StringArgumentType;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.fabricmc.fabric.api.event.player.UseBlockCallback;
import net.fabricmc.fabric.api.itemgroup.v1.ItemGroupEvents;
import net.minecraft.block.AbstractBlock;
import net.minecraft.block.Block;
import net.minecraft.block.Blocks;
import net.minecraft.block.entity.BlockEntity;
import net.minecraft.item.BlockItem;
import net.minecraft.item.Item;
import net.minecraft.item.ItemGroups;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.server.command.CommandManager;
import net.minecraft.server.command.ServerCommandSource;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.text.Text;
import net.minecraft.util.ActionResult;
import net.minecraft.util.Identifier;
import net.minecraft.util.hit.BlockHitResult;
import net.minecraft.util.math.BlockPos;
import net.minecraft.world.World;
import net.minecraft.block.BlockState;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.util.Hand;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public final class AlpCraftCompanion implements ModInitializer {
    public static final String MOD_ID = "alpcraft_companion";
    private static final Logger LOGGER = LoggerFactory.getLogger(MOD_ID);

    public static final Block COMMAND_CONSOLE = registerBlock("command_console");
    public static final Block PRIVATE_ANCHOR = registerBlock("private_anchor");
    public static final Block PUBLIC_BEACON = registerBlock("public_beacon");

    private static Block registerBlock(String path) {
        Identifier id = Identifier.of(MOD_ID, path);
        Block block = Registry.register(Registries.BLOCK, id,
                new Block(AbstractBlock.Settings.copy(Blocks.IRON_BLOCK).strength(3.5F)));
        Registry.register(Registries.ITEM, id, new BlockItem(block, new Item.Settings()));
        return block;
    }

    @Override
    public void onInitialize() {
        registerCommands();
        registerCreativeInventory();
        registerBlockInteractions();
        LOGGER.info("AlpCraft Companion loaded: private/public access controls are ready.");
    }

    private static void registerCommands() {
        CommandRegistrationCallback.EVENT.register((dispatcher, registryAccess, environment) ->
                dispatcher.register(CommandManager.literal("alpcraft")
                        .requires(source -> source.hasPermissionLevel(2))
                        .then(CommandManager.literal("private")
                                .executes(context -> runVanilla(context.getSource(), "whitelist on")))
                        .then(CommandManager.literal("public")
                                .executes(context -> runVanilla(context.getSource(), "whitelist off")))
                        .then(CommandManager.literal("invite")
                                .then(CommandManager.argument("player", StringArgumentType.word())
                                        .executes(context -> runVanilla(context.getSource(),
                                                "whitelist add " + StringArgumentType.getString(context, "player")))))
                        .then(CommandManager.literal("revoke")
                                .then(CommandManager.argument("player", StringArgumentType.word())
                                        .executes(context -> runVanilla(context.getSource(),
                                                "whitelist remove " + StringArgumentType.getString(context, "player")))))
                        .then(CommandManager.literal("invites")
                                .executes(context -> runVanilla(context.getSource(), "whitelist list")))
                        .then(CommandManager.literal("kit")
                                .then(CommandManager.argument("player", StringArgumentType.word())
                                        .executes(context -> {
                                            String player = StringArgumentType.getString(context, "player");
                                            ServerCommandSource source = context.getSource();
                                            runVanilla(source, "give " + player + " alpcraft_companion:command_console");
                                            runVanilla(source, "give " + player + " alpcraft_companion:private_anchor");
                                            runVanilla(source, "give " + player + " alpcraft_companion:public_beacon");
                                            return 1;
                                        })))
                        .then(CommandManager.literal("help").executes(context -> {
                            ServerCommandSource source = context.getSource();
                            source.sendFeedback(() -> Text.literal(
                                    "AlpCraft: /alpcraft private | public | invite <player> | revoke <player> | invites | kit <player>"), false);
                            source.sendFeedback(() -> Text.literal(
                                    "Public mode disables the whitelist. Only use it when you intend anyone who can reach the server to join."), false);
                            return 1;
                        }))));
    }

    private static int runVanilla(ServerCommandSource source, String command) {
        source.getServer().getCommandManager().executeWithPrefix(source, command);
        return 1;
    }

    private static void registerCreativeInventory() {
        ItemGroupEvents.modifyEntriesEvent(ItemGroups.FUNCTIONAL).register(entries -> {
            entries.add(COMMAND_CONSOLE);
            entries.add(PRIVATE_ANCHOR);
            entries.add(PUBLIC_BEACON);
        });
    }

    private static void registerBlockInteractions() {
        UseBlockCallback.EVENT.register((PlayerEntity player, World world, Hand hand, BlockHitResult hit) -> {
            BlockState state = world.getBlockState(hit.getBlockPos());
            if (state.getBlock() != COMMAND_CONSOLE && state.getBlock() != PRIVATE_ANCHOR && state.getBlock() != PUBLIC_BEACON) {
                return ActionResult.PASS;
            }
            // Return success on the client so the authoritative action is handled once on the server.
            if (world.isClient) return ActionResult.SUCCESS;
            if (!(player instanceof ServerPlayerEntity serverPlayer)) return ActionResult.FAIL;

            ServerCommandSource source = serverPlayer.getCommandSource();
            if (!source.hasPermissionLevel(2)) {
                serverPlayer.sendMessage(Text.literal("Only server operators can use AlpCraft controls."), true);
                return ActionResult.FAIL;
            }
            if (state.getBlock() == COMMAND_CONSOLE) {
                serverPlayer.sendMessage(Text.literal(
                        "AlpCraft controls: /alpcraft private, /alpcraft public, /alpcraft invite <player>, /alpcraft revoke <player>, /alpcraft kit <player>"), false);
            } else if (state.getBlock() == PRIVATE_ANCHOR) {
                runVanilla(source, "whitelist on");
                serverPlayer.sendMessage(Text.literal("Private access enabled: only whitelisted players can join."), true);
            } else if (state.getBlock() == PUBLIC_BEACON) {
                runVanilla(source, "whitelist off");
                serverPlayer.sendMessage(Text.literal(
                        "Whitelist disabled. Anyone able to reach this server may try to join; check your network exposure."), true);
            }
            return ActionResult.SUCCESS;
        });
    }
}
