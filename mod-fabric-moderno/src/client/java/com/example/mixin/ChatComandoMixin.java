package com.example.mixin;

import com.example.Holograma3D;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientPacketListener;
import net.minecraft.network.chat.Component;
import net.minecraft.world.level.Level;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.InetAddress;
import java.nio.charset.StandardCharsets;

@Mixin(ClientPacketListener.class)
public class ChatComandoMixin {

    @Inject(method = "sendCommand", at = @At("HEAD"), cancellable = true)
    private void onSendCommand(String command, CallbackInfo ci) {
        if (command == null) return;
        String cmd = command.trim();
        String lower = cmd.toLowerCase();

        Minecraft client = Minecraft.getInstance();
        if (client.player == null || client.level == null) return;

        // 1. /guardar <nombre> | /guardar_posicion <nombre> | /wp <nombre>
        String nombreWp = null;
        if (lower.equals("guardar") || lower.equals("guardar_posicion") || lower.equals("wp")) {
            nombreWp = "Punto";
        } else if (lower.startsWith("guardar_posicion ")) {
            nombreWp = cmd.substring("guardar_posicion ".length()).trim();
        } else if (lower.startsWith("guardar ")) {
            nombreWp = cmd.substring("guardar ".length()).trim();
        } else if (lower.startsWith("wp ")) {
            nombreWp = cmd.substring("wp ".length()).trim();
        }

        if (nombreWp != null) {
            ci.cancel(); // No se envía al servidor (100% privado)
            if (nombreWp.isEmpty()) nombreWp = "Punto";
            nombreWp = nombreWp.replace("|", "-");

            int x = client.player.getBlockX();
            int y = client.player.getBlockY();
            int z = client.player.getBlockZ();

            String dim = "Overworld";
            if (client.level.dimension() == Level.NETHER) dim = "Nether";
            else if (client.level.dimension() == Level.END) dim = "End";

            String mundoId = Holograma3D.obtenerIdMundo(client);
            enviarUdp("WP|" + nombreWp + "|" + x + "|" + y + "|" + z + "|" + dim + "|" + mundoId);
            Holograma3D.mostrarMensajeLocal(
                client,
                Component.literal("§a[JLauncher] Waypoint guardado: §e" + nombreWp + " §7(" + x + ", " + y + ", " + z + " - " + dim + ")")
            );
            return;
        }

        // 2. /jtodo <texto de la tarea>
        if (lower.startsWith("jtodo ")) {
            String tarea = cmd.substring(6).trim().replace("|", "-");
            if (!tarea.isEmpty()) {
                ci.cancel();
                enviarUdp("TODO|" + tarea);
                Holograma3D.mostrarMensajeLocal(
                    client,
                    Component.literal("§a[JLauncher] Tarea añadida: §e" + tarea)
                );
            }
        }
    }

    private static void enviarUdp(String msg) {
        int puerto = Integer.getInteger("radar.port", 25599);
        new Thread(() -> {
            try (DatagramSocket socket = new DatagramSocket()) {
                byte[] datos = msg.getBytes(StandardCharsets.UTF_8);
                socket.send(new DatagramPacket(datos, datos.length, InetAddress.getByName("127.0.0.1"), puerto));
            } catch (Exception ignored) {}
        }, "JLauncher-ChatUDP").start();
    }
}
