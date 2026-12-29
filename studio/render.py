"""Render frames of an episode: python render.py <episode> <timeline.json> <outdir> [--frames a:b] [--every n] [--draft]"""
import argparse, importlib, json, os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), "scenes")]
import bpy
import kit

ap = argparse.ArgumentParser()
ap.add_argument("scene"); ap.add_argument("timeline"); ap.add_argument("out")
ap.add_argument("--frames", default=""); ap.add_argument("--every", type=int, default=1)
ap.add_argument("--draft", action="store_true"); ap.add_argument("--samples", type=int, default=4)
a = ap.parse_args()
tl = json.load(open(a.timeline))
mod = importlib.import_module(a.scene)
state, clock = mod.build(), kit.Clock(tl)
sc = bpy.context.scene
r = sc.render
r.engine = "CYCLES"
sc.cycles.device, sc.cycles.samples = "CPU", a.samples
sc.cycles.use_denoising, sc.cycles.denoiser = True, "OPENIMAGEDENOISE"
sc.cycles.denoising_quality, sc.cycles.denoising_prefilter = "FAST", "NONE"
sc.cycles.max_bounces, sc.cycles.diffuse_bounces, sc.cycles.glossy_bounces = 3, 1, 1
sc.cycles.transparent_max_bounces, sc.cycles.seed = 8, 1
r.use_persistent_data = True
r.resolution_x, r.resolution_y = (360, 640) if a.draft else (540, 960)  # upscaled in compose.py; 3x faster than 720p and hard to tell apart
r.image_settings.file_format = "JPEG"
r.image_settings.quality = 95
sc.view_settings.view_transform = "Khronos PBR Neutral"
total = round(tl["duration"] * tl["fps"])
lo, hi = (int(x) for x in a.frames.split(":")) if a.frames else (0, total)
os.makedirs(a.out, exist_ok=True)
for f in range(lo, min(hi, total), a.every):
    path = os.path.join(a.out, f"{f:05d}.jpg")
    if os.path.exists(path) and os.path.getsize(path):
        continue  # resumable
    mod.update(state, f / tl["fps"], clock)
    r.filepath = path[:-4] + ".tmp.jpg"
    bpy.ops.render.render(write_still=True)
    os.replace(r.filepath, path)
