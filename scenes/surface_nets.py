"""Segment 8: meshing for physics with Surface Nets, in 2D. For a general audience.

A grid is sampled around the player; where the surface crosses a cell, the
cell gets one vertex at the mean of its edge crossings; vertices of cells on
either side of a crossed edge are joined. (manifold-core's buildMesh does the
same in 3D, with quads.) Then a dig rebuilds the mesh, and walking on makes
the region snap forward a few cells and rebuild, as ManifoldWorld does (the
old mesh is dropped whole). Last, a reminder that the mesh is only for physics.

Render:  .venv/Scripts/manim -pql scenes/surface_nets.py SurfaceNets
"""

from manim import *
import numpy as np

BG = "#0e1014"
LABEL = "#d8dee9"
ROCK_RGB = color_to_rgb("#6b7f68")
BG_RGB = color_to_rgb(BG)
GRID = "#8fa1b3"
MESH = "#f2c14e"
CROSS = "#5fb3b3"
DIG = "#e06c75"

config.background_color = BG

CELL = 0.5                    # grid spacing, scene units
NX, NY = 12, 8                # cells in the meshed region
SNAP = 4                      # region origin snaps to this many cells


# The world ------------------------------------------------------------------------
def terrain(x, y, dig=None):
    """Rolling ground with an overhanging ledge; dig = (cx, cy, r) carves a hole."""
    ground = y - (-1.6 + 0.55 * np.sin(0.7 * x + 0.4) + 0.25 * np.sin(1.9 * x + 1.3))
    ledge = np.hypot((x - 3.2) / 1.8, (y + 0.1) / 0.45) - 1.0
    f = np.minimum(ground, ledge * 0.5)
    if dig is not None:
        cx, cy, r = dig
        f = np.maximum(f, -(np.hypot(x - cx, y - cy) - r))
    return f


def ground_y(x, dig=None):
    """Height of the ground under x (below the ledge), found by bisection on the field."""
    lo, hi = -4.0, -0.6
    for _ in range(40):
        mid = (lo + hi) / 2
        if terrain(np.array([x]), np.array([mid]), dig)[0] < 0:
            lo = mid
        else:
            hi = mid
    return hi


class Canvas:
    def __init__(self, scale=1.5):
        self.W, self.H = int(1422 * scale), int(800 * scale)
        hw, hh = config.frame_width / 2, config.frame_height / 2
        self.Y, self.X = np.mgrid[hh:-hh:self.H * 1j, -hw:hw:self.W * 1j]

    def pixels(self, dig=None):
        rock = terrain(self.X, self.Y, dig) < 0
        rgb = np.where(rock[..., None], ROCK_RGB * 0.8, BG_RGB)
        return np.concatenate([rgb * 255, np.full((self.H, self.W, 1), 255.0)], -1).astype(np.uint8)


# Surface Nets in 2D -----------------------------------------------------------------
def surface_nets(origin, dig=None):
    """Returns sample points and signs, edge crossings, cell vertices and mesh segments."""
    ox, oy = origin
    xs = ox + np.arange(NX + 1) * CELL
    ys = oy + np.arange(NY + 1) * CELL
    X, Y = np.meshgrid(xs, ys)                         # [j, i]: j up, i right
    f = terrain(X, Y, dig)
    rock = f < 0

    def crossing(fa, fb, pa, pb):
        t = fa / (fa - fb)
        return pa + t * (pb - pa)

    crossings, cell_pts = [], {}
    # Horizontal edges (j, i)-(j, i+1) and vertical edges (j, i)-(j+1, i).
    for j in range(NY + 1):
        for i in range(NX):
            if rock[j, i] != rock[j, i + 1]:
                p = crossing(f[j, i], f[j, i + 1], np.array([xs[i], ys[j]]), np.array([xs[i + 1], ys[j]]))
                crossings.append(p)
                for cj in (j - 1, j):
                    if 0 <= cj < NY:
                        cell_pts.setdefault((cj, i), []).append(p)
    for j in range(NY):
        for i in range(NX + 1):
            if rock[j, i] != rock[j + 1, i]:
                p = crossing(f[j, i], f[j + 1, i], np.array([xs[i], ys[j]]), np.array([xs[i], ys[j + 1]]))
                crossings.append(p)
                for ci in (i - 1, i):
                    if 0 <= ci < NX:
                        cell_pts.setdefault((j, ci), []).append(p)
    verts = {c: np.mean(ps, axis=0) for c, ps in cell_pts.items()}

    # One segment per crossed interior edge, joining the two cells it separates.
    segs = []
    for j in range(1, NY):            # horizontal edge at row j separates cells (j-1, i), (j, i)
        for i in range(NX):
            if rock[j, i] != rock[j, i + 1]:
                segs.append((verts[(j - 1, i)], verts[(j, i)]))
    for j in range(NY):               # vertical edge at column i separates cells (j, i-1), (j, i)
        for i in range(1, NX):
            if rock[j, i] != rock[j + 1, i]:
                segs.append((verts[(j, i - 1)], verts[(j, i)]))
    return X, Y, rock, crossings, verts, segs


def P(p):
    return np.array([p[0], p[1], 0.0])


def region_origin(player_x):
    """Region around the player, its origin snapped to whole SNAP-cell steps."""
    step = SNAP * CELL
    ox = np.floor((player_x - NX * CELL / 2) / step + 0.5) * step
    return np.array([ox, -3.0])


def mesh_mob(segs, width=5):
    return VGroup(*[Line(P(a), P(b), color=MESH, stroke_width=width) for a, b in segs])


