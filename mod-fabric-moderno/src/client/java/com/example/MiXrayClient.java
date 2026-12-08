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

    @Override
    public void onInitializeClient() {
    }

    public static void alHacerTick(Minecraft client) {
        if (client.getWindow() == null || client.player == null || client.level == null) return;

        // 88 = Tecla X
        boolean presionadaAhora = InputConstants.isKeyDown(88);
        if (presionadaAhora && !teclaEstabaPresionada) {
            xrayActivo = !xrayActivo;
            int px = client.player.getBlockX();
            int py = client.player.getBlockY();
            int pz = client.player.getBlockZ();

            // Una sola llamada ligera (radio de 24 bloques en todas direcciones) para 0 congelamientos
            client.level.setBlocksDirty(px - 24, py - 24, pz - 24, px + 24, py + 24, pz + 24);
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
