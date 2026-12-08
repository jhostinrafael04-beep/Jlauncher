package com.example;

import com.mojang.blaze3d.platform.InputConstants;
import net.fabricmc.api.ClientModInitializer;
import net.minecraft.client.Minecraft;
import net.minecraft.world.level.Level;

import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.InetAddress;
import java.nio.charset.StandardCharsets;

public class MiXrayClient implements ClientModInitializer {
    public static boolean xrayActivo = false;
    private static boolean teclaEstabaPresionada = false;
    private static int contadorTicks = 0;
    private static int codigoTeclaX = -1;

    @Override
    public void onInitializeClient() {
    }

    public static void alHacerTick(Minecraft client) {
        if (client.getWindow() == null || client.player == null || client.level == null) return;

        // Obtiene el código real de la tecla X en SDL3 (Minecraft 26.3)
        if (codigoTeclaX == -1) {
            codigoTeclaX = InputConstants.getKey("key.keyboard.x").getValue();
        }

        boolean presionadaAhora = InputConstants.isKeyDown(codigoTeclaX);
        if (presionadaAhora && !teclaEstabaPresionada) {
            xrayActivo = !xrayActivo;

            // Sube el brillo del cliente sin afectar el rendimiento del mundo
            if (client.options != null) {
                client.options.gamma().set(xrayActivo ? 10.0 : 1.0);
            }

            // Recarga ligera solo de las secciones inmediatas (3x3x3 = 27 secciones)
            int cx = client.player.getBlockX() >> 4;
            int cy = client.player.getBlockY() >> 4;
            int cz = client.player.getBlockZ() >> 4;
            for (int x = cx - 1; x <= cx + 1; x++) {
                for (int y = cy - 1; y <= cy + 1; y++) {
                    for (int z = cz - 1; z <= cz + 1; z++) {
                        client.level.setSectionDirtyWithNeighbors(x, y, z);
                    }
                }
            }
        }
        teclaEstabaPresionada = presionadaAhora;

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
