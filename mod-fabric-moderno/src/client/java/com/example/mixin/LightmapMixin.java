package com.example.mixin;

import com.example.MiXrayClient;
import net.minecraft.world.level.block.state.BlockBehaviour;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(BlockBehaviour.BlockStateBase.class)
public class LightmapMixin {
    @Inject(method = "getLightEmission", at = @At("HEAD"), cancellable = true)
    private void iluminacionTotal(CallbackInfoReturnable<Integer> cir) {
        cir.setReturnValue(15);
    }

    @Inject(method = "canOcclude", at = @At("HEAD"), cancellable = true)
    private void desactivarOclusionEnXray(CallbackInfoReturnable<Boolean> cir) {
        if (MiXrayClient.xrayActivo) {
            cir.setReturnValue(false);
        }
    }
}
