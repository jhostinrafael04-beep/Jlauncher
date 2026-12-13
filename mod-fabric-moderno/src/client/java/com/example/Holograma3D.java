package com.example;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.QuadInstance;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.block.BlockStateModelSet;
import net.minecraft.client.renderer.block.dispatch.BlockStateModel;
import net.minecraft.client.renderer.block.dispatch.BlockStateModelPart;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.client.renderer.state.level.LevelRenderState;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.client.resources.model.geometry.BakedQuad;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.gizmos.GizmoStyle;
import net.minecraft.gizmos.Gizmos;
import net.minecraft.gizmos.TextGizmo.Style;
import net.minecraft.util.LightCoordsUtil;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.InetAddress;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;

public class Holograma3D {
    public static class BloqueHolo {
        public final int dx, dy, dz;
        public final String tipo, dir;
        public final String etiqueta;
        public final int colorTexto;
        public final int colorTextura;
        public final BlockState estadoBloque;
        public final GizmoStyle estiloBorde;
        public final GizmoStyle estiloColocado;
        public final GizmoStyle estiloError; // NUEVO: Estilo para bordes rojos de error

        public BloqueHolo(int dx, int dy, int dz, String tipo, String dir) {
            this.dx = dx;
            this.dy = dy;
            this.dz = dz;
            this.tipo = tipo;
            this.dir = dir;

            BlockState estado = Blocks.STONE_BRICKS.defaultBlockState();
            int texTint = 0x7ADCF2FF; 
            int stroke = 0x667DD3FC;
            String label = "";
            int textCol = 0xFFFFFFFF;

            if ("water".equals(tipo)) {
                estado = Blocks.STAINED_GLASS.blue().defaultBlockState();
                texTint = 0x8C93C5FD;
                stroke = 0xAA3B82F6;
                label = "AGUA";
                textCol = 0xFF60A5FA;
            } else if ("glass".equals(tipo)) {
                estado = Blocks.GLASS.defaultBlockState();
                texTint = 0x70E0F7FF;
                stroke = 0x8838BDF8;
                label = "CRISTAL";
                textCol = 0xFF7DD3FC;
            } else if ("bed".equals(tipo)) {
                estado = Blocks.WOOL.red().defaultBlockState();
                texTint = 0x99FFFFFF;
                stroke = 0xCCEF4444;
                label = "CAMA";
                textCol = 0xFFFCA5A5;
            } else if ("dirt".equals(tipo)) {
                estado = Blocks.DIRT.defaultBlockState();
                texTint = 0x88FFFFFF;
                stroke = 0x77A16207;
                label = "TIERRA";
                textCol = 0xFFFDE047;
            } else if ("hopper".equals(tipo)) {
                estado = Blocks.HOPPER.defaultBlockState();
                texTint = 0x99FFFFFF;
                stroke = 0xAA94A3B8;
                label = "TOLVA";
                textCol = 0xFFE2E8F0;
            } else if ("chest".equals(tipo)) {
                estado = Blocks.BARREL.defaultBlockState();
                texTint = 0x99FFE8B3;
                stroke = 0xCCF59E0B;
                label = "COFRE";
                textCol = 0xFFFCD34D;
            } else if ("trapdoor".equals(tipo)) {
                estado = Blocks.OAK_TRAPDOOR.defaultBlockState();
                texTint = 0x94FFFFFF;
                stroke = 0xAAEAB308;
                label = "TRAMPILLA";
                textCol = 0xFFFEF08A;
            } else if ("leaves".equals(tipo)) {
                estado = Blocks.OAK_LEAVES.defaultBlockState();
                texTint = 0x846EE787;
                stroke = 0x8822C55E;
                label = "HOJAS";
                textCol = 0xFF86EFAC;
            } else if ("piston".equals(tipo)) {
                estado = Blocks.PISTON.defaultBlockState();
                texTint = 0x94FFFFFF;
                stroke = 0xAAE2E8F0;
                label = "PISTON";
                textCol = 0xFFFFFFFF;
            } else if ("observer".equals(tipo)) {
                estado = Blocks.OBSERVER.defaultBlockState();
                texTint = 0x94FFFFFF;
                stroke = 0xAA64748B;
                label = "OBS";
                textCol = 0xFFCBD5E1;
            } else if ("redstone".equals(tipo)) {
                estado = Blocks.REDSTONE_BLOCK.defaultBlockState();
                texTint = 0x8CFFFFFF;
                stroke = 0xCCF43F5E;
                label = "REDSTONE";
                textCol = 0xFFFDA4AF;
            } else if ("mob_spot".equals(tipo)) {
                estado = Blocks.STAINED_GLASS.purple().defaultBlockState();
                texTint = 0x80E9D5FF;
                stroke = 0xAAA855F7;
                label = "MOBS";
                textCol = 0xFFD8B4FE;
            } else if ("magma".equals(tipo)) {
                estado = Blocks.MAGMA_BLOCK.defaultBlockState();
                texTint = 0x96FFFFFF;
                stroke = 0xCCF97316;
                label = "MAGMA";
                textCol = 0xFFFDBA74;
            } else if ("lava".equals(tipo)) {
                estado = Blocks.STAINED_GLASS.orange().defaultBlockState();
                texTint = 0x96FED7AA;
                stroke = 0xCCFB923C;
                label = "LAVA";
                textCol = 0xFFFED7AA;
            } else if ("campfire".equals(tipo)) {
                estado = Blocks.CAMPFIRE.defaultBlockState();
                texTint = 0x99FFFFFF;
                stroke = 0xCCFACC15;
                label = "FOGATA";
                textCol = 0xFFFEF08A;
            }

            this.estadoBloque = estado;
            this.colorTextura = texTint;
            this.etiqueta = label;
            this.colorTexto = textCol;
            this.estiloBorde = GizmoStyle.stroke(stroke, 1.3F);
            this.estiloColocado = GizmoStyle.stroke(0x3822C55E, 1.0F);
            this.estiloError = GizmoStyle.stroke(0xFFFF2222, 2.5F); // NUEVO: Rojo brillante y más grueso para errores
        }
    }

