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
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.time.Instant;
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
                                .executes(context -> {
                                    ServerCommandSource source = context.getSource();
                                    runVanilla(source, "whitelist on");
                                    clearNetworkRequest();
                                    source.sendFeedback(() -> Text.literal("Private access enabled. Any existing router/firewall opening is not changed."), false);
                                    return 1;
                                }))
                        .then(CommandManager.literal("public")
                                .executes(context -> {
                                    ServerCommandSource source = context.getSource();
                                    runVanilla(source, "whitelist off");
                                    queueNetworkRequest(source);
                                    return 1;
                                }))
                        .then(CommandManager.literal("network")
                                .then(CommandManager.literal("request")
                                        .executes(context -> {
                                            queueNetworkRequest(context.getSource());
                                            return 1;
                                        })))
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
                                    "AlpCraft: /alpcraft private | public | network request | invite <player> | revoke <player> | invites | kit <player>"), false);
                            source.sendFeedback(() -> Text.literal(
                                    "Public mode disables the whitelist and stages a fixed Java TCP 25565 request. A host administrator must separately approve network exposure."), false);
                            return 1;
                        }))));
    }

    private static void queueNetworkRequest(ServerCommandSource source) {
        try {
            Path request = Path.of(System.getProperty("user.dir"), "alpcraft-network-request.json");
            Path temporary = request.resolveSibling("alpcraft-network-request.json.tmp");
            String json = "{\"request\":\"open-java-port\",\"port\":25565,\"protocol\":\"tcp\",\"created_utc\":\"" + Instant.now() + "\"}\n";
            Files.writeString(temporary, json);
            try {
                Files.move(temporary, request, StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING);
            } catch (java.nio.file.AtomicMoveNotSupportedException ignored) {
                Files.move(temporary, request, StandardCopyOption.REPLACE_EXISTING);
            }
            source.sendFeedback(() -> Text.literal("Public mode requested. Host action is still pending: run the AlpCraft Virtual host CLI network approve java --firewall --router-upnp and confirm each change there."), false);
        } catch (Exception exception) {
            LOGGER.error("Could not queue the local host-network approval request", exception);
            source.sendFeedback(() -> Text.literal("Public mode is on, but the host network request could not be saved. No router/firewall change was made."), false);
        }
    }

    private static void clearNetworkRequest() {
        try {
            Files.deleteIfExists(Path.of(System.getProperty("user.dir"), "alpcraft-network-request.json"));
            Files.deleteIfExists(Path.of(System.getProperty("user.dir"), "alpcraft-network-request.json.tmp"));
        } catch (Exception exception) {
            LOGGER.warn("Could not clear pending host-network request", exception);
        }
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
                clearNetworkRequest();
                serverPlayer.sendMessage(Text.literal("Private access enabled: only whitelisted players can join. Existing router/firewall openings are unchanged."), true);
            } else if (state.getBlock() == PUBLIC_BEACON) {
                runVanilla(source, "whitelist off");
                queueNetworkRequest(source);
                serverPlayer.sendMessage(Text.literal(
                        "Whitelist disabled. Host firewall/router changes still need separate local approval."), true);
            }
            return ActionResult.SUCCESS;
        });
    }
}
