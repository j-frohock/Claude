"""Shared Blender helpers. Scenes are procedural: build() once, then update(t) before every frame."""
import math
import bpy
from mathutils import Vector


def ease(p):
    p = max(0.0, min(1.0, p))
    return p * p * (3 - 2 * p)


def lerp(a, b, p):
    return a + (b - a) * p


class Clock:
    """Turns narration timings into animation progress, so visuals always follow the voice."""

    def __init__(self, timeline):
        self.beats = {b["id"]: b for b in timeline["beats"]}

    def p(self, beat, t, start=0.0, length=0.6):
        """Eased 0..1 progress of a move beginning `start` seconds into a beat."""
        return ease((t - self.beats[beat]["start"] - start) / length)

    def frac(self, beat, t):
        b = self.beats[beat]
        return max(0.0, min(1.0, (t - b["start"]) / (b["end"] - b["start"])))


def material(name, rgb, rough=0.45, metal=0.0, emit=0.0, alpha=1.0, glass=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    s = m.node_tree.nodes["Principled BSDF"].inputs
    s["Base Color"].default_value = (*rgb, 1)
    s["Roughness"].default_value = rough
    s["Metallic"].default_value = metal
    s["Alpha"].default_value = alpha
    s["Transmission Weight"].default_value = glass
    if emit:
        s["Emission Color"].default_value = (*rgb, 1)
        s["Emission Strength"].default_value = emit
    return m


def _finish(o, mat, bevel):
    if mat:
        o.data.materials.append(mat)
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL")
        b.width, b.segments, b.limit_method = bevel, 3, "ANGLE"
    for poly in getattr(o.data, "polygons", []):
        poly.use_smooth = bool(bevel) and len(poly.vertices) == 4
    return o


def box(size, loc=(0, 0, 0), mat=None, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return _finish(o, mat, bevel)


def cylinder(r, h, loc=(0, 0, 0), mat=None, bevel=0.0, rot=(0, 0, 0), verts=64):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot, vertices=verts)
    return _finish(bpy.context.object, mat, bevel)


def sphere(r, loc=(0, 0, 0), mat=None, seg=48):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg // 2)
    o = bpy.context.object
    for poly in o.data.polygons:
        poly.use_smooth = True
    return _finish(o, mat, 0) if not mat else (o.data.materials.append(mat), o)[1]


def lathe(profile, mat=None, steps=96, angle=2 * math.pi, start=0.0):
    """Spin an (r, z) profile around Z. An angle below 2*pi gives a cutaway."""
    full = angle >= 2 * math.pi - 1e-6
    cols = steps if full else steps + 1
    verts = [(r * math.cos(start + angle * i / steps), r * math.sin(start + angle * i / steps), z)
             for i in range(cols) for r, z in profile]
    n = len(profile)
    faces = [(i * n + j, ((i + 1) % cols) * n + j, ((i + 1) % cols) * n + j + 1, i * n + j + 1)
             for i in range(steps) for j in range(n - 1)]
    if not full and profile[0] == profile[-1]:  # closed profile: cap both cut faces
        faces += [tuple(range(n - 1)), tuple(reversed(range((cols - 1) * n, cols * n - 1)))]
    me = bpy.data.meshes.new("lathe")
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new("lathe", me)
    bpy.context.collection.objects.link(o)
    for poly in me.polygons:
        poly.use_smooth = True
    if mat:
        me.materials.append(mat)
    return o


def half_cylinder(r, z0, z1, mat, steps=48):
    """Solid back half of a cylinder with a flat face at y=0, for showing contents of a cutaway."""
    ring = [(r * math.cos(math.pi * i / steps), r * math.sin(math.pi * i / steps)) for i in range(steps + 1)]
    n = len(ring)
    me = bpy.data.meshes.new("half")
    me.from_pydata([(x, y, z0) for x, y in ring] + [(x, y, z1) for x, y in ring], [],
                   [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
                   + [(n - 1, 0, n, 2 * n - 1), tuple(reversed(range(n))), tuple(range(n, 2 * n))])
    me.materials.append(mat)
    o = bpy.data.objects.new("half", me)
    bpy.context.collection.objects.link(o)
    return o


def perforated(nx, ny, pitch, r, thick, mat, seg=16):
    """Flat sheet in XY with round holes; centred on the origin."""
    verts, faces = [], []
    h = pitch / 2
    for i in range(nx):
        for j in range(ny):
            cx, cy, k = (i - (nx - 1) / 2) * pitch, (j - (ny - 1) / 2) * pitch, len(verts)
            for a in range(seg):
                t = 2 * math.pi * (a + 0.5) / seg
                c, s = math.cos(t), math.sin(t)
                m = h / max(abs(c), abs(s))
                verts += [(cx + r * c, cy + r * s, 0), (cx + m * c, cy + m * s, 0)]
            faces += [(k + 2 * a, k + 2 * a + 1, k + (2 * a + 3) % (2 * seg), k + (2 * a + 2) % (2 * seg)) for a in range(seg)]
    me = bpy.data.meshes.new("mesh")
    me.from_pydata(verts, [], faces)
    me.materials.append(mat)
    o = bpy.data.objects.new("mesh", me)
    bpy.context.collection.objects.link(o)
    sol = o.modifiers.new("solid", "SOLIDIFY")
    sol.thickness, sol.offset = thick, 0
    return o


def tube(n, r, mat):
    """A poly curve whose points are set every frame with set_tube()."""
    cu = bpy.data.curves.new("tube", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", r, 4
    cu.splines.new("POLY").points.add(n - 1)
    cu.materials.append(mat)
    o = bpy.data.objects.new("tube", cu)
    bpy.context.collection.objects.link(o)
    return o


def set_tube(o, pts):
    o.data.splines[0].points.foreach_set("co", [v for p in pts for v in (*p, 1)])
    o.data.update_tag()


def text(body, size, loc, mat, rot=(0, 0, 0), extrude=0.01):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    o = bpy.context.object
    o.data.body, o.data.size, o.data.extrude = body, size, extrude
    o.data.align_x, o.data.align_y = "CENTER", "CENTER"
    o.data.materials.append(mat)
    return o


def cut(target, cutter):
    m = target.modifiers.new("cut", "BOOLEAN")
    m.operation, m.object, m.solver = "DIFFERENCE", cutter, "EXACT"
    cutter.hide_render = True
    cutter.display_type = "WIRE"


def group(*objs):
    e = bpy.data.objects.new("group", None)
    bpy.context.collection.objects.link(e)
    for o in objs:
        o.parent = e
    return e


def show(o, visible):
    o.hide_render = not visible
    for c in o.children:
        show(c, visible)


def aim(cam, eye, target):
    cam.location = eye
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()


def stage(bg, floor_z=None, lens=50, key=900):
    """Empty studio: coloured backdrop, three soft lights, portrait camera."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    w = bpy.data.worlds.new("world")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (*bg, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.75
    if floor_z is not None:
        box((400, 400, 1), (0, 0, floor_z - 0.5), material("floor", bg, rough=0.9))
    for name, loc, energy, size in (("key", (-9, -12, 15), key * 3, 8),
                                    ("fill", (13, -10, 6), key, 9), ("rim", (4, 13, 12), key * 2, 7)):
        d = bpy.data.lights.new(name, "AREA")
        d.energy, d.size = energy, size
        o = bpy.data.objects.new(name, d)
        sc.collection.objects.link(o)
        aim(o, loc, (0, 0, 0))
    c = bpy.data.cameras.new("cam")
    c.lens, c.sensor_fit = lens, "VERTICAL"
    cam = bpy.data.objects.new("cam", c)
    sc.collection.objects.link(cam)
    sc.camera = cam
    return cam
