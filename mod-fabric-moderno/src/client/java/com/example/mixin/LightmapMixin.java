package com.example.mixin;

import com.example.MiXrayClient;
import net.minecraft.client.renderer.GameRenderer;
import net.minecraft.world.entity.LivingEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(GameRenderer.class)
public class LightmapMixin {
    @Inject(method = "getNightVisionScale", at = @At("HEAD"), cancellable = true)
    private static void visionNocturnaEnXray(LivingEntity entity, float partialTick, CallbackInfoReturnable<Float> cir) {
        if (MiXrayClient.xrayActivo) {
            cir.setReturnValue(1.0F);
        }
    }
}
