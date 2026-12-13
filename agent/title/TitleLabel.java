package io.github.magma.brand;

public final class TitleLabel {
    private TitleLabel() {}

    public static String format(String original) {
        String version = System.getProperty("magma.minecraft", "");
        if (version.isEmpty() || original == null || !original.startsWith("Minecraft " + version)) {
            return original;
        }
        return "Magma Core (" + version + ")";
    }
}
