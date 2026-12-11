package com.example;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.gizmos.GizmoStyle;
import net.minecraft.gizmos.Gizmos;
import net.minecraft.world.phys.AABB;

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
        public final GizmoStyle estiloNormal;
        public final GizmoStyle estiloColocado;

        public BloqueHolo(int dx, int dy, int dz, String tipo, String dir) {
            this.dx = dx;
            this.dy = dy;
            this.dz = dz;
            this.tipo = tipo;
            this.dir = dir;

            int stroke = 0xCC60A5FA;
            int fill = 0x2E38BDF8;

            if ("water".equals(tipo)) {
                stroke = 0xDD3B82F6;
                fill = 0x452563EB;
            } else if ("glass".equals(tipo)) {
                stroke = 0xCC67E8F9;
                fill = 0x2867E8F9;
            } else if ("bed".equals(tipo)) {
                stroke = 0xDDEF4444;
                fill = 0x45DC2626;
            } else if ("dirt".equals(tipo)) {
                stroke = 0xCCA16207;
                fill = 0x38854D0E;
            } else if ("hopper".equals(tipo)) {
                stroke = 0xCC94A3B8;
                fill = 0x40475569;
            } else if ("chest".equals(tipo)) {
                stroke = 0xDDF59E0B;
                fill = 0x40D97706;
            } else if ("trapdoor".equals(tipo)) {
                stroke = 0xCCEAB308;
                fill = 0x38CA8A04;
            } else if ("leaves".equals(tipo)) {
                stroke = 0xCC4ADE80;
                fill = 0x3222C55E;
            } else if ("piston".equals(tipo)) {
                stroke = 0xCCE2E8F0;
                fill = 0x3894A3B8;
            } else if ("observer".equals(tipo)) {
                stroke = 0xCC64748B;
                fill = 0x40334155;
            } else if ("redstone".equals(tipo)) {
                stroke = 0xDDF43F5E;
                fill = 0x40E11D48;
            } else if ("mob_spot".equals(tipo)) {
                stroke = 0xDDA855F7;
                fill = 0x3C9333EA;
            } else if ("magma".equals(tipo) || "lava".equals(tipo)) {
                stroke = 0xDDF97316;
                fill = 0x48EA580C;
            } else if ("campfire".equals(tipo)) {
                stroke = 0xDDFACC15;
                fill = 0x40EAB308;
            }

            this.estiloNormal = GizmoStyle.strokeAndFill(stroke, 2.0F, fill);
            this.estiloColocado = GizmoStyle.stroke(0x4522C55E, 1.0F);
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
        Gizmos.cuboid(cajaTotal, GizmoStyle.stroke(0xCC22D3EE, 2.5F));

        for (BloqueHolo b : bloques) {
            int mx = anclaX + b.dx;
            int my = anclaY + b.dy;
            int mz = anclaZ + b.dz;

            if (Math.abs(mx - px) <= 48 && Math.abs(mz - pz) <= 48 && Math.abs(my - py) <= 32) {
                BlockPos pos = new BlockPos(mx, my, mz);
                boolean vacio = client.level.getBlockState(pos).isAir();
                Gizmos.cuboid(pos, 0.002F, vacio ? b.estiloNormal : b.estiloColocado);
            }
        }
    }
}
