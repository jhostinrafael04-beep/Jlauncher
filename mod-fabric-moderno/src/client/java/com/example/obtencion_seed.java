package com.example;

import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;

import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.InetAddress;
import java.nio.charset.StandardCharsets;

public class obtencion_seed {

    // Método principal para escanear el entorno del jugador en busca de pistas de seed
    public static void escanearEntorno(Minecraft client) {
        if (client.player == null || client.level == null) return;

        BlockPos playerPos = client.player.blockPosition();
        Level level = client.level;

        // Escaneo en un radio cercano de bloques clave (ej: portales en ruinas, obsidiana, etc.)
        int radio = 16;
        for (int x = -radio; x <= radio; x += 4) {
            for (int z = -radio; z <= radio; z += 4) {
                for (int y = -10; y <= 10; y += 4) {
                    BlockPos checkPos = playerPos.offset(x, y, z);
                    BlockState state = level.getBlockState(checkPos);

                    // Si detecta bloques de portales en ruinas o estructuras clave
                    if (state.is(Blocks.CRYING_OBSIDIAN) || state.is(Blocks.GILDED_BLACKSTONE)) {
                        enviarDatosPorUdp("PORTAL_RUINAS", checkPos.getX(), checkPos.getY(), checkPos.getZ());
                    }
                }
            }
        }
    }

    // Método para enviar las coordenadas detectadas a JLauncher por UDP (Puerto 25600)
    private static void enviarDatosPorUdp(String tipoEstructura, int x, int y, int z) {
        new Thread(() -> {
            try {
                DatagramSocket socket = new DatagramSocket();
                InetAddress address = InetAddress.getByName("127.0.0.1");
                
                // Formatear el paquete en JSON para que JLauncher lo interprete
                String jsonStr = String.format(
                    "{\"accion\": \"pista_seed\", \"tipo\": \"%s\", \"x\": %d, \"y\": %d, \"z\": %d}",
                    tipoEstructura, x, y, z
                );
                
                byte[] buffer = jsonStr.getBytes(StandardCharsets.UTF_8);
                DatagramPacket packet = new DatagramPacket(buffer, buffer.length, address, 25600);
                
                socket.send(packet);
                socket.close();
            } catch (Exception e) {
                // Silenciar errores de red para no congelar el juego
            }
        }).start();
    }
}
