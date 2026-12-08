package com.example;

import com.mojang.blaze3d.platform.InputConstants;
import net.fabricmc.api.ClientModInitializer;
import net.minecraft.client.Minecraft;
import net.minecraft.world.level.Level;

import java.lang.reflect.Method;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.InetAddress;
import java.nio.charset.StandardCharsets;

public class MiXrayClient implements ClientModInitializer {
    public static boolean xrayActivo = false;
    private static int contadorTicks = 0;
    private static int cooldownRecarga = 0;
    private static Method metodoDirty = null;

    @Override
    public void onInitializeClient() {
    }

    public static void alHacerTick(Minecraft client) {
        if (client.getWindow() == null || client.player == null) return;

        if (cooldownRecarga > 0) {
            cooldownRecarga--;
        }

        // 88 = Tecla X
        boolean presionando = InputConstants.isKeyDown(88);

        if (presionando != xrayActivo && cooldownRecarga == 0) {
            xrayActivo = presionando;
            cooldownRecarga = 10; // Evita congelamientos si pulsas teclas rápido
            recargarSoloSecciones(client);
        }

        if (client.level != null) {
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

    private static void recargarSoloSecciones(Minecraft client) {
        if (client.levelRenderer == null || client.player == null) return;

        // Busca únicamente el método que contiene "dirty" en su nombre (evita llamar métodos ajenos)
        if (metodoDirty == null) {
            for (Method m : client.levelRenderer.getClass().getMethods()) {
                Class<?>[] p = m.getParameterTypes();
                if (m.getReturnType() == void.class && m.getName().toLowerCase().contains("dirty") &&
                    p.length == 3 && p[0] == int.class && p[1] == int.class && p[2] == int.class) {
                    metodoDirty = m;
                    break;
                }
            }
        }

        if (metodoDirty == null) return;

        int cx = client.player.getBlockX() >> 4;
        int cy = client.player.getBlockY() >> 4;
        int cz = client.player.getBlockZ() >> 4;

        try {
            // Radio ligero de 2 chunks (solo 27 secciones) para 0 lag
            for (int x = cx - 2; x <= cx + 2; x++) {
                for (int y = cy - 2; y <= cy + 2; y++) {
                    for (int z = cz - 2; z <= cz + 2; z++) {
                        metodoDirty.invoke(client.levelRenderer, x, y, z);
                    }
                }
            }
        } catch (Exception ignored) {}
    }
}
