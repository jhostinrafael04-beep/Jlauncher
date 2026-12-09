package com.example.mixin;

import com.example.MiXrayForge;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(Block.class)
public class BlockMixin {
    @Inject(method = "shouldRenderFace", at = @At("HEAD"), cancellable = true)
    private static void filtrarMinerales(BlockState state, BlockGetter level, BlockPos pos, Direction side, BlockPos neighborPos, CallbackInfoReturnable<Boolean> cir) {
        if (MiXrayForge.xrayActivo) {
            cir.setReturnValue(MiXrayForge.BLOQUES_XRAY_VISIBLES.contains(state.getBlock()));
        }
    }
}
