"""Erosion time-lapse: one run of manifold-core's erosion lab on a tile,
recorded as it goes and rendered in 3D.

The lab's --snapshots records the run (mf_erode_tile_recorded) into
footage/erosion/recorded: the bare tile, then a snapshot after each stage
of each of the 4 passes and 16 through each pass's droplets, 81 in all, the
last the finished tile. Frames step through them in order, crossfading
between neighbours. Record the run with --record (about 8 s), then:

  .venv/Scripts/python scenes/erosion_timelapse.py [--record] [--preview] [--still T]

What's literal about it: lakes are routed once a pass, so the water
changes 4 times (crossfaded here); stream power cuts valleys at the start
of each pass; river beds are cut at the very end.

It ends by rising to look straight down on the finished tile, and saves that
frame at 3x as timelapse_end.png: the picture rivers_julia.py opens on.

Writes footage/erosion/erosion_timelapse.mp4 (or a PNG with --still, T
in [0, 1] through the run).
"""

import argparse
import functools
import json
import os
import subprocess
from pathlib import Path

import numpy as np
import pyvista as pv

REPO = Path(__file__).resolve().parent.parent
RUNS = REPO / "footage" / "erosion"
RECORDED = RUNS / "recorded"
LAB = Path("C:/Users/griff/Documents/GitHub/manifold-core/build/bin/Release/manifold_lab.exe")
SNAPSHOTS = 16                    # per pass's droplets
CELL = 7.67                       # metres per cell
EXAGGERATION = 2.0
BG = "#0e1014"

GRASS = np.array([0.30, 0.34, 0.25])
DIRT = np.array([0.40, 0.35, 0.29])
ROCK = np.array([0.46, 0.45, 0.43])
WATER = np.array([0.30, 0.45, 0.55])


def record_run():
    """Erodes the lab's default tile once, with the defaults, recording it."""
    args = [str(LAB), "--out", str(RECORDED), "--size", "1024", "--amplitude", "1000",
            "--frequency", "0.00025", "--octaves", "10", "--planet-seed", "1337",
            "--snapshots", str(SNAPSHOTS)]
    subprocess.run(args, check=True)


def snapshot_prefixes():
    """The bare tile, then every snapshot in order."""
    index = json.loads((RECORDED / "snapshots.json").read_text())
    return ["run0_"] + [s["prefix"] for s in index["snapshots"]]


def colours(h, water):
    """Ground by slope (grass on gentle ground, dirt then rock on steep); water where it stands."""
    gy, gx = np.gradient(h, CELL)
    slope = np.hypot(gx, gy)
    a = np.clip((slope - 0.15) / 0.25, 0, 1)[..., None]
    b = np.clip((slope - 0.45) / 0.3, 0, 1)[..., None]
    rgb = GRASS * (1 - a) + DIRT * a
    rgb = rgb * (1 - b) + ROCK * b
    return np.where((water > h)[..., None], WATER, rgb)


class Terrain:
    """The recorded run's snapshots, each drawn when first needed: a frame blends two neighbours."""

    def __init__(self, step=1):
        self.step = step
        self.prefixes = snapshot_prefixes()
        h0 = np.load(RECORDED / "run0_height.npy")[::step, ::step]
        n = self.n = h0.shape[0]
        self.spacing = CELL * step
        y, x = np.mgrid[0:n, 0:n] * self.spacing
        # A quad mesh built once (point i = row * n + col); frames only move
        # its heights and set its colours and normals. Handing pyvista a grid
        # instead makes it rebuild a surface and its normals every frame.
        pts = np.stack([(x - x.mean()).ravel(), (y - y.mean()).ravel(), (h0 * EXAGGERATION).ravel()], 1)
        r, c = np.mgrid[0:n - 1, 0:n - 1]
        a = (r * n + c).ravel()
        quads = np.stack([np.full_like(a, 4), a, a + 1, a + n + 1, a + n], 1)
        self.grid = pv.PolyData(pts.astype(np.float32), faces=quads.ravel())

    @functools.lru_cache(maxsize=4)
    def level(self, k):
        """Snapshot k's surface (lakes lie flat) and colours, flattened in the mesh's point order."""
        prefix = self.prefixes[k]
        h = np.load(RECORDED / f"{prefix}height.npy")
        water = h if prefix == "run0_" else np.load(RECORDED / f"{prefix}water.npy")
        top = np.maximum(water, h)
        rgb = colours(h, water)
        s = self.step
        return ((top[::s, ::s] * EXAGGERATION).astype(np.float32),
                (rgb[::s, ::s] * 255).reshape(-1, 3).astype(np.float32))

    def update(self, t):
        """Shows the run at t in [0, 1], bare to finished, the snapshots evenly
        spaced: heights, water and colours crossfade between neighbours."""
        x = float(np.clip(t, 0, 1)) * (len(self.prefixes) - 1)
        i = min(int(x), len(self.prefixes) - 2)
        u = np.float32(x - i)
        (top0, rgb0), (top1, rgb1) = self.level(i), self.level(i + 1)
        z = top0 + (top1 - top0) * u
        gy, gx = np.gradient(z, self.spacing)
        normals = np.stack([-gx, -gy, np.ones_like(z)], -1)
        normals /= np.linalg.norm(normals, axis=-1, keepdims=True)
        self.grid.points[:, 2] = z.ravel()
        self.grid.point_data["Normals"] = normals.reshape(-1, 3)
        self.grid.point_data.active_normals_name = "Normals"
        self.grid["rgb"] = (rgb0 + (rgb1 - rgb0) * u).astype(np.uint8)
        self.grid.Modified()


