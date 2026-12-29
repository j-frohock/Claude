"""Cutaway spray can: pigment settles, the ball stirs it back in."""
import random
from kit import *

R, FLOOR, FILL = 1.9, -4.0, 0.6
N = 260


def build():
    cam = stage((0.17, 0.06, 0.30), key=1100)
    shell = material("shell", (0.93, 0.92, 0.95), 0.3, 0.2)
    inner = material("inner", (0.80, 0.80, 0.86), 0.35, 0.6)
    band = material("band", (1.0, 0.22, 0.12), 0.4)
    ball_m = material("ball", (0.92, 0.94, 0.97), 0.22, 0.35)
    pig = material("pigment", (1.0, 0.13, 0.05), 0.5)
    tube_m = material("tube", (0.95, 0.95, 0.98), 0.3)
    liquid = material("liquid", (0.95, 0.80, 0.72), 0.25)
    dome_m = material("dome", (0.8, 0.8, 0.85), 0.2, 1.0)

    wall = lathe([(R, FLOOR), (R, 3.2), (R + 0.14, 3.2), (R + 0.14, FLOOR - 0.14), (0.001, FLOOR - 0.14), (0.001, FLOOR), (R, FLOOR)],
                 inner, angle=math.pi)
    label = lathe([(R + 0.15, -3.2), (R + 0.17, -3.2), (R + 0.17, 2.4), (R + 0.15, 2.4), (R + 0.15, -3.2)], band, angle=math.pi)
    dome = lathe([(R + 0.14, 3.2), (R + 0.14, 3.4), (1.5, 3.95), (0.8, 4.3), (0.75, 4.15), (1.4, 3.8), (R, 3.2), (R + 0.14, 3.2)],
                 dome_m, angle=math.pi)
    for poly in dome.data.polygons:
        poly.use_smooth = False
    stem = cylinder(0.28, 0.7, (0, 0.1, 4.4), tube_m, 0.03)
    cap = cylinder(0.62, 0.8, (0, 0.1, 5.0), shell, 0.12)
    hole = cylinder(0.09, 0.1, (-0.60, 0.1, 5.05), material("hole", (0.02, 0.02, 0.02)), rot=(0, math.pi / 2, 0))
    dip = cylinder(0.13, 8.0, (0.55, 0.02, 0.2), tube_m)
    liq = half_cylinder(R - 0.01, FLOOR, FILL, liquid)
    ball = sphere(0.42, (0, -0.1, FLOOR + 0.42), ball_m)

    rnd = random.Random(4)
    dots = []
    me = sphere(0.1, (0, 0, 0), pig, seg=12)
    for i in range(N):
        o = me if i == 0 else bpy.data.objects.new("dot", me.data)
        if i:
            bpy.context.collection.objects.link(o)
        cols = 20
        low = (-R + 0.13 + (i % cols) * (2 * R - 0.26) / (cols - 1), FLOOR + 0.1 + (i // cols) * 0.115 + rnd.uniform(-.02, .02))
        high = (rnd.uniform(-R + 0.13, R - 0.13), rnd.uniform(FLOOR + 0.12, FILL - 0.12))
        dots.append((o, low, high, rnd.uniform(0, 6.28), rnd.uniform(0, 0.35)))
    can = group(wall, label, dome, stem, cap, hole, dip, liq, ball, *[d[0] for d in dots])

    drops = []
    for i in range(70):
        o = bpy.data.objects.new("drop", me.data)
        bpy.context.collection.objects.link(o)
        drops.append((o, rnd.random(), rnd.uniform(-1, 1), rnd.uniform(0.35, 1.6 if i % 6 == 0 else 0.7)))
    return dict(cam=cam, can=can, ball=ball, dots=dots, drops=drops, liquid=liquid)


def update(s, t, c):
    settle = c.p("settle", t, 1.2, 2.2)
    mix_len = c.beats["mix"]["end"] - c.beats["mix"]["start"]
    mix = c.p("mix", t, 0.5, mix_len - 0.6)
    m = max(1 - settle, mix) if t < c.beats["mix"]["start"] else mix
    # shaking: at the hook, through the mix and the minute beat, until the "no rattle" ending
    shake = max(1 - c.p("settle", t, 0, 0.4), c.p("mix", t, 0.1, 0.3) * (1 - c.p("end", t, 0, 0.4)))
    w = 2 * math.pi * 2.0
    y = math.sin(w * t)
    s["can"].location.z = 0.75 * shake * y
    s["can"].rotation_euler.y = 0.10 * shake * math.sin(w * t * 0.5)
    # the ball lags the can, so it knocks both ends of the liquid
    bz = 0.5 - 0.5 * math.cos(w * t * 0.5 + 0.6)
    s["ball"].location.x = 0.95 * shake * math.sin(w * 0.37 * t) - 0.55 * (1 - shake)
    s["ball"].location.z = FLOOR + 0.42 + shake * bz * 3.6
    s["ball"].rotation_euler = (t * 5 * shake, t * 3 * shake, 0)
    bx, bzz = s["ball"].location.x, s["ball"].location.z
    for o, low, high, ph, delay in s["dots"]:
        k = ease((m - delay * (1 - m)) if 0 < m < 1 else m)
        x = lerp(low[0], high[0], k) + 0.12 * k * math.sin(3 * t + ph)
        z = lerp(low[1], high[1], k) + 0.12 * k * math.cos(2.6 * t + ph)
        d = math.hypot(x - bx, z - bzz)
        if d < 0.5:  # pushed aside by the ball
            x, z = bx + (x - bx) * 0.5 / max(d, 0.05), bzz + (z - bzz) * 0.5 / max(d, 0.05)
        lim = R - 0.12
        o.location = (max(-lim, min(lim, x)), -0.03, max(FLOOR + 0.1, min(FILL - 0.1, z)))
    pale, full = (0.95, 0.86, 0.80), (1.0, 0.40, 0.25)
    s["liquid"].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*[lerp(a, b, m) for a, b in zip(pale, full)], 1)
    spray = c.p("bad", t, 0.4, 0.3) * (1 - c.p("mix", t, 0, 0.2))
    for o, ph, spread, size in s["drops"]:
        q = (t * 1.6 + ph) % 1
        show(o, spray > 0.5)
        o.location = (-0.7 - 4.2 * q, 0, 5.05 + spread * 1.3 * q)
        o.scale = (size,) * 3
    near = max(c.p("settle", t, 0.2, 1.2) * (1 - c.p("bad", t, 0, 0.6)), c.p("mix", t, 0.4, 1.0) * (1 - c.p("minute", t, 0, 1.0)))
    drift = 0.8 * math.sin(t * 0.3)
    aim(s["cam"], (1.5 + drift, -27, lerp(5, 1.5, near)), (0, 0, lerp(-0.9, -2.6, near)))
    s["cam"].data.lens = lerp(54, 80, near)
