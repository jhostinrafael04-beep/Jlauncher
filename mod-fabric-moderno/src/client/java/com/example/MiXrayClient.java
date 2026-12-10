package com.example;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.mojang.blaze3d.platform.InputConstants;
import com.mojang.blaze3d.vertex.BufferBuilder;
import com.mojang.blaze3d.vertex.DefaultVertexFormat;
import com.mojang.blaze3d.vertex.Tesselator;
import com.mojang.blaze3d.vertex.VertexFormat;
import net.fabricmc.api.ClientModInitializer;
import net.minecraft.client.Minecraft;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.level.Level;

import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.InetAddress;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;

public class MiXrayClient implements ClientModInitializer {
    public static boolean xrayActivo = false;
    private static int contadorTicks = 0;
    private static int codigoTeclaX = -1;

    public static class BloqueHolo {
        public final int x, y, z;
        public final String tipo, dir;
        public final float r, g, b;

        public BloqueHolo(int x, int y, int z, String tipo, String dir) {
            this.x = x;
            this.y = y;
            this.z = z;
            this.tipo = tipo;
            this.dir = dir;

            float cr = 0.5f, cg = 0.5f, cb = 0.5f;
            if ("water".equals(tipo)) { cr = 0.17f; cg = 0.42f; cb = 1.0f; }
            else if ("bed".equals(tipo)) { cr = 0.88f; cg = 0.24f; cb = 0.32f; }
            else if ("dirt".equals(tipo)) { cr = 0.49f; cg = 0.33f; cb = 0.20f; }
            else if ("glass".equals(tipo)) { cr = 0.40f; cg = 0.84f; cb = 0.96f; }
            else if ("hopper".equals(tipo)) { cr = 0.32f; cg = 0.35f; cb = 0.40f; }
            else if ("chest".equals(tipo)) { cr = 0.79f; cg = 0.55f; cb = 0.23f; }
            else if ("trapdoor".equals(tipo)) { cr = 0.61f; cg = 0.42f; cb = 0.23f; }
            else if ("leaves".equals(tipo)) { cr = 0.23f; cg = 0.56f; cb = 0.24f; }
            else if ("piston".equals(tipo)) { cr = 0.60f; cg = 0.60f; cb = 0.60f; }
            else if ("observer".equals(tipo)) { cr = 0.24f; cg = 0.25f; cb = 0.28f; }
            else if ("redstone".equals(tipo)) { cr = 0.94f; cg = 0.14f; cb = 0.24f; }
            else if ("mob_spot".equals(tipo)) { cr = 0.66f; cg = 0.33f; cb = 0.97f; }
            else if ("magma".equals(tipo)) { cr = 0.72f; cg = 0.23f; cb = 0.0f; }
            else if ("campfire".equals(tipo)) { cr = 1.0f; cg = 0.62f; cb = 0.11f; }
            else if ("lava".equals(tipo)) { cr = 1.0f; cg = 0.36f; cb = 0.08f; }
            else if ("composter".equals(tipo)) { cr = 0.56f; cg = 0.37f; cb = 0.18f; }
            else if ("solid".equals(tipo)) { cr = 0.48f; cg = 0.51f; cb = 0.56f; }

            this.r = cr;
            this.g = cg;
            this.b = cb;
        }
    }

    public static final List<BloqueHolo> bloquesHolograma = new CopyOnWriteArrayList<>();
    public static volatile boolean hologramaVisible = false;

    @Override
    public void onInitializeClient() {
        iniciarReceptorHologramaUDP();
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

    public static void renderizarHolograma(double camX, double camY, double camZ) {
        if (!hologramaVisible || bloquesHolograma.isEmpty()) return;

        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null || mc.player == null) return;

        // Si tienes bloques para mostrar, aquí se recorren dentro de un radio de 64 metros
        for (BloqueHolo b : bloquesHolograma) {
            double dx = b.x - camX;
            double dy = b.y - camY;
            double dz = b.z - camZ;

            if (Math.abs(dx) > 64.0 || Math.abs(dz) > 64.0 || Math.abs(dy) > 40.0) continue;

            // Marcador visual ligero en el mundo
            if (mc.level.random.nextInt(6) == 0) {
                mc.level.addParticle(
                    net.minecraft.core.particles.ParticleTypes.END_ROD,
                    b.x + 0.5, b.y + 0.5, b.z + 0.5,
                    0.0, 0.0, 0.0
                );
            }
        }
    }

    public static void alHacerTick(Minecraft client) {
        if (client.getWindow() == null || client.player == null || client.level == null) return;

        client.player.forceAddEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, 300, 0, false, false), null);

        if (codigoTeclaX == -1) {
            codigoTeclaX = InputConstants.getKey("key.keyboard.x").getValue();
        }

        boolean presionando = InputConstants.isKeyDown(codigoTeclaX);

        if (presionando != xrayActivo) {
            xrayActivo = presionando;

            if (xrayActivo) {
                client.player.addEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, 999999, 0, false, false));
            } else {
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