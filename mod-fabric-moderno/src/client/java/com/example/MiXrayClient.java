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
    private static boolean teclaEstabaPresionada = false;
    private static int contadorTicks = 0;
    private static Method metodoDirtyCache = null;

    @Override
    public void onInitializeClient() {
    }

    public static void alHacerTick(Minecraft client) {
        if (client.getWindow() == null || client.player == null) return;

        // Modo interruptor: pulsa X una vez para encender, pulsa X otra vez para apagar
        boolean presionadaAhora = InputConstants.isKeyDown(88);
        if (presionadaAhora && !teclaEstabaPresionada) {
            xrayActivo = !xrayActivo;
            recargarCuadricula3x3(client);
        }
        teclaEstabaPresionada = presionadaAhora;

        // Envía la coordenada Y y dimensión al launcher cada 1 segundo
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

    private static void recargarCuadricula3x3(Minecraft client) {
        if (client.levelRenderer == null || client.player == null) return;

        if (metodoDirtyCache == null) {
            for (Method m : client.levelRenderer.getClass().getMethods()) {
                Class<?>[] p = m.getParameterTypes();
                if (m.getReturnType() == void.class && m.getName().toLowerCase().contains("dirty") &&
                    p.length == 3 && p[0] == int.class && p[1] == int.class && p[2] == int.class) {
                    metodoDirtyCache = m;
                    break;
                }
            }
        }

        if (metodoDirtyCache == null) return;

        int cx = client.player.getBlockX() >> 4;
        int cy = client.player.getBlockY() >> 4;
        int cz = client.player.getBlockZ() >> 4;

        try {
            // 3x3 chunks en horizontal y 3 secciones por debajo hasta 3 por arriba (cy - 3 a cy + 3)
            for (int x = cx - 1; x <= cx + 1; x++) {
                for (int z = cz - 1; z <= cz + 1; z++) {
                    for (int y = cy - 3; y <= cy + 3; y++) {
                        metodoDirtyCache.invoke(client.levelRenderer, x, y, z);
                    }
                }
            }
        } catch (Exception ignored) {}
    }
}
