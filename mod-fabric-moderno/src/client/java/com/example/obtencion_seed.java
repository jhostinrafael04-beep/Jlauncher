package com.example;

import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;

import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.InetAddress;
import java.nio.charset.StandardCharsets;
import java.util.HashSet;
import java.util.Optional;
import java.util.Set;

public class obtencion_seed {
    private static final Set<Long> CHUNKS_ESCANEADOS = new HashSet<>();
    private static final Set<String> PISTAS_ENVIADAS = new HashSet<>();
    private static Level ultimoLevel = null;
    private static int contadorTicks = 0;

    private static int ultimoBiomaX = Integer.MAX_VALUE;
    private static int ultimoBiomaZ = Integer.MAX_VALUE;
    private static String ultimoBiomaNombre = "";

    private static long packChunk(int cx, int cz) {
        return (((long) cx) << 32) | (cz & 0xFFFFFFFFL);
    }

    public static void alHacerTick(Minecraft client) {
        if (client == null || client.player == null || client.level == null) return;
        contadorTicks++;
        if (contadorTicks < 20) return; // 1 vez por segundo
        contadorTicks = 0;

        escanearEntorno(client);
        enviarBiomaActual(client);
    }

    private static void enviarBiomaActual(Minecraft client) {
        if (client.level.dimension() != Level.OVERWORLD) return;

        int px = client.player.getBlockX();
        int py = client.player.getBlockY();
        int pz = client.player.getBlockZ();

        String bioma = "";
        try {
            Holder<Biome> holder = client.level.getBiome(new BlockPos(px, py, pz));
            Optional<ResourceKey<Biome>> keyOpt = holder.unwrapKey();
            if (keyOpt.isPresent()) {
                String raw = keyOpt.get().toString();
                int idx = raw.lastIndexOf(" / ");
                if (idx != -1 && raw.endsWith("]")) {
                    bioma = raw.substring(idx + 3, raw.length() - 1);
                }
            }
        } catch (Exception ignored) {}

        if (bioma.isEmpty()) return;
        if (bioma.equals(ultimoBiomaNombre) && Math.abs(px - ultimoBiomaX) < 32 && Math.abs(pz - ultimoBiomaZ) < 32) {
            return;
        }
        ultimoBiomaNombre = bioma;
        ultimoBiomaX = px;
        ultimoBiomaZ = pz;

        enviarUdp("SEED_BIOME|" + bioma + "|" + px + "|" + pz);
    }

    public static void escanearEntorno(Minecraft client) {
        if (client.player == null || client.level == null) return;
        Level level = client.level;

        if (level != ultimoLevel) {
            CHUNKS_ESCANEADOS.clear();
            ultimoLevel = level;
        }
        if (level.dimension() != Level.OVERWORLD) return;

        int pCx = client.player.getBlockX() >> 4;
        int pCz = client.player.getBlockZ() >> 4;
        int procesados = 0;

        for (int r = 0; r <= 4 && procesados < 3; r++) {
            for (int dx = -r; dx <= r && procesados < 3; dx++) {
                for (int dz = -r; dz <= r && procesados < 3; dz++) {
                    if (Math.abs(dx) != r && Math.abs(dz) != r) continue;
                    int cx = pCx + dx;
                    int cz = pCz + dz;
                    long key = packChunk(cx, cz);
                    if (CHUNKS_ESCANEADOS.contains(key)) continue;

                    BlockPos prueba = new BlockPos(cx * 16 + 8, 64, cz * 16 + 8);
                    if (level.getBlockState(prueba).is(Blocks.VOID_AIR)) continue;

                    CHUNKS_ESCANEADOS.add(key);
                    escanearChunk(level, cx, cz);
                    procesados++;
                }
            }
        }

        if (CHUNKS_ESCANEADOS.size() > 6000) {
            CHUNKS_ESCANEADOS.clear();
        }
    }

    private static void escanearChunk(Level level, int cx, int cz) {
        int baseX = cx * 16;
        int baseZ = cz * 16;
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        BlockPos.MutableBlockPos check = new BlockPos.MutableBlockPos();

        for (int y = 55; y <= 112; y++) {
            for (int lx = 0; lx < 16; lx++) {
                int wx = baseX + lx;
                for (int lz = 0; lz < 16; lz++) {
                    int wz = baseZ + lz;
                    pos.set(wx, y, wz);
                    BlockState st = level.getBlockState(pos);

                    if (st.is(Blocks.BLUE_TERRACOTTA)) {
                        if (esTemploDesierto(level, check, wx, y, wz)) {
                            enviarPista("templo_desierto", Math.floorDiv(wx, 16), Math.floorDiv(wz, 16));
                            return;
                        }
                    } else if (st.is(Blocks.CAULDRON)) {
                        if (esChozaBruja(level, check, wx, y, wz)) {
                            enviarPista("bruja", Math.floorDiv(wx, 16), Math.floorDiv(wz, 16));
                            return;
                        }
                    } else if (st.is(Blocks.RED_BED)) {
                        if (esIglu(level, check, wx, y, wz)) {
                            enviarPista("iglu", Math.floorDiv(wx, 16), Math.floorDiv(wz, 16));
                            return;
                        }
                    } else if (st.is(Blocks.CHISELED_STONE_BRICKS)) {
                        if (esTemploJungla(level, check, wx, y, wz)) {
                            enviarPista("templo_jungla", Math.floorDiv(wx, 16), Math.floorDiv(wz, 16));
                            return;
                        }
                    }
                }
            }
        }
    }

