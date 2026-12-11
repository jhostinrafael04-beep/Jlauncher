package com.example;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.mojang.blaze3d.platform.InputConstants;
import net.fabricmc.api.ClientModInitializer;
import net.minecraft.client.Minecraft;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;

import java.io.File;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.InetAddress;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.HashSet;
import java.util.Set;

public class MiXrayClient implements ClientModInitializer {
    public static volatile boolean xrayActivo = false;
    public static volatile boolean visionNocturnaActiva = false;
    public static final Set<Block> BLOQUES_XRAY_VISIBLES = new HashSet<>();

    private static int contadorTicksPos = 0;
    private static int codigoTeclaX = -1;

    @Override
    public void onInitializeClient() {
        recargarConfigXray();
        Holograma3D.iniciarReceptorUDP();
    }

    private static void recargarConfigXray() {
        Set<String> filtrosActivos = new HashSet<>();
        boolean cargarTodosPorDefecto = true;
        boolean nvPermanente = false;

        try {
            File dirJuego = Minecraft.getInstance().gameDirectory;
            File cfgFile = new File(dirJuego, "xray_config.json");
            if (cfgFile.exists()) {
                String jsonStr = Files.readString(cfgFile.toPath(), StandardCharsets.UTF_8);
                JsonObject cfg = JsonParser.parseString(jsonStr).getAsJsonObject();
                cargarTodosPorDefecto = false;

                if (cfg.has("vision_nocturna")) {
                    nvPermanente = cfg.get("vision_nocturna").getAsBoolean();
                }

                String[] claves = {
                    "diamante", "escombros", "hierro", "oro", "cobre", "redstone",
                    "lapislazuli", "carbon", "esmeralda", "cuarzo", "crudos",
                    "spawners", "obsidiana", "cofres"
                };
                for (String k : claves) {
                    if (!cfg.has(k) || cfg.get(k).getAsBoolean()) {
                        filtrosActivos.add(k);
                    }
                }
            }
        } catch (Exception ignored) {}

        visionNocturnaActiva = nvPermanente;
        BLOQUES_XRAY_VISIBLES.clear();

        for (Block b : BuiltInRegistries.BLOCK) {
            String id = BuiltInRegistries.BLOCK.getKey(b).getPath();

            if (cargarTodosPorDefecto) {
                if (id.contains("ore") || id.contains("debris") || id.contains("raw_")
                    || id.contains("chest") || id.contains("barrel") || id.contains("spawner")
                    || id.equals("obsidian")) {
                    BLOQUES_XRAY_VISIBLES.add(b);
                }
                continue;
            }

            if (filtrosActivos.contains("diamante") && id.contains("diamond_ore")) BLOQUES_XRAY_VISIBLES.add(b);
            else if (filtrosActivos.contains("escombros") && id.contains("ancient_debris")) BLOQUES_XRAY_VISIBLES.add(b);
            else if (filtrosActivos.contains("hierro") && id.contains("iron_ore")) BLOQUES_XRAY_VISIBLES.add(b);
            else if (filtrosActivos.contains("oro") && id.contains("gold_ore")) BLOQUES_XRAY_VISIBLES.add(b);
            else if (filtrosActivos.contains("cobre") && id.contains("copper_ore")) BLOQUES_XRAY_VISIBLES.add(b);
            else if (filtrosActivos.contains("redstone") && id.contains("redstone_ore")) BLOQUES_XRAY_VISIBLES.add(b);
            else if (filtrosActivos.contains("lapislazuli") && id.contains("lapis_ore")) BLOQUES_XRAY_VISIBLES.add(b);
            else if (filtrosActivos.contains("carbon") && id.contains("coal_ore")) BLOQUES_XRAY_VISIBLES.add(b);
            else if (filtrosActivos.contains("esmeralda") && id.contains("emerald_ore")) BLOQUES_XRAY_VISIBLES.add(b);
            else if (filtrosActivos.contains("cuarzo") && id.contains("nether_quartz_ore")) BLOQUES_XRAY_VISIBLES.add(b);
            else if (filtrosActivos.contains("crudos") && id.contains("raw_") && id.contains("block")) BLOQUES_XRAY_VISIBLES.add(b);
            else if (filtrosActivos.contains("spawners") && id.contains("spawner")) BLOQUES_XRAY_VISIBLES.add(b);
            else if (filtrosActivos.contains("obsidiana") && id.equals("obsidian")) BLOQUES_XRAY_VISIBLES.add(b);
            else if (filtrosActivos.contains("cofres") && (id.contains("chest") || id.contains("barrel"))) BLOQUES_XRAY_VISIBLES.add(b);
        }
    }

    private static void recargarChunksCercanos(Minecraft client) {
        int cx = client.player.getBlockX() >> 4;
        int cy = client.player.getBlockY() >> 4;
        int cz = client.player.getBlockZ() >> 4;

        for (int x = cx - 2; x <= cx + 2; x++) {
            for (int z = cz - 2; z <= cz + 2; z++) {
                for (int y = cy - 3; y <= cy + 3; y++) {
                    client.level.setSectionDirtyWithNeighbors(x, y, z);
                }
            }
        }
    }

    public static void alHacerTick(Minecraft client) {
        if (client.getWindow() == null || client.player == null || client.level == null) return;

        // X-Ray: solo activo mientras mantienes presionada la tecla X jugando
        if (codigoTeclaX == -1) {
            codigoTeclaX = InputConstants.getKey("key.keyboard.x").getValue();
        }

        boolean presionandoX = (client.mouseHandler != null && client.mouseHandler.isMouseGrabbed())
                && InputConstants.isKeyDown(codigoTeclaX);
        if (presionandoX != xrayActivo) {
            if (presionandoX) {
                recargarConfigXray();
            }
            xrayActivo = presionandoX;

            if (xrayActivo) {
                client.player.addEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, 999999, 0, false, false));
            } else if (!visionNocturnaActiva) {
                client.player.removeEffect(MobEffects.NIGHT_VISION);
            }

            recargarChunksCercanos(client);
        } else if (visionNocturnaActiva) {
            client.player.forceAddEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, 300, 0, false, false), null);
        }

        // Envío de coordenadas al Launcher por UDP
        contadorTicksPos++;
        if (contadorTicksPos >= 10) {
            contadorTicksPos = 0;
            int px = client.player.getBlockX();
            int py = client.player.getBlockY();
            int pz = client.player.getBlockZ();
            String dim = (client.level.dimension() == Level.NETHER) ? "Nether"
                    : ((client.level.dimension() == Level.END) ? "End" : "Overworld");
            String mensaje = "POS|" + px + "|" + py + "|" + pz + "|" + dim + "|minecraft:plains";
            int puerto = Integer.getInteger("radar.port", 25599);

            new Thread(() -> {
                try (DatagramSocket socket = new DatagramSocket()) {
                    byte[] datos = mensaje.getBytes(StandardCharsets.UTF_8);
                    DatagramPacket paquete = new DatagramPacket(
                        datos, datos.length, InetAddress.getByName("127.0.0.1"), puerto
                    );
                    socket.send(paquete);
                } catch (Exception ignored) {}
            }).start();
        }
    }
}
