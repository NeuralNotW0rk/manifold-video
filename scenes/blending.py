"""Segment 6: the blending pitfall. For a general audience.

The planet melts into the fractal through a blend band. It looks fine, but in
the band the field's "how far is the nearest surface?" answer overstates the
distance, so a ray that trusts it jumps through a wall; a ray that plays safe
takes tiny steps; blending in fixed slices with sharp joins fixes both.

Every circle and step comes from blend_world.py's real fields and marches.

Render:  .venv/Scripts/manim -pql scenes/blending.py Blending
"""

import sys
from pathlib import Path

from manim import *
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blend_world as bw  # noqa: E402
from folds import ROCK  # noqa: E402

BG = "#0e1014"
LABEL = "#d8dee9"
RAY = "#f2c14e"
SAFE = "#5fb3b3"
BAD = "#e06c75"
GOOD = "#a3be8c"
PLANET_RGB = color_to_rgb("#6b7f68")
BG_RGB = color_to_rgb(BG)

config.background_color = BG


class Canvas:
    """A pixel grid over the whole frame, in world units = scene units."""

    def __init__(self, scale):
        self.W, self.H = int(1422 * scale), int(800 * scale)
        hw, hh = config.frame_width / 2, config.frame_height / 2
        self.Y, self.X = np.mgrid[hh:-hh:self.H * 1j, -hw:hw:self.W * 1j]
        # Both worlds once: every blend of them is a mix of these.
        self.p = bw.planet(self.X, self.Y)
        self.f, trap = bw.fractal_and_trap(self.X, self.Y)
        t = np.clip(np.log1p(trap) / 2.2, 0, 1)[..., None]     # as the folds scene colours it
        a, b, c = ROCK
        self.fractal_rgb = np.where(t < 0.5, a + (b - a) * (t * 2), b + (c - b) * ((t - 0.5) * 2))

    def mix(self, w):
        return (1 - w) * self.p + w * self.f

    def world(self, f, w):
        """Hill green blending into the fractal's rock by w, with a light rim on the surface."""
        rock = f < 0
        rgb = np.where(rock[..., None],
                       (1 - w)[..., None] * PLANET_RGB + w[..., None] * self.fractal_rgb, BG_RGB)
        rim = rock & ~(np.roll(rock, 1, 0) & np.roll(rock, -1, 0) & np.roll(rock, 1, 1)
                       & np.roll(rock, -1, 1))
        rgb = np.where(rim[..., None], np.minimum(rgb * 1.6 + 0.08, 1), rgb)
        return np.concatenate([rgb * 255, np.full((self.H, self.W, 1), 255.0)], -1).astype(np.uint8)

    def blended(self, width):
        w = bw.weight(self.X, width=width)
        return self.world(self.mix(w), w)

    def sliced(self):
        w = bw.sliced_weight(self.X)
        return self.world(self.mix(w), w)

    def overlap(self, centre, radius):
        """Red where a circle covers rock: the part of the 'safe' circle that isn't."""
        inside = (np.hypot(self.X - centre[0], self.Y - centre[1]) < radius) \
            & (self.mix(bw.weight(self.X)) < 0)
        out = np.zeros((self.H, self.W, 4), np.uint8)
        out[inside] = [*(np.array(color_to_rgb(BAD)) * 255).astype(int), 190]
        return out

    def nearest_rock(self, p):
        return float(np.min(np.hypot(self.X - p[0], self.Y - p[1])[self.mix(bw.weight(self.X)) < 0]))


def image(pixels):
    return ImageMobject(pixels).set_height(config.frame_height)


def P(p):
    return np.array([p[0], p[1], 0.0])


