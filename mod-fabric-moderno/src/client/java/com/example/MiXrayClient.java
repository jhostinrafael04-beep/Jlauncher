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
            this.dx = dx; this.dy = dy; this.dz = dz; this.tipo = tipo; this.dir = dir;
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
            if (id.contains("ore") || id.contains("debris") || id.contains("raw_") || id.contains("chest") || id.contains("spawner") || id.equals("obsidian")) {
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
                                nuevaLista.add(new BloqueHolo(b.get("x").getAsInt(), b.get("y").getAsInt(), b.get("z").getAsInt(), b.get("b").getAsString(), b.has("d") ? b.get("d").getAsString() : ""));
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
        hilo.start();
    }

    public static void alHacerTick(Minecraft client) {
        if (client.getWindow() == null || client.player == null || client.level == null) return;

        if (visionNocturnaActiva) {
            client.player.forceAddEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, 300, 0, false, false), null);
        }

        // Envío continuo de coordenadas al Launcher por UDP (Puerto 25599)
        contadorTicks++;
        if (contadorTicks >= 10) { // Cada 0.5 segundos
            contadorTicks = 0;
            int px = client.player.getBlockX();
            int py = client.player.getBlockY();
            int pz = client.player.getBlockZ();
            String dim = (client.level.dimension() == Level.NETHER) ? "Nether" : ((client.level.dimension() == Level.END) ? "End" : "Overworld");
            String mensaje = f"POS|{px}|{py}|{pz}|{dim}|minecraft:plains";

            new Thread(() -> {
                try (DatagramSocket socket = new DatagramSocket()) {
                    byte[] datos = mensaje.getBytes(StandardCharsets.UTF_8);
                    DatagramPacket paquete = new DatagramPacket(datos, datos.length, InetAddress.getByName("127.0.0.1"), 25599);
                    socket.send(paquete);
                } catch (Exception ignored) {}
            }).start();
        }
    }
}
