# Manifold: project video

A 3-4 minute video about Manifold, a procedural world engine of fractals and planets
built on raymarched distance fields, for a general audience.

## Layout

```
script/      narration script (script.md) and transcripts
scenes/      Manim scenes (explainer animations)
footage/     source clips: godot/ (Movie Maker captures), prototype/ (2021 UE4 build),
             reference/ (other games), not committed
audio/       narration/ and music/, not committed
edit/        the edit: a MoviePy script that assembles the final cut into out/
```

## Setup

Python 3.11 virtual environment in `.venv` (PyTorch with CUDA, for Whisper):

```sh
py -3.11 -m venv .venv
.venv/Scripts/python -m pip install torch --index-url https://download.pytorch.org/whl/cu126
.venv/Scripts/python -m pip install manim moviepy openai-whisper
```

ffmpeg must be on PATH (`winget install Gyan.FFmpeg`).

## Render a Manim scene

```sh
.venv/Scripts/manim -pql scenes/<file>.py <SceneName>   # quick low-quality preview
.venv/Scripts/manim -qh  scenes/<file>.py <SceneName>   # 1080p60 for the edit
```

## Godot footage

`godot/shoot.py` flies a keyframed camera through the Manifold demo
(`demo.tscn` in manifold-core's Godot project) and records it with Godot's Movie Maker.
Build the extension in Release first, and run the demo once so its erosion bakes are cached.

```sh
.venv/Scripts/python godot/shoot.py record hook   # fly; K adds a key, Backspace removes one, Enter previews
.venv/Scripts/python godot/shoot.py render hook   # 1080p60 to footage/godot/hook.mp4
```

Shots are JSON files in `godot/shots/`; keys are 4 s apart when recorded, so edit their
`t` values to set the pacing. Other options (fov, pre/post roll, scene, player args) are
listed at the top of `godot/shot_driver.gd`. Rendering waits for the world's bakes to
settle (`settle_timeout`, default 20 s) and trims that wait off the clip.
