"""Segment 7 (end): a river network from the erosion sim beside a Julia set.

Opens on the time-lapse's last frame (erosion_timelapse.py ends looking straight
down on the finished tile and saves it at 3x), then the land goes dark and the
same tile's rivers light up in the Julia set's blue: drainage from the recorded
run's final snapshot, lakes as dim pools with glowing shores. That shrinks
into the left panel. Middle: the
dendrite Julia set z -> z^2 + i, drawn by its distance estimate. Both zoom in
together; the Julia set zooms into its branch point (the alpha fixed point),
where it is exactly self-similar, so branches keep turning up. Right: random
branching, a stochastic L-system grown as it zooms, for the less orderly side
of the same idea.

Render:  .venv/Scripts/manim -pql scenes/rivers_julia.py RiversJulia
Render erosion_timelapse.py first (it records the run and saves the end frame).
"""

import json
import random
from pathlib import Path

from manim import *
import numpy as np
from PIL import Image

BG = "#0e1014"
LABEL = "#d8dee9"
BLUE = np.array([0.55, 0.78, 0.92])
EROSION = Path(__file__).resolve().parent.parent / "footage" / "erosion"
RECORDED = EROSION / "recorded"
GLOW_BASE = np.array([0.045, 0.05, 0.06])
N = 720                          # panel resolution in pixels
SIDE = 4.1                       # panel size in scene units
XS = (-4.55, 0.0, 4.55)          # panel centres: rivers, Julia set, random branching

config.background_color = BG


# Rivers ---------------------------------------------------------------------------
def timelapse_end():
    """The time-lapse's last frame (saved at 3x) cropped to the tile, the tile's
    height as a fraction of the frame's, and its centre as a fraction of the frame
    from the middle (x right, y up), so it can be placed exactly where it was."""
    path = EROSION / "timelapse_end.png"
    if not path.exists():
        path = EROSION / "timelapse_end_preview.png"
    rgb = np.asarray(Image.open(path).convert("RGB"))
    tile = np.abs(rgb.astype(int) - [14, 16, 20]).sum(-1) > 30
    ys, xs = np.nonzero(tile)
    crop = Image.fromarray(np.ascontiguousarray(rgb[ys.min():ys.max() + 1, xs.min():xs.max() + 1]))
    centre = ((xs.min() + xs.max()) / 2 / rgb.shape[1] - 0.5, 0.5 - (ys.min() + ys.max()) / 2 / rgb.shape[0])
    return crop, (ys.max() - ys.min() + 1) / rgb.shape[0], centre


def river_glow(up=3):
    """The finished tile's rivers glowing like the Julia set: dark ground, drainage
    as light blue lines with a halo, lakes as dim pools with bright shores.
    Upsampled 3x so the zoom stays smooth; rows flipped to match the time-lapse's
    top-down view (x right, y up)."""
    from PIL import ImageFilter
    run = json.loads((RECORDED / "snapshots.json").read_text())["snapshots"][-1]["prefix"]
    h = np.load(RECORDED / f"{run}height.npy")[::-1]
    drainage = np.load(RECORDED / f"{run}drainage.npy")[::-1]
    water = np.load(RECORDED / f"{run}water.npy")[::-1]
    n = h.shape[0] * up

    def big(a, resample=Image.Resampling.BICUBIC):
        return Image.fromarray(a.astype(np.float32)).resize((n, n), resample)

    from scipy.ndimage import gaussian_filter
    flow = gaussian_filter(np.asarray(big(np.log10(np.maximum(drainage, 1)))), up * 0.4)
    river = np.clip((flow - 3.2) / 2.3, 0, 1) ** 0.9
    lake = Image.fromarray(((water - h > 0.3) * 255).astype(np.uint8)).resize((n, n), Image.Resampling.BILINEAR)
    lake = lake.filter(ImageFilter.GaussianBlur(up * 0.5)).point(lambda v: 255 * (v > 127))
    inside = np.asarray(lake).astype(float) / 255
    shore = np.asarray(lake.filter(ImageFilter.MaxFilter(2 * up + 1))).astype(float) / 255 - inside
    core = np.clip(np.maximum(river * (1 - inside), np.maximum(0.16 * inside, shore)), 0, 1)   # no flow lines across lakes
    halo = np.asarray(Image.fromarray((core * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2 * up)))
    img = GLOW_BASE + (core + 0.8 * halo.astype(float) / 255)[..., None] * BLUE
    return Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))


