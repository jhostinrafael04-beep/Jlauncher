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
import net.minecraft.network.chat.Component;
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
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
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
        }
    }

    public static class CapaHolo {
        public final String id;
        public final int anclaX, anclaY, anclaZ;
        public final int minX, minY, minZ, maxX, maxY, maxZ;
        public final List<BloqueHolo> bloques;
        public final Set<Long> mundoOcupado;

        public CapaHolo(String id, int ax, int ay, int az, int minX, int minY, int minZ,
                        int maxX, int maxY, int maxZ, List<BloqueHolo> bloques, Set<Long> mundoOcupado) {
            this.id = id;
            this.anclaX = ax; this.anclaY = ay; this.anclaZ = az;
            this.minX = minX; this.minY = minY; this.minZ = minZ;
            this.maxX = maxX; this.maxY = maxY; this.maxZ = maxZ;
            this.bloques = new CopyOnWriteArrayList<>(bloques);
            this.mundoOcupado = mundoOcupado;
        }
    }

    private static final Map<String, CapaHolo> capas = new ConcurrentHashMap<>();
    private static final Set<Long> todasLasPosicionesMundo = ConcurrentHashMap.newKeySet();

    private static volatile long ultimoCheckMundoMs = 0L;
    private static volatile long ultimoEnvioMundoMs = 0L;
    private static volatile String ultimoMundoId = "";

    private static String limpiarIdMundo(String raw) {
        return raw.trim().replaceAll("[^a-zA-Z0-9._-]", "_");
    }

    public static String obtenerIdMundo(Minecraft client) {
        try {
            Object srv = client.getClass().getMethod("getCurrentServer").invoke(client);
            if (srv != null) {
                Object ip = srv.getClass().getField("ip").get(srv);
                if (ip != null && !ip.toString().isBlank()) {
                    return "srv_" + limpiarIdMundo(ip.toString());
                }
            }
        } catch (Exception ignored) {}

        try {
            Object intSrv = client.getClass().getMethod("getSingleplayerServer").invoke(client);
            if (intSrv != null) {
                Object worldData = intSrv.getClass().getMethod("getWorldData").invoke(intSrv);
                if (worldData != null) {
                    Object name = worldData.getClass().getMethod("getLevelName").invoke(worldData);
                    if (name != null && !name.toString().isBlank()) {
                        return "local_" + limpiarIdMundo(name.toString());
                    }
                }
            }
        } catch (Exception ignored) {}

        return "local_mundo";
    }

    public static void mostrarMensajeLocal(Minecraft client, Component msg) {
        try {
            Object gui = client.gui;
            if (gui != null) {
                Object chat = gui.getClass().getMethod("getChat").invoke(gui);
                if (chat != null) {
                    for (String mName : new String[]{"addClientSystemMessage", "addMessage"}) {
                        try {
                            chat.getClass().getMethod(mName, Component.class).invoke(chat, msg);
                            return;
                        } catch (NoSuchMethodException ignored) {}
                    }
                }
            }
        } catch (Exception ignored) {}

        try {
            if (client.player != null) {
                client.player.getClass().getMethod("sendSystemMessage", Component.class).invoke(client.player, msg);
                return;
            }
        } catch (Exception ignored) {}

        try {
            if (client.gui != null) {
                client.gui.getClass().getMethod("setOverlayMessage", Component.class, boolean.class).invoke(client.gui, msg, false);
            }
        } catch (Exception ignored) {}
    }

    private static void verificarMundoActual(Minecraft client) {
        long ahora = System.currentTimeMillis();
        if (ahora - ultimoCheckMundoMs < 2000L) {
            return;
        }
        ultimoCheckMundoMs = ahora;

        String id = obtenerIdMundo(client);
        if (!id.equals(ultimoMundoId) || (ahora - ultimoEnvioMundoMs >= 6000L)) {
            ultimoMundoId = id;
            ultimoEnvioMundoMs = ahora;
            int puerto = Integer.getInteger("radar.port", 25599);
            new Thread(() -> {
                try (DatagramSocket sock = new DatagramSocket()) {
                    byte[] data = ("MUNDO|" + id).getBytes(StandardCharsets.UTF_8);
                    sock.send(new DatagramPacket(data, data.length, InetAddress.getByName("127.0.0.1"), puerto));
                } catch (Exception ignored) {}
            }, "MiXray-MundoUDP").start();
        }
    }

    private static void reconstruirIndiceMundo() {
        Set<Long> nuevo = ConcurrentHashMap.newKeySet();
        for (CapaHolo c : capas.values()) {
            nuevo.addAll(c.mundoOcupado);
        }
        todasLasPosicionesMundo.clear();
        todasLasPosicionesMundo.addAll(nuevo);
    }

    private static void responderPong() {
        int puerto = Integer.getInteger("radar.port", 25599);
        new Thread(() -> {
            try (DatagramSocket sock = new DatagramSocket()) {
                int totalBloques = 0;
                for (CapaHolo c : capas.values()) {
                    totalBloques += c.bloques.size();
                }
                String msg = "PONG|" + capas.size() + "|" + totalBloques;
                byte[] data = msg.getBytes(StandardCharsets.UTF_8);
                sock.send(new DatagramPacket(data, data.length, InetAddress.getByName("127.0.0.1"), puerto));
            } catch (Exception ignored) {}
        }, "MiXray-PongUDP").start();
    }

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

                        if ("ping".equals(accion)) {
                            responderPong();
                        } else if ("sobrantes".equals(accion)) {
                            HologramaError.marcarSobrantesEnAire = !root.has("activo") || root.get("activo").getAsBoolean();
                        } else if ("mostrar".equals(accion)) {
                            String capaId = "default";
                            if (root.has("id") && !root.get("id").getAsString().isEmpty()) {
                                capaId = root.get("id").getAsString();
                            } else if (root.has("granja") && !root.get("granja").getAsString().isEmpty()) {
                                capaId = root.get("granja").getAsString();
                            }

                            JsonObject origen = root.getAsJsonObject("origen");
                            int ax = origen.get("x").getAsInt();
                            int ay = origen.get("y").getAsInt();
                            int az = origen.get("z").getAsInt();

                            JsonArray arr = root.getAsJsonArray("bloques");
                            List<BloqueHolo> nuevaLista = new ArrayList<>();
                            Set<Long> mundoSet = ConcurrentHashMap.newKeySet();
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

                                mundoSet.add(BlockPos.asLong(ax + dx, ay + dy, az + dz));
                                nuevaLista.add(new BloqueHolo(
                                    dx, dy, dz,
                                    b.get("b").getAsString(),
                                    b.has("d") ? b.get("d").getAsString() : ""
                                ));
                            }

                            if (nuevaLista.isEmpty()) {
                                capas.remove(capaId);
                            } else {
                                capas.put(capaId, new CapaHolo(
                                    capaId, ax, ay, az, lxMin, lyMin, lzMin, lxMax, lyMax, lzMax, nuevaLista, mundoSet
                                ));
                            }
                            reconstruirIndiceMundo();
                        } else if ("ocultar".equals(accion)) {
                            String capaId = root.has("id") ? root.get("id").getAsString() : "";
                            if (capaId.isEmpty() && root.has("granja")) {
                                capaId = root.get("granja").getAsString();
                            }
                            if (capaId == null || capaId.isEmpty()) {
                                capas.clear();
                            } else {
                                capas.remove(capaId);
                            }
                            reconstruirIndiceMundo();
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
        if (capas.isEmpty() || levelState == null || levelState.cameraRenderState == null || levelState.cameraRenderState.pos == null) {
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

        for (CapaHolo capa : capas.values()) {
            for (BloqueHolo b : capa.bloques) {
                int mx = capa.anclaX + b.dx;
                int my = capa.anclaY + b.dy;
                int mz = capa.anclaZ + b.dz;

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
        else if ("W".equals(dir) || "O".equals(dir)) vx = -0.38;
        else if ("U".equals(dir)) vy = 0.38;
        else if ("D".equals(dir)) vy = -0.38;
        else return;

        Vec3 centro = new Vec3(mx + 0.5, my + 0.5, mz + 0.5);
        Gizmos.arrow(centro.subtract(vx * 0.6, vy * 0.6, vz * 0.6), centro.add(vx, vy, vz), color, 2.5F);
    }

    public static void emitirGizmos() {
        Minecraft client = Minecraft.getInstance();
        if (client.level == null || client.player == null) {
            return;
        }
        verificarMundoActual(client);

        if (capas.isEmpty()) {
            return;
        }

        int px = client.player.getBlockX();
        int py = client.player.getBlockY();
        int pz = client.player.getBlockZ();

        for (CapaHolo capa : capas.values()) {
            AABB cajaTotal = new AABB(
                capa.anclaX + capa.minX - 0.02, capa.anclaY + capa.minY - 0.02, capa.anclaZ + capa.minZ - 0.02,
                capa.anclaX + capa.maxX + 1.02, capa.anclaY + capa.maxY + 1.02, capa.anclaZ + capa.maxZ + 1.02
            );
            Gizmos.cuboid(cajaTotal, GizmoStyle.stroke(0x9922D3EE, 2.0F));

            for (BloqueHolo b : capa.bloques) {
                int mx = capa.anclaX + b.dx;
                int my = capa.anclaY + b.dy;
                int mz = capa.anclaZ + b.dz;

                int distX = Math.abs(mx - px);
                int distY = Math.abs(my - py);
                int distZ = Math.abs(mz - pz);

                if (distX <= 40 && distZ <= 40 && distY <= 28) {
                    BlockPos pos = new BlockPos(mx, my, mz);
                    BlockState estadoReal = client.level.getBlockState(pos);
                    boolean vacio = estadoReal.isAir();
                    boolean esError = HologramaError.esBloqueErroneo(b.tipo, estadoReal);

                    GizmoStyle estilo = esError ? HologramaError.ESTILO_ERROR : (vacio ? b.estiloBorde : b.estiloColocado);
                    Gizmos.cuboid(crearCajaBorde(mx, my, mz, b.tipo), estilo);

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
                    } else if (esError && distX <= 6 && distY <= 4 && distZ <= 6) {
                        Gizmos.billboardText(
                            "ERROR: " + b.etiqueta,
                            new Vec3(mx + 0.5, my + 0.65, mz + 0.5),
                            Style.forColorAndCentered(0xFFFF4444).withScale(0.38F)
                        );
                    }
                }
            }

            HologramaError.emitirSobrantes(
                client, px, py, pz,
                capa.anclaX, capa.anclaY, capa.anclaZ,
                capa.minX, capa.minY, capa.minZ,
                capa.maxX, capa.maxY, capa.maxZ,
                todasLasPosicionesMundo
            );
        }
    }
}
