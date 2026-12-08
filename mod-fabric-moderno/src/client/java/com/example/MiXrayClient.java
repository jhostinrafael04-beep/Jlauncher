package com.example;

import net.fabricmc.api.ClientModInitializer;
import net.minecraft.client.Minecraft;
import net.minecraft.world.level.Level;
import org.lwjgl.glfw.GLFW;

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
        if (client.getWindow() == null) return;

        long ventana = client.getWindow().handle();
        boolean presionando = client.screen == null &&
            GLFW.glfwGetKey(ventana, GLFW.GLFW_KEY_X) == GLFW.GLFW_PRESS;

        if (presionando != xrayActivo) {
            xrayActivo = presionando;
            // En 26.3 forzamos la recarga de los chunks visibles mediante setSectionDirty o reload
            if (client.levelRenderer != null && client.player != null) {
                int cx = client.player.getBlockX() >> 4;
                int cy = client.player.getBlockY() >> 4;
                int cz = client.player.getBlockZ() >> 4;
                for (int x = cx - 4; x <= cx + 4; x++) {
                    for (int y = cy - 4; y <= cy + 4; y++) {
                        for (int z = cz - 4; z <= cz + 4; z++) {
                            client.levelRenderer.setSectionDirty(x, y, z);
                        }
                    }
                }
            }
        }

        if (client.player != null && client.level != null) {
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
}
