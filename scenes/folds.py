"""Segment 4: fractals are folds, repeated. For a general audience.

1. A sheet coloured by its orbit traps (closest approach to each axis) is
   folded like paper, brightening as folds pull it in, with reference dots
   riding on it to follow: mirror (box fold),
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


def mandelbox(x0, y0, rounds, folds, scale, axes=False):
    """Distance to the shape and an orbit trap: the closest approach to the centre, or
    with axes, to each axis (min |x| and min |y|) as two traps, taken after every fold
    and scale (as the sheet takes them, so its colours match these)."""
    x, y, w = x0.copy(), y0.copy(), np.ones_like(x0)
    trap = np.full_like(x0, 1e9)
    tx, ty = np.abs(x0), np.abs(y0)
    for _ in range(rounds):
        for f in folds:
            x, y, w = f(x, y, w)
            tx, ty = np.minimum(tx, np.abs(x)), np.minimum(ty, np.abs(y))
        x, y, w = x * scale + x0, y * scale + y0, w * abs(scale) + 1  # scale, add back
        trap = np.minimum(trap, np.hypot(x, y))
        tx, ty = np.minimum(tx, np.abs(x)), np.minimum(ty, np.abs(y))
    d = sd_box(x, y, 6.0) / w
    return (d, tx, ty) if axes else (d, trap)


# Two orbit traps, two colours: how near each axis a point's orbit came.
TRAP_BASE = np.array([0.16, 0.17, 0.21])
TRAP_X = np.array([0.16, 0.40, 0.42])     # teal: came near the y axis (small |x|)
TRAP_Y = np.array([0.52, 0.37, 0.17])     # sand: came near the x axis (small |y|)
TRAP_FALLOFF = 0.3                        # how near counts: glow falls off over this distance


def trap_colours(tx, ty):
    u = np.exp(-tx / TRAP_FALLOFF)[..., None]
    v = np.exp(-ty / TRAP_FALLOFF)[..., None]
    return np.clip(TRAP_BASE + u * TRAP_X + v * TRAP_Y, 0, 1)


# Rendering the fractal as an image ---------------------------------------------
ROCK = [np.array(c) for c in ([0.27, 0.29, 0.33], [0.58, 0.50, 0.40], [0.90, 0.85, 0.74])]
BG_RGB = np.array([0.055, 0.063, 0.08])
CONTOUR = np.array([0.25, 0.45, 0.45]) * 0.5


def mandelbox_rounds(x0, y0, rounds, scale=2.0):
    """The Mandelbox (box fold, sphere fold, scale) for a fractional number of rounds:
    the whole rounds, then the next one partway, its mirror, inside out and scale up
    each eased in over a third of the fraction, as the sheet does them. Continuous in
    rounds, so the shape can morph from one round to the next. Returns d, tx, ty."""
    whole = int(np.floor(rounds + 1e-9))
    frac = rounds - whole
    d, tx, ty = None, np.abs(x0), np.abs(y0)
    x, y, w = x0.copy(), y0.copy(), np.ones_like(x0)
    def take(tx, ty, ex, ey, amount):
        """Traps updated with a step's end point, eased in by amount (as the sheet does)."""
        return (tx + (np.minimum(tx, np.abs(ex)) - tx) * amount,
                ty + (np.minimum(ty, np.abs(ey)) - ty) * amount)
    for _ in range(whole):
        for step in (box_fold, sphere_fold):
            x, y, w = step(x, y, w)
            tx, ty = take(tx, ty, x, y, 1.0)
        x, y, w = x * scale + x0, y * scale + y0, w * abs(scale) + 1
        tx, ty = take(tx, ty, x, y, 1.0)
    if frac > 0:
        ease = lambda u: (lambda c: c * c * (3 - 2 * c))(np.clip(u, 0, 1))
        a, b, c = ease(3 * frac), ease(3 * frac - 1), ease(3 * frac - 2)
        fx, fy, _ = box_fold(x, y, w)
        tx, ty = take(tx, ty, fx, fy, a)
        x, y = x + (fx - x) * a, y + (fy - y) * a
        sx, sy, sw = sphere_fold(x, y, w)
        tx, ty = take(tx, ty, sx, sy, b)
        x, y, w = x + (sx - x) * b, y + (sy - y) * b, w + (sw - w) * b
        ex, ey = x * scale + x0, y * scale + y0
        tx, ty = take(tx, ty, ex, ey, c)
        x, y, w = x + (ex - x) * c, y + (ey - y) * c, w + (w * (abs(scale) - 1) + 1) * c
    return sd_box(x, y, 6.0) / w, tx, ty


