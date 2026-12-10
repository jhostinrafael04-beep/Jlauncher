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
import java.net.DatagramSocket;
import java.net.InetAddress;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.ThreadLocalRandom;

public class MiXrayClient implements ClientModInitializer {
    // --- VARIABLES REQUERIDAS POR BLOCKMIXIN Y LIGHTMAPMIXIN ---
    public static boolean xrayActivo = false;
    public static boolean visionNocturnaActiva = true;
    public static final Set<Block> BLOQUES_XRAY_VISIBLES = new HashSet<>();

    private static int contadorTicks = 0;
    private static int codigoTeclaX = -1;

    // --- ESTRUCTURA DEL HOLOGRAMA ---
    public static class BloqueHolo {
        public final int x, y, z;
        public final String tipo, dir;

        public BloqueHolo(int x, int y, int z, String tipo, String dir) {
            this.x = x;
            this.y = y;
            this.z = z;
            this.tipo = tipo;
            this.dir = dir;
        }
    }

    public static final List<BloqueHolo> bloquesHolograma = new CopyOnWriteArrayList<>();
    public static volatile boolean hologramaVisible = false;

    @Override
    public void onInitializeClient() {
        // 1. Inicializa los bloques visibles para BlockMixin
        inicializarBloquesXray();

        // 2. Inicia el receptor UDP del Launcher en el puerto 25600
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
                            int ox = origen.get("x").getAsInt();
                            int oy = origen.get("y").getAsInt();
                            int oz = origen.get("z").getAsInt();

                            JsonArray arr = root.getAsJsonArray("bloques");
                            List<BloqueHolo> nuevaLista = new ArrayList<>();
                            for (JsonElement el : arr) {
                                JsonObject b = el.getAsJsonObject();
                                int dx = b.get("x").getAsInt();
                                int dy = b.get("y").getAsInt();
                                int dz = b.get("z").getAsInt();
                                String tipo = b.get("b").getAsString();
                                String dir = b.has("d") ? b.get("d").getAsString() : "";
                                nuevaLista.add(new BloqueHolo(ox + dx, oy + dy, oz + dz, tipo, dir));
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

    private static ParticleOptions elegirParticula(String tipo) {
        if ("water".equals(tipo)) return ParticleTypes.SOUL_FIRE_FLAME;
        if ("bed".equals(tipo)) return ParticleTypes.HAPPY_VILLAGER;
        if ("dirt".equals(tipo)) return ParticleTypes.COMPOSTER;
        if ("glass".equals(tipo)) return ParticleTypes.END_ROD;
        if ("hopper".equals(tipo) || "chest".equals(tipo)) return ParticleTypes.WAX_ON;
        if ("mob_spot".equals(tipo)) return ParticleTypes.PORTAL;
        if ("magma".equals(tipo) || "lava".equals(tipo)) return ParticleTypes.FLAME;
        return ParticleTypes.END_ROD;
    }

    private static void proyectarHologramaEnTick(Minecraft client) {
        if (!hologramaVisible || bloquesHolograma.isEmpty() || client.level == null || client.player == null) {
            return;
        }

        int px = client.player.getBlockX();
        int py = client.player.getBlockY();
        int pz = client.player.getBlockZ();

        for (BloqueHolo b : bloquesHolograma) {
            // Solo proyecta bloques cercanos al jugador (radio de 32 metros) para máximo rendimiento
            if (Math.abs(b.x - px) > 32 || Math.abs(b.z - pz) > 32 || Math.abs(b.y - py) > 20) {
                continue;
            }

            // Dibuja en el centro del bloque
            ParticleOptions particula = elegirParticula(b.tipo);
            client.level.addParticle(particula, b.x + 0.5, b.y + 0.5, b.z + 0.5, 0.0, 0.0, 0.0);

            // Dibuja vértices del cubo cada ciertos ticks
            if (ThreadLocalRandom.current().nextInt(2) == 0) {
                client.level.addParticle(ParticleTypes.END_ROD, b.x + 0.05, b.y + 0.05, b.z + 0.05, 0.0, 0.0, 0.0);
                client.level.addParticle(ParticleTypes.END_ROD, b.x + 0.95, b.y + 0.95, b.z + 0.95, 0.0, 0.0, 0.0);
            }

            // Indicador de dirección (frente al bloque)
            if (b.dir != null && !b.dir.isEmpty()) {
                double fx = b.x + 0.5;
                double fy = b.y + 0.5;
                double fz = b.z + 0.5;
                if ("N".equals(b.dir)) fz -= 0.45;
                else if ("S".equals(b.dir)) fz += 0.45;
                else if ("E".equals(b.dir)) fx += 0.45;
                else if ("O".equals(b.dir)) fx -= 0.45;
                client.level.addParticle(ParticleTypes.FLAME, fx, fy, fz, 0.0, 0.0, 0.0);
            }
        }
    }

    public static void alHacerTick(Minecraft client) {
        if (client.getWindow() == null || client.player == null || client.level == null) return;

        // Mantiene la visión nocturna si está habilitada
        if (visionNocturnaActiva) {
            client.player.forceAddEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, 300, 0, false, false), null);
        }

        // Proyección continua del holograma en el mundo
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

        contadorTicks++;
        if (contadorTicks >= 20) {
            contadorTicks = 0;
            int yActual = client.player.getBlockY();
            String dim = (client.level.dimension() == Level.NETHER) ? "Nether" : "Overworld";
            String mensaje = yActual + "|" + dim;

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