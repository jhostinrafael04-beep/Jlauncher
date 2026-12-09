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
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;

import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.InetAddress;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.IdentityHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

public class MiXrayClient implements ClientModInitializer {
    public static boolean xrayActivo = false;
    private static int contadorTicks = 0;
    private static int codigoTeclaX = -1;

    private static int ultimoX = Integer.MAX_VALUE;
    private static int ultimoY = Integer.MAX_VALUE;
    private static int ultimoZ = Integer.MAX_VALUE;
    private static final int PUERTO_UDP = Integer.getInteger("radar.port", 25599);

    private static final int RADIO_XZ = 18;
    private static final int RADIO_Y = 12;

    private static final Map<Block, String> BLOQUES_OBJETIVO = new IdentityHashMap<>();

    static {
        BLOQUES_OBJETIVO.put(Blocks.DIAMOND_ORE, "Diamante");
        BLOQUES_OBJETIVO.put(Blocks.DEEPSLATE_DIAMOND_ORE, "Diamante");

        BLOQUES_OBJETIVO.put(Blocks.IRON_ORE, "Hierro");
        BLOQUES_OBJETIVO.put(Blocks.DEEPSLATE_IRON_ORE, "Hierro");

        BLOQUES_OBJETIVO.put(Blocks.GOLD_ORE, "Oro");
        BLOQUES_OBJETIVO.put(Blocks.DEEPSLATE_GOLD_ORE, "Oro");
        BLOQUES_OBJETIVO.put(Blocks.NETHER_GOLD_ORE, "Oro");

        BLOQUES_OBJETIVO.put(Blocks.ANCIENT_DEBRIS, "Escombros (Netherite)");

        BLOQUES_OBJETIVO.put(Blocks.COPPER_ORE, "Cobre");
        BLOQUES_OBJETIVO.put(Blocks.DEEPSLATE_COPPER_ORE, "Cobre");

        BLOQUES_OBJETIVO.put(Blocks.REDSTONE_ORE, "Redstone");
        BLOQUES_OBJETIVO.put(Blocks.DEEPSLATE_REDSTONE_ORE, "Redstone");

        BLOQUES_OBJETIVO.put(Blocks.LAPIS_ORE, "Lapislázuli");
        BLOQUES_OBJETIVO.put(Blocks.DEEPSLATE_LAPIS_ORE, "Lapislázuli");

        BLOQUES_OBJETIVO.put(Blocks.COAL_ORE, "Carbón");
        BLOQUES_OBJETIVO.put(Blocks.DEEPSLATE_COAL_ORE, "Carbón");

        BLOQUES_OBJETIVO.put(Blocks.EMERALD_ORE, "Esmeralda");
        BLOQUES_OBJETIVO.put(Blocks.DEEPSLATE_EMERALD_ORE, "Esmeralda");

        BLOQUES_OBJETIVO.put(Blocks.NETHER_QUARTZ_ORE, "Cuarzo");

        BLOQUES_OBJETIVO.put(Blocks.CHEST, "Cofres / Barriles");
        BLOQUES_OBJETIVO.put(Blocks.TRAPPED_CHEST, "Cofres / Barriles");
        BLOQUES_OBJETIVO.put(Blocks.BARREL, "Cofres / Barriles");
    }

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
        // Escanea y envía si te moviste (máx cada 0.5s) o cada 1s si estás quieto
        if ((cambioBloque && contadorTicks >= 10) || contadorTicks >= 20) {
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
                Holder<Biome> holder = client.level.getBiome(new BlockPos(xActual, yActual, zActual));
                Optional<ResourceKey<Biome>> keyOpt = holder.unwrapKey();
                if (keyOpt.isPresent()) {
                    String raw = keyOpt.get().toString();
                    int idx = raw.lastIndexOf(" / ");
                    if (idx != -1 && raw.endsWith("]")) {
                        bioma = raw.substring(idx + 3, raw.length() - 1);
                    }
                }
            } catch (Exception ignored) {}

            // Escaneo rápido en memoria de bloques reales alrededor del jugador
            Map<String, List<int[]>> encontrados = new HashMap<>();
            BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();

            int yMin = Math.max(-64, yActual - RADIO_Y);
            int yMax = Math.min(320, yActual + RADIO_Y);

            for (int dy = yMin; dy <= yMax; dy++) {
                int distY = dy - yActual;
                for (int dx = -RADIO_XZ; dx <= RADIO_XZ; dx++) {
                    for (int dz = -RADIO_XZ; dz <= RADIO_XZ; dz++) {
                        pos.set(xActual + dx, dy, zActual + dz);
                        Block b = client.level.getBlockState(pos).getBlock();
                        String categoria = BLOQUES_OBJETIVO.get(b);
                        if (categoria != null) {
                            int distSq = dx * dx + distY * distY + dz * dz;
                            encontrados.computeIfAbsent(categoria, k -> new ArrayList<>())
                                    .add(new int[]{xActual + dx, dy, zActual + dz, distSq});
                        }
                    }
                }
            }

            StringBuilder sb = new StringBuilder();
            sb.append("POS|").append(xActual).append("|").append(yActual).append("|").append(zActual)
              .append("|").append(dim).append("|").append(bioma);

            for (Map.Entry<String, List<int[]>> entry : encontrados.entrySet()) {
                List<int[]> lista = entry.getValue();
                lista.sort(Comparator.comparingInt(a -> a[3]));

                // Agrupa por veta (omite bloques a <=3 bloques de una veta ya incluida)
                List<int[]> vetas = new ArrayList<>();
                for (int[] bloque : lista) {
                    boolean mismaVeta = false;
                    for (int[] v : vetas) {
                        if (Math.abs(bloque[0] - v[0]) <= 3 &&
                            Math.abs(bloque[1] - v[1]) <= 3 &&
                            Math.abs(bloque[2] - v[2]) <= 3) {
                            mismaVeta = true;
                            break;
                        }
                    }
                    if (!mismaVeta) {
                        vetas.add(bloque);
                        if (vetas.size() >= 5) break;
                    }
                }

                if (!vetas.isEmpty()) {
                    sb.append("\nORE|").append(entry.getKey()).append("|");
                    for (int i = 0; i < vetas.size(); i++) {
                        int[] v = vetas.get(i);
                        if (i > 0) sb.append(";");
                        sb.append(v[0]).append(",").append(v[1]).append(",").append(v[2]);
                    }
                }
            }

            String mensaje = sb.toString();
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