def shade(d, tx, ty, half, n, ss):
    """Rock coloured by the traps, the outside dark with faint distance contours; RGBA."""
    rock = trap_colours(tx, ty)
    period = 2 * half / n * 40
    dist = np.maximum(d, 0)
    band = (np.abs((dist / period) % 1 - 0.5) > 0.47) * np.exp(-dist / (period * 6))
    rgb = np.where((d < 0)[..., None], rock, BG_RGB + band[..., None] * CONTOUR)
    rgb = rgb.reshape(n, ss, n, ss, 3).mean((1, 3))
    return np.concatenate([np.clip(rgb, 0, 1) * 255, np.full((n, n, 1), 255)], -1).astype(np.uint8)


def fractal_image(key, rounds, folds, scale, half, n=900, ss=2):
    """RGBA uint8, cached on disk under media/folds_cache."""
    path = CACHE / f"{key}_{rounds}_{n}_axes3.npy"
    if path.exists():
        return np.load(path)
    y, x = np.mgrid[half:-half:n * ss * 1j, -half:half:n * ss * 1j]
    d, tx, ty = mandelbox(x, y, rounds, folds, scale, axes=True)
    out = shade(d, tx, ty, half, n, ss)
    CACHE.mkdir(parents=True, exist_ok=True)
    np.save(path, out)
    return out


