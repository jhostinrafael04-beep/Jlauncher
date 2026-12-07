package com.example;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.util.InputUtil;
import org.lwjgl.glfw.GLFW;

import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.InetAddress;
import java.nio.charset.StandardCharsets;

public class MiXrayClient implements ClientModInitializer {
    public static boolean xrayActivo = false;
    private static KeyBinding teclaXray;
    private int contadorTicks = 0;

    @Override
    public void onInitializeClient() {
        teclaXray = KeyBindingHelper.registerKeyBinding(new KeyBinding(
            "key.mixray.activar",
            InputUtil.Type.KEYSYM,
            GLFW.GLFW_KEY_X,
            "category.mixray.general"
        ));

        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            // Activa X-Ray solo mientras mantienes presionada la tecla X
            boolean presionando = teclaXray.isPressed();
            if (presionando != xrayActivo) {
                xrayActivo = presionando;
                if (client.worldRenderer != null) {
                    client.worldRenderer.reload();
                }
            }

            // Envía la coordenada Y y dimensión al launcher cada 1 segundo (20 ticks)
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
        });
    }
}
