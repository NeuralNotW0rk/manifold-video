"""Segment 7 (end): a river network from the erosion sim beside a Julia set.

Left: drainage from manifold-core's erosion lab (lab_out/run1_*), rivers as
bright lines on hill-shaded terrain, lakes from the water surface. Right: the
dendrite Julia set z -> z^2 + i, drawn by its distance estimate. Both zoom in
together; the Julia set zooms into its branch point (the alpha fixed point),
where it is exactly self-similar, so branches keep turning up.

Render:  .venv/Scripts/manim -pql scenes/rivers_julia.py RiversJulia
Set LAB to another lab_out folder to use a different erosion run.
"""

import os
from pathlib import Path

from manim import *
import numpy as np
from PIL import Image

BG = "#0e1014"
LABEL = "#d8dee9"
BLUE = np.array([0.55, 0.78, 0.92])
LAB = Path(os.environ.get("LAB", "C:/Users/griff/Documents/GitHub/manifold-core/lab_out"))
CELL = 7.67                      # metres per sim cell (lab.json "cell")
N = 720                          # panel resolution in pixels
SIDE = 5.6                       # panel size in scene units

config.background_color = BG


# Rivers --------------------------------------------------------------------------
def river_map(run="run1_"):
    """RGB float image of the eroded tile: hill shade, rivers by drainage, lakes."""
    h = np.load(LAB / f"{run}height.npy")
    drainage = np.load(LAB / f"{run}drainage.npy")
    water = np.load(LAB / f"{run}water.npy")
    gy, gx = np.gradient(h, CELL)
    shade = np.clip(0.6 + (-gx + gy) * 0.5, 0, 1)
    ground = np.stack([shade * 0.24 + 0.03, shade * 0.22 + 0.035, shade * 0.19 + 0.04], -1)
    river = (np.clip((np.log10(drainage) - 3.2) / 2.3, 0, 1) ** 0.9)[..., None]
    img = ground * (1 - river) + BLUE * river
    return np.where((water - h > 0.3)[..., None], BLUE * 0.45 + 0.05, img)


class RiverView:
    def __init__(self, centre=(0.73, 0.64)):
        rgb = (np.clip(river_map(), 0, 1) * 255).astype(np.uint8)
        self.img = Image.fromarray(rgb)
        self.size = rgb.shape[0]
        self.centre = np.array(centre) * self.size     # zoom target, in pixels (x right, y down)

    def pixels(self, zoom):
        half = self.size / 2 / zoom
        # Slide the window from the whole tile towards the target as it shrinks.
        t = 1 - 1 / zoom
        cx = self.size / 2 + (self.centre[0] - self.size / 2) * t
        cy = self.size / 2 + (self.centre[1] - self.size / 2) * t
        box = (cx - half, cy - half, cx + half, cy + half)
        crop = self.img.transform((N, N), Image.Transform.EXTENT, box, Image.Resampling.BICUBIC)
        return rgba(np.asarray(crop))


# Julia ---------------------------------------------------------------------------
C = 1j
ALPHA = (1 - np.sqrt(1 - 4 * C)) / 2            # the repelling fixed point: a branch point


def julia_pixels(zoom, centre=ALPHA, half0=1.5, iters=400):
    half = half0 / zoom
    # Slide from the whole set (centred on 0) to the branch point as we zoom.
    t = 1 - 1 / zoom
    c0 = centre * t
    y, x = np.mgrid[half:-half:N * 1j, -half:half:N * 1j]
    z = (x + 1j * y + c0).ravel()
    dz = np.ones_like(z)
    idx = np.arange(z.size)
    de = np.zeros(z.size)
    for _ in range(iters):
        dz = 2 * z * dz
        z = z * z + C
        out = np.abs(z) > 1e4
        if out.any():
            r = np.abs(z[out])
            de[idx[out]] = 0.5 * r * np.log(r) / np.abs(dz[out])
            keep = ~out
            z, dz, idx = z[keep], dz[keep], idx[keep]
        if not z.size:
            break
    px = 2 * half / N
    de = de.reshape(N, N) / px                     # distance to the set, in pixels
    glow = np.exp(-de / 1.1) + 0.3 * np.exp(-de / 7.0)
    base = np.array([0.045, 0.05, 0.06])
    img = base + glow[..., None] * BLUE
    return rgba((np.clip(img, 0, 1) * 255).astype(np.uint8))


def rgba(rgb):
    return np.concatenate([rgb, np.full((*rgb.shape[:2], 1), 255, np.uint8)], -1)


# Scene ---------------------------------------------------------------------------
class RiversJulia(Scene):
    RIVER_ZOOM = 4.0
    JULIA_ZOOM = 60.0

    def construct(self):
        rivers, zoom = RiverView(), ValueTracker(0.0)    # zoom: 0..1 progress

        def rz():
            return self.RIVER_ZOOM ** zoom.get_value()

        def jz():
            return self.JULIA_ZOOM ** zoom.get_value()

        left = ImageMobject(rivers.pixels(1.0)).set_height(SIDE).move_to([-3.4, -0.25, 0])
        right = ImageMobject(julia_pixels(1.0)).set_height(SIDE).move_to([3.4, -0.25, 0])
        frames = [SurroundingRectangle(m, buff=0, color=LABEL, stroke_width=1.5).set_stroke(opacity=0.5)
                  for m in (left, right)]
        l_label = Text("rivers from my erosion simulation", font_size=24, color=LABEL)
        r_label = Text("a Julia set", font_size=24, color=LABEL)
        l_label.next_to(left, UP, buff=0.25)
        r_label.next_to(right, UP, buff=0.25)
        formula = Text("z → z² + i", font_size=20, color=LABEL).set_opacity(0.7)
        formula.next_to(right, DOWN, buff=0.2)

        self.play(FadeIn(left), Create(frames[0]), FadeIn(l_label), run_time=1.2)
        self.wait(0.4)
        self.play(FadeIn(right), Create(frames[1]), FadeIn(r_label), FadeIn(formula), run_time=1.2)
        self.wait(1.0)

        def readout(panel, z):
            def make():
                t = Text(f"zoom × {z():.0f}", font_size=20, color=LABEL)
                return t.move_to(panel.get_corner(DR) + np.array([-0.15, 0.15, 0]), aligned_edge=DR)
            return always_redraw(make)

        readouts = [readout(left, rz), readout(right, jz)]
        self.play(*[FadeIn(r) for r in readouts], run_time=0.5)
        left.add_updater(lambda m: setattr(m, "pixel_array", rivers.pixels(rz())))
        right.add_updater(lambda m: setattr(m, "pixel_array", julia_pixels(jz())))
        self.play(zoom.animate.set_value(1.0), run_time=7.0, rate_func=smooth)
        left.clear_updaters()
        right.clear_updaters()
        self.wait(2.0)
