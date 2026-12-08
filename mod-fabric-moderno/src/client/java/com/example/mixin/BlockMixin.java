package com.example.mixin;

import com.example.MiXrayClient;
import net.minecraft.core.Direction;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(BlockBehaviour.BlockStateBase.class)
public abstract class BlockMixin {
    @Shadow public abstract Block getBlock();

    @Inject(method = "shouldRenderFace", at = @At("HEAD"), cancellable = true)
    private void filtrarMinerales(BlockState neighborState, Direction side, CallbackInfoReturnable<Boolean> cir) {
        if (MiXrayClient.xrayActivo) {
            Block b = this.getBlock();
            boolean esObjetivo =
                b == Blocks.DIAMOND_ORE || b == Blocks.DEEPSLATE_DIAMOND_ORE ||
                b == Blocks.IRON_ORE || b == Blocks.DEEPSLATE_IRON_ORE ||
                b == Blocks.GOLD_ORE || b == Blocks.DEEPSLATE_GOLD_ORE ||
                b == Blocks.NETHER_GOLD_ORE || b == Blocks.NETHER_QUARTZ_ORE ||
                b == Blocks.COPPER_ORE || b == Blocks.DEEPSLATE_COPPER_ORE ||
                b == Blocks.EMERALD_ORE || b == Blocks.DEEPSLATE_EMERALD_ORE ||
                b == Blocks.LAPIS_ORE || b == Blocks.DEEPSLATE_LAPIS_ORE ||
                b == Blocks.REDSTONE_ORE || b == Blocks.DEEPSLATE_REDSTONE_ORE ||
                b == Blocks.COAL_ORE || b == Blocks.DEEPSLATE_COAL_ORE ||
                b == Blocks.ANCIENT_DEBRIS ||
                b == Blocks.CHEST || b == Blocks.TRAPPED_CHEST || b == Blocks.BARREL || b == Blocks.SPAWNER;
            cir.setReturnValue(esObjetivo);
        }
    }
}
