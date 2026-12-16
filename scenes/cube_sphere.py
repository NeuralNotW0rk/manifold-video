"""Segment 7: the 2020 prototype's planet was a cube-sphere, a cube of flat tiles
pushed out onto a sphere. For a general audience; sits just before the GAN-planet
footage.

1. A cube, each face a 4 x 4 grid of tiles in GAN-ish greys, turning slowly.
2. Every point is pushed out to the same distance from the centre: the cube
   inflates into a sphere, tiles and all.
3. Hold on the sphere, still turning.

Each tile is a polygon whose edges are subdivided, so they bend as they inflate:
point = lerp(cube point, cube point / |cube point| * R, t).

Render:  .venv/Scripts/manim -pql scenes/cube_sphere.py CubeSphere
"""

import numpy as np
from manim import *

BG = "#0e1014"
LABEL = "#d8dee9"
EDGE = "#0e1014"

TILES = 4          # tiles along each face edge
SUB = 6            # points along each tile edge
HALF = 1.45        # cube half-size
RADIUS = 2.0       # sphere radius

config.background_color = BG

# The six faces: (normal, u axis, v axis).
FACES = [
    (np.array(n, float), np.array(u, float), np.array(v, float))
    for n, u, v in [
        ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
        ((-1, 0, 0), (0, -1, 0), (0, 0, 1)),
        ((0, 1, 0), (-1, 0, 0), (0, 0, 1)),
        ((0, -1, 0), (1, 0, 0), (0, 0, 1)),
        ((0, 0, 1), (1, 0, 0), (0, 1, 0)),
        ((0, 0, -1), (1, 0, 0), (0, -1, 0)),
    ]
]


def tile_outline(n, u, v, i, j):
    """Points round tile (i, j) of a face, on the unit cube [-1, 1]^3."""
    a0, a1 = -1 + 2 * i / TILES, -1 + 2 * (i + 1) / TILES
    b0, b1 = -1 + 2 * j / TILES, -1 + 2 * (j + 1) / TILES
    s = np.linspace(0, 1, SUB, endpoint=False)
    edges = [
        np.stack([a0 + (a1 - a0) * s, np.full(SUB, b0)], 1),
        np.stack([np.full(SUB, a1), b0 + (b1 - b0) * s], 1),
        np.stack([a1 - (a1 - a0) * s, np.full(SUB, b1)], 1),
        np.stack([np.full(SUB, a0), b1 - (b1 - b0) * s], 1),
    ]
    ab = np.concatenate(edges)
    return n + ab[:, :1] * u + ab[:, 1:] * v


def inflate(cube, t):
    sphere = cube / np.linalg.norm(cube, axis=1, keepdims=True) * RADIUS
    return (1 - t) * cube * HALF + t * sphere


LIGHT = np.array([-0.45, 0.55, 1.0]) / np.linalg.norm([-0.45, 0.55, 1.0])  # camera space


class CubeSphere(ThreeDScene):
    def construct(self):
        # Manim's own 3D shading lights a polygon from its first and last corners, which
        # flickers on these tiles; shade each tile flat instead, lit from the camera.
        self.camera.should_apply_shading = False
        self.set_camera_orientation(phi=68 * DEGREES, theta=-40 * DEGREES)
        rng = np.random.default_rng(7)
        t = ValueTracker(0.0)
        show = ValueTracker(0.0)

        def update(m):
            k = t.get_value()
            pts = inflate(m.cube, k)
            m.set_points_as_corners(np.vstack([pts, pts[:1]]))
            normal = (1 - k) * m.face + k * m.centre
            normal /= np.linalg.norm(normal)
            light = self.camera.get_rotation_matrix().T @ LIGHT
            lit = 0.55 + 0.45 * max(0.0, float(normal @ light))
            m.set_fill(rgb_to_color(np.clip(m.tint * lit, 0, 1)), opacity=show.get_value())
            m.set_stroke(opacity=show.get_value())

        tiles = VGroup()
        for n, u, v in FACES:
            for i in range(TILES):
                for j in range(TILES):
                    cube = tile_outline(n, u, v, i, j)
                    grey = rng.uniform(0.3, 0.75)
                    poly = Polygon(*inflate(cube, 0.0), stroke_color=EDGE, stroke_width=1.5,
                                   fill_opacity=0.0, stroke_opacity=0.0, shade_in_3d=True)
                    poly.cube, poly.face = cube, n
                    c = cube.mean(axis=0)
                    poly.centre = c / np.linalg.norm(c)
                    poly.tint = np.array([grey * 1.02, grey, grey * 0.94])
                    poly.add_updater(update)
                    update(poly)
                    tiles.add(poly)
        self.add(tiles)

        caption = Text("a cube of flat tiles", font_size=30, color=LABEL).to_edge(DOWN, buff=0.5)
        self.add_fixed_in_frame_mobjects(caption)
        caption.set_opacity(0)

        self.begin_ambient_camera_rotation(rate=0.22)
        self.play(show.animate.set_value(1.0), caption.animate.set_opacity(1), run_time=1.0)
        self.wait(0.8)

        pushed = Text("pushed out onto a sphere", font_size=30, color=LABEL).to_edge(DOWN, buff=0.5)
        self.add_fixed_in_frame_mobjects(pushed)
        pushed.set_opacity(0)
        self.play(caption.animate.set_opacity(0), pushed.animate.set_opacity(1), run_time=0.5)
        self.play(t.animate.set_value(1.0), run_time=2.2, rate_func=smooth)
        self.wait(1.6)
