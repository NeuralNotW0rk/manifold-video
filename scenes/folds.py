"""Segment 4: fractals are folds, repeated. For a general audience.

1. A checkered sheet of points is folded like paper: mirror (box fold),
   inside out (sphere fold), scale up (and add back where each point started).
   Each fold drops a card into a recipe bar. Then a second, faster round.
2. The real 2D Mandelbox for 1..12 rounds: detail appears with every repeat.
3. Mix and match: the same blocks with a bigger scale, and with a twist added.

The folds are the ones in manifold-core's sde_fractal.h, in 2D; the shape is
the Mandelbox preset's box (half-size 6), divided by the scale tracker w.

Render:  .venv/Scripts/manim -pql scenes/folds.py Folds
"""

from pathlib import Path

from manim import *
import numpy as np

BG = "#0e1014"
LABEL = "#d8dee9"
GUIDE = "#8fa1b3"
CARD = {"mirror": "#5fb3b3", "inside out": "#9a86c2", "scale up": "#d0a85c",
        "bigger scale": "#d0a85c", "twist": "#c2788a"}

config.background_color = BG
CACHE = Path(__file__).resolve().parent.parent / "media" / "folds_cache"


# Folds (2D versions of sde_fractal.h) -----------------------------------------
def box_fold(x, y, w, r=1.0):
    return np.clip(x, -r, r) * 2 - x, np.clip(y, -r, r) * 2 - y, w


def sphere_fold(x, y, w, min_r2=0.5, fixed_r2=1.0):
    f = np.maximum(fixed_r2 / np.maximum(min_r2, x * x + y * y), 1.0)
    return x * f, y * f, w * f


def twist(angle):
    c, s = np.cos(angle), np.sin(angle)
    return lambda x, y, w: (c * x + s * y, c * y - s * x, w)


def sd_box(x, y, h):
    qx, qy = np.abs(x) - h, np.abs(y) - h
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0)


def mandelbox(x0, y0, rounds, folds, scale):
    """Distance to the shape and an orbit trap (closest approach to the centre)."""
    x, y, w = x0.copy(), y0.copy(), np.ones_like(x0)
    trap = np.full_like(x0, 1e9)
    for _ in range(rounds):
        for f in folds:
            x, y, w = f(x, y, w)
        x, y, w = x * scale + x0, y * scale + y0, w * abs(scale) + 1  # scale, add back
        trap = np.minimum(trap, np.hypot(x, y))
    return sd_box(x, y, 6.0) / w, trap


# Rendering the fractal as an image ---------------------------------------------
ROCK = [np.array(c) for c in ([0.27, 0.29, 0.33], [0.58, 0.50, 0.40], [0.90, 0.85, 0.74])]
BG_RGB = np.array([0.055, 0.063, 0.08])
CONTOUR = np.array([0.25, 0.45, 0.45]) * 0.5


def fractal_image(key, rounds, folds, scale, half, n=900, ss=2):
    """RGBA uint8, cached on disk under media/folds_cache."""
    path = CACHE / f"{key}_{rounds}_{n}.npy"
    if path.exists():
        return np.load(path)
    y, x = np.mgrid[half:-half:n * ss * 1j, -half:half:n * ss * 1j]
    d, trap = mandelbox(x, y, rounds, folds, scale)
    t = np.clip(np.log1p(trap) / 2.2, 0, 1)[..., None]
    a, b, c = ROCK
    rock = np.where(t < 0.5, a + (b - a) * (t * 2), b + (c - b) * ((t - 0.5) * 2))
    period = 2 * half / n * 40
    dist = np.maximum(d, 0)
    band = (np.abs((dist / period) % 1 - 0.5) > 0.47) * np.exp(-dist / (period * 6))
    rgb = np.where((d < 0)[..., None], rock, BG_RGB + band[..., None] * CONTOUR)
    rgb = rgb.reshape(n, ss, n, ss, 3).mean((1, 3))
    out = np.concatenate([np.clip(rgb, 0, 1) * 255, np.full((n, n, 1), 255)], -1).astype(np.uint8)
    CACHE.mkdir(parents=True, exist_ok=True)
    np.save(path, out)
    return out


