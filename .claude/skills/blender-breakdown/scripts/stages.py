"""Render one Blender scene as a stack of build stages, from toy blockout to finished shot.

Author only the finished scene. This module derives the earlier looks from it:

  0 blockout   chunky low-poly, loud flat colours, sunny sky       ("from this")
  1 modeling   full geometry in grey clay
  2 basecolor  one flat colour per material (the average of its texture)
  3 textures   the image textures, with no shine
  4 materials  the full material: roughness, normals, wet surfaces
  5 lighting   the real lights replace the soft studio daylight
  6 fx         objects tagged fx=6 (falling water, steam, mist)
  7 storm      objects tagged fx=7 (rain, lightning)
  8 post       made from the stage 7 frames by reveal.py, not rendered here

A scene file defines build(kit) and is run with:

  python3 stages.py scene.py assets/ out/ [--stages 0-7] [--frames 48] [--width 540] [--samples 48]
  blender --background --python stages.py -- scene.py assets/ out/ ...

Output: out/stage_N/0001.png ... (stages 0-5 are one still unless --animate-all) and out/scene.blend.
"""
import argparse
import colorsys
import importlib.util
import math
import os
import random
import sys
import warnings

import bpy
from mathutils import Vector

FPS = 24
sys.dont_write_bytecode = True      # importing the scene file should not litter its folder
warnings.filterwarnings("ignore", category=DeprecationWarning)


# ---------- materials ----------

def principled(mat):
    return next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)


def image_behind(socket):
    """The image node feeding a socket, and the product of the multiply tints on the way to it."""
    todo, seen, tint = [l.from_node for l in socket.links], set(), [1.0, 1.0, 1.0]
    while todo:
        n = todo.pop()
        if n in seen:
            continue
        seen.add(n)
        if n.type == "TEX_IMAGE" and n.image:
            return n, tint
        if n.type == "MIX" and n.data_type == "RGBA" and n.blend_type == "MULTIPLY":
            for s in (n.inputs[6], n.inputs[7]):
                if not s.links:
                    tint = [a * b for a, b in zip(tint, s.default_value)]
        todo += [l.from_node for s in n.inputs for l in s.links]
    return None, tint


def average_colour(mat, obj):
    if "flat" in mat:
        return tuple(mat["flat"])
    sock = principled(mat).inputs["Base Color"]
    node, tint = image_behind(sock)
    if not node:
        return tuple(sock.default_value)[:3]
    import numpy as np
    img = node.image.copy()
    img.scale(128, 128)
    px = np.array(img.pixels[:]).reshape(128, 128, 4)
    bpy.data.images.remove(img)
    uv = obj.data.uv_layers.active if obj.type == "MESH" else None
    if uv and node.projection == "FLAT":     # atlas: only the parts this mesh really uses
        co = np.empty(len(uv.data) * 2)
        uv.data.foreach_get("uv", co)
        i = (co.reshape(-1, 2) % 1 * 127.999).astype(int)
        px = px[i[:, 1], i[:, 0]]
    px = px.reshape(-1, 4)
    px = px[px[:, 3] > 0.5] if (px[:, 3] > 0.5).any() else px
    rgb = px[:, :3].mean(axis=0)
    # image.pixels are display values; shader colours are linear
    linear = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb)
    return tuple(float(min(1, c * t)) for c, t in zip(linear, tint))


def cut(mat, socket_name, value):
    sock = principled(mat).inputs[socket_name]
    for l in list(sock.links):
        mat.node_tree.links.remove(l)
    sock.default_value = value


def flat_material(name, rgb):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = principled(m)
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = 1
    b.inputs["Specular IOR Level"].default_value = 0
    return m


def boost(rgb, sat, gain, lift=0.0):
    h, s, v = colorsys.rgb_to_hsv(*rgb)
    return colorsys.hsv_to_rgb(h, min(1, s * sat), min(1, v * gain + lift))


def variant(mat, obj, stage, cache={}):
    if stage >= 5:
        return mat
    key = (mat.name, stage)
    if key in cache:
        return cache[key]
    if stage == 1:
        m = cache.get("clay") or flat_material("clay", (0.55, 0.55, 0.56))
        cache["clay"] = m
    elif stage in (0, 2):
        rgb = average_colour(mat, obj)
        if stage == 0:
            rgb = tuple(mat["toy"]) if "toy" in mat else boost(rgb, 1.5, 1.7, 0.06)
        else:
            rgb = boost(rgb, 1.25, 1.3)      # a true average reads as mud next to the textured stage
        m = flat_material(f"{mat.name}.{stage}", rgb)
    else:
        m = mat.copy()
        cut(m, "Emission Strength", 0.0)
        if stage == 3:
            for name, v in (("Roughness", 1.0), ("Metallic", 0.0), ("Specular IOR Level", 0.0), ("Coat Weight", 0.0)):
                cut(m, name, v)
    cache[key] = m
    return m


