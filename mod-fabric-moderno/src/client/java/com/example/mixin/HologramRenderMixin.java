package com.example.mixin;

import com.example.MiXrayClient;
import net.minecraft.client.renderer.culling.Frustum;
import net.minecraft.client.renderer.debug.DebugRenderer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(DebugRenderer.class)
public class HologramRenderMixin {
    @Inject(method = "emitGizmos", at = @At("TAIL"))
    private void alEmitirGizmos(Frustum frustum, double camX, double camY, double camZ, float partialTicks, CallbackInfo ci) {
        MiXrayClient.emitirHologramaGizmos();
    }
}