class RiverView:
    """Zooms into the time-lapse's finished tile, seen from above."""

    def __init__(self, img, centre=(0.73, 0.36)):
        self.img = img
        self.size = np.array(img.size, float)                  # width, height in pixels
        self.centre = np.array(centre) * self.size             # zoom target (x right, y down)

    def pixels(self, zoom):
        half = self.size / 2 / zoom
        # Slide the window from the whole tile towards the target as it shrinks.
        t = 1 - 1 / zoom
        cx, cy = self.size / 2 + (self.centre - self.size / 2) * t
        box = (cx - half[0], cy - half[1], cx + half[0], cy + half[1])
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


# Random branching ---------------------------------------------------------------
# A stochastic L-system, roughly F -> F[+F]F with random angles, lengths and sides,
# styled after lightning: each stem zigzags in sharp kinks about its heading,
# carries on as a long main channel and sometimes forks off a shorter side channel.
# Grown on demand, each branch drawing its randomness from its own seed, so the
# pattern is the same at every zoom and new forks keep appearing.
BRANCH_ROOT = (np.array([0.0, 1.3]), -np.pi / 2, 0.55)     # start, heading (striking down), first stem
BRANCH_REACH = 4.5                                           # a subtree stays within this * its stem
ZIGS = 6                                                     # kinks per stem
ZIG = 0.58                                                   # how far each kink swings off the heading
FORK = 0.7                                                   # chance a stem forks


def branch_genes(seed):
    """One stem's random choices: its wiggles, then (turn, length ratio) for the
    main branch and the side branch."""
    rng = random.Random(seed)
    wiggles = [rng.gauss(0, ZIG) for _ in range(ZIGS)]
    side = rng.choice((-1, 1))
    main = (side * -rng.uniform(0.0, 0.25) + rng.gauss(0, 0.12), rng.uniform(0.68, 0.8))
    if rng.random() > FORK:
        return wiggles, (main,)
    return wiggles, (main, (side * rng.uniform(0.35, 0.85), rng.uniform(0.38, 0.55)))


def stem(start, heading, length, wiggles):
    """A stem as points: equal steps, each kinked off the heading (not turning it),
    so the stem zigzags but keeps its course."""
    pts = [start]
    for w in wiggles:
        a = heading + w
        pts.append(pts[-1] + length / len(wiggles) * np.array([np.cos(a), np.sin(a)]))
    return pts, heading


def branch_target(depth=40, seed=1):
    """A point deep in the pattern to zoom into: down the main branches, turning
    into a side branch every third level so it lands among the branching."""
    p, h, l, s = *BRANCH_ROOT, seed
    for level in range(depth):
        wiggles, kids = branch_genes(s)
        pts, h = stem(p, h, l, wiggles)
        k = 1 if level % 3 == 2 and len(kids) > 1 else 0
        turn, ratio = kids[k]
        p, h, l, s = pts[-1], h + turn, l * ratio, s * 2 + k + 1
    return p


def branch_extent(min_length=0.02):
    """The whole pattern's centre and half-size (square, with a margin)."""
    pts = []

    def walk(p, h, l, seed):
        if l < min_length:
            return
        wiggles, kids = branch_genes(seed)
        stem_pts, end_h = stem(p, h, l, wiggles)
        pts.extend(stem_pts)
        for k, (turn, ratio) in enumerate(kids):
            walk(stem_pts[-1], end_h + turn, l * ratio, seed * 2 + k + 1)

    walk(*BRANCH_ROOT, 1)
    pts = np.array(pts)
    lo, hi = pts.min(0), pts.max(0)
    return (lo + hi) / 2, (hi - lo).max() / 2 * 1.08


BRANCH_TARGET = branch_target()
BRANCH_CENTRE, BRANCH_HALF = branch_extent()


def branch_pixels(zoom, ss=2):
    from PIL import ImageDraw, ImageFilter
    half = BRANCH_HALF / zoom
    centre = BRANCH_CENTRE + (BRANCH_TARGET - BRANCH_CENTRE) * (1 - 1 / zoom)   # whole pattern -> target
    n = N * ss
    scale = n / (2 * half)
    core = Image.new("L", (n, n), 0)
    draw = ImageDraw.Draw(core)

    def grow(p, h, l, seed):
        if l * scale < 2.5 or np.abs(p - centre).max() > half + l * BRANCH_REACH:
            return                                   # too small to see, or all out of view
        wiggles, kids = branch_genes(seed)
        pts, end_h = stem(p, h, l, wiggles)
        width = int(np.clip(l * scale * 0.02, 1, 5 * ss))
        draw.line([(float((x - centre[0]) * scale + n / 2), float(n / 2 - (y - centre[1]) * scale))
                   for x, y in pts], fill=255, width=width)
        for k, (turn, ratio) in enumerate(kids):
            grow(pts[-1], end_h + turn, l * ratio, seed * 2 + k + 1)

    grow(*BRANCH_ROOT, 1)
    core = core.filter(ImageFilter.GaussianBlur(0.6 * ss))
    halo = core.filter(ImageFilter.GaussianBlur(7 * ss))
    hot, glow = np.asarray(core).astype(float) / 255, np.asarray(halo).astype(float) / 255
    # A white-hot core in a blue glow, like the Julia set's but hotter.
    img = np.array([0.045, 0.05, 0.06]) + hot[..., None] * (0.55 * BLUE + 0.45) + 0.7 * glow[..., None] * BLUE
    img = (np.clip(img, 0, 1) * 255).astype(np.uint8)
    return rgba(np.asarray(Image.fromarray(img).resize((N, N), Image.Resampling.LANCZOS)))