    private static final List<BloqueHolo> bloques = new CopyOnWriteArrayList<>();
    private static volatile boolean visible = false;
    private static int anclaX = 0, anclaY = 0, anclaZ = 0;
    private static int minX = 0, minY = 0, minZ = 0;
    private static int maxX = 0, maxY = 0, maxZ = 0;

    public static void iniciarReceptorUDP() {
        Thread hilo = new Thread(() -> {
            try (DatagramSocket socket = new DatagramSocket(25600, InetAddress.getByName("127.0.0.1"))) {
                byte[] buffer = new byte[65536];
                while (true) {
                    DatagramPacket paquete = new DatagramPacket(buffer, buffer.length);
                    socket.receive(paquete);
                    String mensaje = new String(paquete.getData(), 0, paquete.getLength(), StandardCharsets.UTF_8).trim();
                    try {
                        JsonObject root = JsonParser.parseString(mensaje).getAsJsonObject();
                        String accion = root.has("accion") ? root.get("accion").getAsString() : "";

                        if ("mostrar".equals(accion)) {
                            JsonObject origen = root.getAsJsonObject("origen");
                            anclaX = origen.get("x").getAsInt();
                            anclaY = origen.get("y").getAsInt();
                            anclaZ = origen.get("z").getAsInt();

                            JsonArray arr = root.getAsJsonArray("bloques");
                            List<BloqueHolo> nuevaLista = new ArrayList<>();
                            int lxMin = Integer.MAX_VALUE, lyMin = Integer.MAX_VALUE, lzMin = Integer.MAX_VALUE;
                            int lxMax = Integer.MIN_VALUE, lyMax = Integer.MIN_VALUE, lzMax = Integer.MIN_VALUE;

                            for (JsonElement el : arr) {
                                JsonObject b = el.getAsJsonObject();
                                int dx = b.get("x").getAsInt();
                                int dy = b.get("y").getAsInt();
                                int dz = b.get("z").getAsInt();
                                if (dx < lxMin) lxMin = dx;
                                if (dy < lyMin) lyMin = dy;
                                if (dz < lzMin) lzMin = dz;
                                if (dx > lxMax) lxMax = dx;
                                if (dy > lyMax) lyMax = dy;
                                if (dz > lzMax) lzMax = dz;

                                nuevaLista.add(new BloqueHolo(
                                    dx, dy, dz,
                                    b.get("b").getAsString(),
                                    b.has("d") ? b.get("d").getAsString() : ""
                                ));
                            }

                            if (!nuevaLista.isEmpty()) {
                                minX = lxMin; minY = lyMin; minZ = lzMin;
                                maxX = lxMax; maxY = lyMax; maxZ = lzMax;
                            }
                            bloques.clear();
                            bloques.addAll(nuevaLista);
                            visible = !bloques.isEmpty();
                        } else if ("ocultar".equals(accion)) {
                            visible = false;
                            bloques.clear();
                        }
                    } catch (Exception ignored) {}
                }
            } catch (Exception ignored) {}
        });
        hilo.setDaemon(true);
        hilo.setName("MiXray-HologramaUDP");
        hilo.start();
    }

