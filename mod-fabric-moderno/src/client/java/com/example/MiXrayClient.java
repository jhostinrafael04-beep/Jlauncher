package com.example;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.mojang.blaze3d.platform.InputConstants;
import net.fabricmc.api.ClientModInitializer;
import net.minecraft.client.Minecraft;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;

import java.net.DatagramPacket;
import net.minecraft.client.Minecraft;
import java.net.DatagramSocket;
import java.net.InetAddress;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.concurrent.CopyOnWriteArrayList;

public class MiXrayClient implements ClientModInitializer {
    public static boolean xrayActivo = false;
    public static boolean visionNocturnaActiva = true;
    public static final Set<Block> BLOQUES_XRAY_VISIBLES = new HashSet<>();

    private static int contadorTicks = 0;
    private static int codigoTeclaX = -1;

    public static class BloqueHolo {
        public final int dx, dy, dz;
        public final String tipo, dir;

        public BloqueHolo(int dx, int dy, int dz, String tipo, String dir) {
            this.dx = dx;
            this.dy = dy;
            this.dz = dz;
            this.tipo = tipo;
            this.dir = dir;
        }
    }

    public static final List<BloqueHolo> bloquesHolograma = new CopyOnWriteArrayList<>();
    public static volatile boolean hologramaVisible = false;
    public static int anclaX = 0, anclaY = 0, anclaZ = 0;

    @Override
    public void onInitializeClient() {
        inicializarBloquesXray();
        iniciarReceptorHologramaUDP();
    }

    private static void inicializarBloquesXray() {
        BLOQUES_XRAY_VISIBLES.clear();
        for (Block b : BuiltInRegistries.BLOCK) {
            String id = BuiltInRegistries.BLOCK.getKey(b).getPath();
            if (id.contains("ore") || id.contains("debris") || id.contains("raw_")
                || id.contains("chest") || id.contains("barrel") || id.contains("spawner")
                || id.equals("obsidian")) {
                BLOQUES_XRAY_VISIBLES.add(b);
            }
        }
    }

    private static void iniciarReceptorHologramaUDP() {
        Thread hilo = new Thread(() -> {
            try (DatagramSocket socket = new DatagramSocket(25600, InetAddress.getByName("127.0.0.1"))) {
                byte[] buffer = new byte[65536];
                while (true) {
                    DatagramPacket paquete = new DatagramPacket(buffer, buffer.length);
                    socket.receive(paquete);
                    String mensaje = new String(paquete.getData(), 0, paquete.getLength(), StandardCharsets.UTF_8).trim();
                    try {
                        JsonObject root = JsonParser.parseString(mensaje).getAsJsonObject();
                        String accion = root.has("accion") ? root.get("accion").getAsString() : "";
                        if ("mostrar".equals(accion)) {
                            JsonObject origen = root.getAsJsonObject("origen");
                            anclaX = origen.get("x").getAsInt();
                            anclaY = origen.get("y").getAsInt();
                            anclaZ = origen.get("z").getAsInt();

                            JsonArray arr = root.getAsJsonArray("bloques");
                            List<BloqueHolo> nuevaLista = new ArrayList<>();
                            for (JsonElement el : arr) {
                                JsonObject b = el.getAsJsonObject();
                                nuevaLista.add(new BloqueHolo(
                                    b.get("x").getAsInt(),
                                    b.get("y").getAsInt(),
                                    b.get("z").getAsInt(),
                                    b.get("b").getAsString(),
                                    b.has("d") ? b.get("d").getAsString() : ""
                                ));
                            }
                            bloquesHolograma.clear();
                            bloquesHolograma.addAll(nuevaLista);
                            hologramaVisible = true;
                        } else if ("ocultar".equals(accion)) {
                            hologramaVisible = false;
                            bloquesHolograma.clear();
                        }
                    } catch (Exception ignored) {}
                }
            } catch (Exception ignored) {}
        });
        hilo.setDaemon(true);
        hilo.setName("MiXray-HologramaUDP");
        hilo.start();
    }

    private static void proyectarHologramaEnTick(Minecraft client) {
        if (!hologramaVisible || bloquesHolograma.isEmpty() || client.level == null || client.player == null) {
            return;
        }

        int indexCiclo = (int) (System.currentTimeMillis() / 120) % bloquesHolograma.size();
        BloqueHolo b = bloquesHolograma.get(indexCiclo);

        int mundoX = anclaX + b.dx;
        int mundoY = anclaY + b.dy;
        int mundoZ = anclaZ + b.dz;

        if (Math.abs(mundoX - client.player.getBlockX()) <= 28 &&
            Math.abs(mundoZ - client.player.getBlockZ()) <= 28) {

            ParticleOptions particula = ParticleTypes.END_ROD;
            if ("water".equals(b.tipo)) particula = ParticleTypes.SOUL_FIRE_FLAME;
            else if ("bed".equals(b.tipo)) particula = ParticleTypes.HAPPY_VILLAGER;
            else if ("magma".equals(b.tipo) || "lava".equals(b.tipo)) particula = ParticleTypes.FLAME;
            else if ("hopper".equals(b.tipo) || "chest".equals(b.tipo)) particula = ParticleTypes.WAX_ON;

            client.level.addParticle(particula, mundoX + 0.5, mundoY + 0.5, mundoZ + 0.5, 0.0, 0.0, 0.0);
        }
    }

    public static void alHacerTick(Minecraft client) {
        if (client.getWindow() == null || client.player == null || client.level == null) return;

        if (visionNocturnaActiva) {
            client.player.forceAddEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, 300, 0, false, false), null);
        }

        proyectarHologramaEnTick(client);

        if (codigoTeclaX == -1) {
            codigoTeclaX = InputConstants.getKey("key.keyboard.x").getValue();
        }

        boolean presionando = InputConstants.isKeyDown(codigoTeclaX);
        if (presionando != xrayActivo) {
            xrayActivo = presionando;
            if (xrayActivo) {
                client.player.addEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, 999999, 0, false, false));
            } else if (!visionNocturnaActiva) {
                client.player.removeEffect(MobEffects.NIGHT_VISION);
            }

            int cx = client.player.getBlockX() >> 4;
            int cy = client.player.getBlockY() >> 4;
            int cz = client.player.getBlockZ() >> 4;

            for (int x = cx - 1; x <= cx + 1; x++) {
                for (int z = cz - 1; z <= cz + 1; z++) {
                    for (int y = cy - 3; y <= cy + 3; y++) {
                        client.level.setSectionDirtyWithNeighbors(x, y, z);
                    }
                }
            }
        }

        // Envío continuo de coordenadas al Launcher por UDP (Puerto 25599)
        contadorTicks++;
        if (contadorTicks >= 10) {
            contadorTicks = 0;
            int px = client.player.getBlockX();
            int py = client.player.getBlockY();
            int pz = client.player.getBlockZ();
            String dim = (client.level.dimension() == Level.NETHER) ? "Nether"
                    : ((client.level.dimension() == Level.END) ? "End" : "Overworld");
            String mensaje = "POS|" + px + "|" + py + "|" + pz + "|" + dim + "|minecraft:plains";

            new Thread(() -> {
                try (DatagramSocket socket = new DatagramSocket()) {
                    byte[] datos = mensaje.getBytes(StandardCharsets.UTF_8);
                    DatagramPacket paquete = new DatagramPacket(
                        datos, datos.length, InetAddress.getByName("127.0.0.1"), 25599
                    );
                    socket.send(paquete);
                } catch (Exception ignored) {}
            }).start();
        }
    }
}