# ---------- what a scene file builds with ----------

class Kit:
    def __init__(self, assets, frames):
        self.assets, self.frames = assets, frames
        self.scene = bpy.context.scene

    def tag(self, obj, detail=False, fx=0):
        """detail: hidden in the blockout. fx: first stage in which the object appears."""
        obj["detail"], obj["fx"] = int(detail), fx
        return obj

    def surface(self, name, texture=None, scale=1.0, colour=(0.5, 0.5, 0.5), tint=None, roughness=0.6,
                metallic=0.0, bump=1.0, puddles=0.0, wet=0.0, emission=0.0, toy=None):
        """A finished material. texture is a Poly Haven texture id; scale is metres per tile.
        puddles 0-1 is how much of the surface is standing water; wet 0-1 lowers roughness everywhere."""
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt, b = m.node_tree, principled(m)
        new, link = nt.nodes.new, nt.links.new
        b.inputs["Base Color"].default_value = (*colour, 1)
        b.inputs["Roughness"].default_value = roughness * (1 - 0.6 * wet)
        b.inputs["Metallic"].default_value = metallic
        if emission:
            b.inputs["Emission Color"].default_value = (*colour, 1)
            b.inputs["Emission Strength"].default_value = emission
        if toy:
            m["toy"] = toy
        if texture:
            coord, mapping = new("ShaderNodeTexCoord"), new("ShaderNodeMapping")
            mapping.inputs["Scale"].default_value = (1 / scale,) * 3
            link(coord.outputs["Object"], mapping.inputs["Vector"])

            def image(kind, data):
                path = os.path.join(self.assets, texture, kind + ".jpg")
                n = new("ShaderNodeTexImage")
                n.image = bpy.data.images.load(path, check_existing=True)
                n.projection, n.projection_blend = "BOX", 0.1
                if data:
                    n.image.colorspace_settings.name = "Non-Color"
                link(mapping.outputs[0], n.inputs[0])
                return n.outputs[0]

            col = image("diff", False)
            if tint:
                mix = new("ShaderNodeMix")
                mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
                mix.inputs[0].default_value = 1
                link(col, mix.inputs[6])
                mix.inputs[7].default_value = (*tint, 1)
                col = mix.outputs[2]
            rough = image("rough", True)
            dry = new("ShaderNodeMath")
            dry.operation = "MULTIPLY"
            dry.inputs[1].default_value = 1 - 0.6 * wet
            link(rough, dry.inputs[0])
            rough = dry.outputs[0]
            nor = new("ShaderNodeBump")       # box projection has no tangents, so bump from the colour's luminance
            nor.inputs["Strength"].default_value = 0.35 * bump
            nor.inputs["Distance"].default_value = 0.02
            link(col, nor.inputs["Height"])
            if puddles:
                noise, ramp = new("ShaderNodeTexNoise"), new("ShaderNodeMapRange")
                noise.inputs["Scale"].default_value = 0.55
                link(coord.outputs["Object"], noise.inputs["Vector"])
                edge = 0.68 - 0.36 * puddles
                ramp.inputs[1].default_value, ramp.inputs[2].default_value = edge, edge + 0.05
                link(noise.outputs[0], ramp.inputs[0])
                water = ramp.outputs[0]
                rm = new("ShaderNodeMix")
                link(water, rm.inputs[0])
                link(rough, rm.inputs[2])
                rm.inputs[3].default_value = 0.03
                rough = rm.outputs[0]
                inv = new("ShaderNodeMath")
                inv.operation = "SUBTRACT"
                inv.inputs[0].default_value = 1
                link(water, inv.inputs[1])
                st = new("ShaderNodeMath")
                st.operation = "MULTIPLY"
                st.inputs[1].default_value = 0.35 * bump
                link(inv.outputs[0], st.inputs[0])
                link(st.outputs[0], nor.inputs["Strength"])
            link(col, b.inputs["Base Color"])
            link(rough, b.inputs["Roughness"])
            link(nor.outputs[0], b.inputs["Normal"])
        return m

    def box(self, name, size, at, mat, detail=False, bevel=0.0):
        bpy.ops.mesh.primitive_cube_add(size=1, location=at)
        o = bpy.context.object
        o.name, o.scale = name, size
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        if bevel:
            mod = o.modifiers.new("bevel", "BEVEL")
            mod.width, mod.segments = bevel, 3
        o.data.materials.append(mat)
        return self.tag(o, detail)

    def tube(self, name, points, radius, mat, detail=True):
        cu = bpy.data.curves.new(name, "CURVE")
        cu.dimensions, cu.bevel_depth = "3D", radius
        sp = cu.splines.new("NURBS")
        sp.points.add(len(points) - 1)
        for p, q in zip(sp.points, points):
            p.co = (*q, 1)
        sp.use_endpoint_u, sp.order_u = True, min(4, len(points))
        o = bpy.data.objects.new(name, cu)
        self.scene.collection.objects.link(o)
        cu.materials.append(mat)
        return self.tag(o, detail)

    def model(self, asset, at=(0, 0, 0), rot_z=0.0, scale=1.0, detail=True, only=None, wet=0.0):
        """Import a Poly Haven model. only: keep just the parts whose name contains one of these words."""
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(self.assets, asset, asset + ".gltf"))
        new = [o for o in bpy.data.objects if o not in before]
        root = bpy.data.objects.new(asset, None)
        self.scene.collection.objects.link(root)
        for o in new:
            if only and o.type == "MESH" and not any(w in o.name for w in only):
                bpy.data.objects.remove(o)
                continue
            if not o.parent:
                o.parent = root
            if o.type == "MESH":
                self.tag(o, detail)
                for s in o.material_slots:
                    if wet and s.material and principled(s.material):
                        p = principled(s.material)
                        p.inputs["Coat Weight"].default_value = wet
                        p.inputs["Coat Roughness"].default_value = 0.12
        root.location, root.rotation_euler.z, root.scale = at, math.radians(rot_z), (scale,) * 3
        return root

    def light(self, kind, name, at, energy, colour=(1, 1, 1), size=0.3, look_at=None, fx=5, spot_deg=90):
        d = bpy.data.lights.new(name, kind)
        d.energy, d.color = energy, colour
        if kind == "SUN":
            d.angle = size
        elif kind == "AREA":
            d.size = size
        else:
            d.shadow_soft_size = size
        if kind == "SPOT":
            d.spot_size, d.spot_blend = math.radians(spot_deg), 0.6
        o = bpy.data.objects.new(name, d)
        self.scene.collection.objects.link(o)
        o.location = at
        if look_at:
            o.rotation_euler = (Vector(look_at) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
        return self.tag(o, fx=fx)

    def camera(self, at, look_at, lens=28, focus=None, fstop=2.8):
        c = bpy.data.cameras.new("cam")
        c.lens = lens
        o = bpy.data.objects.new("cam", c)
        self.scene.collection.objects.link(o)
        o.location = at
        o.rotation_euler = (Vector(look_at) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
        if focus:
            c.dof.use_dof, c.dof.focus_distance, c.dof.aperture_fstop = True, focus, fstop
        self.scene.camera = o
        return o

    def every_frame(self, fn):
        """fn(frame, t) sets values and returns the (datablock, data_path) pairs to key; t runs 0 to 1 over the loop."""
        for f in range(1, self.frames + 1):
            for block, path in fn(f, (f - 1) / self.frames):
                block.keyframe_insert(path, frame=f)

    def rain(self, bounds, count=900, fx=7, tile=6.0, falls=3, slant=0.12, width=0.0035, length=0.35, seed=1):
        """Streaks that loop perfectly: the pattern repeats every `tile` metres and drops `falls` tiles per loop."""
        (x0, x1), (y0, y1), top = bounds
        rnd = random.Random(seed)
        tiles = math.ceil(top / tile) + falls
        verts, faces = [], []
        for _ in range(count):
            x, y, z = rnd.uniform(x0, x1), rnd.uniform(y0, y1), rnd.uniform(0, tile)
            ln = length * rnd.uniform(0.6, 1.3)
            for k in range(tiles):
                i, zz = len(verts), z + k * tile
                sx = slant * zz
                verts += [(x + sx - width, y, zz), (x + sx + width, y, zz),
                          (x + sx + width + slant * ln, y, zz + ln), (x + sx - width + slant * ln, y, zz + ln)]
                faces.append((i, i + 1, i + 2, i + 3))
        me = bpy.data.meshes.new("rain")
        me.from_pydata(verts, [], faces)
        m = bpy.data.materials.new("rain")
        m.use_nodes = True
        b = principled(m)
        b.inputs["Base Color"].default_value = (0.75, 0.82, 0.95, 1)
        b.inputs["Emission Color"].default_value = (0.6, 0.7, 0.9, 1)
        b.inputs["Emission Strength"].default_value = 0.2
        b.inputs["Alpha"].default_value = 0.45
        me.materials.append(m)
        o = bpy.data.objects.new("rain", me)
        self.scene.collection.objects.link(o)
        o.visible_shadow = False
        self.tag(o, fx=fx)

        def fall(_, t):
            o.location = (-slant * falls * tile * t, 0, -falls * tile * t)
            return [(o, "location")]
        self.every_frame(fall)
        return o

    def steam(self, at, height=3.0, width=0.7, puffs=10, density=0.35, colour=(0.8, 0.85, 0.95), fx=6, seed=2):
        """Soft puffs that rise, grow and fade on a loop. Cheap planes facing the camera, not a volume."""
        m = bpy.data.materials.new("steam")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        new, link = nt.nodes.new, nt.links.new
        co, grad, noise = new("ShaderNodeTexCoord"), new("ShaderNodeTexGradient"), new("ShaderNodeTexNoise")
        info, m1, m2 = new("ShaderNodeObjectInfo"), new("ShaderNodeMath"), new("ShaderNodeMath")
        diff, clear, mix, out = (new(n) for n in ("ShaderNodeBsdfTranslucent", "ShaderNodeBsdfTransparent",
                                                 "ShaderNodeMixShader", "ShaderNodeOutputMaterial"))
        grad.gradient_type = "SPHERICAL"
        noise.noise_dimensions, noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = "4D", 2.2, 7
        diff.inputs[0].default_value = (*colour, 1)
        m1.operation = m2.operation = "MULTIPLY"
        link(co.outputs["Object"], grad.inputs[0])
        link(co.outputs["Object"], noise.inputs["Vector"])
        link(info.outputs["Random"], noise.inputs["W"])
        link(grad.outputs["Fac"], m1.inputs[0])
        wisp = new("ShaderNodeMapRange")          # cut holes in the noise so puffs read as wisps, not balls
        wisp.inputs[1].default_value, wisp.inputs[2].default_value = 0.42, 0.75
        link(noise.outputs[0], wisp.inputs[0])
        link(wisp.outputs[0], m1.inputs[1])
        link(m1.outputs[0], m2.inputs[0])
        link(info.outputs["Alpha"], m2.inputs[1])
        link(m2.outputs[0], mix.inputs[0])
        link(clear.outputs[0], mix.inputs[1])
        link(diff.outputs[0], mix.inputs[2])
        link(mix.outputs[0], out.inputs[0])
        rnd, items = random.Random(seed), []
        cam = self.scene.camera
        for i in range(puffs):
            bpy.ops.mesh.primitive_plane_add(size=2)
            o = bpy.context.object
            o.name = f"steam.{i}"
            o.data.materials.append(m)
            o.visible_shadow = False
            o.rotation_euler = cam.rotation_euler
            self.tag(o, fx=fx)
            items.append((o, i / puffs, rnd.uniform(-1, 1), rnd.uniform(-0.3, 0.3)))

        def rise(_, t):
            keys = []
            for o, phase, side, depth in items:
                p = (phase + t) % 1
                o.location = Vector(at) + Vector((side * width * (0.25 + p * 0.6), depth, p * height))
                o.scale = (width * (0.5 + p * 1.3),) * 3
                o.color = (1, 1, 1, math.sin(math.pi * p) ** 1.2 * density)
                keys += [(o, "location"), (o, "scale"), (o, "color")]
            return keys
        self.every_frame(rise)

    def lightning(self, light, peak, at=0.55):
        """Double strike read off real footage: hard peak, dip, second peak, then gone in about 0.4 s."""
        start = int(self.frames * at)
        curve = [1.0, 0.95, 0.3, 0.7, 0.6, 0.35, 0.2, 0.1, 0.04]

        def flash(f, _):
            i = f - start
            light.data.energy = peak * curve[i] if 0 <= i < len(curve) else 0
            return [(light.data, "energy")]
        self.every_frame(flash)


# ---------- stages ----------

def set_world(rgb, strength):
    w = bpy.context.scene.world or bpy.data.worlds.new("world")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    for l in list(bg.inputs[0].links):
        w.node_tree.links.remove(l)
    bg.inputs[0].default_value, bg.inputs[1].default_value = (*rgb, 1), strength


def apply_stage(stage, slots, studio, night):
    for (obj, i), mat in slots.items():
        obj.material_slots[i].link = "OBJECT"
        obj.material_slots[i].material = variant(mat, obj, stage) if obj["fx"] < 6 else mat
    for o in bpy.data.objects:
        if "fx" in o:
            o.hide_render = o.hide_viewport = stage < o["fx"] or (stage == 0 and bool(o["detail"]))
        for m in o.modifiers:
            if m.name.startswith("blockout"):
                m.show_render = m.show_viewport = stage == 0
    studio.hide_render = studio.hide_viewport = stage >= 5
    studio.data.energy = 4.0 if stage == 0 else 2.2
    # daylight stages must be easy to read; only the finished light is moody
    bpy.context.scene.view_settings.exposure = 1.1 if 2 <= stage <= 4 else 0.0
    if stage == 0:
        set_world((0.42, 0.33, 0.72), 0.9)
    elif stage < 5:
        set_world((0.93, 0.95, 1.0), 0.85)
    else:
        set_world(*night)


def parse_stages(text):
    out = []
    for part in text.split(","):
        a, _, b = part.partition("-")
        out += range(int(a), int(b or a) + 1)
    return out


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("scene")
    p.add_argument("assets")
    p.add_argument("out")
    p.add_argument("--stages", default="0-7")
    p.add_argument("--frames", type=int, default=48, help="length of the fx loop")
    p.add_argument("--only", help="render just these frames of the fx loop, e.g. 1-12 (to split work or preview)")
    p.add_argument("--animate-all", action="store_true", help="render the loop for stages 0-5 too (for moving cameras)")
    p.add_argument("--width", type=int, default=540)
    p.add_argument("--height", type=int, default=960)
    p.add_argument("--samples", type=int, default=48)
    p.add_argument("--threads", type=int, default=0)
    p.add_argument("--gpu", action="store_true", help="use the graphics card (Metal, OptiX, CUDA or HIP)")
    a = p.parse_args(argv)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = a.samples, True
    sc.cycles.max_bounces, sc.cycles.transparent_max_bounces = 6, 32
    sc.render.resolution_x, sc.render.resolution_y = a.width, a.height
    sc.render.fps, sc.frame_start, sc.frame_end = FPS, 1, a.frames
    sc.render.use_persistent_data = True
    sc.view_settings.view_transform = "AgX"
    if a.threads:
        sc.render.threads_mode, sc.render.threads = "FIXED", a.threads
    if a.gpu:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
            try:
                prefs.compute_device_type = kind
            except TypeError:
                continue
            prefs.get_devices()
            if any(d.type == kind for d in prefs.devices):
                for d in prefs.devices:
                    d.use = d.type == kind
                sc.cycles.device = "GPU"
                break

    spec = importlib.util.spec_from_file_location("scene_file", a.scene)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    kit = Kit(os.path.abspath(a.assets), a.frames)
    mod.build(kit)

    studio = kit.light("SUN", "studio", (0, 0, 10), 1.6, (1, 0.97, 0.92), 0.35, look_at=getattr(mod, "SUN_TO", (1.2, 3, 0)), fx=0)
    slots = {}
    for o in bpy.data.objects:
        if "fx" not in o or o.type not in ("MESH", "CURVE", "FONT"):
            continue
        for i, s in enumerate(o.material_slots):
            if s.material and (o["fx"] >= 6 or principled(s.material)):
                slots[(o, i)] = s.material
        if o.type == "MESH" and len(o.data.polygons) > 400 and o["fx"] < 6:
            o.modifiers.new("blockout weld", "WELD").merge_threshold = 0.004   # glTF splits vertices at seams
            d = o.modifiers.new("blockout", "DECIMATE")
            d.ratio = max(0.01, 500 / len(o.data.polygons))
    night = getattr(mod, "NIGHT", ((0.02, 0.03, 0.07), 1.0))

    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    for stage in parse_stages(a.stages):
        if stage == 8:
            continue
        apply_stage(stage, slots, studio, night)
        moving = stage >= 6 or a.animate_all
        frames = parse_stages(a.only) if a.only and moving else range(1, a.frames + 1) if moving else [1]
        for f in frames:
            sc.frame_set(f)
            sc.render.filepath = os.path.join(out, f"stage_{stage}", f"{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        print(f"stage {stage}: {len(list(frames))} frame(s)", flush=True)
    if not a.only:
        apply_stage(7, slots, studio, night)
        sc.render.filepath = "//render/"
        bpy.ops.file.pack_all()                      # textures travel inside the .blend
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "scene.blend"))


if __name__ == "__main__":
    main()
