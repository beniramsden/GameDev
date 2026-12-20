"""Create Vespera's surface shader in Unreal Editor 5.5 before packaging.

Run with -run=pythonscript -script=<absolute path to this file>. The source
project keeps the texture sources in Web/textures. This script owns /Game/Frostwake/M_Frostwake and
rebuilds the graph on every run so a clean checkout and a rebuild agree.
"""
from pathlib import Path
import sys

import unreal as ue

sys.path.insert(0, str(Path(__file__).resolve().parent))
from surfaces import surface_color

FOLDER = "/Game/Frostwake"
NAME = "M_Frostwake"
PATH = FOLDER + "/" + NAME
edit = ue.MaterialEditingLibrary
assets = ue.get_editor_subsystem(ue.EditorAssetSubsystem)


def make_material():
    if assets.does_asset_exist(PATH):
        material = assets.load_asset(PATH)
        if not isinstance(material, ue.Material):
            raise RuntimeError(f"{PATH} is not a Material")
        edit.delete_all_material_expressions(material)
    else:
        material = ue.AssetToolsHelpers.get_asset_tools().create_asset(
            NAME, FOLDER, ue.Material, ue.MaterialFactoryNew()
        )
        if not material:
            raise RuntimeError(f"Could not create {PATH}")

    material.set_editor_property("used_with_instanced_static_meshes", True)

    def node(cls, x, y, **properties):
        result = edit.create_material_expression(material, cls, x, y)
        for key, value in properties.items():
            result.set_editor_property(key, value)
        return result

    def link(source, target, pin):
        if not edit.connect_material_expressions(source, "", target, pin):
            raise RuntimeError(f"Cannot connect {source} to pin {pin} of {target}")

    def output(source, prop):
        if not edit.connect_material_property(source, "", prop):
            raise RuntimeError(f"Cannot connect {source} to material property {prop}")

    color = node(
        ue.MaterialExpressionVectorParameter, -1040, -440,
        parameter_name="Color", default_value=ue.LinearColor(0.36, 0.44, 0.54, 1.0),
    )
    # UE supplies white for meshes without a colour stream. Sculpted
    # architecture, cloth and people carry paint on the vertices.
    vertex = node(ue.MaterialExpressionVertexColor, -1480, -240)
    paint = node(ue.MaterialExpressionMultiply, -860, -440)
    link(color, paint, "A")
    link(vertex, paint, "B")
    # A little mottling crosses mesh boundaries. The runtime turns it off on
    # moving parts to keep the grain from sliding over the wardens or cars.
    variation = node(
        ue.MaterialExpressionNoise, -1040, -160,
        noise_function=ue.NoiseFunction.NOISEFUNCTION_GRADIENT_TEX3D,
        scale=0.042, levels=3, level_scale=2.3, turbulence=False,
        output_min=0.60, output_max=1.12,
    )
    grain = node(
        ue.MaterialExpressionScalarParameter, -1040, 120,
        parameter_name="Grain", default_value=1.0,
    )
    tone = node(ue.MaterialExpressionLinearInterpolate, -660, -180, const_a=1.0)
    link(variation, tone, "B")
    link(grain, tone, "Alpha")
    albedo = node(ue.MaterialExpressionMultiply, -340, -390)
    link(surface_color(paint, node, link), albedo, "A")
    link(tone, albedo, "B")
    output(albedo, ue.MaterialProperty.MP_BASE_COLOR)
    roughness = node(
        ue.MaterialExpressionScalarParameter, -350, -130,
        parameter_name="Roughness", default_value=0.76,
    )
    output(roughness, ue.MaterialProperty.MP_ROUGHNESS)
    metal = node(
        ue.MaterialExpressionScalarParameter, -350, 60,
        parameter_name="Metal", default_value=0.0,
    )
    output(metal, ue.MaterialProperty.MP_METALLIC)
    strength = node(
        ue.MaterialExpressionScalarParameter, -670, 260,
        parameter_name="Glow", default_value=0.0,
    )
    emission = node(ue.MaterialExpressionMultiply, -340, 280)
    link(paint, emission, "A")
    link(strength, emission, "B")
    output(emission, ue.MaterialProperty.MP_EMISSIVE_COLOR)
    edit.recompile_material(material)
    if not assets.save_loaded_asset(material, only_if_is_dirty=False):
        raise RuntimeError(f"Could not save {PATH}")
    ue.log(f"Frostwake surface saved to {PATH}")


make_material()
