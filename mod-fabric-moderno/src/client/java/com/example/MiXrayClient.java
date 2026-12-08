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

        // 88 es el código de tecla X en InputConstants
        boolean presionando = InputConstants.isKeyDown(88);

        if (presionando != xrayActivo) {
            xrayActivo = presionando;
           if (client.levelRenderer != null) {
                client.levelRenderer.allChanged();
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
