package com.example;

import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.gizmos.GizmoStyle;
import net.minecraft.gizmos.Gizmos;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;

import java.util.Set;

public class HologramaError {
    public static volatile boolean marcarSobrantesEnAire = true;

    public static final GizmoStyle ESTILO_ERROR = GizmoStyle.stroke(0xFFFF2222, 2.6F);
    public static final GizmoStyle ESTILO_SOBRANTE = GizmoStyle.stroke(0xDDFF3333, 2.2F);

    public static String extraerIdBloque(BlockState estado) {
        String raw = estado.toString();
        int i1 = raw.indexOf(':');
        int i2 = raw.indexOf('}');
        if (i1 >= 0 && i2 > i1) {
            return raw.substring(i1 + 1, i2);
        }
        return raw.toLowerCase();
    }

    public static boolean esBloqueErroneo(String tipoEsperado, BlockState estadoReal) {
        if (estadoReal.isAir()) {
            return false; // Si está vacío, falta colocarlo (no es error rojo)
        }
        String raw = estadoReal.toString();
        String id = extraerIdBloque(estadoReal);

        switch (tipoEsperado) {
            case "mob_spot":
                return false;
            case "water":
                return !(id.equals("water") || !estadoReal.getFluidState().isEmpty() || raw.contains("waterlogged=true"));
            case "lava":
                return !id.equals("lava");
            case "glass":
                return !id.contains("glass");
            case "bed":
                return !id.endsWith("_bed");
            case "dirt":
                return !(id.equals("dirt") || id.equals("farmland") || id.equals("grass_block")
                    || id.equals("dirt_path") || id.equals("coarse_dirt") || id.equals("moss_block")
                    || id.equals("soul_sand") || id.equals("gravel"));
            case "hopper":
                return !id.equals("hopper");
            case "chest":
                return !(id.contains("chest") || id.equals("barrel"));
            case "trapdoor":
                return !id.contains("trapdoor");
            case "leaves":
                return !(id.contains("leaves") || id.contains("slab") || id.contains("carpet"));
            case "piston":
                return !(id.contains("piston") || id.equals("dispenser") || id.equals("dropper"));
            case "observer":
                return !(id.equals("observer") || id.equals("comparator"));
            case "redstone":
                return !(id.contains("redstone") || id.equals("repeater") || id.equals("comparator")
                    || id.equals("lever") || id.contains("button"));
            case "magma":
                return !(id.equals("magma_block") || id.contains("furnace") || id.equals("smoker"));
            case "campfire":
                return !id.contains("campfire");
            case "rail":
                return !id.contains("rail");
            case "sign":
                return !id.contains("sign");
            case "composter":
                return !(id.equals("composter") || id.equals("lectern") || id.equals("barrel")
                    || id.equals("brewing_stand") || id.equals("cauldron") || id.contains("table")
                    || id.equals("grindstone") || id.equals("stonecutter") || id.equals("loom")
                    || id.equals("blast_furnace") || id.equals("smoker"));
            case "carpet":
                return !(id.contains("carpet") || id.contains("torch") || id.contains("lantern")
                    || id.equals("glowstone") || id.equals("sea_lantern") || id.contains("button")
                    || id.equals("lever"));
            case "turtle_egg":
                return !id.contains("turtle_egg");
            default:
                // "solid": marca error si en lugar de bloque sólido pusiste agua, lava, trampilla o cama
                return id.equals("water") || id.equals("lava") || id.contains("trapdoor") || id.endsWith("_bed");
        }
    }

    public static void emitirSobrantes(
        Minecraft client,
        int px, int py, int pz,
        int anclaX, int anclaY, int anclaZ,
        int minX, int minY, int minZ,
        int maxX, int maxY, int maxZ,
        Set<Long> todasLasCapasMundo
    ) {
        if (!marcarSobrantesEnAire) {
            return;
        }
        int rMinX = Math.max(minX, (px - anclaX) - 8);
        int rMaxX = Math.min(maxX, (px - anclaX) + 8);
        int rMinY = Math.max(minY + 1, (py - anclaY) - 6);
        int rMaxY = Math.min(maxY, (py - anclaY) + 6);
        int rMinZ = Math.max(minZ, (pz - anclaZ) - 8);
        int rMaxZ = Math.min(maxZ, (pz - anclaZ) + 8);

        for (int dx = rMinX; dx <= rMaxX; dx++) {
            for (int dy = rMinY; dy <= rMaxY; dy++) {
                for (int dz = rMinZ; dz <= rMaxZ; dz++) {
                    int mx = anclaX + dx;
                    int my = anclaY + dy;
                    int mz = anclaZ + dz;
                    if (todasLasCapasMundo.contains(BlockPos.asLong(mx, my, mz))) {
                        continue;
                    }
                    BlockState estadoReal = client.level.getBlockState(new BlockPos(mx, my, mz));
                    if (!estadoReal.isAir() && estadoReal.getFluidState().isEmpty()) {
                        AABB caja = new AABB(mx + 0.02, my + 0.02, mz + 0.02, mx + 0.98, my + 0.98, mz + 0.98);
                        Gizmos.cuboid(caja, ESTILO_SOBRANTE);
                    }
                }
            }
        }
    }
}