class Blending(MovingCameraScene):
    # Camera: the ray skims past the seam, high up the fractal's wall, where the
    # blend's answer lies worst (found by search: its second step tunnels).
    O = np.array([-4.91, 2.44])
    DIR = np.array([np.cos(np.radians(-11.2)), np.sin(np.radians(-11.2))])
    ZOOM_W, ZOOM_C = 9.6, np.array([-1.1, 0.05, 0.0])

    def construct(self):
        fast, sharp = Canvas(1.0), Canvas(2.0)    # sharp: still crisp once zoomed in
        frame = self.camera.frame

        # 1. Planet on the left, fractal on the right, hard joined, then melted together.
        width = ValueTracker(0.0)
        world = image(fast.blended(0.0))
        planet_label = Text("planet", font_size=28, color=LABEL).move_to([-5.0, 3.2, 0])
        fractal_label = Text("fractal", font_size=28, color=LABEL).move_to([5.0, 3.2, 0])
        fractal_label.add_background_rectangle(color=BG, opacity=0.75, buff=0.08)   # it sits on rock
        self.play(FadeIn(world), FadeIn(planet_label), FadeIn(fractal_label), run_time=1.2)

        band = Rectangle(width=0.01, height=config.frame_height, stroke_width=0,
                         fill_color=LABEL, fill_opacity=0.07)
        band_label = Text("blend", font_size=24, color=LABEL).move_to([0, 3.55, 0])
        world.add_updater(lambda m: setattr(m, "pixel_array", fast.blended(width.get_value())))
        band.add_updater(lambda m: m.stretch_to_fit_width(max(width.get_value(), 0.01)))
        self.add(band)
        self.play(width.animate.set_value(bw.WIDTH), FadeIn(band_label), run_time=2.5)
        world.clear_updaters()
        band.clear_updaters()
        self.wait(0.8)                                            # "it looks fine"

        # Swap in the sharp image underneath, then move in on the band.
        crisp = image(sharp.blended(bw.WIDTH))
        self.add(crisp)
        self.bring_to_back(crisp)
        self.remove(world)
        k = self.ZOOM_W / config.frame_width                      # text scale once zoomed
        self.play(frame.animate.set(width=self.ZOOM_W).move_to(self.ZOOM_C),
                  band_label.animate.scale(k).move_to(
                      self.ZOOM_C + [0, self.ZOOM_W * 9 / 32 - 0.25, 0]),
                  FadeOut(planet_label), FadeOut(fractal_label), run_time=1.5)

        # 2. Trust it: the second step's circle claims more room than there is.
        pts, radii, _ = bw.march(bw.blended, self.O, self.DIR)
        cam = Dot(P(self.O), color=LABEL, radius=0.06)
        guide = DashedLine(P(self.O), P(self.O + 11 * self.DIR), color=RAY, stroke_width=2,
                           dash_length=0.1).set_opacity(0.4)
        self.play(FadeIn(cam), Create(guide), run_time=0.6)

        probe = Dot(P(self.O), color=RAY, radius=0.05)
        self.add(probe)
        trust = Group()
        ring0 = Circle(radius=radii[0], color=SAFE, stroke_width=2).move_to(P(pts[0]))
        self.play(GrowFromCenter(ring0), run_time=0.6)
        step0 = Line(P(pts[0]), P(pts[1]), color=RAY, stroke_width=4)
        self.play(Create(step0), probe.animate.move_to(P(pts[1])),
                  ring0.animate.set_stroke(opacity=0.25), run_time=0.6)
        trust.add(ring0, step0)

        # The lie: the claimed circle, red where it covers rock; the honest circle inside it.
        p1, claim = pts[1], radii[1]
        true_d = sharp.nearest_rock(p1)
        ring1 = Circle(radius=claim, color=BAD, stroke_width=3).move_to(P(p1))
        red = image(sharp.overlap(p1, claim))
        says = Text(f"says {claim:.1f} m", font_size=int(26 * k), color=BAD)
        says.next_to(ring1, LEFT, buff=0.1).shift(0.9 * DOWN)            # under the ray, in the air
        honest = Circle(radius=true_d, color=SAFE, stroke_width=3).move_to(P(p1))
        really = Text(f"really {true_d:.1f} m", font_size=int(26 * k), color=SAFE)
        really.next_to(says, DOWN, aligned_edge=RIGHT, buff=0.12)
        self.play(GrowFromCenter(ring1), FadeIn(says), run_time=0.8)
        self.play(FadeIn(red), run_time=0.5)
        self.play(GrowFromCenter(honest), FadeIn(really), run_time=0.8)
        self.wait(0.6)

        # It jumps the whole claimed distance: straight through the rock.
        step1 = Line(P(p1), P(pts[2]), color=RAY, stroke_width=4)
        self.play(Create(step1), probe.animate.move_to(P(pts[2])), FadeOut(honest),
                  run_time=0.7)
        line = [p1 + s * (pts[2] - p1) for s in np.linspace(0, 1, 600)]
        inside = [q for q in line if bw.blended(np.array([q[0]]), np.array([q[1]]))[0] < 0]
        hole = Line(P(inside[0]), P(inside[-1]), color=BAD, stroke_width=8)
        self.play(Create(hole), Flash(hole.get_center(), color=BAD, line_length=0.2,
                                      flash_radius=0.25), run_time=0.6)
        # Then it wanders about inside, lost: played quickly.
        rest = [Line(P(pts[i]), P(pts[i + 1]), color=RAY, stroke_width=4) for i in range(2, len(pts) - 1)]
        if rest:
            self.play(LaggedStart(*[Create(s) for s in rest], lag_ratio=1.0),
                      probe.animate.move_to(P(pts[-1])), run_time=min(0.3 * len(rest), 1.5))
            trust.add(*rest)
        trust.add(ring1, step1, hole, red, says, really, probe)

        tally = VGroup()
        corner = frame.get_corner(DL) + np.array([0.3, 1.75, 0])   # open air above the hills

        def tally_line(text, colour):
            t = Text(text, font_size=int(24 * k), color=colour)
            if len(tally):
                t.next_to(tally, DOWN, aligned_edge=LEFT, buff=0.1)
            else:
                t.move_to(corner, aligned_edge=UL)
            tally.add(t)
            return FadeIn(t, shift=0.1 * LEFT)

        self.play(tally_line(f"trust it: {len(radii)} steps, through a wall", BAD), run_time=0.6)
        self.wait(0.4)
        self.play(*[FadeOut(m) for m in trust], run_time=0.6)

        # 3. Play it safe: divide every answer by the field's worst slope. Tiny steps.
        L = bw.lipschitz(bw.blended)
        n_safe = self.crawl(bw.blended, dict(step_scale=1 / L), run_time=3.0)
        self.play(tally_line(f"play it safe: {n_safe} steps", SAFE), run_time=0.6)

        # 4. Blend in steps: fixed mixes per slice, sharp joins, rays stop at each join.
        edges = bw.slice_edges()
        joins = VGroup(*[DashedLine([x, -4, 0], [x, 4, 0], color=LABEL, stroke_width=1.5,
                                    dash_length=0.08).set_opacity(0.6) for x in edges])
        stepped = image(sharp.sliced())
        self.add(stepped)
        self.bring_to_back(stepped)
        new_label = Text("blend in steps", font_size=int(24 * k), color=LABEL).move_to(band_label)
        self.play(FadeOut(self.last_crawl), FadeOut(crisp), Create(joins),
                  Transform(band_label, new_label), run_time=1.2)
        n_sliced = self.crawl(bw.sliced, dict(walls=edges), run_time=2.0, colour=GOOD)
        self.play(tally_line(f"in steps: {n_sliced} steps", GOOD), run_time=0.6)
        self.wait(2.0)

    def crawl(self, field, kw, run_time, colour=SAFE):
        """March and draw a ray: a circle of each step's size, then the step."""
        pts, radii, _ = bw.march(field, self.O, self.DIR, **kw)
        group, anims = VGroup(), []
        for i, r in enumerate(radii):
            ring = Circle(radius=max(r, 0.005), color=colour, stroke_width=1.5).move_to(P(pts[i]))
            ring.set_stroke(opacity=0.6)
            seg = Line(P(pts[i]), P(pts[i + 1]), color=RAY, stroke_width=4)
            group.add(ring, seg)
            anims.append(Succession(GrowFromCenter(ring), Create(seg)))
        hit = Dot(P(pts[-1]), color=colour, radius=0.05)
        group.add(hit)
        self.play(LaggedStart(*anims, lag_ratio=0.7), run_time=run_time)
        self.play(Flash(hit, color=colour, line_length=0.15, flash_radius=0.15), FadeIn(hit),
                  run_time=0.5)
        self.last_crawl = group
        return len(radii)