    public static void emitirBloquesTexturizados(PoseStack poseStack, SubmitNodeCollector collector, LevelRenderState levelState) {
        if (!visible || bloques.isEmpty() || levelState == null || levelState.cameraRenderState == null || levelState.cameraRenderState.pos == null) {
            return;
        }
        Minecraft client = Minecraft.getInstance();
        if (client.level == null || client.player == null) {
            return;
        }

        BlockStateModelSet modelSet = client.getModelManager().getBlockStateModelSet();
        Vec3 camPos = levelState.cameraRenderState.pos;
        int px = client.player.getBlockX();
        int py = client.player.getBlockY();
        int pz = client.player.getBlockZ();
        RandomSource random = RandomSource.create(42L);

        for (BloqueHolo b : bloques) {
            int mx = anclaX + b.dx;
            int my = anclaY + b.dy;
            int mz = anclaZ + b.dz;

            if (Math.abs(mx - px) > 40 || Math.abs(mz - pz) > 40 || Math.abs(my - py) > 28) {
                continue;
            }
            if (!client.level.getBlockState(new BlockPos(mx, my, mz)).isAir()) {
                continue;
            }

            BlockStateModel modelo = modelSet.get(b.estadoBloque);
            List<BlockStateModelPart> partes = new ArrayList<>();
            modelo.collectParts(random, partes);
            if (partes.isEmpty()) {
                continue;
            }

            poseStack.pushPose();
            poseStack.translate(mx - camPos.x + 0.01, my - camPos.y + 0.01, mz - camPos.z + 0.01);
            if ("bed".equals(b.tipo)) {
                poseStack.scale(0.98F, 0.54F, 0.98F);
            } else if ("redstone".equals(b.tipo)) {
                poseStack.scale(0.84F, 0.20F, 0.84F);
            } else {
                poseStack.scale(0.98F, 0.98F, 0.98F);
            }

            final int tint = b.colorTextura;
            collector.submitCustomGeometry(poseStack, RenderTypes.translucentMovingBlock(), (pose, buffer) -> {
                QuadInstance qi = new QuadInstance();
                qi.setColor(tint);
                qi.setLightCoords(LightCoordsUtil.FULL_BRIGHT);
                qi.setOverlayCoords(OverlayTexture.NO_OVERLAY);

                for (BlockStateModelPart part : partes) {
                    for (BakedQuad quad : part.getQuads(null)) {
                        buffer.putBakedQuad(pose, quad, qi);
                    }
                    for (Direction dir : Direction.values()) {
                        for (BakedQuad quad : part.getQuads(dir)) {
                            buffer.putBakedQuad(pose, quad, qi);
                        }
                    }
                }
            });
            poseStack.popPose();
        }
    }

