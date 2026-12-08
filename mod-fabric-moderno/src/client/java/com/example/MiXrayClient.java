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

        // 88 = Tecla X
        boolean jugandoSinMenu = client.mouseHandler != null && client.mouseHandler.isMouseGrabbed();
        boolean presionando = jugandoSinMenu && InputConstants.isKeyDown(88);

        if (presionando != xrayActivo) {
            xrayActivo = presionando;
            recargarChunksCercanos(client);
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

    private static void recargarChunksCercanos(Minecraft client) {
        if (client.levelRenderer == null || client.player == null) return;
        int cx = client.player.getBlockX() >> 4;
        int cy = client.player.getBlockY() >> 4;
        int cz = client.player.getBlockZ() >> 4;

        // Busca el método setSectionDirty(int, int, int) en LevelRenderer
        for (Method m : client.levelRenderer.getClass().getMethods()) {
            Class<?>[] params = m.getParameterTypes();
            if (m.getReturnType() == void.class && params.length == 3 &&
                params[0] == int.class && params[1] == int.class && params[2] == int.class) {
                try {
                    for (int x = cx - 4; x <= cx + 4; x++) {
                        for (int y = cy - 4; y <= cy + 4; y++) {
                            for (int z = cz - 4; z <= cz + 4; z++) {
                                m.invoke(client.levelRenderer, x, y, z);
                            }
                        }
                    }
                    return;
                } catch (Exception ignored) {}
            }
        }
    }
}
