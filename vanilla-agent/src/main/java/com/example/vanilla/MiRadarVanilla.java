package com.example.vanilla;

import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.InetAddress;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.IdentityHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

public class MiRadarVanilla {
    private static final int PUERTO_UDP = Integer.getInteger("radar.port", 25599);
    private static final int RADIO_XZ = 18;
    private static final int RADIO_Y = 12;

    private static final Map<String, String> classMap = new HashMap<>();
    private static final Map<String, Map<String, String>> fieldMap = new HashMap<>();
    private static final Map<String, Map<String, String>> methodMap = new HashMap<>();

    private static boolean initAttempted = false;
    private static boolean initOk = false;

    private static Field fPlayer;
    private static Field fLevel;
    private static Method mGetBlockX, mGetBlockY, mGetBlockZ;
    private static Method mGetX, mGetY, mGetZ;
    private static Method mDimension, mGetBiome, mGetBlockState;
    private static Method mUnwrapKey;
    private static Method mSetPos;
    private static Method mGetBlock, mIsAir, mCanOcclude;
    private static Class<?> clsMutablePos;

    private static final Map<Object, String> BLOQUES_OBJETIVO = new IdentityHashMap<>();

    private static int contadorTicks = 0;
    private static int ultimoX = Integer.MAX_VALUE;
    private static int ultimoY = Integer.MAX_VALUE;
    private static int ultimoZ = Integer.MAX_VALUE;

    public static void cargarMapeos() {
        String ruta = System.getProperty("radar.mappings", "");
        if (ruta == null || ruta.isEmpty()) return;
        try {
            Path p = Path.of(ruta);
            if (!Files.exists(p)) return;
            List<String> lineas = Files.readAllLines(p, StandardCharsets.UTF_8);
            String claseActual = null;
            for (String raw : lineas) {
                if (raw.isEmpty() || raw.startsWith("#")) continue;
                if (!raw.startsWith(" ")) {
                    int idx = raw.indexOf(" -> ");
                    if (idx > 0 && raw.endsWith(":")) {
                        claseActual = raw.substring(0, idx).trim();
                        String obf = raw.substring(idx + 4, raw.length() - 1).trim();
                        classMap.put(claseActual, obf);
                    }
                } else if (claseActual != null) {
                    String linea = raw.trim();
                    int arrow = linea.indexOf(" -> ");
                    if (arrow <= 0) continue;
                    String izq = linea.substring(0, arrow).trim();
                    String obf = linea.substring(arrow + 4).trim();
                    int paren = izq.indexOf('(');
                    if (paren > 0) {
                        int espacio = izq.lastIndexOf(' ', paren);
                        if (espacio > 0) {
                            String nombreMetodo = izq.substring(espacio + 1, paren);
                            String args = izq.substring(paren).replace(" ", "");
                            methodMap.computeIfAbsent(claseActual, k -> new HashMap<>())
                                    .put(nombreMetodo + args, obf);
                        }
                    } else {
                        int espacio = izq.lastIndexOf(' ');
                        if (espacio > 0) {
                            String nombreCampo = izq.substring(espacio + 1);
                            fieldMap.computeIfAbsent(claseActual, k -> new HashMap<>())
                                    .put(nombreCampo, obf);
                        }
                    }
                }
            }
        } catch (Throwable ignored) {}
    }

    private static String mapClass(String readable) {
        return classMap.getOrDefault(readable, readable);
    }

    private static String mapField(String readableClass, String readableField) {
        Map<String, String> m = fieldMap.get(readableClass);
        return (m != null) ? m.getOrDefault(readableField, readableField) : readableField;
    }

    private static String mapMethod(String[] readableClasses, String sig, String fallbackName) {
        for (String rc : readableClasses) {
            Map<String, String> m = methodMap.get(rc);
            if (m != null && m.containsKey(sig)) {
                return m.get(sig);
            }
        }
        return fallbackName;
    }

    public static String getClaseMinecraftInterna() {
        return mapClass("net.minecraft.client.Minecraft").replace('.', '/');
    }

    public static String getMetodoTick() {
        return mapMethod(new String[]{"net.minecraft.client.Minecraft"}, "tick()", "tick");
    }