AA = os.environ.get("AA", "ssaa")     # anti-aliasing: ssaa, msaa or fxaa


def plotter(size):
    pl = pv.Plotter(off_screen=True, window_size=size)
    pl.set_background(BG)
    pl.enable_anti_aliasing(AA)
    light = pv.Light(position=(-6000, 5000, 6000), focal_point=(0, 0, 0), intensity=1.1)
    pl.add_light(light)
    return pl


def camera(pl, angle):
    """Orbits the tile's centre at a low, oblique angle; angle in degrees."""
    r, height = 7200.0, 3600.0
    a = np.radians(angle)
    pl.camera.position = (r * np.cos(a), r * np.sin(a), height)
    pl.camera.focal_point = (0, 0, 300)
    pl.camera.up = (0, 0, 1)
    pl.camera.view_angle = 35


# The time-lapse ends looking straight down on the finished tile, x right and y up,
# framed so the rivers clip (rivers_julia.py) can open on the same picture.
TOP_DISTANCE = 26000.0
TOP_VIEW_ANGLE = 20.0
RISE_SECONDS = 2.5


def rise(pl, start_angle, u):
    """From the orbit at start_angle (degrees) up to the top-down view, u in [0, 1]:
    turning to face north, tilting down and pulling back as it goes."""
    a0, a1 = np.radians(start_angle), np.radians(-90.0)
    e0, e1 = np.arctan2(3600.0, 7200.0), np.radians(90.0)
    r0, r1 = np.hypot(7200.0, 3600.0), TOP_DISTANCE
    a, e = a0 + (a1 - a0) * u, e0 + (e1 - e0) * u
    r = r0 * (r1 / r0) ** u                        # pull back evenly in scale
    focus = np.array([0.0, 0.0, 300.0])
    pl.camera.position = tuple(focus + r * np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)]))
    pl.camera.focal_point = tuple(focus)
    pl.camera.up = (-np.sin(e) * np.cos(a), -np.sin(e) * np.sin(a), np.cos(e))
    pl.camera.view_angle = 35 + (TOP_VIEW_ANGLE - 35) * u


def render(preview, still):
    size = (960, 540) if preview else (1920, 1080)
    terrain = Terrain(step=2 if preview else 1)
    pl = plotter(size)
    terrain.update(0.0)
    actor = pl.add_mesh(terrain.grid, scalars="rgb", rgb=True, smooth_shading=False, specular=0.05,
                ambient=0.12, diffuse=0.95)
    actor.prop.interpolation = "gouraud"    # light by the mesh's own normals
    if still is not None:
        terrain.update(still)
        camera(pl, -60)
        out = RUNS / f"still_{still}.png"
        pl.screenshot(str(out))
        print("wrote", out)
        return
    fps, seconds = (30, 8) if preview else (60, 10)
    out = RUNS / ("erosion_preview.mp4" if preview else "erosion_timelapse.mp4")
    pl.open_movie(str(out), framerate=fps, quality=8, macro_block_size=1)
    frames = fps * seconds
    hold = fps * 1                              # a second of bare ground, a second at the end
    for i in range(frames):
        t = np.clip((i - hold) / (frames - 2 * hold), 0, 1)
        t = t * t * (3 - 2 * t)                 # ease in and out
        terrain.update(float(t))
        camera(pl, -75 + 30 * i / frames)       # a slow quarter-ish orbit
        pl.write_frame()
    end_angle = -75 + 30 * (frames - 1) / frames
    rises = int(fps * RISE_SECONDS)
    for i in range(1, rises + 1):               # then up to look straight down
        u = i / rises
        rise(pl, end_angle, u * u * (3 - 2 * u))
        pl.write_frame()
    for _ in range(fps // 2):                   # and hold there for the cut
        pl.write_frame()
    # The last frame again at 3x, the picture rivers_julia.py opens on and zooms into.
    end = RUNS / ("timelapse_end_preview.png" if preview else "timelapse_end.png")
    pl.window_size = [3 * size[0], 3 * size[1]]
    pl.screenshot(str(end))
    print("wrote", end)
    pl.close()
    print("wrote", out)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--preview", action="store_true")
    p.add_argument("--still", type=float)
    p.add_argument("--record", action="store_true", help="record the run first")
    a = p.parse_args()
    if a.record:
        record_run()
    render(a.preview, a.still)
