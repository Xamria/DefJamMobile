using System.Text.Json;
using MVPWorkshop.Core.Formats.Eagl;

if (args.Length != 2)
{
    Console.Error.WriteLine("Usage: DefJamEaglExporter <decoded-elf32-file> <output.gltf>");
    return 2;
}

var input = Path.GetFullPath(args[0]);
var output = Path.GetFullPath(args[1]);
if (!File.Exists(input)) throw new FileNotFoundException("Decoded EAGL ELF was not found.", input);
if (File.Exists(output)) throw new IOException($"Refusing to overwrite {output}");
Directory.CreateDirectory(Path.GetDirectoryName(output)!);

var elf = File.ReadAllBytes(input);
var relocated = RelocatedObject.Load(elf);
var file = EaglReader.Read(relocated);
var candidates = file.Models
    .Where(m => m.Mesh.Positions.Count >= 3 && m.Mesh.Indices.Count >= 3)
    .OrderByDescending(m => m.Mesh.Indices.Count)
    .ToArray();
if (candidates.Length == 0)
{
    var details = string.Join("; ", file.Models.Select(m =>
        $"{m.Name}: vertices={m.Mesh.Positions.Count}, indices={m.Mesh.Indices.Count}, warnings={string.Join("|", m.Mesh.Warnings)}"));
    throw new InvalidDataException("No drawable triangle mesh was decoded. " + details);
}

var model = candidates[0];
var skeleton = file.Skeleton;
if (skeleton is not null && (!float.IsFinite(skeleton.BindError) || skeleton.BindError > 0.05f))
    skeleton = null;

GltfInterchange.Export(output, model, null, skeleton);
var triangleCount = model.Mesh.Indices.Count / 3;
var skinnedVertices = model.Mesh.Skin.Count == model.Mesh.Positions.Count
    ? model.Mesh.Skin.Count(s => s.B0 >= 0)
    : 0;
var summary = new
{
    schema = 1,
    source_elf = Path.GetFileName(input),
    model = model.Name,
    vertices = model.Mesh.Positions.Count,
    triangles = triangleCount,
    draw_calls = model.Mesh.Draws.Count(d => d.TriangleCount > 0),
    parts = model.Parts.Count,
    bones = skeleton?.Bones.Count ?? 0,
    bind_pose_error = skeleton?.BindError,
    skinned_vertices = skinnedVertices,
    textures = file.Textures,
    warnings = model.Mesh.Warnings
};
var summaryPath = Path.ChangeExtension(output, ".json");
File.WriteAllText(summaryPath, JsonSerializer.Serialize(summary, new JsonSerializerOptions { WriteIndented = true }));
Console.WriteLine(JsonSerializer.Serialize(summary, new JsonSerializerOptions { WriteIndented = true }));
Console.WriteLine($"GLTF: {output}");
return 0;
