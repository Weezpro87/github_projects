"""90s graffiti alley at night: the sample scene for the blender-breakdown skill.

Units are metres. The camera looks down +Y; the mural wall is at y = 12.
"""
import os

import bpy

FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                    "../../.claude/skills/shorts/remotion/public/fonts/Bangers-Regular.ttf")
TAG = os.environ.get("TAG", "WEEZ")          # the word on the wall
NIGHT = ((0.018, 0.028, 0.075), 1.0)
SUN_TO = (1.0, 5.0, 0.0)


def mural(k):
    """Bubble letters: the same word stacked in layers, each a little fatter and further back."""
    def layer(name, fat, y, mat, dx=0.0, dz=0.0, detail=False):
        cu = bpy.data.curves.new(name, "FONT")
        cu.body, cu.font = TAG, bpy.data.fonts.load(FONT, check_existing=True)
        cu.align_x, cu.align_y = "CENTER", "CENTER"
        cu.size, cu.offset, cu.shear, cu.space_character = 3.7, fat, 0.12, 1.04
        o = bpy.data.objects.new(name, cu)
        k.scene.collection.objects.link(o)
        o.rotation_euler, o.location = (1.5708, -0.06, 0), (dx, y, 3.15 + dz)
        cu.materials.append(mat)
        return k.tag(o, detail)

    paint = dict(roughness=0.38)
    layer("halo", 0.13, 11.985, k.surface("halo", colour=(0.02, 0.55, 0.75), **paint), detail=True)
    layer("shadow", 0.05, 11.975, k.surface("shadow", colour=(0.16, 0.02, 0.32), **paint), 0.16, -0.16)
    layer("outline", 0.055, 11.965, k.surface("outline", colour=(0.008, 0.008, 0.012), **paint))
    fill = k.surface("fill", colour=(1.0, 0.18, 0.16), toy=(1.0, 0.2, 0.3), **paint)
    nt = fill.node_tree
    co, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    rng, ramp = nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeValToRGB")
    rng.inputs[1].default_value, rng.inputs[2].default_value = -1.3, 1.3
    ramp.color_ramp.elements[0].color = (0.95, 0.03, 0.30, 1)
    ramp.color_ramp.elements[1].color = (1.0, 0.72, 0.05, 1)
    nt.links.new(co.outputs["Object"], sep.inputs[0])
    nt.links.new(sep.outputs["Y"], rng.inputs[0])
    nt.links.new(rng.outputs[0], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    layer("fill", 0.0, 11.955, fill)


def build(k):
    brick = k.surface("brick", "brick_wall_10", 1.6, wet=0.45, tint=(1.5, 1.15, 1.05), toy=(0.62, 0.17, 0.10))
    brick2 = k.surface("brick_end", "brick_wall_10", 1.6, wet=0.3, tint=(1.9, 1.7, 1.6), toy=(0.80, 0.42, 0.22))
    road = k.surface("asphalt", "asphalt_02", 2.2, wet=0.5, puddles=0.6, tint=(0.75, 0.75, 0.8), toy=(0.20, 0.24, 0.36))
    metal = k.surface("metal", "rusty_metal_02", 1.2, metallic=0.15, tint=(0.25, 0.42, 0.37), wet=0.4, toy=(0.05, 0.42, 0.34))
    dark = k.surface("dark", colour=(0.02, 0.02, 0.025), roughness=0.35, toy=(0.08, 0.09, 0.16))
    trim = k.surface("trim", colour=(0.30, 0.27, 0.24), roughness=0.7, toy=(0.85, 0.75, 0.55))
    glass = k.surface("glass", colour=(0.03, 0.05, 0.07), roughness=0.08, toy=(0.25, 0.55, 0.80))
    lit = k.surface("lit_window", colour=(1.0, 0.55, 0.18), emission=3.0, toy=(1.0, 0.8, 0.25))

    k.camera((0.15, -1.2, 1.35), (0.0, 12, 3.35), lens=27, focus=10.5, fstop=1.4)

    # shell
    k.box("road", (9, 24, 0.2), (0, 8, -0.1), road)
    k.box("wall_l", (1, 24, 13), (-3.2, 8, 6.5), brick)
    k.box("wall_r", (1, 24, 11), (3.2, 8, 5.5), brick)
    k.box("wall_end", (7, 0.6, 6.4), (0, 12.3, 3.2), brick2)
    k.box("coping", (7, 0.8, 0.18), (0, 12.3, 6.45), trim)
    for x in (-2.62, 2.62):
        k.box("kerb", (0.2, 24, 0.12), (x, 8, 0.05), trim, bevel=0.02)

    # windows with frames and sills
    for side, x in (("l", -2.7), ("r", 2.7)):
        s = 1 if side == "l" else -1
        for y in (3.2, 6.4, 9.6):
            for z in (4.2, 7.6):
                on = (side, y, z) in {("r", 6.4, 4.2), ("l", 9.6, 7.6)}
                k.box("pane", (0.06, 1.1, 1.6), (x + s * 0.01, y, z), lit if on else glass)
                k.box("sill", (0.28, 1.4, 0.12), (x + s * 0.1, y, z - 0.86), trim, detail=True, bevel=0.015)
                k.box("lintel", (0.14, 1.4, 0.2), (x + s * 0.05, y, z + 0.9), trim, detail=True, bevel=0.015)
                k.box("bar_v", (0.1, 0.05, 1.6), (x + s * 0.03, y, z), dark, detail=True)
                k.box("bar_h", (0.1, 1.1, 0.05), (x + s * 0.03, y, z), dark, detail=True)

    mural(k)

    # dumpster, right side
    k.box("dumpster", (1.15, 2.1, 1.15), (2.0, 7.6, 0.72), metal, bevel=0.04)
    k.box("dumpster_lid", (1.25, 2.2, 0.08), (2.0, 7.6, 1.34), dark, bevel=0.02)
    for y in (6.9, 7.3, 7.9, 8.3):
        k.box("rib", (0.07, 0.07, 1.0), (1.40, y, 0.74), metal, detail=True, bevel=0.01)

    # pipes, conduit, cables
    k.tube("drain", [(-2.6, 5.0, 0), (-2.6, 5.0, 6), (-2.6, 5.0, 12.5)], 0.07, metal)
    k.tube("conduit", [(2.62, 5.0, 0.3), (2.62, 5.0, 3), (2.62, 5.0, 10)], 0.035, dark)
    for y, z0, z1, sag in ((5.5, 6.6, 7.2, 1.1), (7.5, 8.2, 7.4, 1.3), (9.5, 7.0, 6.6, 0.8)):
        k.tube("cable", [(-2.7, y, z0), (-1, y, z0 - sag), (1, y, z1 - sag), (2.7, y, z1)], 0.018, dark)
    k.tube("near_cable", [(-0.95, 0.1, 3.2), (-0.72, 0.15, 2.4), (-0.80, 0.1, 1.5), (-0.62, 0.1, 0.75)], 0.022, dark)

    # hero props (Poly Haven, CC0)
    k.model("modular_fire_escape", (-2.05, 8.3, 6.6), rot_z=90, wet=0.4, only=["platform", "railing", "stairs"])
    k.model("plastic_crate_02", (-0.75, 4.3, 0.0), rot_z=12, scale=1.5, detail=False)
    k.model("boombox", (-0.75, 4.3, 0.375), rot_z=8, scale=1.35, detail=False, wet=0.5)
    k.model("spray_paint_bottles", (0.05, 3.9, 0.0), rot_z=20, scale=1.2)
    k.model("metal_trash_can", (-1.95, 6.3, 0.0), rot_z=75, only=["trash_can_rust"], wet=0.4)
    for x, y, r, s in ((1.05, 6.5, 20, 1.15), (1.35, 5.9, 140, 1.0), (1.95, 6.15, 250, 1.25)):
        k.model("trashbag", (x, y, 0), rot_z=r, scale=s, wet=0.7)
    k.model("cardboard_box_01", (2.1, 5.2, 0), rot_z=-25, scale=1.3)
    k.model("street_rat", (0.95, 5.0, 0), rot_z=60, scale=2.2)
    k.model("industrial_wall_lamp", (0, 11.99, 5.75), scale=2.0)

    # neon arrow pointing at the mural
    pink = k.surface("neon", colour=(1.0, 0.05, 0.45), emission=14, toy=(1.0, 0.3, 0.6))
    cyan = k.surface("neon_cyan", colour=(0.05, 0.75, 1.0), emission=10, toy=(0.3, 0.9, 1.0))
    k.box("sign", (0.12, 1.0, 1.5), (2.60, 9.0, 2.75), dark, bevel=0.03)
    for name, mat, text, z in (("neon_a", pink, "WAX", 3.05), ("neon_b", cyan, "TAPES", 2.5)):
        cu = bpy.data.curves.new(name, "FONT")
        cu.body, cu.font = text, bpy.data.fonts.load(FONT, check_existing=True)
        cu.align_x, cu.size, cu.bevel_depth, cu.extrude = "CENTER", 0.42, 0.006, 0.01
        o = bpy.data.objects.new(name, cu)
        k.scene.collection.objects.link(o)
        o.rotation_euler, o.location = (1.5708, 0, -1.5708), (2.52, 9.0, z - 0.1)
        cu.materials.append(mat)
        k.tag(o)

    # stage 5: night. Cool moon from behind, warm lamp on the hero, neon as accent.
    k.light("AREA", "moon", (-1.5, 16, 14), 480, (0.45, 0.62, 1.0), 5, look_at=(0, 5, 0))
    k.light("AREA", "sky_fill", (0, 4, 12), 110, (0.35, 0.5, 1.0), 6, look_at=(0, 5, 0))
    k.light("SPOT", "lamp", (0, 11.0, 6.1), 900, (1.0, 0.62, 0.28), 0.12, look_at=(0, 11.9, 1.6), spot_deg=140)
    k.light("AREA", "neon_glow", (2.3, 9.0, 2.8), 90, (1.0, 0.15, 0.5), 0.9, look_at=(0, 8.6, 1.0))
    k.light("SPOT", "boombox_key", (1.6, 1.8, 4.6), 420, (1.0, 0.72, 0.42), 0.25, look_at=(-0.7, 4.3, 0.6), spot_deg=38)

    # metal shows what it reflects: a low softbox behind the camera gives the boombox a face at night
    k.light("AREA", "front_soft", (-0.6, -1.9, 0.9), 55, (0.75, 0.82, 1.0), 1.4, look_at=(-0.4, 5, 0.7))

    # stage 6: steam from the grate and behind the dumpster. Stage 7: rain and lightning.
    k.steam((-1.15, 8.6, 0.0), height=3.6, width=0.95, puffs=12, density=0.5)
    k.steam((1.5, 9.6, 0.2), height=2.6, width=0.7, puffs=8, density=0.4, seed=5)
    k.rain(((-4.5, 2.6), (0.8, 11.5), 9.0), count=800)
    bolt = k.light("AREA", "lightning", (2.0, 15, 13), 0, (0.72, 0.82, 1.0), 4, look_at=(0, 5, 0), fx=7)
    k.lightning(bolt, 8000)
