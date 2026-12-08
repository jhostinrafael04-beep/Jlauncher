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

    @Override
    public void onInitializeClient() {
    }

    public static void alHacerTick(Minecraft client) {
        if (client.getWindow() == null) return;

        // 88 = Tecla X; isMouseGrabbed() asegura que no tengas el chat o inventario abierto
        boolean jugandoSinMenu = client.mouseHandler != null && client.mouseHandler.isMouseGrabbed();
        boolean presionando = jugandoSinMenu && InputConstants.isKeyDown(88);

        if (presionando != xrayActivo) {
            xrayActivo = presionando;
            recargarChunks(client);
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

    private static void recargarChunks(Minecraft client) {
        if (client.levelRenderer == null) return;
        // Invoca dinámicamente el método de recarga de secciones de LevelRenderer en 26.3
        for (Method m : client.levelRenderer.getClass().getDeclaredMethods()) {
            if (m.getParameterCount() == 0 && m.getReturnType() == void.class) {
                String nombre = m.getName().toLowerCase();
                if (nombre.contains("allchanged") || nombre.contains("reload") || nombre.contains("rebuild")) {
                    try {
                        m.setAccessible(true);
                        m.invoke(client.levelRenderer);
                        return;
                    } catch (Exception ignored) {}
                }
            }
        }
    }
}