    private static Method buscarMetodo(Class<?> cls, String nombre, Class<?>... params) {
        Class<?> cur = cls;
        while (cur != null) {
            try {
                Method m = cur.getDeclaredMethod(nombre, params);
                m.setAccessible(true);
                return m;
            } catch (NoSuchMethodException ignored) {}
            for (Class<?> iface : cur.getInterfaces()) {
                Method m = buscarMetodoEnInterfaz(iface, nombre, params);
                if (m != null) return m;
            }
            cur = cur.getSuperclass();
        }
        return null;
    }

    private static Method buscarMetodoEnInterfaz(Class<?> iface, String nombre, Class<?>... params) {
        try {
            Method m = iface.getDeclaredMethod(nombre, params);
            m.setAccessible(true);
            return m;
        } catch (NoSuchMethodException ignored) {}
        for (Class<?> sub : iface.getInterfaces()) {
            Method m = buscarMetodoEnInterfaz(sub, nombre, params);
            if (m != null) return m;
        }
        return null;
    }

    private static void registrarBloque(Class<?> clsBlocks, String campo, String categoria) {
        try {
            String obf = mapField("net.minecraft.world.level.block.Blocks", campo);
            Field f = clsBlocks.getDeclaredField(obf);
            f.setAccessible(true);
            Object val = f.get(null);
            if (val != null) {
                BLOQUES_OBJETIVO.put(val, categoria);
            }
        } catch (Throwable ignored) {}
    }

