package com.example.mixin;

import net.minecraft.client.Minecraft;
import org.spongepowered.asm.mixin.Mixin;

@Mixin(Minecraft.class)
public class LightmapMixin {
    // Sin inyecciones de luz en el motor del mundo para evitar crashes en 26.3
}
