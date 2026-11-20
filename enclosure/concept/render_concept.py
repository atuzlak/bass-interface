"""bass-(inter)face - prototype v1 - concept mock-up render (Blender, headless).

Imports the STL groups written by concept_model.py, assigns simple materials,
adds the laser-marking labels as text objects and renders a front and a rear
3/4 view with Cycles (CPU).

Run:  blender -b --python enclosure/concept/render_concept.py -- <out_dir>
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import concept_params as P  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = Path(argv[0]) if argv else HERE.parent / "out"
SAMPLES = int(argv[1]) if len(argv) > 1 else 96
S = 0.01                                   # mm -> Blender units

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def material(name, color, metallic=0.0, rough=0.5, emit=None, strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    return m


MATS = {
    "body": material("anodized_black", (0.012, 0.012, 0.014), 0.85, 0.42),
    "knobs": material("knob_alu", (0.62, 0.62, 0.64), 1.0, 0.30),
    "knob_marks": material("mark", (0.02, 0.02, 0.02), 0.0, 0.6),
    "nuts": material("nickel", (0.70, 0.70, 0.72), 1.0, 0.22),
    "dark": material("black_plastic", (0.01, 0.01, 0.01), 0.0, 0.5),
    "toggles": material("chrome", (0.80, 0.80, 0.82), 1.0, 0.12),
    "led_green": material("led_green", (0.02, 0.25, 0.04), 0, 0.3, (0.05, 1.0, 0.15), 1.6),
    "led_green_on": material("led_green_on", (0.02, 0.25, 0.04), 0, 0.3, (0.05, 1.0, 0.15), 1.6),
    "led_amber": material("led_amber", (0.20, 0.10, 0.01), 0, 0.3, (1.0, 0.45, 0.02), 0.15),
    "led_red": material("led_red", (0.15, 0.01, 0.01), 0, 0.3, (1.0, 0.03, 0.02), 0.05),
    "xlr": material("xlr_metal", (0.55, 0.55, 0.57), 1.0, 0.3),
    "usb": material("usb_metal", (0.70, 0.70, 0.72), 1.0, 0.25),
    "screws": material("screw_black", (0.02, 0.02, 0.02), 0.9, 0.35),
    "feet": material("rubber", (0.015, 0.015, 0.015), 0.0, 0.9),
}
LABEL = material("laser_mark", (0.78, 0.78, 0.76), 0.0, 0.55)

for stl in sorted((HERE / "stl").glob("*.stl")):
    bpy.ops.wm.stl_import(filepath=str(stl), global_scale=S)
    ob = bpy.context.selected_objects[0]
    ob.name = stl.stem
    ob.data.materials.append(MATS[stl.stem])
    if stl.stem in ("knobs", "nuts", "toggles", "xlr", "feet"):
        for poly in ob.data.polygons:
            poly.use_smooth = True
        mod = ob.modifiers.new("edge", "EDGE_SPLIT")
        mod.split_angle = math.radians(35)


def label(text, x, z, size, face="front", align="CENTER"):
    """Laser-marking text on the front (y = 0) or rear (y = D) panel."""
    cu = bpy.data.curves.new("txt", "FONT")
    cu.body = text
    cu.size = size * S
    cu.align_x = align
    cu.align_y = "CENTER"
    ob = bpy.data.objects.new("lbl_" + text, cu)
    scene.collection.objects.link(ob)
    if face == "front":
        ob.rotation_euler = (math.radians(90), 0, 0)
        ob.location = (x * S, -0.03 * S, z * S)
    else:
        ob.rotation_euler = (math.radians(90), 0, math.radians(180))
        ob.location = (x * S, (P.D + 0.03) * S, z * S)
    ob.data.materials.append(LABEL)
    return ob


# ---- front labels ---------------------------------------------------------
label("bass-(inter)face", (P.X_GAIN + P.X_MIX) / 2, 36.2, 3.0)
label("BASS", P.X_BASS, 8.2, 2.0)
label("-10 dB", P.X_BASS + 5.2, P.Z_TOGGLE, 1.7, align="LEFT")
label("GAIN", P.X_GAIN, 13.0, 2.0)
label("MIX", P.X_MIX, 13.0, 2.0)
label("BASS", P.X_MIX - 6.5, 9.4, 1.4)
label("USB", P.X_MIX + 6.5, 9.4, 1.4)
label("VOLUME", P.X_VOL, 8.6, 2.0)
label("PHONES", P.X_PHONES, 8.2, 2.0)
label("HI", P.X_PHONES - 5.2, P.Z_TOGGLE + 2.2, 1.6, align="RIGHT")
label("LO", P.X_PHONES - 5.2, P.Z_TOGGLE - 2.2, 1.6, align="RIGHT")
label("CLIP", P.X_METER + 2.6, P.METER_Z[4], 1.3, align="LEFT")
# ---- rear labels ----------------------------------------------------------
label("LINE L", P.X_LINE_L, 28.5, 1.9, "rear")
label("LINE R", P.X_LINE_R, 28.5, 1.9, "rear")
label("SUB", P.X_SUB, 28.5, 1.9, "rear")
label("THRU", P.X_THRU, 28.5, 1.9, "rear")
label("DI OUT", P.X_XLR, 36.0, 1.9, "rear")
label("LIFT", P.X_LIFT, 18.5, 1.5, "rear")
label("USB-C", P.X_USB, 18.5, 1.5, "rear")
label("5 V  0.5 A", P.X_USB, 8.5, 1.2, "rear")

# ---- stage ----------------------------------------------------------------
bpy.ops.mesh.primitive_plane_add(size=40, location=(P.W / 2 * S, P.D / 2 * S, -P.FOOT_H * S))
desk = bpy.context.object
desk.data.materials.append(material("desk", (0.30, 0.31, 0.33), 0.0, 0.55))

world = bpy.data.worlds.new("w")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.57, 0.60, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55


def area_light(loc, target, power, size):
    data = bpy.data.lights.new("L", "AREA")
    data.energy = power
    data.size = size
    ob = bpy.data.objects.new("L", data)
    scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def camera(loc, target, lens=70):
    data = bpy.data.cameras.new("cam")
    data.lens = lens
    ob = bpy.data.objects.new("cam", data)
    scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 1600, 900
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "Standard"

centre = (P.W / 2 * S, P.D / 2 * S, 0.17)
views = {
    "mockup_concept_front": dict(cam=(1.25, -3.05, 0.62), lights=[((-1.0, -2.6, 2.2), 260, 2.5), ((3.0, -1.2, 1.6), 120, 2.0), ((0.6, 1.5, 2.6), 160, 3.0)]),
    "mockup_concept_back": dict(cam=(-0.10, 3.95, 0.62), lights=[((2.2, 3.4, 2.2), 260, 2.5), ((-1.8, 2.2, 1.6), 120, 2.0), ((0.6, -0.5, 2.6), 160, 3.0)]),
}
OUT.mkdir(parents=True, exist_ok=True)
for name, v in views.items():
    for ob in [o for o in scene.objects if o.type in ("LIGHT", "CAMERA")]:
        bpy.data.objects.remove(ob, do_unlink=True)
    scene.camera = camera(v["cam"], centre)
    for loc, power, size in v["lights"]:
        area_light(loc, centre, power, size)
    scene.render.filepath = str(OUT / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", scene.render.filepath)
