"""bass-(inter)face - prototype v1 - product mock-up render (Blender, headless, Cycles on CPU).

Imports the STL files written by build.py (the real enclosure parts, the bought hardware and the board parts
that show through the openings) and the laser-marking artwork (the same outlines as in the *_marking.dxf files)
and renders a front and a rear view.

Run:  /snap/blender/current/blender -b --python enclosure/render_mockup.py -- enclosure/out [samples]
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = Path(argv[0]) if argv else Path(__file__).resolve().parent / "out"
SAMPLES = int(argv[1]) if len(argv) > 1 else 110
STL = OUT / "stl"
SC = json.loads((STL / "scene.json").read_text())
W, D, H = SC["W"], SC["D"], SC["H"]
S = 0.01                                   # mm -> Blender units

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def material(name, color, metallic=0.0, rough=0.5, emit=None, strength=0.0, transmission=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    if transmission and "Transmission Weight" in b.inputs:
        b.inputs["Transmission Weight"].default_value = transmission
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    return m


MAT = {
    "anodized": material("anodized_black", (0.013, 0.013, 0.015), 0.85, 0.46),
    "knob_alu": material("knob_alu", (0.60, 0.60, 0.62), 1.0, 0.32),
    "mark": material("mark", (0.02, 0.02, 0.02), 0.0, 0.6),
    "nickel": material("nickel", (0.68, 0.68, 0.70), 1.0, 0.24),
    "chrome": material("chrome", (0.80, 0.80, 0.82), 1.0, 0.12),
    "black_plastic": material("black_plastic", (0.012, 0.012, 0.012), 0.0, 0.45),
    "nylon_black": material("nylon_black", (0.02, 0.02, 0.02), 0.0, 0.6),
    "screw_black": material("screw_black", (0.02, 0.02, 0.022), 0.9, 0.38),
    "rubber": material("rubber", (0.015, 0.015, 0.015), 0.0, 0.9),
    "usb": material("usb_metal", (0.70, 0.70, 0.72), 1.0, 0.25),
    "board": material("board", (0.01, 0.05, 0.03), 0.0, 0.5),
    "misc": material("misc", (0.03, 0.03, 0.03), 0.2, 0.5),
    "lp_green_on": material("lp_green_on", (0.05, 0.5, 0.1), 0, 0.3, (0.05, 1.0, 0.15), 4.0),
    "lp_green": material("lp_green", (0.16, 0.20, 0.17), 0, 0.2),
    "lp_amber": material("lp_amber", (0.20, 0.18, 0.14), 0, 0.2),
    "lp_red": material("lp_red", (0.20, 0.15, 0.15), 0, 0.2),
    "lp_white_on": material("lp_white_on", (0.9, 0.9, 0.9), 0, 0.3, (1.0, 0.97, 0.9), 3.0),
    "laser": material("laser_mark", (0.74, 0.74, 0.72), 0.0, 0.6),
}
PCB_MAT = {"pcb_bores": "black_plastic", "pcb_black": "black_plastic", "pcb_nickel": "nickel", "pcb_chrome": "chrome", "pcb_usb": "usb",
           "pcb_board": "board", "pcb_misc": "misc"}
SMOOTH = ("knobs", "nuts", "feet", "pcb_chrome", "pcb_nickel", "lp_", "screws", "part_real", "washer", "spacers")

for stl in sorted(STL.glob("*.stl")):
    n = stl.stem
    if n.startswith("enc_"):
        mat = "anodized"
    elif n.startswith("hw_"):
        mat = SC["hw_material"].get(n[3:], "nickel")
    elif n.startswith("lp_"):
        mat = n
    else:
        mat = PCB_MAT.get(n, "misc")
    bpy.ops.wm.stl_import(filepath=str(stl), global_scale=S)
    ob = bpy.context.selected_objects[0]
    ob.name = n
    ob.data.materials.append(MAT[mat if mat in MAT else "nickel"])
    if any(k in n for k in SMOOTH):
        for poly in ob.data.polygons:
            poly.use_smooth = True
        mod = ob.modifiers.new("edge", "EDGE_SPLIT")
        mod.split_angle = math.radians(35)


def marking(face, polys):
    cu = bpy.data.curves.new("marking_" + face, "CURVE")
    cu.dimensions = "2D"
    cu.fill_mode = "BOTH"
    for poly in polys:
        sp = cu.splines.new("POLY")
        sp.points.add(len(poly) - 1)
        for p, (u, v) in zip(sp.points, poly):
            p.co = (u * S, v * S, 0, 1)
        sp.use_cyclic_u = True
    ob = bpy.data.objects.new("marking_" + face, cu)
    scene.collection.objects.link(ob)
    ob.data.materials.append(MAT["laser"])
    e = 0.015 * S
    if face == "front":
        ob.rotation_euler = (math.radians(90), 0, 0)
        ob.location = (0, -e, 0)
    elif face == "rear":
        ob.rotation_euler = (math.radians(90), 0, math.radians(180))
        ob.location = (W * S, D * S + e, 0)
    else:
        ob.rotation_euler = (math.radians(180), 0, 0)
        ob.location = (0, D * S, -e)


for face, polys in SC["art"].items():
    marking(face, polys)

# ---- stage ----------------------------------------------------------------
bpy.ops.mesh.primitive_plane_add(size=40, location=(W / 2 * S, D / 2 * S, -SC["foot_h"] * S))
bpy.context.object.data.materials.append(material("desk", (0.30, 0.31, 0.33), 0.0, 0.55))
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

views = {
    "mockup_front": dict(cam=(1.20, -3.15, 0.66), target=(W / 2 * S, D / 2 * S - 0.12, 0.17),
                         lights=[((-1.0, -2.6, 2.2), 260, 2.5), ((3.0, -1.2, 1.6), 120, 2.0), ((0.6, 1.5, 2.6), 160, 3.0)]),
    "mockup_back": dict(cam=(-0.05, 4.05, 0.66), target=(W / 2 * S, D / 2 * S + 0.05, 0.17),
                        lights=[((2.2, 3.4, 2.2), 260, 2.5), ((-1.8, 2.2, 1.6), 120, 2.0), ((0.6, -0.5, 2.6), 160, 3.0)]),
}
for name, v in views.items():
    for ob in [o for o in scene.objects if o.type in ("LIGHT", "CAMERA")]:
        bpy.data.objects.remove(ob, do_unlink=True)
    scene.camera = camera(v["cam"], v["target"])
    for loc, power, size in v["lights"]:
        area_light(loc, v["target"], power, size)
    scene.render.filepath = str(OUT / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", scene.render.filepath)
