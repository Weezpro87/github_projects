#!/usr/bin/env python3
"""Build a grey previz blockout from a shot.json and render it as a reference video.

Two ways to run it:
  Blender app:   blender --background --python previz.py -- shot.json out_dir
  bpy module:    python3 previz.py shot.json out_dir

It writes out_dir/previz.blend (open it in Blender to adjust) and
out_dir/previz.mp4 (the motion reference to give the video model).

The shot.json format is the one shot-map/scripts/shot_map.py draws: positions are
a clock hour (12 = top of the map / +Y, 3 = right / +X) and a distance from the
centre (0 = centre, 1 = the location's edge).
"""
import json
import math
import os
import re
import shutil
import subprocess
import sys

import ctypes.util
import warnings

import bpy
from mathutils import Vector

FPS = 24
warnings.filterwarnings("ignore", category=DeprecationWarning)


def args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else argv[1:]
    if len(argv) != 2:
        sys.exit("usage: previz.py shot.json out_dir")
    return argv[0], argv[1]


def pos(clock, dist, radius, z=0.0):
    a = math.radians(90 - clock * 30)
    return Vector((math.cos(a) * dist * radius, math.sin(a) * dist * radius, z))


def material(name, rgb):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*rgb, 1)
        bsdf.inputs["Roughness"].default_value = 0.8
    return m


def add(obj, mat):
    obj.data.materials.append(mat)
    return obj


def path_points(waypoints, direction, steps_per_hour=12):
    pts = []
    for (c0, d0), (c1, d1) in zip(waypoints, waypoints[1:]):
        delta = (c1 - c0) % 12
        if direction == "ccw" and delta:
            delta -= 12
        n = max(6, int(abs(delta) * steps_per_hour + abs(d1 - d0) * 12))
        for i in range(n):
            t = i / n
            pts.append((c0 + delta * t, d0 + (d1 - d0) * t))
    pts.append(waypoints[-1])
    return pts


def height_m(cam):
    if "height_m" in cam:
        return float(cam["height_m"])
    m = re.search(r"([\d.]+)\s*m", str(cam.get("height", "")))
    return float(m.group(1)) if m else 1.6


