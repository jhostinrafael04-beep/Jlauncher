package com.example.mixin;

import com.example.MiXrayClient;
import net.minecraft.client.Minecraft;
import net.minecraft.client.OptionInstance;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(OptionInstance.class)
public class LightmapMixin<T> {
    @SuppressWarnings("unchecked")
    @Inject(method = "get", at = @At("HEAD"), cancellable = true)
    private void brilloMaximoSiempre(CallbackInfoReturnable<T> cir) {
        if (MiXrayClient.visionNocturnaActiva) {
            Minecraft client = Minecraft.getInstance();
            if (client != null && client.options != null && (Object) this == client.options.gamma()) {
                cir.setReturnValue((T) Double.valueOf(15.0));
            }
        }
    }
}
