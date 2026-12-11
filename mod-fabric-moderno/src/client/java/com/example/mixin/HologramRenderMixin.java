package com.example.mixin;

import com.example.MiXrayClient;
import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.renderer.LevelRenderer;
import net.minecraft.client.renderer.LightTexture;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(LevelRenderer.class)
public class HologramRenderMixin {
    @Inject(method = "renderSnowAndRain", at = @At("HEAD"))
    private void alRenderizarClima(LightTexture lightTexture, float partialTick, double camX, double camY, double camZ, CallbackInfo ci) {
        MiXrayClient.renderizarHolograma3D(camX, camY, camZ);
    }
}
