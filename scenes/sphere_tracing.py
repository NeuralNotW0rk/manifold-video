"""Segment 3: raymarching (sphere tracing), for a general audience.

One ray, slowed down: at each point the world answers "how far is the nearest
surface?", a circle of that radius shows the space that's safe, and the ray
jumps to its edge. Then a fan of rays paints the whole screen.

Render:  .venv/Scripts/manim -pql scenes/sphere_tracing.py SphereTracing
"""

from manim import *
import numpy as np

# Palette ---------------------------------------------------------------------
BG = "#0e1014"
RAY = "#f2c14e"
SAFE = "#5fb3b3"
LABEL = "#d8dee9"
DIM = "#4c566a"
SKY_TOP = np.array([0.45, 0.62, 0.85])
SKY_LOW = np.array([0.80, 0.86, 0.92])
LIGHT = np.array([-0.5, 1.0, 0.0]) / np.linalg.norm([-0.5, 1.0])

config.background_color = BG


# The world: a few shapes with exact distance functions -----------------------
class Disc:
    def __init__(self, c, r, colour):
        self.c, self.r, self.colour = np.array([*c, 0.0]), r, colour

    def sdf(self, p):
        return np.linalg.norm(p[:2] - self.c[:2]) - self.r

    def mobject(self):
        return Circle(radius=self.r, color=self.colour, fill_opacity=1,
                      stroke_width=0).move_to(self.c)


class Box:
    def __init__(self, c, half, colour, corner=0.15):
        self.c, self.h = np.array([*c, 0.0]), np.array(half)
        self.colour, self.k = colour, corner

    def sdf(self, p):
        q = np.abs(p[:2] - self.c[:2]) - (self.h - self.k)
        return np.linalg.norm(np.maximum(q, 0)) + min(max(q[0], q[1]), 0) - self.k

    def mobject(self):
        return RoundedRectangle(width=2 * self.h[0], height=2 * self.h[1],
                                corner_radius=self.k, color=self.colour,
                                fill_opacity=1, stroke_width=0).move_to(self.c)


class Ground:
    def __init__(self, y, colour):
        self.y, self.colour = y, colour

    def sdf(self, p):
        return p[1] - self.y

    def mobject(self):
        return Rectangle(width=30, height=4, color=self.colour, fill_opacity=1,
                         stroke_width=0).next_to([0, self.y, 0], DOWN, buff=0)


SHAPES = [
    Ground(-3.1, "#3b4252"),
    Disc((-1.0, -2.0), 0.6, "#8f6f5a"),
    Box((3.9, -1.3), (1.0, 1.8), "#6b7f68"),
    Disc((1.6, 1.4), 0.95, "#7a6a8f"),
    Disc((5.6, 2.4), 0.6, "#a08a5c"),
]
BOX = 2  # the slow ray lands on this shape


def world(p):
    ds = [s.sdf(p) for s in SHAPES]
    i = int(np.argmin(ds))
    return ds[i], i


def normal(p, e=1e-4):
    dx = world(p + [e, 0, 0])[0] - world(p - [e, 0, 0])[0]
    dy = world(p + [0, e, 0])[0] - world(p - [0, e, 0])[0]
    n = np.array([dx, dy, 0.0])
    return n / np.linalg.norm(n)


def march(origin, direction, eps=0.03, max_t=14.0, max_steps=80):
    """Sphere-trace; returns the points visited, their distances and the hit."""
    pts, ds, t = [], [], 0.0
    for _ in range(max_steps):
        p = origin + t * direction
        d, i = world(p)
        pts.append(p)
        ds.append(d)
        if d < eps:
            return pts, ds, i
        t += d
        if t > max_t:
            break
    return pts, ds, None


def shade(origin, direction, pts, hit):
    if hit is None:
        k = np.clip((direction[1] + 0.3) / 0.8, 0, 1)
        return rgb_to_color(SKY_LOW * (1 - k) + SKY_TOP * k)
    base = color_to_rgb(SHAPES[hit].colour)
    lam = max(np.dot(normal(pts[-1]), LIGHT), 0.0)
    return rgb_to_color(np.clip(base * (0.35 + 0.9 * lam), 0, 1))