def main():
    spec_path, out_dir = args()
    spec = json.load(open(spec_path))
    os.makedirs(out_dir, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    loc = spec.get("location", {})
    radius = float(loc.get("size_m", 20)) / 2
    grey = material("Grey", (0.55, 0.55, 0.56))
    floor_m = material("Floor", (0.32, 0.2, 0.18))
    red = material("Anchor", (0.85, 0.08, 0.1))
    blue = material("Character", (0.35, 0.55, 0.85))

    # Set: floor and a stepped ring of tiers so camera moves read clearly.
    tiers = []  # (inner radius, outer radius, top height) for keeping the camera clear
    if loc.get("shape", "circle") == "rect":
        bpy.ops.mesh.primitive_plane_add(size=radius * 2)
        floor = bpy.context.object
        floor.scale.y = 0.7
    else:
        bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=radius, depth=0.1, location=(0, 0, -0.05))
        floor = bpy.context.object
        for i in range(int(loc.get("tiers", 4))):
            r = radius * (1.05 + 0.08 * i)
            bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=r, depth=1.0 + i * 1.0, end_fill_type="NOTHING",
                                                location=(0, 0, (1.0 + i * 1.0) / 2))
            tier = bpy.context.object
            mod = tier.modifiers.new("hollow", "SOLIDIFY")
            mod.thickness = radius * 0.08
            add(tier, grey)
            tier.name = f"Tier {i + 1}"
            tiers.append((r - radius * 0.08, r, 1.0 + i * 1.0))
    add(floor, floor_m).name = "Floor"

    named = {"center": Vector((0, 0, 1.0))}

    a = spec.get("anchor")
    if a:
        p = pos(a["clock"], a["dist"], radius, 0.5)
        bpy.ops.mesh.primitive_cube_add(size=1, location=p)
        box = bpy.context.object
        box.scale = (1.4, 1.0, 1.0)
        box.rotation_euler.z = math.radians(-a.get("rotation", 20))
        add(box, red).name = a["name"]
        named[a["name"].lower()] = p

    for c in spec.get("characters", []):
        base = pos(c["clock"], c["dist"], radius)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.25, depth=1.4, location=base + Vector((0, 0, 0.7)))
        body = add(bpy.context.object, blue)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.18, location=base + Vector((0, 0, 1.6)))
        head = add(bpy.context.object, blue)
        bpy.ops.mesh.primitive_cube_add(size=0.12, location=base + Vector((0.22, 0, 1.6)))
        nose = add(bpy.context.object, red)  # shows which way the character faces
        for o in (head, nose):
            o.parent = body
            o.matrix_parent_inverse = body.matrix_world.inverted()
        f = c.get("facing", "center")
        target = Vector((0, 0, 0)) if f == "center" else pos(f, 1.0, radius)
        d = target - base
        body.rotation_euler.z = math.atan2(d.y, d.x)
        body.name = c["name"]
        named[c["name"].lower()] = base + Vector((0, 0, 1.5))

    # Camera
    cam_spec = spec["camera"]
    seconds = float(cam_spec.get("seconds", 5))
    h = height_m(cam_spec)
    bpy.ops.object.camera_add()
    cam = bpy.context.object
    cam.data.lens = float(cam_spec.get("lens_mm", 35))
    scene.camera = cam
    bpy.ops.object.empty_add(location=(0, 0, 1))
    look = bpy.context.object
    look.name = "Look target"
    track = cam.constraints.new("TRACK_TO")
    track.target = look
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    def resolve(name):
        if not name:
            return None
        n = str(name).lower()
        for k, v in named.items():
            if k in n or n in k:
                return v
        return named["center"]

    def clear_height(d):
        # Over the stands, ride 1 m above the highest tier at or inside this radius.
        tops = [top for inner, _, top in tiers if inner <= d * radius + 0.5]
        return max([h] + [t + 1.0 for t in tops]) if d > 1.0 else h

    look_start = resolve(cam_spec.get("start_look")) or (named[a["name"].lower()] if a else named["center"])
    look_end = resolve(cam_spec.get("end_look")) or named["center"]

    frame = 1
    wps = [(p["clock"], p["dist"]) for p in cam_spec["path"]]

    # Optional 2-second context shot: a wide, high, still frame that shows the
    # model who stands where, then a hard cut into the move. Trim it off later.
    if spec.get("context_shot"):
        cam.location = pos(wps[0][0], 1.35, radius, max(6.0, radius * 0.6))
        look.location = named["center"]
        for o in (cam, look):
            o.keyframe_insert("location", frame=frame)
        frame += 2 * FPS

    pts = path_points(wps, cam_spec.get("direction", "cw"))
    total = int(seconds * FPS)
    for i, (c, d) in enumerate(pts):
        f = frame + round(i / (len(pts) - 1) * (total - 1))
        t = i / (len(pts) - 1)
        cam.location = pos(c, d, radius, clear_height(d))
        look.location = look_start.lerp(look_end, t)
        for o in (cam, look):
            o.keyframe_insert("location", frame=f)
    end_frame = frame + total - 1

    # Hard cut after the context shot; smooth motion everywhere else.
    for o in (cam, look):
        ad = o.animation_data
        fcurves = ad.action.fcurves if hasattr(ad.action, "fcurves") else [
            fc for layer in ad.action.layers for strip in layer.strips
            for bag in strip.channelbags for fc in bag.fcurves]
        for fc in fcurves:
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"
            if spec.get("context_shot"):
                fc.keyframe_points[0].interpolation = "CONSTANT"

    # Light and world
    bpy.ops.object.light_add(type="SUN", location=(0, 0, 20))
    bpy.context.object.data.energy = 3.0
    bpy.context.object.rotation_euler = (math.radians(40), 0, math.radians(30))
    world = bpy.data.worlds.new("World")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.05, 0.06, 1)
    scene.world = world

    scene.frame_start, scene.frame_end = 1, end_frame
    scene.render.fps = FPS
    scene.render.resolution_x, scene.render.resolution_y = 960, 540
    scene.render.resolution_percentage = 100

    blend = os.path.abspath(os.path.join(out_dir, "previz.blend"))
    bpy.ops.wm.save_as_mainfile(filepath=blend)

    frames_dir = os.path.abspath(os.path.join(out_dir, "frames"))
    os.makedirs(frames_dir, exist_ok=True)
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = os.path.join(frames_dir, "f_")
    # Workbench (fast grey preview) needs a GPU: fine on a Mac or a desktop.
    # Headless servers without one get a quick CPU render instead.
    engine = os.environ.get("PREVIZ_ENGINE") or (
        "WORKBENCH" if sys.platform == "darwin" or ctypes.util.find_library("EGL") else "CYCLES")
    if engine.upper().startswith("WORK"):
        scene.render.engine = "BLENDER_WORKBENCH"
        scene.display.shading.light = "STUDIO"
        scene.display.shading.color_type = "MATERIAL"
    else:
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = 8
        scene.cycles.use_denoising = False
    bpy.ops.render.render(animation=True)

    mp4 = os.path.abspath(os.path.join(out_dir, "previz.mp4"))
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        subprocess.run([ffmpeg, "-v", "error", "-y", "-framerate", str(FPS),
                        "-i", os.path.join(frames_dir, "f_%04d.png"),
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", mp4], check=True)
        shutil.rmtree(frames_dir)
        print(mp4)
    else:
        print(f"Frames in {frames_dir} (install ffmpeg to join them into an mp4)")
    print(blend)


main()