def grid_mob(origin, opacity=0.35):
    ox, oy = origin
    g = VGroup(*[Line(P((ox + i * CELL, oy)), P((ox + i * CELL, oy + NY * CELL))) for i in range(NX + 1)],
               *[Line(P((ox, oy + j * CELL)), P((ox + NX * CELL, oy + j * CELL))) for j in range(NY + 1)])
    return g.set_stroke(GRID, width=1.2, opacity=opacity)


class SurfaceNets(Scene):
    def construct(self):
        canvas = Canvas()
        world = ImageMobject(canvas.pixels()).set_height(config.frame_height)
        px = -2.0
        player = RoundedRectangle(corner_radius=0.15, width=0.3, height=0.75, fill_color=LABEL,
                                  fill_opacity=1, stroke_width=0)
        player.move_to([px, ground_y(px) + 0.375, 0])

        self.caption = None

        self.play(FadeIn(world), FadeIn(player, shift=0.2 * DOWN), run_time=1.0)
        self.play(self.say("physics engines need triangles"), run_time=0.8)
        self.wait(0.6)

        # 1. Sample a grid around the player.
        origin = region_origin(px)
        X, Y, rock, crossings, verts, segs = surface_nets(origin)
        grid = grid_mob(origin)
        dots = VGroup(*[Dot(P((X[j, i], Y[j, i])), radius=0.045,
                            color=LABEL if rock[j, i] else GRID).set_fill(opacity=1 if rock[j, i] else 0)
                        .set_stroke(GRID if not rock[j, i] else LABEL, width=1.2)
                        for j in range(NY + 1) for i in range(NX + 1)])
        self.play(self.say("check rock or air on a grid around the player"), Create(grid), run_time=1.0)
        self.play(LaggedStart(*[FadeIn(d, scale=0.5) for d in dots], lag_ratio=0.004), run_time=1.2)
        self.wait(0.4)

        # 2. Where neighbours disagree, the surface crosses between them.
        cross = VGroup(*[Dot(P(p), radius=0.05, color=CROSS) for p in crossings])
        self.play(self.say("the surface passes between rock and air"), LaggedStart(*[FadeIn(c, scale=0.5) for c in cross],
                                                           lag_ratio=0.03), run_time=1.4)
        # 3. One point per cell, in the middle of its crossings.
        vdots = VGroup(*[Dot(P(v), radius=0.07, color=MESH) for v in verts.values()])
        self.play(FadeIn(vdots, scale=0.5), cross.animate.set_opacity(0.35), run_time=0.9)
        # 4. Join them up.
        mesh = mesh_mob(segs)
        self.play(self.say("join the dots: something to stand on"), Create(mesh), run_time=1.4)
        self.play(FadeOut(dots), FadeOut(cross), vdots.animate.scale(0.6), grid.animate.set_stroke(opacity=0.18),
                  run_time=0.7)
        self.wait(0.5)

        # 5. Dig: the hole grows, the mesh is rebuilt to match.
        dig_c = np.array([px + 1.1, ground_y(px + 1.1)])
        r = ValueTracker(0.01)

        def dig():
            return (dig_c[0], dig_c[1], r.get_value())

        def rebuild_mesh():
            _, _, _, _, v, s = surface_nets(origin, dig())
            return VGroup(mesh_mob(s), VGroup(*[Dot(P(q), radius=0.042, color=MESH) for q in v.values()]))

        self.remove(mesh, vdots)
        live = always_redraw(rebuild_mesh)
        self.add(live)
        world.add_updater(lambda m: setattr(m, "pixel_array", canvas.pixels(dig())))
        tool = always_redraw(lambda: Circle(radius=r.get_value(), color=DIG, stroke_width=3)
                             .move_to(P(dig_c)))
        self.add(tool)
        self.play(self.say("dig, and the mesh is rebuilt"), r.animate.set_value(0.85), run_time=2.0)
        tool.clear_updaters()
        self.play(FadeOut(tool), run_time=0.4)
        world.clear_updaters()
        hole = (dig_c[0], dig_c[1], 0.85)
        live.clear_updaters()
        self.wait(0.4)

        # 6. Walk on: past a snap step, the region jumps ahead and remeshes.
        self.play(self.say("walk on, and it follows you"), run_time=0.6)
        mesh_now, grid_now = live, grid
        x = px
        for target in (px + 1.2, px + 2.4, px + 3.6):
            path_x = np.linspace(x, target, 12)
            pts = [P((xx, ground_y(xx, hole) + 0.375)) for xx in path_x]
            self.play(MoveAlongPath(player, VMobject().set_points_smoothly(pts)), run_time=0.9,
                      rate_func=linear)
            x = target
            o2 = region_origin(x)
            if not np.allclose(o2, origin):
                origin = o2
                _, _, _, _, v, s = surface_nets(origin, hole)
                new_mesh = VGroup(mesh_mob(s), VGroup(*[Dot(P(q), radius=0.042, color=MESH) for q in v.values()]))
                new_grid = grid_mob(origin, opacity=0.18)
                self.play(FadeOut(mesh_now), FadeOut(grid_now), FadeIn(new_mesh), FadeIn(new_grid),
                          run_time=0.5)
                mesh_now, grid_now = new_mesh, new_grid
        self.wait(0.6)

        # 7. The mesh is never seen: the picture comes from the raymarcher.
        self.play(self.say("only for physics: what you see is raymarched"), run_time=0.8)
        self.wait(1.5)

    def say(self, text):
        """Swap the caption in the top-left corner."""
        new = Text(text, font_size=28, color=LABEL).to_corner(UL, buff=0.45)
        old, self.caption = self.caption, new
        return FadeTransform(old, new) if old is not None else FadeIn(new)
