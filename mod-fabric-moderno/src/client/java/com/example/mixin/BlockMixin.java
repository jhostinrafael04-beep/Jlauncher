package com.example.mixin;

import com.example.MiXrayClient;
import net.minecraft.client.renderer.block.BlockAndTintGetter;
import net.minecraft.client.renderer.block.BlockQuadOutput;
import net.minecraft.client.renderer.block.ModelBlockRenderer;
import net.minecraft.client.renderer.block.dispatch.BlockStateModel;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.block.state.BlockState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(ModelBlockRenderer.class)
public class BlockMixin {
    // Oculta cualquier bloque que NO esté en la lista de X-Ray (piedra, tierra, etc.)
    @Inject(method = "tesselateBlock", at = @At("HEAD"), cancellable = true)
    private void alTeselarBloque(
            BlockQuadOutput output,
            float x, float y, float z,
            BlockAndTintGetter level,
            BlockPos pos,
            BlockState blockState,
            BlockStateModel model,
            long seed,
            CallbackInfo ci
    ) {
        if (MiXrayClient.xrayActivo && !MiXrayClient.BLOQUES_XRAY_VISIBLES.contains(blockState.getBlock())) {
            ci.cancel();
        }
    }

    // Fuerza a mostrar las 6 caras de los minerales/spawners aunque estén enterrados en piedra
    @Inject(method = "shouldRenderFace", at = @At("HEAD"), cancellable = true)
    private void alVerificarCara(
            BlockAndTintGetter level,
            BlockState state,
            Direction direction,
            BlockPos neighborPos,
            CallbackInfoReturnable<Boolean> cir
    ) {
        if (MiXrayClient.xrayActivo && MiXrayClient.BLOQUES_XRAY_VISIBLES.contains(state.getBlock())) {
            cir.setReturnValue(true);
        }
    }
}
