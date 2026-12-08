package com.example.mixin;

import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(ClientLevel.class)
public class LightmapMixin {
    @Inject(method = "getShade", at = @At("HEAD"), cancellable = true)
    private void brilloUniforme(Direction direction, boolean shade, CallbackInfoReturnable<Float> cir) {
        cir.setReturnValue(1.0F);
    }
    
    @Inject(method = "getRawBrightness", at = @At("HEAD"), cancellable = true)
    private void luzMaximaSubterranea(BlockPos pos, int amount, CallbackInfoReturnable<Integer> cir) {
        cir.setReturnValue(15);
    }
}
