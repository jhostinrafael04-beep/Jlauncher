package com.example.mixin;

import com.example.MiXrayClient;
import net.minecraft.core.Direction;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(Block.class)
public class BlockMixin {
    @Inject(method = "shouldRenderFace", at = @At("HEAD"), cancellable = true)
    private static void filtrarMinerales(BlockState state, BlockState neighborState, Direction side, CallbackInfoReturnable<Boolean> cir) {
        if (MiXrayClient.xrayActivo) {
            cir.setReturnValue(MiXrayClient.BLOQUES_XRAY_VISIBLES.contains(state.getBlock()));
        }
    }
}
