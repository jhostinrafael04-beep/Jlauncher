package com.example;

import net.fabricmc.api.ClientModInitializer;
import net.minecraft.client.MinecraftClient;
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
        // No requiere registrar eventos de Fabric API
    }

    public static void alHacerTick(MinecraftClient client) {
        if (client.getWindow() == null) return;

        // 1. Detecta directamente si mantienes presionada la tecla X (solo si no hay menús abiertos)
        long ventana = client.getWindow().getHandle();
        boolean presionando = client.currentScreen == null &&
            GLFW.glfwGetKey(ventana, GLFW.GLFW_KEY_X) == GLFW.GLFW_PRESS;

        if (presionando != xrayActivo) {
            xrayActivo = presionando;
            if (client.worldRenderer != null) {
                client.worldRenderer.reload();
            }
        }

        // 2. Envía tu altura Y y dimensión al launcher cada 1 segundo (20 ticks)
        if (client.player != null && client.world != null) {
            contadorTicks++;
            if (contadorTicks >= 20) {
                contadorTicks = 0;
                int yActual = client.player.getBlockY();
                String dim = client.world.getRegistryKey().getValue().getPath().contains("nether")
                    ? "Nether" : "Overworld";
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