def rgba(rgb):
    return np.concatenate([rgb, np.full((*rgb.shape[:2], 1), 255, np.uint8)], -1)


# Scene ---------------------------------------------------------------------------
class RiversJulia(Scene):
    RIVER_ZOOM = 4.0
    JULIA_ZOOM = 60.0
    BRANCH_ZOOM = 60.0

    def construct(self):
        tile, frac, (cx, cy) = timelapse_end()
        rivers, zoom = RiverView(river_glow()), ValueTracker(0.0)    # zoom: 0..1 progress

        def rz():
            return self.RIVER_ZOOM ** zoom.get_value()

        def jz():
            return self.JULIA_ZOOM ** zoom.get_value()

        def bz():
            return self.BRANCH_ZOOM ** zoom.get_value()

        opening = ImageMobject(rgba(np.asarray(tile))).set_height(frac * config.frame_height)
        opening.move_to([cx * config.frame_width, cy * config.frame_height, 0])
        left = ImageMobject(rivers.pixels(1.0)).set_height(SIDE).move_to([XS[0], -0.25, 0])
        left_target = left.copy()
        left.replace(opening, stretch=True)
        right = ImageMobject(julia_pixels(1.0)).set_height(SIDE).move_to([XS[1], -0.25, 0])
        branches = ImageMobject(branch_pixels(1.0)).set_height(SIDE).move_to([XS[2], -0.25, 0])
        frames = [SurroundingRectangle(m, buff=0, color=LABEL, stroke_width=1.5).set_stroke(opacity=0.5)
                  for m in (left_target, right, branches)]
        l_label = Text("rivers from my erosion sim", font_size=21, color=LABEL)
        r_label = Text("a Julia set", font_size=21, color=LABEL)
        b_label = Text("random branching", font_size=21, color=LABEL)
        l_label.next_to(left_target, UP, buff=0.25)
        r_label.next_to(right, UP, buff=0.25)
        b_label.next_to(branches, UP, buff=0.25)
        formula = Text("z → z² + i", font_size=18, color=LABEL).set_opacity(0.7)
        formula.next_to(right, DOWN, buff=0.2)
        rule = Text("F → F [±F] F, at random", font_size=18, color=LABEL).set_opacity(0.7)
        rule.next_to(branches, DOWN, buff=0.2)

        # Cut in on the time-lapse's last frame, light up its rivers, then make room.
        self.add(opening)
        self.wait(0.5)
        self.play(FadeIn(left), run_time=1.5)
        self.remove(opening)
        self.wait(0.4)
        self.play(left.animate.replace(left_target, stretch=True), run_time=1.2)
        self.play(Create(frames[0]), FadeIn(l_label), run_time=0.8)
        self.wait(0.4)
        self.play(FadeIn(right), Create(frames[1]), FadeIn(r_label), FadeIn(formula), run_time=1.2)
        self.wait(0.6)
        self.play(FadeIn(branches), Create(frames[2]), FadeIn(b_label), FadeIn(rule), run_time=1.2)
        self.wait(1.0)

        def readout(panel, z):
            def make():
                t = Text(f"zoom × {z():.0f}", font_size=18, color=LABEL)
                return t.move_to(panel.get_corner(DR) + np.array([-0.15, 0.15, 0]), aligned_edge=DR)
            return always_redraw(make)

        readouts = [readout(left, rz), readout(right, jz), readout(branches, bz)]
        self.play(*[FadeIn(r) for r in readouts], run_time=0.5)
        left.add_updater(lambda m: setattr(m, "pixel_array", rivers.pixels(rz())))
        right.add_updater(lambda m: setattr(m, "pixel_array", julia_pixels(jz())))
        branches.add_updater(lambda m: setattr(m, "pixel_array", branch_pixels(bz())))
        self.play(zoom.animate.set_value(1.0), run_time=7.0, rate_func=smooth)
        left.clear_updaters()
        right.clear_updaters()
        branches.clear_updaters()
        self.wait(2.0)
