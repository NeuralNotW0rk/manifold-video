"""Segment 2, tongue in cheek: "both of them turn everything into triangles", and
here is a triangle. One, drawn, then left alone. The edit holds its last frame.

Render:  .venv/Scripts/manim -pql scenes/triangle.py Triangle
"""

from manim import *

BG = "#0e1014"
EDGE = "#d8dee9"
FILL = "#5fb3b3"

config.background_color = BG


class Triangle(Scene):
    def construct(self):
        tri = Polygon([-1.6, -1.2, 0], [1.6, -1.2, 0], [0.2, 1.5, 0], stroke_color=EDGE,
                      stroke_width=4, fill_color=FILL, fill_opacity=0.0)
        self.wait(0.2)
        self.play(Create(tri), run_time=0.9)
        self.play(tri.animate.set_fill(opacity=0.25), run_time=0.4)
        self.wait(1.0)