    private static void inicializarReflexion(ClassLoader cl) {
        try {
            Class<?> clsMc = cl.loadClass(mapClass("net.minecraft.client.Minecraft"));
            fPlayer = clsMc.getDeclaredField(mapField("net.minecraft.client.Minecraft", "player"));
            fPlayer.setAccessible(true);
            fLevel = clsMc.getDeclaredField(mapField("net.minecraft.client.Minecraft", "level"));
            fLevel.setAccessible(true);

            Class<?> clsPos = cl.loadClass(mapClass("net.minecraft.core.BlockPos"));
            clsMutablePos = cl.loadClass(mapClass("net.minecraft.core.BlockPos$MutableBlockPos"));
            mSetPos = buscarMetodo(
                clsMutablePos,
                mapMethod(new String[]{"net.minecraft.core.BlockPos$MutableBlockPos"}, "set(int,int,int)", "set"),
                int.class, int.class, int.class
            );

            Class<?> clsEntity = cl.loadClass(mapClass("net.minecraft.world.entity.Entity"));
            String[] clsPlayerChain = {
                "net.minecraft.client.player.LocalPlayer",
                "net.minecraft.world.entity.player.Player",
                "net.minecraft.world.entity.Entity"
            };
            mGetBlockX = buscarMetodo(clsEntity, mapMethod(clsPlayerChain, "getBlockX()", "getBlockX"));
            mGetBlockY = buscarMetodo(clsEntity, mapMethod(clsPlayerChain, "getBlockY()", "getBlockY"));
            mGetBlockZ = buscarMetodo(clsEntity, mapMethod(clsPlayerChain, "getBlockZ()", "getBlockZ"));
            mGetX = buscarMetodo(clsEntity, mapMethod(clsPlayerChain, "getX()", "getX"));
            mGetY = buscarMetodo(clsEntity, mapMethod(clsPlayerChain, "getY()", "getY"));
            mGetZ = buscarMetodo(clsEntity, mapMethod(clsPlayerChain, "getZ()", "getZ"));

            Class<?> clsLevel = cl.loadClass(mapClass("net.minecraft.world.level.Level"));
            String[] clsLevelChain = {
                "net.minecraft.client.multiplayer.ClientLevel",
                "net.minecraft.world.level.Level",
                "net.minecraft.world.level.LevelReader",
                "net.minecraft.world.level.BlockGetter"
            };
            mDimension = buscarMetodo(clsLevel, mapMethod(clsLevelChain, "dimension()", "dimension"));
            mGetBiome = buscarMetodo(clsLevel, mapMethod(clsLevelChain, "getBiome(net.minecraft.core.BlockPos)", "getBiome"), clsPos);
            mGetBlockState = buscarMetodo(clsLevel, mapMethod(clsLevelChain, "getBlockState(net.minecraft.core.BlockPos)", "getBlockState"), clsPos);

            Class<?> clsHolder = cl.loadClass(mapClass("net.minecraft.core.Holder"));
            mUnwrapKey = buscarMetodo(clsHolder, mapMethod(new String[]{"net.minecraft.core.Holder"}, "unwrapKey()", "unwrapKey"));

            Class<?> clsStateBase = cl.loadClass(mapClass("net.minecraft.world.level.block.state.BlockBehaviour$BlockStateBase"));
            String[] clsStateChain = {
                "net.minecraft.world.level.block.state.BlockState",
                "net.minecraft.world.level.block.state.BlockBehaviour$BlockStateBase"
            };
            mGetBlock = buscarMetodo(clsStateBase, mapMethod(clsStateChain, "getBlock()", "getBlock"));
            mIsAir = buscarMetodo(clsStateBase, mapMethod(clsStateChain, "isAir()", "isAir"));
            mCanOcclude = buscarMetodo(clsStateBase, mapMethod(clsStateChain, "canOcclude()", "canOcclude"));

            Class<?> clsBlocks = cl.loadClass(mapClass("net.minecraft.world.level.block.Blocks"));
            registrarBloque(clsBlocks, "DIAMOND_ORE", "Diamante");
            registrarBloque(clsBlocks, "DEEPSLATE_DIAMOND_ORE", "Diamante");
            registrarBloque(clsBlocks, "IRON_ORE", "Hierro");
            registrarBloque(clsBlocks, "DEEPSLATE_IRON_ORE", "Hierro");
            registrarBloque(clsBlocks, "GOLD_ORE", "Oro");
            registrarBloque(clsBlocks, "DEEPSLATE_GOLD_ORE", "Oro");
            registrarBloque(clsBlocks, "NETHER_GOLD_ORE", "Oro");
            registrarBloque(clsBlocks, "ANCIENT_DEBRIS", "Escombros (Netherite)");
            registrarBloque(clsBlocks, "COPPER_ORE", "Cobre");
            registrarBloque(clsBlocks, "DEEPSLATE_COPPER_ORE", "Cobre");
            registrarBloque(clsBlocks, "REDSTONE_ORE", "Redstone");
            registrarBloque(clsBlocks, "DEEPSLATE_REDSTONE_ORE", "Redstone");
            registrarBloque(clsBlocks, "LAPIS_ORE", "Lapislázuli");
            registrarBloque(clsBlocks, "DEEPSLATE_LAPIS_ORE", "Lapislázuli");
            registrarBloque(clsBlocks, "COAL_ORE", "Carbón");
            registrarBloque(clsBlocks, "DEEPSLATE_COAL_ORE", "Carbón");
            registrarBloque(clsBlocks, "EMERALD_ORE", "Esmeralda");
            registrarBloque(clsBlocks, "DEEPSLATE_EMERALD_ORE", "Esmeralda");
            registrarBloque(clsBlocks, "NETHER_QUARTZ_ORE", "Cuarzo");
            registrarBloque(clsBlocks, "RAW_IRON_BLOCK", "Bloques Crudos");
            registrarBloque(clsBlocks, "RAW_COPPER_BLOCK", "Bloques Crudos");
            registrarBloque(clsBlocks, "SPAWNER", "Spawners");
            registrarBloque(clsBlocks, "OBSIDIAN", "Obsidiana");
            registrarBloque(clsBlocks, "CHEST", "Cofres / Barriles");
            registrarBloque(clsBlocks, "TRAPPED_CHEST", "Cofres / Barriles");
            registrarBloque(clsBlocks, "BARREL", "Cofres / Barriles");

            initOk = (mGetBlockState != null && mSetPos != null && mGetBlock != null && !BLOQUES_OBJETIVO.isEmpty());
        } catch (Throwable ignored) {
            initOk = false;
        }
    }

    private static boolean noOcluye(Object level, Object checkPos, int x, int y, int z) throws Exception {
        mSetPos.invoke(checkPos, x, y, z);
        Object st = mGetBlockState.invoke(level, checkPos);
        if (mIsAir != null && (Boolean) mIsAir.invoke(st)) return true;
        if (mCanOcclude != null && !((Boolean) mCanOcclude.invoke(st))) return true;
        return false;
    }

