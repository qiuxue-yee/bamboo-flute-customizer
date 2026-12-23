"""Studio pictures of a detailed GLB. Run by Blender:
blender -b -P render_blender.py -- model.glb layout.json out_prefix [samples] [views]
"""
import bpy, json, math, sys
from mathutils import Euler, Vector

glb, info, out, *rest = sys.argv[sys.argv.index("--") + 1:]
samples = int(rest[0]) if rest else 96; views = rest[1].split(",") if len(rest) > 1 else ["hero", "close", "exploded"]
I = json.load(open(info)); K = 0.01                                  # layout in mm, scene in decimetres
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=glb)
objs = [o for o in sc.objects if o.type == "MESH"]
root = bpy.data.objects.new("flute", None); sc.collection.objects.link(root)
for o in list(sc.objects):
    if o.parent is None and o is not root: o.parent = root
root.scale = (10, 10, 10)                                            # metres -> decimetres
# glTF import turns +Y (front) into Blender +Z
for m in bpy.data.materials:
    b = m.node_tree and next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not b: continue
    if m.name == "membrane":
        b.inputs["Alpha"].default_value = .46; b.inputs["Specular IOR Level"].default_value = .8
    if m.name.startswith("bone"):
        b.inputs["Subsurface Weight"].default_value = .15; b.inputs["Subsurface Radius"].default_value = (.03, .02, .012)

sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True
p = bpy.context.preferences.addons["cycles"].preferences
for kind in ("OPTIX", "CUDA"):
    try:
        p.compute_device_type = kind; p.get_devices(); [setattr(d, "use", d.type == kind) for d in p.devices]; sc.cycles.device = "GPU"; break
    except TypeError: pass
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = 0.0
sc.render.film_transparent = True; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
w = bpy.data.worlds.new("w"); sc.world = w; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = .55


lit = bpy.data.collections.new("lit")                                # studio lights shine on the flute only,
for o in objs: lit.objects.link(o)                                  # so the floor gets a soft shadow from the white room


def light(loc, at, size, power):
    l = bpy.data.lights.new("l", "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = size; l.energy = power
    o = bpy.data.objects.new("l", l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); o.light_linking.receiver_collection = lit
    return o


x0, x1 = I["head"] * K, I["end"] * K; mid = (x0 + x1) / 2; T = x1 - x0; R = I["R"] * K
light((mid, 2.6, 5.2), (mid, 0, 0), (9.5, .9), 420)                   # long soft box: the bright line along the lacquer
light((mid - 3, -5.0, 3.6), (mid, 0, 0), (7, 3), 330)
bpy.ops.mesh.primitive_plane_add(size=60, location=(mid, 0, -R - .10)); floor = bpy.context.object; floor.is_shadow_catcher = True
cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co; cam.clip_end = 200


def shoot(name, at, width, res, elev, az=0.0, lens=110, roll=0.0, dof=None):
    at = Vector(at); e, a = math.radians(elev), math.radians(az)
    v = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam.lens = lens; dist = width * lens / cam.sensor_width
    co.location = at + v * dist; q = (-v).to_track_quat("-Z", "Y"); co.rotation_euler = q.to_euler()
    co.rotation_euler.rotate_axis("Z", math.radians(roll))
    cam.dof.use_dof = dof is not None
    if dof: cam.dof.focus_distance = dist; cam.dof.aperture_fstop = dof
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.filepath = f"{out}-{name}.png"; bpy.ops.render.render(write_still=True)


def turn(deg): root.rotation_euler = Euler((math.radians(deg), 0, 0))


by = {o.name.split(".")[0]: o for o in objs}
if "hero" in views:
    turn(I.get("turn", 60)); shoot("hero", (mid, 0, 0), T * 1.05, (3000, 520), 34)
if "close" in views:
    turn(I.get("turn", 60) - 8); a, b = I["canvas"][0] + 16, I["mem"] + 17; shoot("close", ((a + b) / 2 * K, 0, 0), (b - a) * K, (2400, 860), 40, az=-7, dof=9)
if "mouth" in views:
    turn(34); shoot("mouth", ((I["mem"] / 2 - 6) * K, 0, 0), 1.75, (2400, 1100), 42, az=0, dof=9)
if "tail" in views:
    turn(34); shoot("tail", ((I["end"] - 60) * K, 0, 0), 1.75, (2400, 1100), 40, az=18, dof=8)
if "exploded" in views:
    turn(I.get("turn", 60))
    gap = {"section_head": -.62, "plug": -.30, "section_mouth": 0, "section_upper": .42, "membrane": .42, "section_lower": .80}
    for n, g in gap.items():
        if n in by: by[n].location.x += g / 10
    lo, hi = x0 - .62, x1 + .80
    shoot("exploded", ((lo + hi) / 2, 0, 0), (hi - lo) * 1.05, (3000, 480), 34)
