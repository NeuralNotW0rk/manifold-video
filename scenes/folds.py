"""Segment 4: fractals are folds, repeated. For a general audience.

1. The plane, drawn the whole way as the fractal image: every point coloured
   by its orbit traps (closest approach to each axis) after a fractional
   number of rounds, with reference dots showing where points go: mirror (box fold),
   inside out (sphere fold), scale up (and add back where each point started).
   Each fold drops a card into a recipe bar. Then a second, faster round.
2. The real 2D Mandelbox for 1..12 rounds: detail appears with every repeat.
3. Mix and match: the Mandelbox, the Mandelbox with a twist added, and a different
   recipe from the same kind of blocks (PySpace's butterweed hills, sliced flat).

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
        "twist": "#c2788a", "scale + shift": "#d0a85c",
        "box": "#a7b1bd", "ball": "#a7b1bd"}     # the base shape the folded point is measured against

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


def butterweed(x0, y0, rounds=30, trap_rounds=5):
    """PySpace's butterweed hills (mirror, scale 1.5 and shift, twist about x, twist
    about y; a unit sphere), sliced at z = 0: distance and the per-axis traps, taken
    after every step like mandelbox()'s but only over the first trap_rounds rounds,
    since its small scale lets every point wander near an axis eventually."""
    x, y, z, w = x0.copy(), y0.copy(), np.zeros_like(x0), np.ones_like(x0)
    tx, ty = np.abs(x0), np.abs(y0)
    turn = lambda a, u, v: (np.cos(a) * u + np.sin(a) * v, np.cos(a) * v - np.sin(a) * u)
    for i in range(rounds):
        steps = (lambda x, y, z, w: (np.abs(x), np.abs(y), np.abs(z), w),               # mirror
                 lambda x, y, z, w: (1.5 * x - 1.0, 1.5 * y - 0.5, 1.5 * z - 0.2, 1.5 * w),  # scale + shift
                 lambda x, y, z, w: (x, *turn(3.61, y, z), w),                          # twist
                 lambda x, y, z, w: (turn(2.03, z, x)[1], y, turn(2.03, z, x)[0], w))   # twist
        for step in steps:
            x, y, z, w = step(x, y, z, w)
            if i < trap_rounds:
                tx, ty = np.minimum(tx, np.abs(x)), np.minimum(ty, np.abs(y))
    return (np.sqrt(x * x + y * y + z * z) - 1.0) / w, tx, ty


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


def trap_colours(tx, ty, falloff=TRAP_FALLOFF):
    u = np.exp(-tx / falloff)[..., None]
    v = np.exp(-ty / falloff)[..., None]
    return np.clip(TRAP_BASE + u * TRAP_X + v * TRAP_Y, 0, 1)


# Rendering the fractal as an image ---------------------------------------------
ROCK = [np.array(c) for c in ([0.27, 0.29, 0.33], [0.58, 0.50, 0.40], [0.90, 0.85, 0.74])]
BG_RGB = np.array([0.055, 0.063, 0.08])
CONTOUR = np.array([0.25, 0.45, 0.45]) * 0.5


def orbit(x0, y0, rounds, scale=2.0):
    """Where the Mandelbox (box fold, sphere fold, scale) takes points in a fractional
    number of rounds: the whole rounds, then the next one partway, its mirror, inside
    out and scale up each eased in over a third of the fraction. Continuous in rounds,
    so it can be animated. Returns x, y, w (the scale tracker) and the traps tx, ty
    (closest approach to each axis, taken where the points are as they move)."""
    whole = int(np.floor(rounds + 1e-9))
    frac = rounds - whole
    tx, ty = np.abs(x0), np.abs(y0)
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
        # The traps see where the points are now, partway along each step, so the
        # colours travel with the points instead of fading in; at a whole round this
        # is the end point, the same rule as above.
        fx, fy, _ = box_fold(x, y, w)
        x, y = x + (fx - x) * a, y + (fy - y) * a
        tx, ty = take(tx, ty, x, y, 1.0)
        sx, sy, sw = sphere_fold(x, y, w)
        x, y, w = x + (sx - x) * b, y + (sy - y) * b, w + (sw - w) * b
        tx, ty = take(tx, ty, x, y, 1.0)
        ex, ey = x * scale + x0, y * scale + y0
        x, y, w = x + (ex - x) * c, y + (ey - y) * c, w + (w * (abs(scale) - 1) + 1) * c
        tx, ty = take(tx, ty, x, y, 1.0)
    return x, y, w, tx, ty


def mandelbox_rounds(x0, y0, rounds, scale=2.0):
    """The Mandelbox after a fractional number of rounds (orbit()): d, tx, ty."""
    x, y, w, tx, ty = orbit(x0, y0, rounds, scale)
    return sd_box(x, y, 6.0) / w, tx, ty


def shade(d, tx, ty, half, n, ss, falloff=TRAP_FALLOFF, contours=True):
    """Rock coloured by the traps, the outside dark with faint distance contours; RGBA."""
    rock = trap_colours(tx, ty, falloff)
    period = 2 * half / n * 40
    dist = np.maximum(d, 0)
    band = (np.abs((dist / period) % 1 - 0.5) > 0.47) * np.exp(-dist / (period * 6))
    rgb = np.where((d < 0)[..., None], rock, BG_RGB + band[..., None] * CONTOUR * contours)
    rgb = rgb.reshape(n, ss, n, ss, 3).mean((1, 3))
    return np.concatenate([np.clip(rgb, 0, 1) * 255, np.full((n, n, 1), 255)], -1).astype(np.uint8)


def fractal_image(key, rounds, shape, half, falloff=TRAP_FALLOFF, contours=True, n=900, ss=2):
    """RGBA uint8, cached on disk under media/folds_cache. shape(x, y) gives d, tx, ty."""
    path = CACHE / f"{key}_{rounds}_{n}_axes3.npy"
    if path.exists():
        return np.load(path)
    y, x = np.mgrid[half:-half:n * ss * 1j, -half:half:n * ss * 1j]
    d, tx, ty = shape(x, y)
    out = shade(d, tx, ty, half, n, ss, falloff, contours)
    CACHE.mkdir(parents=True, exist_ok=True)
    np.save(path, out)
    return out


# The plane, drawn as the fractal image the whole way through, with dots ---------------
class Plane:
    """Every pixel's point taken through a fractional number of Mandelbox rounds and
    coloured by its orbit traps (teal near the y axis, sand near the x axis), dark
    where it has left the box: at 0 rounds a glowing cross on a plate, at 12 the
    Mandelbox. Over it, a lattice of reference dots shows where points actually go,
    moved by the same eased steps, so the two always agree; a faint ring stays where
    each started, since that's where its colour shows."""
    W, H = 1600, 900                      # canvas pixels covering the whole frame
    PX = W / config.frame_width           # pixels per scene unit

    def __init__(self, half=3.0, spacing=0.5):
        self.sy, self.sx = np.mgrid[self.H / 2:-self.H / 2:self.H * 1j, -self.W / 2:self.W / 2:self.W * 1j] / self.PX
        m = int(round(2 * half / spacing)) + 1
        dy, dx = np.mgrid[half:-half:m * 1j, -half:half:m * 1j]
        self.dx0, self.dy0 = dx.ravel(), dy.ravel()
        self.dot_fill, self.dot_rim = self.disc(3.2), self.disc(4.6)
        # A faint ring where each dot started: the spot whose colour its journey sets.
        oy_, ox_ = self.disc(4.4)
        keep = ox_ ** 2 + oy_ ** 2 >= 3.2 ** 2
        self.home_ring = (oy_[keep], ox_[keep])

    @staticmethod
    def disc(radius):
        r = int(np.ceil(radius))
        oy, ox = np.mgrid[-r:r + 1, -r:r + 1]
        keep = ox ** 2 + oy ** 2 <= radius ** 2
        return oy[keep], ox[keep]

    def stamp(self, img, px, py, offsets, rgb, alpha):
        for dy, dx in zip(*offsets):
            qx, qy = px + dx, py + dy
            ok = (qx >= 0) & (qx < self.W) & (qy >= 0) & (qy < self.H)
            q = img[qy[ok], qx[ok]].astype(float)
            q[:, :3] = q[:, :3] * (1 - alpha) + np.array(rgb) * alpha
            q[:, 3] = np.maximum(q[:, 3], 255 * alpha)
            img[qy[ok], qx[ok]] = q.astype(np.uint8)

    def draw(self, rounds, k, oy, window, dots):
        """rounds of folding, k scene units per fractal unit, the plane centred at y = oy,
        shown out to +-window fractal units; dots the reference dots' opacity."""
        fx, fy = self.sx / k, (self.sy - oy) / k
        inside = (np.abs(fx) <= window) & (np.abs(fy) <= window)
        img = np.zeros((self.H, self.W, 4), np.uint8)
        d, tx, ty = mandelbox_rounds(fx[inside], fy[inside], rounds)
        rock = trap_colours(tx, ty)
        period = 40 / (k * self.PX)                     # faint contours outside, 40 px apart
        dist = np.maximum(d, 0)
        band = (np.abs((dist / period) % 1 - 0.5) > 0.47) * np.exp(-dist / (period * 6))
        rgb = np.where((d < 0)[:, None], rock, BG_RGB + band[:, None] * CONTOUR)
        img[inside, :3] = (np.clip(rgb, 0, 1) * 255).astype(np.uint8)
        img[inside, 3] = 255
        if dots > 0:
            hx = np.round(self.W / 2 + self.dx0 * k * self.PX).astype(np.int64)
            hy = np.round(self.H / 2 - (self.dy0 * k + oy) * self.PX).astype(np.int64)
            self.stamp(img, hx, hy, self.home_ring, (232, 236, 240), 0.45 * dots)
            x, y, *_ = orbit(self.dx0, self.dy0, rounds)
            px = np.round(self.W / 2 + x * k * self.PX).astype(np.int64)
            py = np.round(self.H / 2 - (y * k + oy) * self.PX).astype(np.int64)
            self.stamp(img, px, py, self.dot_rim, (14, 16, 20), dots)
            self.stamp(img, px, py, self.dot_fill, (232, 236, 240), dots)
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
        plane = Plane()
        rounds = ValueTracker(0.0)                 # Mandelbox rounds applied so far
        k = ValueTracker(1.25)                     # scene units per fractal unit
        window = ValueTracker(3.0)                 # the plane shown: +-3 at first, a sheet
        dots = ValueTracker(1.0)                   # the reference dots' opacity
        oy = self.SHEET_Y

        def draw():
            return plane.draw(rounds.get_value(), k.get_value(), oy, window.get_value(), dots.get_value())

        live = ImageMobject(draw()).set_height(config.frame_height)
        live.set_resampling_algorithm(RESAMPLING_ALGORITHMS["linear"])

        def to_scene(x, y):
            return np.array([x * k.get_value(), y * k.get_value() + oy, 0.0])


        bar = VGroup()

        def add_card(name, buff=0.2):
            c = card(name)
            if len(bar):
                c.next_to(bar, RIGHT, buff=buff)
            else:
                c.to_edge(UP, buff=0.35).to_edge(LEFT, buff=0.6)
            bar.add(c)
            return FadeIn(c, shift=0.2 * DOWN)

        def advance(to, run_time, *extra):
            """Fold on to `to` rounds; each third of a round (mirror, inside out, scale up)
            eases itself, so the rounds move linearly."""
            self.play(rounds.animate.set_value(to), *extra, run_time=run_time, rate_func=linear)

        self.play(FadeIn(live), add_card("box"), run_time=1.0)   # the base shape, then the folds
        live.add_updater(lambda m: setattr(m, "pixel_array", draw()))

        # 1. Mirror over the creases at +-1.
        creases = VGroup(*[DashedLine(to_scene(s, -3.4), to_scene(s, 3.4)) for s in (-1, 1)],
                         *[DashedLine(to_scene(-3.4, s), to_scene(3.4, s)) for s in (-1, 1)])
        creases.set_stroke(GUIDE, width=2, opacity=0.8)
        self.play(add_card("mirror", buff=0.45), Create(creases), run_time=0.8)
        advance(1 / 3, 2.2)
        self.play(FadeOut(creases), run_time=0.4)

        # 2. Inside out: points near the middle are pushed out past the circle.
        ring = Circle(radius=1.0 * k.get_value(), color=GUIDE, stroke_width=2).move_to(to_scene(0, 0))
        self.play(add_card("inside out"), Create(ring), run_time=0.8)
        advance(2 / 3, 1.4)
        self.play(FadeOut(ring), run_time=0.4)

        # 3. Scale up (and add back where each point started), zooming out to keep it in view.
        self.play(add_card("scale up"), run_time=0.5)
        advance(1.0, 1.5, k.animate.set_value(0.7))

        # Again, faster.
        repeat = Text("× 2", font_size=30, color=LABEL).next_to(bar, RIGHT, buff=0.35)
        self.play(FadeIn(repeat), *[Indicate(c, scale_factor=1.1, color=None) for c in bar[1:]],
                  run_time=0.5)
        advance(5 / 3, 1.4)
        advance(2.0, 0.9, k.animate.set_value(0.47))

        # Then for real: the dots go, the rest of the plane joins in, and the rounds roll on.
        self.play(dots.animate.set_value(0.0), window.animate.set_value(7.0), run_time=1.0)
        count = Text("× 2", font_size=30, color=LABEL).move_to(repeat, aligned_edge=LEFT)
        self.remove(repeat)
        self.add(count)
        count.text = "× 2"

        def recount(mob):
            n = int(np.ceil(rounds.get_value() - 1e-6))
            if mob.text != f"× {n}":
                mob.become(Text(f"× {n}", font_size=30, color=LABEL).move_to(repeat, aligned_edge=LEFT))
                mob.text = f"× {n}"
        count.add_updater(recount)
        # Early rounds slowly (most changes), later ones quicker.
        self.play(rounds.animate.set_value(12.0), run_time=6.5, rate_func=lambda t: t ** 1.5)
        live.clear_updaters()
        count.clear_updaters()
        side = 14.0 * 0.47                         # the cached image spans -7..7 fractal units
        folds = [box_fold, sphere_fold]
        shown = ImageMobject(fractal_image("mandelbox", 12, lambda x, y: mandelbox(x, y, 12, folds, 2.0, axes=True), 7.0)).set_height(side).move_to([0, oy, 0])
        self.add(shown)
        self.remove(live)                          # the sharper cached round 12 for the hold
        self.wait(1.0)

        # 3. Mix and match.
        panel = 4.1
        box = lambda fs, r: (lambda x, y: mandelbox(x, y, r, fs, 2.0, axes=True))
        variants = [   # key, recipe, rounds, shape, half-width, trap falloff, contours, new cards
            ("mandelbox", ["box", "mirror", "inside out", "scale up"], 12,
             box([box_fold, sphere_fold], 12), 7.0, TRAP_FALLOFF, True, []),
            ("twist", ["box", "mirror", "inside out", "twist", "scale up"], 7,
             box([box_fold, sphere_fold, twist(0.25)], 7), 7.0, TRAP_FALLOFF, True, ["twist"]),
            ("butterweed", ["ball", "mirror", "scale + shift", "twist", "twist"], 30,
             butterweed, 2.0, 0.1, False, ["scale + shift"]),
        ]
        xs = [-4.65, 0.0, 4.65]
        panels, recipes, new_parts = [], [], []
        for (key, names, rounds, shape, half, falloff, contours, new), x in zip(variants, xs):
            img = ImageMobject(fractal_image(key, rounds, shape, half, falloff, contours)).set_height(panel)
            img.move_to([x, 0.75, 0])
            cards = VGroup(*[card(n, height=0.42, font=19) for n in names]).arrange(RIGHT, buff=0.1)
            cards.next_to(img, DOWN, buff=0.3)
            if cards.width > 4.4:
                cards.scale_to_fit_width(4.4)
            panels.append(img)
            recipes.append(cards)
            if new:
                new_parts.append(VGroup(*[SurroundingRectangle(cards[i], color=LABEL, buff=0.06,
                                                               corner_radius=0.12, stroke_width=2)
                                          for i, n in enumerate(names) if n in new]))

        self.play(FadeOut(bar), FadeOut(count),
                  FadeTransform(shown, panels[0]), FadeIn(recipes[0], shift=0.2 * UP), run_time=1.0)
        for i in (1, 2):
            self.play(FadeIn(panels[i], shift=0.2 * LEFT), FadeIn(recipes[i], shift=0.2 * UP),
                      run_time=0.8)
            self.play(Create(new_parts[i - 1]), run_time=0.5)
        self.wait(2.0)
