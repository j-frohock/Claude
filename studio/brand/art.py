"""Render the channel art: python art.py <outdir>. Then: node art.js <outdir>"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bpy
import kit

OUT = sys.argv[1]
YELLOW, CREAM, NAVY, CORAL, STEEL, BRASS = (.98, .55, .01), (1, .9, .68), (.012, .035, .07), (.95, .07, .035), (.72, .76, .8), (.9, .5, .16)


def mats():
    m = kit.material
    return (m("shell", YELLOW, .35), m("section", CREAM, .6, emit=.3), m("liner", NAVY, .7), m("spring", CORAL, .3),
            m("steel", STEEL, .22, 1), m("brass", BRASS, .25, 1))


def section(o, mat):
    """Paint the two flat cut faces so the object reads as cut open."""
    o.data.materials.append(mat)
    for p in o.data.polygons[-2:]:
        p.material_index, p.use_smooth = 1, False
    return o


def spring(r, wire, z0, z1, turns, mat, n=420):
    o = kit.tube(n, wire, mat)
    kit.set_tube(o, [(r * math.cos(a), r * math.sin(a), z0 + (z1 - z0) * i / (n - 1))
                     for i in range(n) for a in [2 * math.pi * turns * i / (n - 1)]])
    return o


def render(name, w, h, samples):
    sc = bpy.context.scene
    r = sc.render
    r.engine, sc.cycles.device, sc.cycles.samples = "CYCLES", "CPU", samples
    sc.cycles.use_denoising, r.film_transparent = True, True
    r.resolution_x, r.resolution_y = w, h
    r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA"
    sc.view_settings.view_transform = "Khronos PBR Neutral"
    r.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)


def avatar():
    """A push button with a wedge cut out, spring inside."""
    cam = kit.stage((.02, .1, .24), lens=70)
    shell, cut, liner, coral, steel, brass = mats()
    a, s = math.radians(254), math.radians(341)
    dome = [(1.5 * math.cos(t), 1.2 + .45 * math.sin(t)) for t in [math.pi / 2 * i / 10 for i in range(11)]]
    outer = [(0, -1.6), (1.5, -1.6)] + [(r, z) for r, z in dome if r > .5] + [(.5, 1.62)]
    inner = [(.5, 1.2), (1.2, 1.12), (1.2, -1.28), (0, -1.28)]
    section(kit.lathe(outer + inner + outer[:1], shell, 128, a, s), cut)
    kit.lathe([(1.19, 1.11), (1.19, -1.27), (0, -1.27)], liner, 128, a, s)
    kit.cylinder(.42, 1.25, (0, 0, 1.6), brass, .08)
    kit.cylinder(.8, .22, (0, 0, .92), brass, .05)
    kit.cylinder(.2, 2.2, (0, 0, -.1), steel, .02)
    spring(.62, .15, -1.05, .72, 3.5, coral)
    kit.aim(cam, (3.6, -14.2, 6.4), (0, 0, .28))
    render("avatar_3d.png", 800, 800, 48)


def pen():
    """A click pen split along its length; drawn upright, then laid on its side."""
    cam = kit.stage((.02, .1, .24), lens=50, key=1400)
    shell, cut, liner, coral, steel, brass = mats()
    half = dict(steps=64, angle=math.pi)
    parts = [kit.lathe([(.44, -9), (.62, -9), (.62, -3.6), (.44, -3.6)], shell),
             section(kit.lathe([(.62, -3.6), (.62, 6.2), (.2, 8.6), (.12, 8.6), (.12, 8.2), (.44, 6.1), (.44, -3.6), (.62, -3.6)], shell, **half), cut),
             kit.lathe([(.43, -3.7), (.43, 6.1), (.13, 8.1)], liner, **half),
             kit.cylinder(.2, 12.6, (0, 0, -.6), steel, .02), kit.cylinder(.3, .16, (0, 0, 5.55 - 2.7), brass, .03),
             kit.cylinder(.09, 3.6, (0, 0, 7.2), brass, .02), kit.cylinder(.36, 2.2, (0, 0, -8.1), brass, .05),
             kit.cylinder(.3, 1.6, (0, 0, -9.7), steel, .1), kit.cylinder(.67, .3, (0, 0, -9), steel, .05),
             spring(.3, .065, 2.98, 6.2, 9, coral)]
    kit.group(*parts).rotation_euler = (0, math.pi / 2, 0)
    cam.data.sensor_fit = "HORIZONTAL"
    kit.aim(cam, (0, -28, 6), (0, 0, 0))
    render("pen_3d.png", 2560, 300, 32)


avatar()
pen()
