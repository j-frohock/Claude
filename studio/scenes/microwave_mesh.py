"""Two sets: a microwave oven at the origin, and the door mesh as a wave/light diagram at x=100."""
from kit import *

B = 100.0
PITCH = 0.62


def build():
    cam = stage((0.03, 0.24, 0.21), key=1300)
    body = material("body", (0.88, 0.87, 0.83), 0.35)
    dark = material("dark", (0.03, 0.03, 0.035), 0.5)
    cavity = material("cavity", (0.75, 0.72, 0.66), 0.4)
    steel = material("steel", (0.62, 0.65, 0.7), 0.3, 0.9)
    warm = material("warm", (1.0, 0.72, 0.4), emit=16)
    plate = material("plate", (0.95, 0.95, 0.97), 0.2)
    bun = material("bun", (0.85, 0.42, 0.10), 0.5)
    leaf = material("leaf", (0.15, 0.6, 0.1), 0.5)
    meat = material("meat", (0.22, 0.08, 0.04), 0.7)
    # oven: five walls around an open cavity, then the door frame, mesh and control strip
    for size, loc in (((9.4, 5, 0.3), (0, 0, 2.95)), ((9.4, 5, 0.3), (0, 0, -2.95)), ((0.3, 5, 6), (-4.6, 0, 0)),
                      ((2.3, 5, 6), (3.6, 0, 0)), ((9.4, 0.3, 6), (0, 2.4, 0))):
        box(size, loc, body, 0.08)
    box((6.8, 0.1, 5.6), (-1.0, 2.2, 0), cavity)
    for size, loc in (((7.0, 0.35, 0.8), (-1.05, -2.7, 2.65)), ((7.0, 0.35, 0.8), (-1.05, -2.7, -2.65)),
                      ((0.8, 0.35, 4.6), (-4.15, -2.7, 0)), ((0.8, 0.35, 4.6), (2.05, -2.7, 0))):
        box(size, loc, dark, 0.06)
    mesh = perforated(44, 36, 0.127, 0.047, 0.03, dark, seg=12)
    mesh.rotation_euler.x, mesh.location = math.pi / 2, (-1.05, -2.62, 0)
    box((0.22, 0.4, 3.6), (2.05, -3.1, 0), steel, 0.1)
    box((1.5, 0.1, 0.7), (3.75, -2.52, 2.0), dark, 0.03)
    text("1:30", 0.5, (3.75, -2.6, 2.0), material("led", (0.1, 1.0, 0.5), emit=4), rot=(math.pi / 2, 0, 0))
    for i in range(9):
        cylinder(0.17, 0.12, (3.3 + (i % 3) * 0.45, -2.54, 0.9 - (i // 3) * 0.5), dark, 0.03, rot=(math.pi / 2, 0, 0), verts=24)
    lamp = box((3, 2, 0.05), (-1, 0, 2.75), warm)
    dish = group(cylinder(1.9, 0.12, (0, 0, -2.5), plate, 0.05), cylinder(1.05, 0.35, (0, 0, -2.2), bun, 0.1),
                 cylinder(1.15, 0.12, (0, 0, -1.98), leaf, 0.04), cylinder(1.1, 0.3, (0, 0, -1.77), meat, 0.1))
    top = sphere(1.08, (0, 0, -1.62), bun)
    top.scale.z = 0.75
    top.parent = dish
    box((0.7, 0.7, 0.04), (0.45, -0.75, -1.60), material("cheese", (1, 0.6, 0.02), 0.4)).parent = dish
    dish.location.x = -1.0

    # diagram: a horizontal sheet, oven below, you above
    sheet = perforated(17, 11, PITCH, 0.21, 0.14, steel, seg=24)
    sheet.location.x = B
    wave = tube(140, 0.16, material("wave", (1.0, 0.22, 0.03), 0.4, emit=1.6))
    back = tube(140, 0.16, material("back", (1.0, 0.55, 0.05), 0.4, emit=1.2))
    lm = material("light", (0.75, 1.0, 0.95), emit=5)
    first = sphere(0.085, (B, 0, 0), lm, seg=12)
    rays = []
    for i in range(-3, 4):
        for j in (-2, 0, 2):
            for k in range(9):
                o = first if not rays else bpy.data.objects.new("ray", first.data)
                if rays:
                    bpy.context.collection.objects.link(o)
                rays.append((o, B + i * PITCH, j * PITCH, k / 9 + 0.13 * i + 0.07 * j))
    for loc, e in (((B - 6, -9, 9), 1800), ((B + 8, -8, -5), 900)):
        d = bpy.data.lights.new("b", "AREA")
        d.energy, d.size = e, 7
        o = bpy.data.objects.new("b", d)
        bpy.context.collection.objects.link(o)
        aim(o, loc, (B, 0, 0))
    return dict(cam=cam, dish=dish, wave=wave, back=back, rays=rays)


def update(s, t, c):
    s["dish"].rotation_euler.z = t * 0.9
    cam = s["cam"]
    diagram = c.beats["wave"]["start"] <= t < c.beats["end"]["start"]
    if not diagram:
        z = c.p("mesh", t, 0.1, 2.0) if t < c.beats["wave"]["start"] else 1 - c.p("end", t, 0, 1.4)
        drift = 0.6 * math.sin(t * 0.4)
        aim(cam, (lerp(-3.6, -1.9, z) + drift * (1 - z), lerp(-30, -6.6, z), lerp(4.5, 0.2, z)), (lerp(-0.1, -1.0, z), -2.6 * z, lerp(-0.7, -0.9, z)))
        cam.data.lens = lerp(39, 50, z)
        return
    # incoming wave climbs to the sheet; the reflection heads back down
    L, amp, v, H = 5.2, 1.55, 5.0, 9.0
    tw = t - c.beats["wave"]["start"]
    reach = min(H, tw * v)                    # front of the incoming wave
    hold = c.beats["bounce"]["start"] - c.beats["wave"]["start"]
    if t < c.beats["bounce"]["start"]:
        reach = min(reach, H - 1.6)
    fade = 1 - c.p("light", t, 0, 0.4)
    ph = 2 * math.pi * (tw * 0.9)
    def pts(n, z0, z1, sign, y):
        return [(B + amp * fade * math.sin(2 * math.pi * (z0 + (z1 - z0) * i / (n - 1)) / L - sign * ph), y,
                 z0 + (z1 - z0) * i / (n - 1)) for i in range(n)]
    set_tube(s["wave"], pts(140, -H, -H + max(0.05, reach) - 0.25, 1, 0))
    show(s["wave"], fade > 0.05)
    tb = t - c.beats["bounce"]["start"]
    rb = max(0.0, min(H, (tb - 0.35) * v))
    show(s["back"], rb > 0.1 and fade > 0.05)
    set_tube(s["back"], pts(140, -0.25 - max(0.05, rb), -0.25, -1, -0.5))
    lit = c.p("light", t, 0.2, 0.4)
    for o, x, y, k in s["rays"]:
        q = (k + t * 0.45) % 1
        show(o, lit > 0.5)
        o.location = (x, y, -7 + 14 * q)
        o.scale = (0.7, 0.7, 4.5)  # streaks, so direction reads at a glance
    a = 0.35 * math.sin(t * 0.3)
    up = c.p("light", t, 0, 0.8)
    aim(cam, (B + 5 + a, -23, lerp(8.0, 9.5, up)), (B, 0, lerp(-2.0, -0.6, up)))
    cam.data.lens = 50
