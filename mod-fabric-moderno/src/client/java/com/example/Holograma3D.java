package com.example;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.gizmos.GizmoStyle;
import net.minecraft.gizmos.Gizmos;
import net.minecraft.gizmos.TextGizmo.Style;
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
        public final GizmoStyle estiloNormal;
        public final GizmoStyle estiloColocado;

        public BloqueHolo(int dx, int dy, int dz, String tipo, String dir) {
            this.dx = dx;
            this.dy = dy;
            this.dz = dz;
            this.tipo = tipo;
            this.dir = dir;

            // Por defecto (solid): borde blanco nítido y relleno casi invisible para no tapar el interior
            int stroke = 0xB8E2E8F0;
            int fill = 0x10CBD5E1;
            String label = "";
            int textCol = 0xFFFFFFFF;

            if ("water".equals(tipo)) {
                stroke = 0xEE2563EB;
                fill = 0x441D4ED8;
                label = "AGUA";
                textCol = 0xFF60A5FA;
            } else if ("glass".equals(tipo)) {
                stroke = 0xCC38BDF8;
                fill = 0x0C38BDF8;
                label = "CRISTAL";
                textCol = 0xFF7DD3FC;
            } else if ("bed".equals(tipo)) {
                stroke = 0xEEEF4444;
                fill = 0x48DC2626;
                label = "CAMA";
                textCol = 0xFFFCA5A5;
            } else if ("dirt".equals(tipo)) {
                stroke = 0xCCA16207;
                fill = 0x35854D0E;
                label = "TIERRA";
                textCol = 0xFFFDE047;
            } else if ("hopper".equals(tipo)) {
                stroke = 0xEE94A3B8;
                fill = 0x48475569;
                label = "TOLVA";
                textCol = 0xFFE2E8F0;
            } else if ("chest".equals(tipo)) {
                stroke = 0xEEF59E0B;
                fill = 0x44D97706;
                label = "COFRE";
                textCol = 0xFFFCD34D;
            } else if ("trapdoor".equals(tipo)) {
                stroke = 0xEEEAB308;
                fill = 0x3CCA8A04;
                label = "TRAMPILLA";
                textCol = 0xFFFEF08A;
            } else if ("leaves".equals(tipo)) {
                stroke = 0xCC22C55E;
                fill = 0x2416A34A;
                label = "HOJAS";
                textCol = 0xFF86EFAC;
            } else if ("piston".equals(tipo)) {
                stroke = 0xEEE2E8F0;
                fill = 0x3894A3B8;
                label = "PISTON";
                textCol = 0xFFFFFFFF;
            } else if ("observer".equals(tipo)) {
                stroke = 0xEE64748B;
                fill = 0x45334155;
                label = "OBS";
                textCol = 0xFFCBD5E1;
            } else if ("redstone".equals(tipo)) {
                stroke = 0xEEF43F5E;
                fill = 0x45E11D48;
                label = "REDSTONE";
                textCol = 0xFFFDA4AF;
            } else if ("mob_spot".equals(tipo)) {
                stroke = 0xEEA855F7;
                fill = 0x3C9333EA;
                label = "MOBS";
                textCol = 0xFFD8B4FE;
            } else if ("magma".equals(tipo)) {
                stroke = 0xEEF97316;
                fill = 0x48EA580C;
                label = "MAGMA";
                textCol = 0xFFFDBA74;
            } else if ("lava".equals(tipo)) {
                stroke = 0xEEFB923C;
                fill = 0x52EA580C;
                label = "LAVA";
                textCol = 0xFFFED7AA;
            } else if ("campfire".equals(tipo)) {
                stroke = 0xEEFACC15;
                fill = 0x45EAB308;
                label = "FOGATA";
                textCol = 0xFFFEF08A;
            }

            this.etiqueta = label;
            this.colorTexto = textCol;
            this.estiloNormal = GizmoStyle.strokeAndFill(stroke, 2.0F, fill);
            this.estiloColocado = GizmoStyle.stroke(0x4022C55E, 1.0F);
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

    private static AABB crearCajaBloque(int mx, int my, int mz, String tipo) {
        if ("bed".equals(tipo)) {
            return new AABB(mx + 0.04, my + 0.02, mz + 0.04, mx + 0.96, my + 0.56, mz + 0.96);
        }
        if ("trapdoor".equals(tipo)) {
            return new AABB(mx + 0.04, my + 0.02, mz + 0.04, mx + 0.96, my + 0.20, mz + 0.96);
        }
        if ("redstone".equals(tipo)) {
            return new AABB(mx + 0.12, my + 0.02, mz + 0.12, mx + 0.88, my + 0.20, mz + 0.88);
        }
        if ("campfire".equals(tipo)) {
            return new AABB(mx + 0.06, my + 0.02, mz + 0.06, mx + 0.94, my + 0.44, mz + 0.94);
        }
        if ("chest".equals(tipo)) {
            return new AABB(mx + 0.07, my + 0.01, mz + 0.07, mx + 0.93, my + 0.88, mz + 0.93);
        }
        if ("hopper".equals(tipo)) {
            return new AABB(mx + 0.12, my + 0.10, mz + 0.12, mx + 0.88, my + 0.96, mz + 0.88);
        }
        if ("water".equals(tipo)) {
            return new AABB(mx + 0.03, my + 0.02, mz + 0.03, mx + 0.97, my + 0.88, mz + 0.97);
        }
        return new AABB(mx + 0.035, my + 0.035, mz + 0.035, mx + 0.965, my + 0.965, mz + 0.965);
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

        // Marco exterior cian suave
        AABB cajaTotal = new AABB(
            anclaX + minX - 0.02, anclaY + minY - 0.02, anclaZ + minZ - 0.02,
            anclaX + maxX + 1.02, anclaY + maxY + 1.02, anclaZ + maxZ + 1.02
        );
        Gizmos.cuboid(cajaTotal, GizmoStyle.stroke(0x8822D3EE, 2.0F));

        for (BloqueHolo b : bloques) {
            int mx = anclaX + b.dx;
            int my = anclaY + b.dy;
            int mz = anclaZ + b.dz;

            int distX = Math.abs(mx - px);
            int distY = Math.abs(my - py);
            int distZ = Math.abs(mz - pz);

            if (distX <= 48 && distZ <= 48 && distY <= 32) {
                BlockPos pos = new BlockPos(mx, my, mz);
                boolean vacio = client.level.getBlockState(pos).isAir();
                AABB caja = crearCajaBloque(mx, my, mz, b.tipo);
                Gizmos.cuboid(caja, vacio ? b.estiloNormal : b.estiloColocado);

                if (vacio) {
                    // Cruz interna en el cristal para distinguirlo de bloques sólidos
                    if ("glass".equals(b.tipo)) {
                        Gizmos.line(new Vec3(mx + 0.15, my + 0.15, mz + 0.15), new Vec3(mx + 0.85, my + 0.85, mz + 0.85), 0xAA7DD3FC, 1.5F);
                        Gizmos.line(new Vec3(mx + 0.85, my + 0.15, mz + 0.15), new Vec3(mx + 0.15, my + 0.85, mz + 0.85), 0xAA7DD3FC, 1.5F);
                    }

                    // Flecha direccional para tolvas, pistones, observadores
                    if (!b.dir.isEmpty()) {
                        dibujarFlechaDireccion(mx, my, mz, b.dir, b.colorTexto);
                    }

                    // Nombre flotante cuando estás a menos de 6 bloques del bloque especial
                    if (!b.etiqueta.isEmpty() && !"glass".equals(b.tipo) && distX <= 6 && distY <= 5 && distZ <= 6) {
                        Gizmos.billboardText(
                            b.etiqueta,
                            new Vec3(mx + 0.5, my + 0.55, mz + 0.5),
                            Style.forColorAndCentered(b.colorTexto).withScale(0.38F)
                        );
                    }
                }
            }
        }
    }
}
