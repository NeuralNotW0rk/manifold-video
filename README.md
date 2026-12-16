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
