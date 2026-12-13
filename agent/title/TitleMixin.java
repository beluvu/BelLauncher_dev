package io.github.magma.title;

import io.github.magma.brand.TitleLabel;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyArg;

@Pseudo
@Mixin(targets = {"net.minecraft.client.gui.screens.TitleScreen", "net.minecraft.class_442"}, remap = false)
abstract class TitleMixin {
    // Match the version label only at the point where it is drawn.
    @ModifyArg(method = "*", index = 1, require = 0, at = @At(value = "INVOKE",
        target = "Lnet/minecraft/client/gui/GuiGraphicsExtractor;text(Lnet/minecraft/client/gui/Font;Ljava/lang/String;III)V"))
    private String magma$extractLabel(String original) {
        return TitleLabel.format(original);
    }

    @ModifyArg(method = "*", index = 1, require = 0, at = @At(value = "INVOKE",
        target = "Lnet/minecraft/class_332;method_25303(Lnet/minecraft/class_327;Ljava/lang/String;III)I"))
    private String magma$legacyLabel(String original) {
        return TitleLabel.format(original);
    }

    @ModifyArg(method = "*", index = 1, require = 0, at = @At(value = "INVOKE",
        target = "Lnet/minecraft/class_332;method_25303(Lnet/minecraft/class_327;Ljava/lang/String;III)V"))
    private String magma$intermediaryLabel(String original) {
        return TitleLabel.format(original);
    }
}
