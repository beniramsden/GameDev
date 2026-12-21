"""Import Vespera's shared photoscans and project them in world space in UE5."""
from pathlib import Path

import unreal as ue


FOLDER = "/Game/Frostwake/Art"
TILES = ("brick", "paving", "roof", "stucco", "timber", "grass")


def import_tiles():
    source = Path(__file__).resolve().parent.parent / "Web" / "textures"
    assets = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
    jobs = []
    for tile in TILES:
        if assets.does_asset_exist(f"{FOLDER}/{tile}"):
            continue
        task = ue.AssetImportTask()
        task.set_editor_property("filename", str(source / f"{tile}.jpg"))
        task.set_editor_property("destination_path", FOLDER)
        task.set_editor_property("automated", True)
        task.set_editor_property("save", True)
        jobs.append(task)
    if jobs:
        ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks(jobs)
    maps = [assets.load_asset(f"{FOLDER}/{tile}") for tile in TILES]
    if not all(isinstance(tex, ue.Texture2D) for tex in maps):
        raise RuntimeError("Check texture import. See Web/textures and /Game/Frostwake/Art.")
    return maps[0]


def surface_color(color, node, link):
    """Return albedo. DetailGain of zero keeps the original paint on moving parts."""
    texture = node(
        ue.MaterialExpressionTextureObjectParameter, -1880, -810,
        parameter_name="DetailMap", texture=import_tiles(),
    )
    gain = node(
        ue.MaterialExpressionScalarParameter, -1880, -520,
        parameter_name="DetailGain", default_value=0.0,
    )
    period = node(
        ue.MaterialExpressionScalarParameter, -1880, -300,
        parameter_name="RepeatCm", default_value=260.0,
    )
    position = node(ue.MaterialExpressionWorldPosition, -1880, -75)
    normal = node(ue.MaterialExpressionPixelNormalWS, -1880, 150)
    ripple = node(
        ue.MaterialExpressionScalarParameter, -1880, 390,
        parameter_name="Ripple", default_value=0.0,
    )
    time = node(ue.MaterialExpressionTime, -1880, 550)
    camera = node(ue.MaterialExpressionCameraVectorWS, -1880, 690)
    ports = {"TileMap":texture, "Gain":gain, "Period":period, "P":position, "N":normal,
             "Ripple":ripple, "WaveTime":time, "EyeRay":camera}
    fields = []
    for key in ports:
        field = ue.CustomInput()
        field.set_editor_property("input_name", key)
        fields.append(field)
    # Use the dominant face normal for joined stone blocks. Sampling the
    # same world plane on both faces makes the mortar line continuous.
    shader = node(
        ue.MaterialExpressionCustom, -1390, -818,
        description="Vespera world tiling", inputs=fields,
        output_type=ue.CustomMaterialOutputType.CMOT_FLOAT3,
        code="""
float3 p = P / max(Period, 1.0);
float3 a = abs(N);
float2 uv = (a.z > 0.68) ? p.xy : float2(a.x > a.y ? p.y : p.x, -p.z);
float3 tile = Texture2DSample(TileMap, TileMapSampler, uv).rgb;
if (Ripple > 0.5) {
    // Crossed swells on the canals, with a faster descending shimmer on
    // the vertical streams of the courtyard fountain.
    float2 q = (a.z > 0.65) ? P.xy * 0.01 : float2(P.x+P.y, P.z) * 0.01;
    float t = WaveTime;
    float u = sin(dot(q,float2(3.5,7.8)) + 1.76*t);
    float v = sin(dot(q,float2(13.3,-2.7)) - 2.8*t + u);
    float w = sin(dot(q,float2(-11.7,22.2)) + 4.5*t + v);
    float3 tilt = normalize(N + float3(0.085*u + 0.049*w,0.074*v + 0.016*w,0.0));
    float edge = pow(1.0 - saturate(dot(tilt,EyeRay)),3.5);
    float sunDisk = saturate(dot(reflect(-EyeRay,tilt),normalize(float3(0.78,-0.68,0.39))));
    float sparkle = pow(sunDisk,128.0);
    return float3(0.59,0.84,0.94) * (0.92 + 0.11*u + 0.14*v + 0.07*w)
        + float3(4.8,1.1,1.35)*edge + float3(13.0,1.75,1.1)*sparkle;
}
float grey = dot(tile, float3(0.28, 0.55, 0.17));
float3 relief = lerp(grey.xxx, tile, 0.18) * Gain;
return Gain > 0.0 ? clamp(0.16 + 0.84 * relief, 0.12, 1.95) : float3(1,1,1);
""",
    )
    for key, source in ports.items():
        link(source, shader, key)
    paint = node(ue.MaterialExpressionMultiply, -720, -640)
    link(color, paint, "A")
    link(shader, paint, "B")
    return paint
