# Manifold: project video

A four-minute video about Manifold, a procedural world engine of fractals and planets
built on raymarched distance fields, for a general audience. The engine itself lives in
a separate repo (manifold-core); this one holds everything that went into the video.

There's no video editor project here. Every piece of the video is made by code: the
explainer animations, the camera moves through the engine, the erosion time-lapse, and
the edit itself. The final cut comes out of one Python script that reads the narration's
word timings and puts each shot on the word it belongs to.

## How it was made

```
script.md ──> record narration ──> Whisper ──> word timings ─┐
                (one take per segment)                       │
Manim scenes (explainers) ───────────────────────────────────┤
Godot captures (the engine, keyframed cameras) ──────────────┼──> edit/cut.py ──> manifold.mp4
erosion time-lapse (PyVista render of a real sim run) ───────┤
2021 prototype footage (recut from the old demo video) ──────┘
```

### 1. Script

[script/script.md](script/script.md) breaks the video into nine segments, each with its
narration and a note on what's on screen. I wrote the narration to be read in my own,
fairly slow voice and cut it from about 550 words to 490 to fit four minutes at that pace.
The table at the top tracks each segment's target length against the clips already built,
which made it easy to see what was still missing.

### 2. Narration and Whisper

I recorded each segment as its own take (`audio/narration/seg1.wav` ... `seg9.wav`). Each take then went through [OpenAI Whisper](https://github.com/openai/whisper)
(the `small.en` model, with word timestamps) to get the start and end time of every
spoken word. Those transcripts are in [script/transcripts/](script/transcripts/). This is
the key to the whole pipeline: once the edit knows *when* each word is said, a shot can
be told to start on "walls" instead of at 14.3 seconds, and a re-recorded take re-times
itself.

### 3. Explainer animations (Manim)

The diagrams are [Manim](https://www.manim.community/) scenes, one file per idea, in
[scenes/](scenes/):

| Scene | Segment | What it shows |
|---|---|---|
| `sphere_tracing.py` | 3 | One ray, slowed down: a circle shows how far is safe, the ray jumps to its edge, then a fan of rays paints the screen |
| `folds.py` | 4 | The plane folded like paper (mirror, inside out, scale up), repeated until the Mandelbox appears; then swapping folds for new shapes |
| `engine_core.py` | 5 | From code locked inside Unreal and a voxel plugin, to one core shared by the GPU (drawing) and CPU (physics), with engines plugged into it |
| `blending.py` + `blend_world.py` | 6 | Why blending the planet into the fractal makes the distance answer lie: rays that trust it go through walls, rays that play safe crawl |
| `cube_sphere.py` | 7 | The 2021 prototype's planet: a cube of flat tiles inflated into a sphere |
| `rivers_julia.py` | 7 | Rivers from the erosion sim beside a Julia set and random branching, all zooming together |
| `surface_nets.py` | 8 | Building a mesh from the distance field around the player, in 2D, and rebuilding it as they dig and walk |
| `triangle.py` | 2 | One triangle.|

Where it mattered, the animations use the engine's real maths rather than a lookalike.
The folds are 2D versions of the ones in manifold-core's `sde_fractal.h`; the blending
scene marches actual rays through actual 2D distance fields, so every circle and step
count on screen is computed, not drawn by hand. They share one dark palette so they cut
together with the engine footage.

### 4. Engine footage (Godot)

The fly-throughs are recorded from the real engine running in Godot, using
[godot/shoot.py](godot/shoot.py). It has two modes:

- **record**: opens the demo and lets me fly around. Pressing K saves the current
  camera as a keyframe into a JSON file in [godot/shots/](godot/shots/); Enter previews
  the path.
- **render**: plays the keyframed path back with Godot's
  [Movie Maker](https://docs.godotengine.org/en/stable/tutorials/animation/creating_movies.html)
  mode, which renders every frame at a fixed 60 fps however long each frame takes. So a
  scene that runs at 20 fps live still comes out smooth.

[godot/shot_driver.gd](godot/shot_driver.gd) does the flying. It waits for the world's
erosion to finish loading before the shot starts, and shoot.py trims that wait off the
clip. It also logs Godot's measured GPU time for every frame. Those numbers are where the
on-screen frame times in segments 6 and 8 come from: the same camera path is rendered
twice, with one setting changed (a hard border versus a smooth blend; the ground drawn
as a mesh or not), and the medians are compared.

### 5. Erosion time-lapse (PyVista)

The terrain in segment 7 is one real run of manifold-core's erosion simulation, not an
animation of one. [scenes/erosion_timelapse.py](scenes/erosion_timelapse.py) runs the
engine's command-line lab tool with snapshots turned on, which saves the terrain 81
times as it erodes. The script loads those height and water maps into
[PyVista](https://pyvista.org/), crossfades between neighbouring snapshots while the
camera orbits, then rises to look straight down. That last overhead frame is saved as an
image, and `rivers_julia.py` opens on it, so the cut from 3D terrain to the river
diagram is seamless.

### 6. Prototype footage

The clips of my 2021 Unreal prototype (voxel fractal planet, GAN terrain tiles) were
recut from the video I made for it back then. The GAN model was trained on an old
TensorFlow setup, so re-running it wasn't worth it. These clips, and the music, are
referenced by path and not committed.

### 7. The edit (MoviePy)

[edit/cut.py](edit/cut.py) builds the video with [MoviePy](https://zulko.github.io/moviepy/)
and ffmpeg. Each segment is a short list of shots, and each shot is placed by an anchor:

```python
6: dict(pre=0.4, post=1.5, shots=[
    dict(at=-0.4, src="seam_hard", label="hard border"),
    dict(at="I wanted", src="seam_smooth", label="smooth blend"),
    dict(at="If you just", src="blending", sync=(14.0, "walls")),
]),
```

An anchor is a number of seconds, a word or phrase from the transcript, or a phrase plus
an offset. A shot runs until the next one starts, and holds its last frame if it runs
out. `sync` lines a moment *inside* a clip up with a word: here, the animation's ray
passes through the wall right as I say "walls". Clips can be sped up, labelled, or
replaced by a title card, and segment 8's side-by-side comparison is built in code too.

The audio is done with ffmpeg filters:

- **Narration**: a high-pass filter, noise reduction, one fixed gain to bring it up to
  -16 LUFS, a gentle gate for the pauses, and a peak limiter.
- **Music**: the track from my 2021 prototype video, under segments 1-8. It was about 37
  seconds too short, so the script jumps back once to a passage that sounds nearly the
  same, crossfading the join, which lands the song's real ending on segment 9. It's
  ducked under the voice with a sidechain compressor and faded out before the closing
  shot.

`--only N` renders a single segment, which made it quick to check one cut without
waiting for the whole video.

### Things that bit me

- **Automatic loudness normalisation made the background hiss pump.** My takes were very
  quiet (about -43 LUFS). ffmpeg's `loudnorm` can't raise them that far in its linear
  mode without clipping, so it silently switches to dynamic mode, which turns the gain up
  during every pause. The hiss swells, then ducks when I start talking again. One fixed
  gain plus a limiter fixed it.
- **MoviePy's text clips cut off the bottoms of g, p and y.** Titles are drawn with PIL
  instead.
- **MoviePy can return the wrong frame when seeking near the end of a clip**, which
  matters for held last frames. The script grabs the real last frame with ffmpeg.
- **Live frame rates lie in recorded footage.** Movie Maker doesn't run in real time, so
  timings come from Godot's per-frame GPU measurements, not from how long the render took.

## Layout

```
script/      narration script (script.md), abstract, Whisper transcripts
scenes/      Manim scenes (explainers) and the PyVista erosion render
godot/       shot recorder/renderer for the engine, and the keyframed shots
footage/     source clips: godot/, erosion/, prototype/, reference/ (not committed)
audio/       narration/ and music/ (not committed)
edit/        cut.py, which assembles the video into out/
```

## Setup

Python 3.11 virtual environment in `.venv` (PyTorch with CUDA, for Whisper):

```sh
py -3.11 -m venv .venv
.venv/Scripts/python -m pip install torch --index-url https://download.pytorch.org/whl/cu126
.venv/Scripts/python -m pip install manim moviepy openai-whisper pyvista
```

ffmpeg must be on PATH (`winget install Gyan.FFmpeg`). `edit/cut.py` uses the ffmpeg in
`FFMPEG_BIN` if set. The Godot footage and the erosion run need a Release build of
manifold-core.

## Reproducing it

Transcribe a narration take (word timestamps are what the edit needs):

```sh
.venv/Scripts/whisper audio/narration/seg1.wav --model small.en --word_timestamps True \
    --output_format json --output_dir script/transcripts
```

Render a Manim scene:

```sh
.venv/Scripts/manim -pql scenes/<file>.py <SceneName>   # quick low-quality preview
.venv/Scripts/manim -qh  scenes/<file>.py <SceneName>   # 1080p60 for the edit
```

Record and render the erosion time-lapse (before `rivers_julia.py`, which opens on its
last frame):

```sh
.venv/Scripts/python scenes/erosion_timelapse.py --record   # add --preview for a quick half-size pass
```

Godot footage: `godot/shoot.py` flies a keyframed camera through the Manifold demo
(`demo.tscn` in manifold-core's Godot project) and records it with Movie Maker. Build the
extension in Release first, and run the demo once so its erosion bakes are cached.

```sh
.venv/Scripts/python godot/shoot.py record hook   # fly; K adds a key, Backspace removes one, Enter previews
.venv/Scripts/python godot/shoot.py render hook   # 1080p60 to footage/godot/hook.mp4
```

Shots are JSON files in `godot/shots/`; keys are 4 s apart when recorded, so edit their
`t` values to set the pacing. Other options (fov, pre/post roll, scene, player args) are
listed at the top of `godot/shot_driver.gd`. Rendering waits for the world's bakes to
settle (`settle_timeout`, default 20 s) and trims that wait off the clip.

Assemble the video:

```sh
.venv/Scripts/python edit/cut.py            # rough cut, 1080p30, fast  -> out/rough_cut.mp4
.venv/Scripts/python edit/cut.py --only 6   # one segment               -> out/seg6.mp4
.venv/Scripts/python edit/cut.py --final    # 1080p60, slow encode      -> out/manifold.mp4
```
