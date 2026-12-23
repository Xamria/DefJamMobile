namespace MVPWorkshop.Core.Formats.Eagl;

// Def Jam PS2 assets use the PS2 EAGL path. This stub keeps the upstream reader's
// shared dispatch compilable without importing its unrelated Xbox-specific reader.
internal static class EaglXboxReader
{
    public static bool LooksLikeXbox(RelocatedObject obj) => false;

    public static EaglFile Read(RelocatedObject obj, int variant = 0) =>
        throw new NotSupportedException("Xbox EAGL objects are outside this PS2-only exporter.");
}
