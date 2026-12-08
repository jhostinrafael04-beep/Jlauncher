package com.example.mixin;

import net.minecraft.client.Minecraft;
import org.spongepowered.asm.mixin.Mixin;

@Mixin(Minecraft.class)
public class LightmapMixin {
    // Vacío para evitar bloqueos en la generación de luz del servidor local
}
