package com.example.mixin;

import com.example.MiXrayClient;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.core.BlockPos;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(ClientLevel.class)
public class LightmapMixin {
    @Inject(method = "getRawBrightness", at = @At("HEAD"), cancellable = true)
    private void iluminarMineralesEnXray(BlockPos pos, int amount, CallbackInfoReturnable<Integer> cir) {
        if (MiXrayClient.xrayActivo) {
            cir.setReturnValue(15);
        }
    }
}
