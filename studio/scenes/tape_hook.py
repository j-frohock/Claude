"""Tape measure hook. Green plane = true zero (x=0). Red plane = where a fixed hook puts zero."""
from kit import *

T = 0.42  # hook thickness, exaggerated so the slide is visible


def marker(mat):
    """A zero line: a post behind the hook and a thin rod in front, so the hook itself stays visible."""
    return group(box((0.06, 0.9, 3.6), (0, 1.75, 0.3), mat), box((0.07, 0.07, 3.4), (0, -1.5, -0.1), mat))


def build():
    cam = stage((0.055, 0.20, 0.36), floor_z=-3.2)
    yellow = material("blade", (0.95, 0.62, 0.03), 0.35)
    ink = material("ink", (0.02, 0.02, 0.02), 0.6)
    steel = material("steel", (0.75, 0.78, 0.82), 0.25, 1.0)
    brass = material("brass", (0.95, 0.45, 0.12), 0.25, 0.9)
    wood = material("wood", (0.62, 0.33, 0.13), 0.6)
    plaster = material("wall", (0.85, 0.83, 0.78), 0.8)
    green = material("zero", (0.05, 1.0, 0.35), 0.5, emit=1.0)
    red = material("wrong", (1.0, 0.03, 0.03), 0.5, emit=1.0)
    amber = material("amber", (1.0, 0.35, 0.0), 0.5, emit=1.5)
    rubber = material("case", (0.07, 0.07, 0.08), 0.5)

    blade = box((13, 2.6, 0.1), (T + 6.5, 0, 0), yellow)
    parts = [blade]
    for i in range(1, 52):  # 1/16 inch marks, counted from the true zero, not from the blade end
        x = i * 0.24
        if x > T + 0.1:
            n = 1.1 if i % 16 == 0 else 0.7 if i % 8 == 0 else 0.35
            parts.append(box((0.035, n, 0.012), (x, -1.3 + n / 2, 0.055), ink))
    for k in range(1, 5):
        parts.append(text(str(k), 0.95, (k * 3.84 - 0.45, 0.45, 0.055), ink))
    rivets = [cylinder(0.17, 0.5, (x, y, 0.12), brass, 0.04) for x, y in ((1.35, 0.6), (1.35, -0.6), (2.2, 0))]
    case = box((5, 3.6, 5), (13.5, 0, 1.4), rubber, 0.6)
    tape = group(*parts, *rivets, case)

    top = box((2.75, 2.3, 0.12), (1.375, 0, 0.12), steel)
    for x, y in ((1.35, 0.6), (1.35, -0.6), (2.2, 0)):
        # slot leaves exactly T of travel: hook offset runs from -T (pulled) to 0 (pushed)
        c = box((0.40 + T, 0.40, 0.6), (x + T / 2, y, 0.12), None, 0.1)
        c.parent = top
        c.matrix_parent_inverse = top.matrix_world.inverted()
        cut(top, c)
    drop = box((T, 2.3, 1.75), (T / 2, 0, -0.695), steel, 0.03)
    hook = group(top, drop)
    hook.parent = tape

    wall = box((3, 5.5, 8), (-1.5, 1.2, 0.8), plaster, 0.05)
    board = box((16, 4.6, 1.5), (8, 0, -0.85), wood, 0.06)
    plane = marker(green)
    wrong = marker(red)
    # two identical amber blocks: the hook's thickness, and the gap it leaves when pulled out
    thick = box((T, 0.12, 0.5), (T / 2, -1.22, -1.2), amber)
    thick.parent = hook
    travel = box((T, 0.12, 0.5), (T / 2, -1.36, 0.0), amber)
    travel.parent = tape
    return dict(cam=cam, tape=tape, hook=hook, wall=wall, board=board, plane=plane, wrong=wrong, thick=thick, travel=travel)


def update(s, t, c):
    # hook: wiggles, pushed in by the wall, pulled out by the board, then welded in the "fixed" case
    wig = 0.5 + 0.5 * math.sin(t * 9)
    slide = -T * wig
    push, pull, fixed, final = c.p("wall", t, 0.7, 0.45), c.p("board", t, 1.0, 0.4), c.p("fixed", t, 0.0, 0.5), c.p("end", t, 0, 0.4)
    slide = lerp(slide, 0, push)
    slide = lerp(slide, -T, pull)
    slide = lerp(slide, 0, fixed)
    slide = lerp(slide, -T * wig, final)
    # the tape travels into the wall, backs off, then catches the board
    x = lerp(1.6, 0, c.p("wall", t, 0.1, 0.8))
    if t >= c.beats["board"]["start"]:  # back off past the board edge, then pull until the hook catches
        x = lerp(lerp(0, -1.4, c.p("board", t, 0.05, 0.35)), 0, c.p("board", t, 0.75, 0.45))
    if t < c.beats["wall"]["start"]:
        x = 0.4
    x = lerp(x, -T, fixed)
    x = lerp(x, 0, final)
    s["tape"].location.x = x
    s["hook"].location.x = slide
    s["wall"].location.x = -1.5 - 7 * (1 - c.p("wall", t, 0, 0.5)) - 9 * c.p("board", t, 0, 0.4)
    size = c.p("size", t, 0.1, 0.5) * (1 - fixed)
    up = c.p("board", t, 0.05, 0.5) * (1 - size) * (1 - final)
    s["board"].location.z = -0.85 - 6 * (1 - up)
    show(s["board"], up > 0.01)
    show(s["plane"], c.p("wall", t, 1.0, 0.2) > 0 and final < 0.5 and size < 0.5)
    show(s["wrong"], fixed > 0.5 and final < 0.5)
    s["wrong"].location.x = x
    show(s["thick"], size > 0.5)
    show(s["travel"], c.p("size", t, 1.0, 0.3) > 0.5 and fixed < 0.5)
    # camera: near side-on so both faces of the hook stay visible
    a = c.p("size", t, 0, 0.9) * (1 - final)
    drift = 0.5 * math.sin(t * 0.35)
    aim(s["cam"], (lerp(5.2, 3.0, a) + drift, -16, lerp(9.5, 6.0, a)), (lerp(1.1, 0.45, a), 0, lerp(-0.9, -0.7, a)))
    s["cam"].data.lens = lerp(54, 68, a)
