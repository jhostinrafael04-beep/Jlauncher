package com.example.mixin;

import com.example.MiXrayClient;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.state.BlockBehaviour;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(BlockBehaviour.BlockStateBase.class)
public abstract class BlockMixin {
    @Shadow
    public abstract Block getBlock();

    @Inject(method = "getRenderShape", at = @At("HEAD"), cancellable = true)
    private void alObtenerFormaRender(CallbackInfoReturnable<RenderShape> cir) {
        if (MiXrayClient.xrayActivo && !MiXrayClient.BLOQUES_XRAY_VISIBLES.contains(this.getBlock())) {
            cir.setReturnValue(RenderShape.INVISIBLE);
        }
    }
}
