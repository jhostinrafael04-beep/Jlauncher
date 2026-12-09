package com.example.mixin;

import com.example.MiXrayClient;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.core.Holder;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffects;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(LocalPlayer.class)
public class LightmapMixin {
    @Inject(method = "hasEffect", at = @At("HEAD"), cancellable = true)
    private void visionNocturnaRealEnXray(Holder<MobEffect> effect, CallbackInfoReturnable<Boolean> cir) {
        if (MiXrayClient.xrayActivo && effect == MobEffects.NIGHT_VISION) {
            cir.setReturnValue(true);
        }
    }
}