    private static boolean esExpuesto(Object level, Object checkPos, int x, int y, int z) throws Exception {
        return noOcluye(level, checkPos, x + 1, y, z) || noOcluye(level, checkPos, x - 1, y, z)
            || noOcluye(level, checkPos, x, y + 1, z) || noOcluye(level, checkPos, x, y - 1, z)
            || noOcluye(level, checkPos, x, y, z + 1) || noOcluye(level, checkPos, x, y, z - 1);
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

    public static void onTick(Object mc) {
        try {
            if (!initAttempted) {
                initAttempted = true;
                inicializarReflexion(mc.getClass().getClassLoader());
            }
            if (!initOk) return;

            Object player = fPlayer.get(mc);
            Object level = fLevel.get(mc);
            if (player == null || level == null) return;

            int xActual = (mGetBlockX != null) ? (Integer) mGetBlockX.invoke(player) : (int) Math.floor((Double) mGetX.invoke(player));
            int yActual = (mGetBlockY != null) ? (Integer) mGetBlockY.invoke(player) : (int) Math.floor((Double) mGetY.invoke(player));
            int zActual = (mGetBlockZ != null) ? (Integer) mGetBlockZ.invoke(player) : (int) Math.floor((Double) mGetZ.invoke(player));

            boolean cambioBloque = (xActual != ultimoX || yActual != ultimoY || zActual != ultimoZ);
            contadorTicks++;
            if (!((cambioBloque && contadorTicks >= 10) || contadorTicks >= 20)) return;

            contadorTicks = 0;
            ultimoX = xActual;
            ultimoY = yActual;
            ultimoZ = zActual;

            String dim = "minecraft:overworld";
            if (mDimension != null) {
                String rawDim = String.valueOf(mDimension.invoke(level)).toLowerCase();
                if (rawDim.contains("the_nether")) dim = "minecraft:the_nether";
                else if (rawDim.contains("the_end")) dim = "minecraft:the_end";
            }

            Object pos = clsMutablePos.getConstructor().newInstance();
            Object checkPos = clsMutablePos.getConstructor().newInstance();

            String bioma = "minecraft:plains";
            if (mGetBiome != null && mUnwrapKey != null) {
                try {
                    mSetPos.invoke(pos, xActual, yActual, zActual);
                    Object holder = mGetBiome.invoke(level, pos);
                    Optional<?> opt = (Optional<?>) mUnwrapKey.invoke(holder);
                    if (opt != null && opt.isPresent()) {
                        String raw = opt.get().toString();
                        int idx = raw.lastIndexOf(" / ");
                        if (idx != -1 && raw.endsWith("]")) {
                            bioma = raw.substring(idx + 3, raw.length() - 1);
                        }
                    }
                } catch (Throwable ignored) {}
            }

            Map<String, List<int[]>> encontrados = new HashMap<>();
            int yMin = Math.max(-64, yActual - RADIO_Y);
            int yMax = Math.min(320, yActual + RADIO_Y);

            for (int dy = yMin; dy <= yMax; dy++) {
                int distY = dy - yActual;
                for (int dx = -RADIO_XZ; dx <= RADIO_XZ; dx++) {
                    for (int dz = -RADIO_XZ; dz <= RADIO_XZ; dz++) {
                        int bx = xActual + dx;
                        int bz = zActual + dz;
                        mSetPos.invoke(pos, bx, dy, bz);
                        Object st = mGetBlockState.invoke(level, pos);
                        Object b = mGetBlock.invoke(st);
                        String categoria = BLOQUES_OBJETIVO.get(b);
                        if (categoria != null) {
                            int distSq = dx * dx + distY * distY + dz * dz;
                            int exp = esExpuesto(level, checkPos, bx, dy, bz) ? 1 : 0;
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
                    if (bloque[4] == 1) agregarSinDuplicarVeta(vetasExp, bloque, 5);
                    else agregarSinDuplicarVeta(vetasOcu, bloque, 4);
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

            final String mensaje = sb.toString();
            new Thread(() -> {
                try (DatagramSocket socket = new DatagramSocket()) {
                    byte[] datos = mensaje.getBytes(StandardCharsets.UTF_8);
                    DatagramPacket paquete = new DatagramPacket(
                        datos, datos.length, InetAddress.getByName("127.0.0.1"), PUERTO_UDP
                    );
                    socket.send(paquete);
                } catch (Exception ignored) {}
            }).start();
        } catch (Throwable ignored) {}
    }
}
