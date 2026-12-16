"""Erosion time-lapse: a tile from manifold-core's erosion lab, eroded a little
more in each run, rendered in 3D as one continuous animation.

The lab erodes from scratch every run, so "time" here is the amount of
erosion: each run (footage/erosion/fF) scales droplets, slumping iterations
and stream power by F of the defaults. Frames blend the heights between
neighbouring runs. Make the runs with make_runs() (or see the loop in the
README), then:

  .venv/Scripts/python scenes/erosion_timelapse.py [--preview] [--still F]

Writes footage/erosion/erosion_timelapse.mp4 (or a PNG with --still).
"""

import argparse
import os
import subprocess
from pathlib import Path

import numpy as np
import pyvista as pv

REPO = Path(__file__).resolve().parent.parent
RUNS = REPO / "footage" / "erosion"
LAB = Path("C:/Users/griff/Documents/GitHub/manifold-core/build/bin/Release/manifold_lab.exe")
LEVELS = [0.03, 0.08, 0.15, 0.25, 0.4, 0.6, 0.8, 1.0]
CELL = 7.67                       # metres per cell
EXAGGERATION = 2.0
BG = "#0e1014"

GRASS = np.array([0.30, 0.34, 0.25])
DIRT = np.array([0.40, 0.35, 0.29])
ROCK = np.array([0.46, 0.45, 0.43])
WATER = np.array([0.30, 0.45, 0.55])


def make_runs():
    """Erodes the lab's default tile at each level (about 2-6 s a run)."""
    for f in LEVELS:
        args = [str(LAB), "--out", str(RUNS / f"f{f}"), "--size", "1024", "--amplitude", "1000",
                "--frequency", "0.00025", "--octaves", "10", "--planet-seed", "1337",
                "--set", f"droplets={f}", "--set", f"thermal={max(1, round(40 * f))}",
                "--set", f"stream={f}"]
        subprocess.run(args, check=True)


def load(level):
    d = RUNS / f"f{level}"
    return (np.load(d / "run1_height.npy"), np.load(d / "run1_water.npy"),
            np.load(d / "run1_kinds.npy"))


def bare():
    return np.load(RUNS / f"f{LEVELS[0]}" / "run0_height.npy")


def colours(h, water, kinds, wet):
    """Ground by slope (grass on gentle ground, dirt then rock on steep), water blended in by wet."""
    gy, gx = np.gradient(h, CELL)
    slope = np.hypot(gx, gy)
    a = np.clip((slope - 0.15) / 0.25, 0, 1)[..., None]
    b = np.clip((slope - 0.45) / 0.3, 0, 1)[..., None]
    rgb = GRASS * (1 - a) + DIRT * a
    rgb = rgb * (1 - b) + ROCK * b
    lake = ((kinds == 2) | (kinds == 1) | (water - h > 0.3))[..., None]
    river = (kinds == 3)[..., None]
    rgb = np.where(lake | river, rgb * (1 - wet) + WATER * wet, rgb)
    return rgb


class Terrain:
    """The tile's levels of erosion, each drawn once: a frame blends two of them."""

    def __init__(self, step=1):
        self.step = step
        h0 = bare()[::step, ::step]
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
        self.amounts = [0.0] + LEVELS
        self.tops, self.rgbs = [], []
        for f in self.amounts:
            if f == 0.0:                    # the bare tile: no water yet
                h = bare()
                top, rgb = h, colours(h, h, np.zeros(h.shape, np.uint8), 0.0)
            else:
                h, water, kinds = load(f)
                lake = (kinds == 2) | (kinds == 1)
                top = np.where(lake, np.maximum(water, h), h)   # lakes lie flat
                rgb = colours(h, water, kinds, 1.0)
            # Flattened in the mesh's point order, ready to upload.
            self.tops.append((top[::step, ::step] * EXAGGERATION).astype(np.float32))
            self.rgbs.append((rgb[::step, ::step] * 255).reshape(-1, 3).astype(np.float32))

    def update(self, t):
        """Shows erosion amount t in [0, 1]: heights, water and colours crossfade
        between the neighbouring runs, so lakes fill and drain smoothly."""
        i = int(np.clip(np.searchsorted(self.amounts, t) - 1, 0, len(self.amounts) - 2))
        f0, f1 = self.amounts[i], self.amounts[i + 1]
        u = np.float32(np.clip((t - f0) / (f1 - f0), 0, 1))
        z = self.tops[i] + (self.tops[i + 1] - self.tops[i]) * u
        gy, gx = np.gradient(z, self.spacing)
        normals = np.stack([-gx, -gy, np.ones_like(z)], -1)
        normals /= np.linalg.norm(normals, axis=-1, keepdims=True)
        self.grid.points[:, 2] = z.ravel()
        self.grid.point_data["Normals"] = normals.reshape(-1, 3)
        self.grid.point_data.active_normals_name = "Normals"
        self.grid["rgb"] = (self.rgbs[i] + (self.rgbs[i + 1] - self.rgbs[i]) * u).astype(np.uint8)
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
    pl.close()
    print("wrote", out)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--preview", action="store_true")
    p.add_argument("--still", type=float)
    p.add_argument("--make-runs", action="store_true")
    a = p.parse_args()
    if a.make_runs:
        make_runs()
    render(a.preview, a.still)
