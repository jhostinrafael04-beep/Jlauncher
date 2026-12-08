package com.example;

import com.mojang.blaze3d.platform.InputConstants;
import net.fabricmc.api.ClientModInitializer;
import net.minecraft.client.Minecraft;
import net.minecraft.network.chat.Component;
import net.minecraft.world.level.Level;

import java.lang.reflect.Method;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.InetAddress;
import java.nio.charset.StandardCharsets;

public class MiXrayClient implements ClientModInitializer {
    public static boolean xrayActivo = false;
    private static int contadorTicks = 0;

    @Override
    public void onInitializeClient() {
    }

    public static void alHacerTick(Minecraft client) {
        if (client.getWindow() == null || client.player == null) return;

        // 88 = Tecla X
        boolean presionando = InputConstants.isKeyDown(88);

               if (presionando != xrayActivo) {
            xrayActivo = presionando;
            // Muestra aviso en pantalla encima de la barra de objetos
            if (client.gui != null) {
                client.gui.setOverlayMessage(
                    Component.literal(xrayActivo ? "§a[X-Ray ON]" : "§c[X-Ray OFF]"),
                    false
                );
            }
            recargarChunksCercanos(client);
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

    private static void recargarChunksCercanos(Minecraft client) {
        if (client.levelRenderer == null || client.player == null) return;
        int px = client.player.getBlockX();
        int py = client.player.getBlockY();
        int pz = client.player.getBlockZ();
        int cx = px >> 4;
        int cy = py >> 4;
        int cz = pz >> 4;

        for (Method m : client.levelRenderer.getClass().getMethods()) {
            Class<?>[] p = m.getParameterTypes();
            if (m.getReturnType() == void.class) {
                try {
                    // Caso 1: Método de 6 enteros (setBlocksDirty)
                    if (p.length == 6 && p[0] == int.class && p[5] == int.class) {
                        m.invoke(client.levelRenderer, px - 64, py - 64, pz - 64, px + 64, py + 64, pz + 64);
                    }
                    // Caso 2: Método de 3 enteros (setSectionDirty)
                    else if (p.length == 3 && p[0] == int.class && p[1] == int.class && p[2] == int.class) {
                        for (int x = cx - 4; x <= cx + 4; x++) {
                            for (int y = cy - 4; y <= cy + 4; y++) {
                                for (int z = cz - 4; z <= cz + 4; z++) {
                                    m.invoke(client.levelRenderer, x, y, z);
                                }
                            }
                        }
                    }
                } catch (Exception ignored) {}
            }
        }
    }
}