    private static AABB crearCajaBorde(int mx, int my, int mz, String tipo) {
        if ("bed".equals(tipo)) {
            return new AABB(mx + 0.01, my + 0.01, mz + 0.01, mx + 0.99, my + 0.55, mz + 0.99);
        }
        if ("trapdoor".equals(tipo) || "redstone".equals(tipo)) {
            return new AABB(mx + 0.01, my + 0.01, mz + 0.01, mx + 0.99, my + 0.21, mz + 0.99);
        }
        return new AABB(mx + 0.01, my + 0.01, mz + 0.01, mx + 0.99, my + 0.99, mz + 0.99);
    }

    private static void dibujarFlechaDireccion(int mx, int my, int mz, String dir, int color) {
        if (dir == null || dir.isEmpty()) return;
        double vx = 0, vy = 0, vz = 0;
        if ("N".equals(dir)) vz = -0.38;
        else if ("S".equals(dir)) vz = 0.38;
        else if ("E".equals(dir)) vx = 0.38;
        else if ("W".equals(dir)) vx = -0.38;
        else if ("U".equals(dir)) vy = 0.38;
        else if ("D".equals(dir)) vy = -0.38;
        else return;

        Vec3 centro = new Vec3(mx + 0.5, my + 0.5, mz + 0.5);
        Gizmos.arrow(centro.subtract(vx * 0.6, vy * 0.6, vz * 0.6), centro.add(vx, vy, vz), color, 2.5F);
    }

    public static void emitirGizmos() {
        if (!visible || bloques.isEmpty()) {
            return;
        }
        Minecraft client = Minecraft.getInstance();
        if (client.level == null || client.player == null) {
            return;
        }

        int px = client.player.getBlockX();
        int py = client.player.getBlockY();
        int pz = client.player.getBlockZ();

        AABB cajaTotal = new AABB(
            anclaX + minX - 0.02, anclaY + minY - 0.02, anclaZ + minZ - 0.02,
            anclaX + maxX + 1.02, anclaY + maxY + 1.02, anclaZ + maxZ + 1.02
        );
        Gizmos.cuboid(cajaTotal, GizmoStyle.stroke(0x9922D3EE, 2.0F));

        for (BloqueHolo b : bloques) {
            int mx = anclaX + b.dx;
            int my = anclaY + b.dy;
            int mz = anclaZ + b.dz;

            int distX = Math.abs(mx - px);
            int distY = Math.abs(my - py);
            int distZ = Math.abs(mz - pz);

            if (distX <= 40 && distZ <= 40 && distY <= 28) {
                BlockPos pos = new BlockPos(mx, my, mz);
                BlockState estadoReal = client.level.getBlockState(pos);
                boolean vacio = estadoReal.isAir();

                // NUEVA LÓGICA DE ERROR:
                // Si el espacio NO está vacío, pero el bloque real del mundo NO coincide con el estado del holograma, es un ERROR (ej. pared movida).
                boolean esError = !vacio && estadoReal.getBlock() != b.estadoBloque.getBlock();

                // Seleccionar el estilo de borde (Si hay error, pinta en ROJO brillante; si está colocado bien, usa estiloColocado; si está vacío, estiloBorde)
                GizmoStyle estiloActual;
                if (esError) {
                    estiloActual = b.estiloError; // Rojo brillante
                } else {
                    estiloActual = vacio ? b.estiloBorde : b.estiloColocado;
                }

                Gizmos.cuboid(crearCajaBorde(mx, my, mz, b.tipo), estiloActual);

                // Si está vacío (falta poner el bloque), dibuja etiquetas y flechas normalmente
                if (vacio) {
                    if (!b.dir.isEmpty()) {
                        dibujarFlechaDireccion(mx, my, mz, b.dir, b.colorTexto);
                    }
                    if (!b.etiqueta.isEmpty() && !"glass".equals(b.tipo) && distX <= 5 && distY <= 4 && distZ <= 5) {
                        Gizmos.billboardText(
                            b.etiqueta,
                            new Vec3(mx + 0.5, my + 0.55, mz + 0.5),
                            Style.forColorAndCentered(b.colorTexto).withScale(0.36F)
                        );
                    }
                }
            }
        }
    }
}