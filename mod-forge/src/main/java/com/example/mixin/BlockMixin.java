package com.example.mixin;

import com.example.MiXrayForge;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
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
            Block b = state.getBlock();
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
                b == Blocks.RAW_IRON_BLOCK || b == Blocks.RAW_COPPER_BLOCK ||
                b == Blocks.SPAWNER || b == Blocks.OBSIDIAN ||
                b == Blocks.CHEST || b == Blocks.TRAPPED_CHEST || b == Blocks.BARREL;
            cir.setReturnValue(esObjetivo);
        }
    }
}
