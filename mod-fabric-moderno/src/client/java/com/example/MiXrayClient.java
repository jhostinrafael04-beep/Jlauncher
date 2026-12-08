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
    private static int contadorTicks = 0;

    @Override
    public void onInitializeClient() {
    }

    public static void alHacerTick(Minecraft client) {
        if (client.getWindow() == null) return;

        // 88 = Tecla X (solo cuando no hay pantallas/chat abiertos)
        boolean presionando = client.screen == null && InputConstants.isKeyDown(88);

        if (presionando != xrayActivo) {
            xrayActivo = presionando;
            if (client.levelRenderer != null && client.player != null) {
                int px = client.player.getBlockX();
                int py = client.player.getBlockY();
                int pz = client.player.getBlockZ();
                // Fuerza la reconstrucción visual de los chunks en un radio de 64 bloques
                client.levelRenderer.setBlocksDirty(px - 64, py - 64, pz - 64, px + 64, py + 64, pz + 64);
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

    private static void recargarRenderizado(Minecraft client) {
        if (client.levelRenderer == null) return;
        // Busca dinámicamente el método de recarga de chunks sin importar cambios de nombre entre versiones
        for (Method m : client.levelRenderer.getClass().getMethods()) {
            if (m.getParameterCount() == 0 && (m.getName().equals("allChanged") || m.getName().equals("reload"))) {
                try {
                    m.invoke(client.levelRenderer);
                    return;
                } catch (Exception ignored) {}
            }
        }
    }
}
