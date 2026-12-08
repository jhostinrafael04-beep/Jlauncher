package com.example.mixin;

import com.example.MiXrayClient;
import net.minecraft.client.Minecraft;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(Minecraft.class)
public class ClientTickMixin {
    @Inject(method = "tick", at = @At("TAIL"))
    private void ejecutarTickPropio(CallbackInfo ci) {
        MiXrayClient.alHacerTick((Minecraft) (Object) this);
    }
}
