"""Segment 5: from a prototype locked inside one engine to a core any engine can use.
For a general audience.

1. 2021: my code inside a voxel plugin inside Unreal, nested boxes, locked in.
2. Now: one core, "the math", that answers how far the nearest surface is. The
   same math runs on the graphics card (what you see) and on the processor
   (walking, digging, physics): in manifold-core it's the shared sde_*.h headers,
   compiled into shaders and into the C library.
3. Engines plug into it: Godot today, and a small test app of my own; others
   could (dashed, since they don't yet).

Render:  .venv/Scripts/manim -pql scenes/engine_core.py EngineCore
"""

from manim import *

BG = "#0e1014"
LABEL = "#d8dee9"
GUIDE = "#8fa1b3"
DIM = "#4c566a"
CORE = "#5fb3b3"
GPU = "#9a86c2"
CPU = "#d0a85c"
ENGINE = "#a7b1bd"
OLD = "#c2788a"

config.background_color = BG


def box(text, width, height, colour, font=24, fill=0.14, dashed=False, text_colour=LABEL):
    rect = RoundedRectangle(corner_radius=0.14, width=width, height=height, stroke_color=colour,
                            stroke_width=2.5, fill_color=colour, fill_opacity=fill)
    if dashed:
        rect = DashedVMobject(rect, num_dashes=40, dashed_ratio=0.55)
    label = Text(text, font_size=font, color=text_colour)
    return VGroup(rect, label.move_to(rect))


class EngineCore(Scene):
    def construct(self):
        # 1. The prototype: nested inside an engine and a plugin.
        unreal = RoundedRectangle(corner_radius=0.2, width=6.2, height=4.4, stroke_color=OLD,
                                  stroke_width=2.5, fill_color=OLD, fill_opacity=0.08)
        plugin = RoundedRectangle(corner_radius=0.16, width=4.6, height=2.9, stroke_color=OLD,
                                  stroke_width=2.5, fill_color=OLD, fill_opacity=0.1)
        mine = box("my code", 2.6, 1.0, LABEL, font=26, fill=0.1)
        plugin.move_to(DOWN * 0.3)
        mine.move_to(plugin).shift(DOWN * 0.25)
        u_label = Text("Unreal Engine", font_size=26, color=LABEL).next_to(unreal.get_top(), DOWN, buff=0.22)
        p_label = Text("voxel plugin", font_size=24, color=LABEL).next_to(plugin.get_top(), DOWN, buff=0.2)
        old = VGroup(unreal, plugin, mine, u_label, p_label)
        year = Text("2021", font_size=30, color=GUIDE).next_to(unreal, UP, buff=0.25)

        self.play(FadeIn(year), Create(unreal), FadeIn(u_label), run_time=0.9)
        self.play(Create(plugin), FadeIn(p_label), run_time=0.7)
        self.play(FadeIn(mine, scale=0.9), run_time=0.6)
        stuck = Text("locked in", font_size=26, color=OLD).next_to(unreal, DOWN, buff=0.25)
        self.play(Wiggle(mine, scale_value=1.06, rotation_angle=0.03 * TAU), FadeIn(stuck), run_time=1.0)
        self.wait(0.6)

        # 2. Now: the math on its own, in the middle.
        now = Text("now", font_size=30, color=GUIDE).to_edge(UP, buff=0.4)
        core = box("the math", 3.2, 1.1, CORE, font=30, fill=0.18)
        question = Text("how far is the nearest surface?", font_size=22, color=LABEL).set_opacity(0.75)
        question.next_to(core, UP, buff=0.18)
        core_group = VGroup(core, question).move_to(UP * 0.55)
        self.play(FadeOut(old, shift=LEFT * 0.4), FadeOut(stuck), FadeTransform(year, now),
                  run_time=0.8)
        self.play(FadeIn(core, scale=0.9), run_time=0.7)
        self.play(FadeIn(question), run_time=0.5)

        # The same math, two places it runs.
        gpu = box("graphics card", 3.0, 0.8, GPU, font=24).move_to([-3.4, -1.55, 0])
        cpu = box("processor", 3.0, 0.8, CPU, font=24).move_to([3.4, -1.55, 0])
        gpu_note = Text("what you see", font_size=21, color=LABEL).set_opacity(0.75).next_to(gpu, DOWN, buff=0.15)
        cpu_note = Text("walking, digging, physics", font_size=21, color=LABEL).set_opacity(0.75)
        cpu_note.next_to(cpu, DOWN, buff=0.15)
        to_gpu = Arrow(core.get_bottom() + LEFT * 0.6, gpu.get_top(), buff=0.12, color=GPU, stroke_width=3,
                       max_tip_length_to_length_ratio=0.12)
        to_cpu = Arrow(core.get_bottom() + RIGHT * 0.6, cpu.get_top(), buff=0.12, color=CPU, stroke_width=3,
                       max_tip_length_to_length_ratio=0.12)
        self.play(GrowArrow(to_gpu), FadeIn(gpu, shift=0.2 * DOWN), run_time=0.8)
        self.play(FadeIn(gpu_note), run_time=0.4)
        self.play(GrowArrow(to_cpu), FadeIn(cpu, shift=0.2 * DOWN), run_time=0.8)
        self.play(FadeIn(cpu_note), run_time=0.4)
        same = Text("same math, both places", font_size=24, color=CORE).move_to([0, -2.55, 0])
        self.play(FadeIn(same), Indicate(core, scale_factor=1.06, color=None), run_time=0.9)
        self.wait(0.8)

        # 3. Engines plug into the core: two real, the rest could.
        self.play(FadeOut(same), FadeOut(question), run_time=0.4)
        hub = VGroup(core, gpu, cpu, gpu_note, cpu_note, to_gpu, to_cpu)
        self.play(hub.animate.scale(0.8).shift(DOWN * 0.55), run_time=0.7)
        slots = [
            ("Godot", False, [-4.6, 2.45, 0]),
            ("my test app", False, [-1.55, 2.45, 0]),
            ("Unreal?", True, [1.55, 2.45, 0]),
            ("Unity?", True, [4.6, 2.45, 0]),
        ]
        engines, links = VGroup(), VGroup()
        for name, maybe, pos in slots:
            e = box(name, 2.5, 0.75, ENGINE, font=23, fill=0.06 if maybe else 0.16, dashed=maybe,
                    text_colour=GUIDE if maybe else LABEL).move_to(pos)
            link = Line(e.get_bottom(), core.get_top(), buff=0.1, color=ENGINE,
                        stroke_width=2.5 if not maybe else 1.8)
            if maybe:
                link = DashedLine(e.get_bottom(), core.get_top(), buff=0.1, color=ENGINE,
                                  stroke_width=1.8, dash_length=0.1).set_opacity(0.6)
            engines.add(e)
            links.add(link)
        self.play(FadeIn(engines[0], shift=0.2 * DOWN), Create(links[0]), run_time=0.8)
        self.play(FadeIn(engines[1], shift=0.2 * DOWN), Create(links[1]), run_time=0.6)
        self.play(LaggedStart(*[AnimationGroup(FadeIn(engines[i], shift=0.2 * DOWN), Create(links[i]))
                                for i in (2, 3)], lag_ratio=0.4), run_time=1.0)
        here = Text("lives here today", font_size=20, color=CORE).next_to(engines[0], UP, buff=0.12)
        self.play(FadeIn(here), Indicate(engines[0], scale_factor=1.08, color=None), run_time=0.8)
        self.wait(2.0)
