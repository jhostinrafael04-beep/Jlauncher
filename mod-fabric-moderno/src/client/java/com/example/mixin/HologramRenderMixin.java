package com.example.mixin;

import com.example.MiXrayClient;
import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.debug.DebugRenderer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(DebugRenderer.class)
public class HologramRenderMixin {
    @Inject(method = "render", at = @At("HEAD"))
    private void renderizarHolograma(PoseStack poseStack, MultiBufferSource.BufferSource bufferSource, double camX, double camY, double camZ, CallbackInfo ci) {
        MiXrayClient.renderizarHolograma(poseStack, bufferSource, camX, camY, camZ);
    }
}
