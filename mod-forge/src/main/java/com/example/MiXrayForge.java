package com.example;

import com.mojang.blaze3d.platform.InputConstants;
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
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import org.lwjgl.glfw.GLFW;

import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.InetAddress;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.IdentityHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;

@Mod("mixray")
@Mod.EventBusSubscriber(modid = "mixray", bus = Mod.EventBusSubscriber.Bus.FORGE, value = Dist.CLIENT)
public class MiXrayForge {
    public static boolean xrayActivo = false;
    public static volatile boolean visionNocturnaActiva = true;
    public static volatile Set<Block> BLOQUES_XRAY_VISIBLES = Collections.emptySet();

    private static int contadorTicks = 0;
    private static int contadorConfig = 40;
    private static boolean visionAnterior = true;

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

        BLOQUES_OBJETIVO.put(Blocks.RAW_IRON_BLOCK, "Bloques Crudos");
        BLOQUES_OBJETIVO.put(Blocks.RAW_COPPER_BLOCK, "Bloques Crudos");

        BLOQUES_OBJETIVO.put(Blocks.SPAWNER, "Spawners");
        BLOQUES_OBJETIVO.put(Blocks.OBSIDIAN, "Obsidiana");

        BLOQUES_OBJETIVO.put(Blocks.CHEST, "Cofres / Barriles");
        BLOQUES_OBJETIVO.put(Blocks.TRAPPED_CHEST, "Cofres / Barriles");
        BLOQUES_OBJETIVO.put(Blocks.BARREL, "Cofres / Barriles");

