package com.example;

import com.mojang.blaze3d.platform.InputConstants;
import net.fabricmc.api.ClientModInitializer;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.biome.Biome;

import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.InetAddress;
import java.nio.charset.StandardCharsets;
import java.util.Optional;

public class MiXrayClient implements ClientModInitializer {
    public static boolean xrayActivo = false;
    private static int contadorTicks = 0;
    private static int codigoTeclaX = -1;

    private static int ultimoX = Integer.MAX_VALUE;
    private static int ultimoY = Integer.MAX_VALUE;
    private static int ultimoZ = Integer.MAX_VALUE;
    private static final int PUERTO_UDP = Integer.getInteger("radar.port", 25599);

    @Override
    public void onInitializeClient() {
    }

    public static void alHacerTick(Minecraft client) {
        if (client.getWindow() == null || client.player == null || client.level == null) return;

        // Mantiene la visión nocturna activa en todo momento
        client.player.forceAddEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, 300, 0, false, false), null);

        if (codigoTeclaX == -1) {
            codigoTeclaX = InputConstants.getKey("key.keyboard.x").getValue();
        }

        // Solo activo mientras mantienes presionada la tecla X
        boolean presionando = InputConstants.isKeyDown(codigoTeclaX);

        if (presionando != xrayActivo) {
            xrayActivo = presionando;

            if (xrayActivo) {
                client.player.addEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, 999999, 0, false, false));
            } else {
                client.player.removeEffect(MobEffects.NIGHT_VISION);
            }

            int cx = client.player.getBlockX() >> 4;
            int cy = client.player.getBlockY() >> 4;
            int cz = client.player.getBlockZ() >> 4;

            // Recarga 3x3 horizontal y 3 secciones arriba / abajo
            for (int x = cx - 1; x <= cx + 1; x++) {
                for (int z = cz - 1; z <= cz + 1; z++) {
                    for (int y = cy - 3; y <= cy + 3; y++) {
                        client.level.setSectionDirtyWithNeighbors(x, y, z);
                    }
                }
            }
        }

        int xActual = client.player.getBlockX();
        int yActual = client.player.getBlockY();
        int zActual = client.player.getBlockZ();
        boolean cambioBloque = (xActual != ultimoX || yActual != ultimoY || zActual != ultimoZ);

        contadorTicks++;
        // Envía si cambió de bloque (mínimo cada 5 ticks = 0.25s) o cada 20 ticks (1s)
        if ((cambioBloque && contadorTicks >= 5) || contadorTicks >= 20) {
            contadorTicks = 0;
            ultimoX = xActual;
            ultimoY = yActual;
            ultimoZ = zActual;

            String dim = "minecraft:overworld";
            if (client.level.dimension() == Level.NETHER) {
                dim = "minecraft:the_nether";
            } else if (client.level.dimension() == Level.END) {
                dim = "minecraft:the_end";
            }

            String bioma = "minecraft:plains";
            try {
                BlockPos pos = new BlockPos(xActual, yActual, zActual);
                Holder<Biome> holder = client.level.getBiome(pos);
                Optional<ResourceKey<Biome>> keyOpt = holder.unwrapKey();
                if (keyOpt.isPresent()) {
                    String raw = keyOpt.get().toString(); // ResourceKey[minecraft:worldgen/biome / minecraft:plains]
                    int idx = raw.lastIndexOf(" / ");
                    if (idx != -1 && raw.endsWith("]")) {
                        bioma = raw.substring(idx + 3, raw.length() - 1);
                    }
                }
            } catch (Exception ignored) {}

            String mensaje = xActual + "," + yActual + "," + zActual + "," + dim + "," + bioma;

            new Thread(() -> {
                try (DatagramSocket socket = new DatagramSocket()) {
                    byte[] datos = mensaje.getBytes(StandardCharsets.UTF_8);
                    DatagramPacket paquete = new DatagramPacket(
                        datos, datos.length, InetAddress.getByName("127.0.0.1"), PUERTO_UDP
                    );
                    socket.send(paquete);
                } catch (Exception ignored) {}
            }).start();
        }
    }
}