# A sheet of points drawn as an image (thousands of Dots would be too slow) ----------
class PointSheet:
    W, H = 1600, 900                      # canvas pixels covering the whole frame
    PX = W / config.frame_width           # pixels per scene unit

    def __init__(self, n=90, half=3.0, radius=3.2):
        y, x = np.mgrid[half:-half:n * 1j, -half:half:n * 1j]
        self.x0, self.y0 = x.ravel(), y.ravel()
        self.x, self.y = self.x0.copy(), self.y0.copy()
        # Checkered paper, teal on the left to sand on the right.
        u = (self.x0 + half) / (2 * half)
        base = np.outer(1 - u, color_to_rgb("#5fb3b3")) + np.outer(u, color_to_rgb("#d0a85c"))
        check = ((np.floor(self.x0 * 2) + np.floor(self.y0 * 2)) % 2)[:, None]
        self.rgb = (base * (0.62 + 0.38 * check) * 255).astype(np.uint8)
        r = int(np.ceil(radius))
        oy, ox = np.mgrid[-r:r + 1, -r:r + 1]
        keep = ox ** 2 + oy ** 2 <= radius ** 2
        self.off = np.stack([oy[keep], ox[keep]], 1)
        self.mob = ImageMobject(self.draw(1.0, 0.0)).set_height(config.frame_height)
        self.mob.set_resampling_algorithm(RESAMPLING_ALGORITHMS["linear"])

    def draw(self, k, oy, x=None, y=None):
        x = self.x if x is None else x
        y = self.y if y is None else y
        img = np.zeros((self.H, self.W, 4), np.uint8)
        cx = np.round(self.W / 2 + x * k * self.PX).astype(int)
        cy = np.round(self.H / 2 - (y * k + oy) * self.PX).astype(int)
        for dy, dx in self.off:
            px, py = cx + dx, cy + dy
            ok = (px >= 0) & (px < self.W) & (py >= 0) & (py < self.H)
            img[py[ok], px[ok], :3] = self.rgb[ok]
            img[py[ok], px[ok], 3] = 255
        return img


# The scene -------------------------------------------------------------------------
def card(name, height=0.5, font=22):
    text = Text(name, font_size=font, color=BG, weight=BOLD)
    box = RoundedRectangle(corner_radius=0.1, height=height, width=text.width + 0.4,
                           fill_color=CARD[name], fill_opacity=1, stroke_width=0)
    return VGroup(box, text.move_to(box))