        BLOQUES_XRAY_VISIBLES = Collections.unmodifiableSet(BLOQUES_OBJETIVO.keySet());
    }

    private static boolean flagJson(String txt, String clave) {
        return !txt.contains("\"" + clave + "\": false") && !txt.contains("\"" + clave + "\":false");
    }

    private static void recargarConfigXray() {
        try {
            Path ruta = Path.of("xray_config.json");
            if (!Files.exists(ruta)) {
                visionNocturnaActiva = true;
                BLOQUES_XRAY_VISIBLES = Collections.unmodifiableSet(BLOQUES_OBJETIVO.keySet());
                return;
            }

            String txt = Files.readString(ruta, StandardCharsets.UTF_8);
            visionNocturnaActiva = flagJson(txt, "vision_nocturna");

            Set<Block> nuevo = Collections.newSetFromMap(new IdentityHashMap<>());
            if (flagJson(txt, "diamante")) {
                nuevo.add(Blocks.DIAMOND_ORE);
                nuevo.add(Blocks.DEEPSLATE_DIAMOND_ORE);
            }
            if (flagJson(txt, "hierro")) {
                nuevo.add(Blocks.IRON_ORE);
                nuevo.add(Blocks.DEEPSLATE_IRON_ORE);
            }
            if (flagJson(txt, "oro")) {
                nuevo.add(Blocks.GOLD_ORE);
                nuevo.add(Blocks.DEEPSLATE_GOLD_ORE);
                nuevo.add(Blocks.NETHER_GOLD_ORE);
            }
            if (flagJson(txt, "escombros")) {
                nuevo.add(Blocks.ANCIENT_DEBRIS);
            }
            if (flagJson(txt, "cobre")) {
                nuevo.add(Blocks.COPPER_ORE);
                nuevo.add(Blocks.DEEPSLATE_COPPER_ORE);
            }
            if (flagJson(txt, "redstone")) {
                nuevo.add(Blocks.REDSTONE_ORE);
                nuevo.add(Blocks.DEEPSLATE_REDSTONE_ORE);
            }
            if (flagJson(txt, "lapislazuli")) {
                nuevo.add(Blocks.LAPIS_ORE);
                nuevo.add(Blocks.DEEPSLATE_LAPIS_ORE);
            }
            if (flagJson(txt, "carbon")) {
                nuevo.add(Blocks.COAL_ORE);
                nuevo.add(Blocks.DEEPSLATE_COAL_ORE);
            }
            if (flagJson(txt, "esmeralda")) {
                nuevo.add(Blocks.EMERALD_ORE);
                nuevo.add(Blocks.DEEPSLATE_EMERALD_ORE);
            }
            if (flagJson(txt, "cuarzo")) {
                nuevo.add(Blocks.NETHER_QUARTZ_ORE);
            }
            if (flagJson(txt, "crudos")) {
                nuevo.add(Blocks.RAW_IRON_BLOCK);
                nuevo.add(Blocks.RAW_COPPER_BLOCK);
            }
            if (flagJson(txt, "spawners")) {
                nuevo.add(Blocks.SPAWNER);
            }
            if (flagJson(txt, "obsidiana")) {
                nuevo.add(Blocks.OBSIDIAN);
            }
            if (flagJson(txt, "cofres")) {
                nuevo.add(Blocks.CHEST);
                nuevo.add(Blocks.TRAPPED_CHEST);
                nuevo.add(Blocks.BARREL);
            }

            BLOQUES_XRAY_VISIBLES = Collections.unmodifiableSet(nuevo);
        } catch (Exception ignored) {}
    }

    private static boolean noOcluye(Level level, BlockPos.MutableBlockPos p, int x, int y, int z) {
        p.set(x, y, z);
        BlockState st = level.getBlockState(p);
        return st.isAir() || !st.canOcclude();
    }

    private static boolean esExpuesto(Level level, BlockPos.MutableBlockPos p, int x, int y, int z) {
        return noOcluye(level, p, x + 1, y, z) || noOcluye(level, p, x - 1, y, z)
            || noOcluye(level, p, x, y + 1, z) || noOcluye(level, p, x, y - 1, z)
            || noOcluye(level, p, x, y, z + 1) || noOcluye(level, p, x, y, z - 1);
    }

    private static void agregarSinDuplicarVeta(List<int[]> destino, int[] candidato, int limite) {
        if (destino.size() >= limite) return;
        for (int[] v : destino) {
            if (Math.abs(candidato[0] - v[0]) <= 3 &&
                Math.abs(candidato[1] - v[1]) <= 3 &&
                Math.abs(candidato[2] - v[2]) <= 3) {
                return;
            }
        }
        destino.add(candidato);
    }

    @SubscribeEvent
    public static void onClientTick(TickEvent.ClientTickEvent event) {
        if (event.phase != TickEvent.Phase.END) return;

        Minecraft client = Minecraft.getInstance();
        if (client.getWindow() == null || client.player == null || client.level == null) return;

        contadorConfig++;
        if (contadorConfig >= 40) {
            contadorConfig = 0;
            recargarConfigXray();
        }

        if (visionNocturnaActiva) {
            client.player.forceAddEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, 300, 0, false, false), null);
        } else if (visionAnterior) {
            client.player.removeEffect(MobEffects.NIGHT_VISION);
        }
        visionAnterior = visionNocturnaActiva;

        boolean presionando = client.screen == null &&
                InputConstants.isKeyDown(client.getWindow().getWindow(), GLFW.GLFW_KEY_X);

        if (presionando != xrayActivo) {
            xrayActivo = presionando;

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
                    bioma = keyOpt.get().location().toString();
                }
            } catch (Exception ignored) {}

            Map<String, List<int[]>> encontrados = new HashMap<>();
            BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
            BlockPos.MutableBlockPos checkPos = new BlockPos.MutableBlockPos();

            int yMin = Math.max(-64, yActual - RADIO_Y);
            int yMax = Math.min(320, yActual + RADIO_Y);

            for (int dy = yMin; dy <= yMax; dy++) {
                int distY = dy - yActual;
                for (int dx = -RADIO_XZ; dx <= RADIO_XZ; dx++) {
                    for (int dz = -RADIO_XZ; dz <= RADIO_XZ; dz++) {
                        int bx = xActual + dx;
                        int bz = zActual + dz;
                        pos.set(bx, dy, bz);
                        Block b = client.level.getBlockState(pos).getBlock();
                        String categoria = BLOQUES_OBJETIVO.get(b);
                        if (categoria != null) {
                            int distSq = dx * dx + distY * distY + dz * dz;
                            int exp = esExpuesto(client.level, checkPos, bx, dy, bz) ? 1 : 0;
                            encontrados.computeIfAbsent(categoria, k -> new ArrayList<>())
                                    .add(new int[]{bx, dy, bz, distSq, exp});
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

                List<int[]> vetasExp = new ArrayList<>();
                List<int[]> vetasOcu = new ArrayList<>();

                for (int[] bloque : lista) {
                    if (bloque[4] == 1) {
                        agregarSinDuplicarVeta(vetasExp, bloque, 5);
                    } else {
                        agregarSinDuplicarVeta(vetasOcu, bloque, 4);
                    }
                    if (vetasExp.size() >= 5 && vetasOcu.size() >= 4) break;
                }

                List<int[]> combinadas = new ArrayList<>(vetasExp);
                combinadas.addAll(vetasOcu);

                if (!combinadas.isEmpty()) {
                    sb.append("\nORE|").append(entry.getKey()).append("|");
                    for (int i = 0; i < combinadas.size(); i++) {
                        int[] v = combinadas.get(i);
                        if (i > 0) sb.append(";");
                        sb.append(v[0]).append(",").append(v[1]).append(",").append(v[2])
                          .append(",").append(v[4] == 1 ? "E" : "H");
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