    private static boolean esTemploDesierto(Level level, BlockPos.MutableBlockPos p, int x, int y, int z) {
        return level.getBlockState(p.set(x + 1, y, z + 1)).is(Blocks.ORANGE_TERRACOTTA)
            && level.getBlockState(p.set(x - 1, y, z + 1)).is(Blocks.ORANGE_TERRACOTTA)
            && level.getBlockState(p.set(x + 1, y, z - 1)).is(Blocks.ORANGE_TERRACOTTA)
            && level.getBlockState(p.set(x - 1, y, z - 1)).is(Blocks.ORANGE_TERRACOTTA)
            && level.getBlockState(p.set(x + 2, y, z)).is(Blocks.ORANGE_TERRACOTTA)
            && level.getBlockState(p.set(x - 2, y, z)).is(Blocks.ORANGE_TERRACOTTA)
            && level.getBlockState(p.set(x, y, z + 2)).is(Blocks.ORANGE_TERRACOTTA)
            && level.getBlockState(p.set(x, y, z - 2)).is(Blocks.ORANGE_TERRACOTTA);
    }

    private static boolean esChozaBruja(Level level, BlockPos.MutableBlockPos p, int x, int y, int z) {
        if (!level.getBlockState(p.set(x, y - 1, z)).is(Blocks.SPRUCE_PLANKS)) return false;
        boolean tieneMesa = false;
        boolean tieneHongo = false;
        for (int dx = -3; dx <= 3; dx++) {
            for (int dz = -3; dz <= 3; dz++) {
                if (Math.abs(dx) <= 2 && Math.abs(dz) <= 2) {
                    if (level.getBlockState(p.set(x + dx, y, z + dz)).is(Blocks.CRAFTING_TABLE)) {
                        tieneMesa = true;
                    }
                }
                if (level.getBlockState(p.set(x + dx, y, z + dz)).is(Blocks.POTTED_RED_MUSHROOM)
                    || level.getBlockState(p.set(x + dx, y + 1, z + dz)).is(Blocks.POTTED_RED_MUSHROOM)) {
                    tieneHongo = true;
                }
            }
        }
        return tieneMesa && tieneHongo;
    }

    private static boolean esIglu(Level level, BlockPos.MutableBlockPos p, int x, int y, int z) {
        boolean tieneHorno = false;
        boolean tieneMesa = false;
        boolean tieneNieve = false;
        boolean tieneHielo = false;
        for (int dx = -3; dx <= 3; dx++) {
            for (int dz = -3; dz <= 3; dz++) {
                BlockState s0 = level.getBlockState(p.set(x + dx, y, z + dz));
                BlockState s1 = level.getBlockState(p.set(x + dx, y + 1, z + dz));
                if (s0.is(Blocks.FURNACE)) tieneHorno = true;
                if (s0.is(Blocks.CRAFTING_TABLE)) tieneMesa = true;
                if (s1.is(Blocks.SNOW_BLOCK)) tieneNieve = true;
                if (s1.is(Blocks.ICE)) tieneHielo = true;
            }
        }
        return tieneHorno && tieneMesa && tieneNieve && tieneHielo;
    }

    private static boolean esTemploJungla(Level level, BlockPos.MutableBlockPos p, int x, int y, int z) {
        boolean tieneMusgo = false;
        boolean tieneMecanismo = false;
        for (int dy = -2; dy <= 2; dy++) {
            for (int dx = -5; dx <= 5; dx++) {
                for (int dz = -5; dz <= 5; dz++) {
                    BlockState s = level.getBlockState(p.set(x + dx, y + dy, z + dz));
                    if (s.is(Blocks.MOSSY_COBBLESTONE)) tieneMusgo = true;
                    if (s.is(Blocks.STICKY_PISTON) || s.is(Blocks.DISPENSER)) tieneMecanismo = true;
                    if (tieneMusgo && tieneMecanismo) return true;
                }
            }
        }
        return false;
    }

    private static void enviarPista(String tipo, int cx, int cz) {
        String clave = tipo + "|" + cx + "|" + cz;
        if (!PISTAS_ENVIADAS.add(clave)) return;
        enviarUdp("SEED_CLUE|" + clave);
    }

    private static void enviarUdp(String msg) {
        int puerto = Integer.getInteger("radar.port", 25599);
        new Thread(() -> {
            try (DatagramSocket socket = new DatagramSocket()) {
                byte[] datos = msg.getBytes(StandardCharsets.UTF_8);
                DatagramPacket packet = new DatagramPacket(
                    datos, datos.length, InetAddress.getByName("127.0.0.1"), puerto
                );
                socket.send(packet);
            } catch (Exception ignored) {}
        }).start();
    }
}
