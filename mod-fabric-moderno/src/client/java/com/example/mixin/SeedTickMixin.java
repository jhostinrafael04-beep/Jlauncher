package com.example.mixin;

import com.example.obtencion_seed;
import net.minecraft.client.Minecraft;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(Minecraft.class)
public class SeedTickMixin {
    @Inject(method = "tick", at = @At("TAIL"))
    private void alTickSeed(CallbackInfo ci) {
        obtencion_seed.alHacerTick((Minecraft) (Object) this);
    }
}