# A solid sheet, drawn as an image, coloured by its orbit traps -----------------------
class Sheet:
    """Paper whose every point is coloured by its orbit traps: the closest it has come
    to each axis so far, teal for the y axis and sand for the x axis. Unfolded, that's a
    glowing cross on a dark plate; each fold that pulls a point nearer an axis brightens it,
    which is how the Mandelbox images after it are coloured. Where folds stack layers,
    the lowest traps show."""
    W, H = 1600, 900                      # canvas pixels covering the whole frame
    PX = W / config.frame_width           # pixels per scene unit

    def __init__(self, n=1800, half=3.0):
        y, x = np.mgrid[half:-half:n * 1j, -half:half:n * 1j]
        self.x0, self.y0 = x.ravel(), y.ravel()
        self.x, self.y = self.x0.copy(), self.y0.copy()
        self.tx, self.ty = np.abs(self.x0), np.abs(self.y0)
        # Reference dots riding on the sheet, every half unit: points to follow through a fold.
        lattice = np.round(np.linspace(0, n - 1, int(round(2 * half / 0.5)) + 1)).astype(int)
        self.dots = (lattice[:, None] * n + lattice[None, :]).ravel()
        self.dot_fill = self.disc(3.2)
        self.dot_rim = self.disc(4.6)
        self.mob = ImageMobject(self.draw(1.0, 0.0)).set_height(config.frame_height)
        self.mob.set_resampling_algorithm(RESAMPLING_ALGORITHMS["linear"])

    @staticmethod
    def disc(radius):
        r = int(np.ceil(radius))
        oy, ox = np.mgrid[-r:r + 1, -r:r + 1]
        keep = ox ** 2 + oy ** 2 <= radius ** 2
        return oy[keep], ox[keep]

    def stamp(self, img, px, py, offsets, rgba):
        for dy, dx in zip(*offsets):
            qx, qy = px + dx, py + dy
            ok = (qx >= 0) & (qx < self.W) & (qy >= 0) & (qy < self.H)
            img[qy[ok], qx[ok]] = rgba

    def draw(self, k, oy):
        """Where folds stack layers, each pixel shows the one with the lowest traps: the
        nearest any of them came to the axes (samples drawn highest traps first)."""
        o = np.argsort(-(self.tx + self.ty))
        rgb = (trap_colours(self.tx[o], self.ty[o]) * 255).astype(np.uint8)
        px = np.round(self.W / 2 + self.x[o] * k * self.PX).astype(np.int64)
        py = np.round(self.H / 2 - (self.y[o] * k + oy) * self.PX).astype(np.int64)
        img = np.zeros((self.H, self.W, 4), np.uint8)
        for dy, dx in ((1, 1), (1, 0), (0, 1), (0, 0)):              # 2x2 each, so stretched paper has no gaps
            qx, qy = px + dx, py + dy
            ok = (qx >= 0) & (qx < self.W) & (qy >= 0) & (qy < self.H)
            img[qy[ok], qx[ok], :3] = rgb[ok]                        # later (lower traps) overwrite
            img[qy[ok], qx[ok], 3] = 255
        # The reference dots on top: light with a dark rim, to read on glow and plate alike.
        d = self.dots
        dx = np.round(self.W / 2 + self.x[d] * k * self.PX).astype(np.int64)
        dy = np.round(self.H / 2 - (self.y[d] * k + oy) * self.PX).astype(np.int64)
        self.stamp(img, dx, dy, self.dot_rim, (14, 16, 20, 255))
        self.stamp(img, dx, dy, self.dot_fill, (232, 236, 240, 255))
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
        sheet = Sheet()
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

        def animate_points(target, run_time, extra=(), traps=True):
            """Move every sample from where it is to target(t) for t in 0..1. The traps
            (closest each point has come to each axis) take in the step's end point,
            eased in as it moves: the same rule the fractal images use."""
            sx, sy, tx0, ty0 = sheet.x.copy(), sheet.y.copy(), sheet.tx.copy(), sheet.ty.copy()
            ex, ey = target(sx, sy, 1.0)
            tx1, ty1 = np.minimum(tx0, np.abs(ex)), np.minimum(ty0, np.abs(ey))
            t = ValueTracker(0)

            def upd(mob):
                u = t.get_value()
                sheet.x, sheet.y = target(sx, sy, u)
                if traps:
                    sheet.tx, sheet.ty = tx0 + (tx1 - tx0) * u, ty0 + (ty1 - ty0) * u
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

        # 2. Repeat for real: the 2D Mandelbox, morphing round by round (each pixel's
        # point taken through whole rounds, then the next one partway).
        side = 14.0 * 0.47                         # the image spans -7..7 fractal units
        folds = [box_fold, sphere_fold]
        res = 800
        gy, gx = np.mgrid[7.0:-7.0:res * 1j, -7.0:7.0:res * 1j]
        rounds = ValueTracker(2.0)

        window = ValueTracker(3.0)                 # the plane shown: the sheet's +-3 at first

        def fractal_at(r):
            img = shade(*mandelbox_rounds(gx, gy, r), 7.0, res, 1)
            h = window.get_value()
            img[(np.abs(gx) > h) | (np.abs(gy) > h), 3] = 0
            return img

        # Every point goes home, keeping its colour: coloured by where it started, the
        # sheet is now the fractal image's picture (its own orbit, at its start).
        animate_points(lambda sx, sy, t: (sx + (sheet.x0 - sx) * t, sy + (sheet.y0 - sy) * t),
                       1.6, traps=False)
        sheet.dots = sheet.dots[:0]
        redraw(sheet.mob)
        # Then the box test: points whose orbits ran off go dark.
        live = ImageMobject(fractal_at(2.0)).set_height(side).move_to([0, oy, 0])
        count = Text("× 2", font_size=30, color=LABEL).move_to(repeat, aligned_edge=LEFT)
        self.play(FadeIn(live), run_time=0.8)
        self.remove(sheet.mob, repeat)
        self.add(count)
        # And the rest of the plane joins in.
        live.add_updater(lambda m: setattr(m, "pixel_array", fractal_at(2.0)))
        self.play(window.animate.set_value(7.0), run_time=1.0)
        live.clear_updaters()

        def morph(mob):
            mob.pixel_array = fractal_at(rounds.get_value())

        def recount(mob):
            n = int(np.ceil(rounds.get_value() - 1e-6))
            if mob.text != f"× {n}":
                mob.become(Text(f"× {n}", font_size=30, color=LABEL).move_to(repeat, aligned_edge=LEFT))
                mob.text = f"× {n}"
        count.text = "× 2"
        live.add_updater(morph)
        count.add_updater(recount)
        # Early rounds slowly (most changes), later ones quicker.
        self.play(rounds.animate.set_value(12.0), run_time=6.5, rate_func=lambda t: t ** 1.5)
        live.clear_updaters()
        count.clear_updaters()
        shown = ImageMobject(fractal_image("mandelbox", 12, folds, 2.0, 7.0)).set_height(side).move_to(live)
        self.add(shown)
        self.remove(live)                          # the sharper cached round 12 for the hold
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