# The scene -------------------------------------------------------------------
class SphereTracing(Scene):
    N_PIXELS = 20

    def construct(self):
        eye = np.array([-6.3, 1.0, 0.0])
        screen_x, screen_lo, screen_hi = -5.2, -1.8, 2.3
        h = (screen_hi - screen_lo) / self.N_PIXELS
        centres = [np.array([screen_x, screen_hi - (j + 0.5) * h, 0.0])
                   for j in range(self.N_PIXELS)]

        # World, camera and screen.
        shapes = VGroup(*[s.mobject() for s in SHAPES])
        eye_dot = Dot(eye, color=LABEL, radius=0.09)
        eye_label = Text("camera", font_size=22, color=LABEL).next_to(eye_dot, DOWN, buff=0.15)
        pixels = VGroup(*[Square(side_length=h * 0.92, stroke_color=DIM, stroke_width=1.5,
                                 fill_color=BG, fill_opacity=1).move_to(c) for c in centres])
        screen_label = Text("screen", font_size=22, color=LABEL).next_to(pixels, UP, buff=0.15)

        self.play(LaggedStart(*[FadeIn(s, shift=0.2 * UP) for s in shapes], lag_ratio=0.15),
                  run_time=1.5)
        self.play(FadeIn(eye_dot), FadeIn(eye_label), Create(pixels), FadeIn(screen_label),
                  run_time=1.2)
        self.wait(0.5)

        # The slow ray: the pixel whose ray lands nearest the middle of the box's face.
        runs = [march(eye, normalize(c - eye)) for c in centres]
        self.HERO = min((j for j, r in enumerate(runs) if r[2] == BOX),
                        key=lambda j: abs(runs[j][0][-1][1] - SHAPES[BOX].c[1]))
        hero_dir = normalize(centres[self.HERO] - eye)
        pts, ds, hit = runs[self.HERO]
        self.METRES = 10.0 / ds[0]  # scene units to metres: the first step reads 10 m

        guide = DashedLine(eye, eye + 14 * hero_dir, color=RAY, stroke_width=2,
                           dash_length=0.12).set_opacity(0.45)
        self.play(pixels[self.HERO].animate.set_stroke(RAY, width=3), Create(guide), run_time=1.0)

        probe = Dot(eye, color=RAY, radius=0.07)
        self.add(probe)
        trail, rings = VGroup(), VGroup()

        for k, (p, d) in enumerate(zip(pts, ds)):
            slow = k < 3
            last = k == len(pts) - 1
            if last:
                break
            ring = Circle(radius=d, color=SAFE, stroke_width=2.5).move_to(p)
            ring.set_fill(SAFE, opacity=0.08)
            nearest = p - d * normal(p)
            if slow:
                # "How far is the nearest surface?"
                reach = Line(p, nearest, color=LABEL, stroke_width=2)
                label = Text(f"{d * self.METRES:.0f} m", font_size=26, color=LABEL)
                side = normalize(np.cross(OUT, reach.get_vector()))
                label.next_to(reach.get_center(), side, buff=0.12)
                self.play(GrowFromCenter(ring), run_time=0.9)
                self.play(Create(reach), FadeIn(label), run_time=0.6)
                self.wait(0.4)
                step = Line(p, pts[k + 1], color=RAY, stroke_width=4)
                self.play(probe.animate.move_to(pts[k + 1]), Create(step),
                          FadeOut(reach), FadeOut(label), run_time=0.8)
                trail.add(step)
                self.play(ring.animate.set_stroke(opacity=0.35).set_fill(opacity=0.03),
                          run_time=0.3)
                rings.add(ring)
            else:
                # Then it gets quicker: ask, jump, ask, jump.
                rt = max(0.12, 0.45 * 0.8 ** (k - 3))
                step = Line(p, pts[k + 1], color=RAY, stroke_width=4)
                self.play(GrowFromCenter(ring), run_time=rt)
                self.play(probe.animate.move_to(pts[k + 1]), Create(step),
                          ring.animate.set_stroke(opacity=0.35).set_fill(opacity=0.03),
                          run_time=rt)
                trail.add(step)
                rings.add(ring)

        # Hit: the pixel takes the surface's colour.
        colour = shade(eye, hero_dir, pts, hit)
        self.play(Flash(probe, color=RAY, line_length=0.25, flash_radius=0.2),
                  pixels[self.HERO].animate.set_fill(colour), run_time=0.8)
        self.wait(0.8)

        # Every pixel, all at once.
        self.play(FadeOut(*rings), FadeOut(guide), FadeOut(probe),
                  trail.animate.set_stroke(opacity=0.5),
                  pixels[self.HERO].animate.set_stroke(DIM, width=1.5), run_time=0.8)

        fans, fan_mobs = [], VGroup()
        for j in range(self.N_PIXELS):
            if j == self.HERO:
                continue
            dirn = normalize(centres[j] - eye)
            pj, dj, hj = march(eye, dirn)
            end = pj[-1] if hj is not None else eye + 14 * dirn
            ray = Line(eye, end, color=RAY, stroke_width=2).set_opacity(0.7)
            small = VGroup(*[Circle(radius=d, color=SAFE, stroke_width=1).move_to(p)
                             .set_stroke(opacity=0.25) for p, d in zip(pj[:-1], dj[:-1])])
            fan_mobs.add(ray, small)
            fans.append(Succession(
                AnimationGroup(Create(ray), LaggedStart(*[GrowFromCenter(c) for c in small],
                                                        lag_ratio=0.3)),
                pixels[j].animate.set_fill(shade(eye, dirn, pj, hj)),
                run_time=1.6))
        self.play(LaggedStart(*fans, lag_ratio=0.18), run_time=6)
        self.wait(0.5)

        # Leave the picture.
        self.play(FadeOut(*fan_mobs), FadeOut(*trail), run_time=1.0)
        self.play(Indicate(pixels, scale_factor=1.08, color=None), run_time=1.0)
        self.wait(1.5)
