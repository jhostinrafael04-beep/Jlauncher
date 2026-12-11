package com.example.mixin;

import com.example.Holograma3D;
import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.renderer.LevelRenderer;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.state.level.LevelRenderState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(LevelRenderer.class)
public class HologramBlockMixin {
    @Inject(method = "submitBlockDestroyAnimation", at = @At("HEAD"))
    private void alEnviarBloquesFantasma(
            PoseStack poseStack,
            SubmitNodeCollector submitNodeCollector,
            LevelRenderState levelRenderState,
            CallbackInfo ci
    ) {
        Holograma3D.emitirBloquesTexturizados(poseStack, submitNodeCollector, levelRenderState);
    }
}