class Folds(Scene):
    SHEET_Y = -0.45          # centre of the working area, under the recipe bar

    def construct(self):
        sheet = PointSheet()
        k = ValueTracker(1.25)                     # scene units per fractal unit
        oy = self.SHEET_Y

        def redraw(mob):
            mob.pixel_array = sheet.draw(k.get_value(), oy)

        def to_scene(x, y):
            return np.array([x * k.get_value(), y * k.get_value() + oy, 0.0])

        self.add(sheet.mob)
        sheet.mob.pixel_array = sheet.draw(k.get_value(), oy)
        self.play(FadeIn(sheet.mob), run_time=1.0)

        bar = VGroup()

        def add_card(name):
            c = card(name)
            if len(bar):
                c.next_to(bar, RIGHT, buff=0.2)
            else:
                c.to_edge(UP, buff=0.35).to_edge(LEFT, buff=0.6)
            bar.add(c)
            return FadeIn(c, shift=0.2 * DOWN)

        def animate_points(target, run_time, extra=()):
            """Move every point from where it is to target(t) for t in 0..1."""
            sx, sy = sheet.x.copy(), sheet.y.copy()
            t = ValueTracker(0)

            def upd(mob):
                sheet.x, sheet.y = target(sx, sy, t.get_value())
                redraw(mob)

            sheet.mob.add_updater(upd)
            self.play(t.animate.set_value(1), *extra, run_time=run_time, rate_func=smooth)
            sheet.mob.remove_updater(upd)

        def flip(axis):
            """Box fold on one axis, drawn as paper flipping over the creases at +-1."""
            def target(sx, sy, t):
                v = sx if axis == 0 else sy
                out = np.abs(v) > 1
                folded = np.where(out, np.sign(v) * (1 + (np.abs(v) - 1) * np.cos(np.pi * t)), v)
                return (folded, sy) if axis == 0 else (sx, folded)
            return target

        # 1. Mirror: fold the paper over the creases.
        creases = VGroup(*[DashedLine(to_scene(s, -3.4), to_scene(s, 3.4)) for s in (-1, 1)],
                         *[DashedLine(to_scene(-3.4, s), to_scene(3.4, s)) for s in (-1, 1)])
        creases.set_stroke(GUIDE, width=2, opacity=0.8)
        self.play(add_card("mirror"), Create(creases), run_time=0.8)
        animate_points(flip(0), 1.3)
        animate_points(flip(1), 1.3)
        self.play(FadeOut(creases), run_time=0.4)

        # 2. Inside out: points near the middle are pushed out past the circle.
        ring = Circle(radius=1.0 * k.get_value(), color=GUIDE, stroke_width=2).move_to(to_scene(0, 0))
        self.play(add_card("inside out"), Create(ring), run_time=0.8)

        def inside_out(sx, sy, t):
            f = np.maximum(1.0 / np.maximum(0.5, sx * sx + sy * sy), 1.0)
            s = 1 + (f - 1) * t
            return sx * s, sy * s
        animate_points(inside_out, 1.4)
        self.play(FadeOut(ring), run_time=0.4)

        # 3. Scale up (and add back where each point started), zooming out to keep it in view.
        def scale_up(sx, sy, t):
            return sx + (sx * 2 + sheet.x0 - sx) * t, sy + (sy * 2 + sheet.y0 - sy) * t
        self.play(add_card("scale up"), run_time=0.5)
        animate_points(scale_up, 1.5, extra=[k.animate.set_value(0.7)])

        # Again, faster.
        repeat = Text("× 2", font_size=30, color=LABEL).next_to(bar, RIGHT, buff=0.35)
        self.play(FadeIn(repeat), *[Indicate(c, scale_factor=1.1, color=None) for c in bar],
                  run_time=0.5)

        def box_both(sx, sy, t):
            x1, _ = flip(0)(sx, sy, t)
            _, y1 = flip(1)(sx, sy, t)
            return x1, y1
        animate_points(box_both, 0.7)
        animate_points(inside_out, 0.7)
        animate_points(scale_up, 0.9, extra=[k.animate.set_value(0.47)])

        # 2. Repeat for real: the 2D Mandelbox, round by round.
        side = 14.0 * 0.47                         # the image spans -7..7 fractal units
        folds = [box_fold, sphere_fold]
        frames = [ImageMobject(fractal_image("mandelbox", n, folds, 2.0, 7.0))
                  .set_height(side).move_to([0, oy, 0]) for n in range(1, 13)]
        count = Text("× 2", font_size=30, color=LABEL).move_to(repeat)
        self.play(FadeOut(sheet.mob), FadeIn(frames[1]), run_time=0.8)
        self.remove(repeat)
        self.add(count)
        shown = frames[1]
        for n in range(3, 13):
            nxt = frames[n - 1]
            new_count = Text(f"× {n}", font_size=30, color=LABEL).move_to(repeat, aligned_edge=LEFT)
            self.play(FadeIn(nxt), FadeOut(shown), Transform(count, new_count),
                      run_time=0.55 if n < 8 else 0.35)
            shown = nxt
        self.wait(1.0)

        # 3. Mix and match.
        panel = 4.1
        variants = [
            ("mandelbox", ["mirror", "inside out", "scale up"], [box_fold, sphere_fold], 2.0, 7.0, None),
            ("bigger", ["mirror", "inside out", "bigger scale"], [box_fold, sphere_fold], 2.5, 5.0,
             "bigger scale"),
            ("twist", ["mirror", "inside out", "twist", "scale up"],
             [box_fold, sphere_fold, twist(0.25)], 2.0, 7.0, "twist"),
        ]
        xs = [-4.65, 0.0, 4.65]
        panels, recipes, new_parts = [], [], []
        for (key, names, fs, scale, half, new), x in zip(variants, xs):
            rounds = 12 if key == "mandelbox" else 7
            img = ImageMobject(fractal_image(key, rounds, fs, scale, half)).set_height(panel)
            img.move_to([x, 0.75, 0])
            cards = VGroup(*[card(n, height=0.42, font=19) for n in names]).arrange(RIGHT, buff=0.1)
            cards.next_to(img, DOWN, buff=0.3)
            if cards.width > 4.4:
                cards.scale_to_fit_width(4.4)
            panels.append(img)
            recipes.append(cards)
            if new:
                ring = SurroundingRectangle(cards[names.index(new)], color=LABEL, buff=0.06,
                                            corner_radius=0.12, stroke_width=2)
                new_parts.append(ring)

        self.play(FadeOut(bar), FadeOut(count),
                  FadeTransform(shown, panels[0]), FadeIn(recipes[0], shift=0.2 * UP), run_time=1.0)
        for i in (1, 2):
            self.play(FadeIn(panels[i], shift=0.2 * LEFT), FadeIn(recipes[i], shift=0.2 * UP),
                      run_time=0.8)
            self.play(Create(new_parts[i - 1]), run_time=0.5)
        self.wait(2.0)
