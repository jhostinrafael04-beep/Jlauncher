package com.example.mixin;

import com.example.MiXrayClient;
import net.minecraft.client.OptionInstance;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(OptionInstance.class)
public abstract class LightmapMixin<T> {
    @Shadow public abstract String toString();

    @Inject(method = "get", at = @At("HEAD"), cancellable = true)
    private void brilloMaximoEnXray(CallbackInfoReturnable<T> cir) {
        if (MiXrayClient.xrayActivo && this.toString().contains("gamma")) {
            cir.setReturnValue((T) Double.valueOf(15.0));
        }
    }
}
