"""Assemble the video: the narration laid end to end, each clip placed on a word.

  python edit/cut.py            rough cut, 1080p30, fast encode -> out/rough_cut.mp4
  python edit/cut.py --final    1080p60, slow encode            -> out/manifold.mp4
  python edit/cut.py --only 6   one segment, for checking it    -> out/seg6.mp4

Each segment is its narration (trimmed to the first and last word, plus a little
air) with `pre` seconds of picture before the first word and `post` after the
last. Times in a segment's shot list are anchors:

  a number            seconds after the first word (negative: into `pre`)
  "word"              when that word (or phrase) is said, from the Whisper
                      transcript in script/transcripts/segN.json
  ("word", 0.5)       that, plus an offset

A shot runs from its anchor to the next shot's (or the segment's end). It plays
its source from `in` at `speed`, and holds the last frame if the source runs
out. `sync=(t, word)` picks `in` so that source time t lands on that word.

Manim clips are taken at 1080p60 when rendered (manim -qh), else the 480p15
preview, scaled up. ffmpeg: FFMPEG_BIN, else the copy on the Desktop.
"""

import argparse
import json
import os
import re
import subprocess
from pathlib import Path

import numpy as np
from moviepy import (AudioFileClip, ColorClip, CompositeAudioClip, CompositeVideoClip, ImageClip,
                     VideoFileClip, afx, concatenate_videoclips, vfx)
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
BUILD = OUT / "build"
W, H = 1920, 1080
FONT = "C:/Windows/Fonts/segoeui.ttf"
FFMPEG_BIN = Path(os.environ.get("FFMPEG_BIN",
                                 "C:/Users/griff/Desktop/ffmpeg-master-latest-win64-gpl-shared/bin"))
os.environ["PATH"] = str(FFMPEG_BIN) + os.pathsep + os.environ["PATH"]
os.environ.setdefault("IMAGEIO_FFMPEG_EXE", str(FFMPEG_BIN / "ffmpeg.exe"))

BG = "#0e1014"
LABEL = (216, 222, 233)


def manim(scene, name):
    hi = ROOT / f"media/videos/{scene}/1080p60/{name}.mp4"
    return hi if hi.exists() else ROOT / f"media/videos/{scene}/480p15/{name}.mp4"


SRC = {
    "hook": ROOT / "footage/godot/hook.mp4",
    "zoom": ROOT / "footage/godot/zoom.mp4",
    "orbit": ROOT / "footage/godot/orbit.mp4",
    "seam_hard": ROOT / "footage/godot/seam_hard.mp4",
    "seam_smooth": ROOT / "footage/godot/seam_smooth.mp4",
    "hybrid_mesh": ROOT / "footage/godot/hybrid_mesh.mp4",
    "hybrid_march": ROOT / "footage/godot/hybrid_march.mp4",
    "erosion": ROOT / "footage/erosion/erosion_timelapse.mp4",
    "gan_training": ROOT / "footage/prototype/gan_training.mp4",
    "gan_planet": ROOT / "footage/prototype/gan_planet.mp4",
    "voxel_planet": ROOT / "footage/prototype/voxel_fractal_planet.mp4",
    "voxel_pan": ROOT / "footage/prototype/voxel_fractal_pan.mp4",
    "sphere_tracing": manim("sphere_tracing", "SphereTracing"),
    "folds": manim("folds", "Folds"),
    "engine_core": manim("engine_core", "EngineCore"),
    "blending": manim("blending", "Blending"),
    "cube_sphere": manim("cube_sphere", "CubeSphere"),
    "rivers_julia": manim("rivers_julia", "RiversJulia"),
    "surface_nets": manim("surface_nets", "SurfaceNets"),
    "triangle": manim("triangle", "Triangle"),
}

# Frame times per frame from Godot's measured GPU time, medians over the shot.
HYBRID_MS = {"hybrid_march": 32.5, "hybrid_mesh": 25.7}

SEGMENTS = {
    1: dict(pre=3.0, post=0.8, shots=[
        dict(at=-3.0, src="hook", **{"in": 1.5}),
    ]),
    2: dict(pre=0.3, post=0.8, shots=[
        dict(at=-0.3, src="card", text="[ Minecraft gameplay ]"),
        dict(at="No Man's", src="card", text="[ No Man's Sky gameplay ]"),
        dict(at="But both", src="triangle"),
        dict(at="until you want", src="zoom", **{"in": 0.3}),
    ]),
    3: dict(pre=0.5, post=1.5, shots=[
        dict(at=-0.5, src="sphere_tracing"),
    ]),
    4: dict(pre=0.4, post=7.5, shots=[
        dict(at=-0.4, src="folds"),
    ]),
    5: dict(pre=0.4, post=1.2, shots=[
        dict(at=-0.4, src="voxel_planet", **{"in": 0.5}),
        dict(at="stuck", src="voxel_pan", **{"in": 1.0}),
        dict(at="So this time", src="engine_core", **{"in": 4.6}),
    ]),
    6: dict(pre=0.4, post=1.5, shots=[
        dict(at=-0.4, src="seam_hard", label="hard border"),
        dict(at="I wanted", src="seam_smooth", label="smooth blend"),
        dict(at="If you just", src="blending", sync=(14.0, "walls")),
    ]),
    7: dict(pre=0.4, post=3.0, shots=[
        dict(at=-0.4, src="hook", **{"in": 13.0}),
        dict(at="My prototype", src="cube_sphere", speed=1.8),
        dict(at="tiles", src="gan_training", **{"in": 2.0}),
        dict(at="So this time", src="erosion", speed=1.6),
        dict(at="To make it", src="rivers_julia", speed=1.4),
    ]),
    8: dict(pre=0.4, post=1.5, shots=[
        dict(at=-0.4, src="surface_nets", speed=1.7),
        dict(at=("It turns out", -0.3), src="hybrid"),
    ]),
    9: dict(pre=1.0, post=2.5, shots=[
        dict(at=-1.0, src="orbit", speed=0.6),
    ], titles=[
        dict(at="Manifold", until="I'll", text="Manifold"),
    ]),
}


# --- narration ---------------------------------------------------------------

def words(n):
    r = json.load(open(ROOT / f"script/transcripts/seg{n}.json"))
    return [dict(w=re.sub(r"[^\w']", "", w["word"]).lower(), start=w["start"], end=w["end"])
            for s in r["segments"] for w in s["words"]]


def find(ws, phrase):
    """Start time of the first occurrence of a phrase in the transcript."""
    want = [re.sub(r"[^\w']", "", p).lower() for p in phrase.split()]
    for i in range(len(ws) - len(want) + 1):
        if all(ws[i + k]["w"] == want[k] for k in range(len(want))):
            return ws[i]["start"]
    raise KeyError(f"'{phrase}' not in transcript: " + " ".join(w["w"] for w in ws))


def clean_audio(n):
    """Narration, cleaned: high-pass, noise reduction, one fixed gain to -16 LUFS,
    a gentle gate for the pauses and a peak limiter.

    Not loudnorm: its dynamic mode rides the gain up through long pauses, so the
    hiss swells and then ducks when speech starts. Its linear mode can't help
    either: these takes sit near -43 LUFS, and +27 dB would push the peaks past
    the true-peak ceiling, so loudnorm silently falls back to dynamic. A fixed
    volume with a fast limiter only touches the peaks."""
    src = ROOT / f"audio/narration/seg{n}.wav"
    dst = BUILD / f"seg{n}_v3.wav"
    if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime:
        return dst
    BUILD.mkdir(parents=True, exist_ok=True)
    pre = "highpass=f=80,afftdn=nr=25:nf=-60"
    probe = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(src), "-af",
                            f"{pre},loudnorm=print_format=json", "-f", "null", "-"],
                           capture_output=True, text=True, check=True).stderr
    m = json.loads(probe[probe.rindex("{"):probe.rindex("}") + 1])
    gain = -16.0 - float(m["input_i"])
    post = (f"volume={gain:.2f}dB,"
            "agate=threshold=0.02:range=0.1:ratio=4:attack=10:release=250,"
            "alimiter=limit=0.84:attack=2:release=50:level=false")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-af",
                    f"{pre},{post}", "-ar", "48000", str(dst)], check=True)
    return dst


# --- pictures ----------------------------------------------------------------

def fit(clip):
    return clip if clip.size == [W, H] or tuple(clip.size) == (W, H) else clip.resized((W, H))


def play(path, start, dur, speed=1.0):
    """`dur` seconds of a source from `start` at `speed`, last frame held after it ends."""
    v = VideoFileClip(str(path), audio=False)
    start = max(0.0, min(start, v.duration - 0.05))
    if speed != 1.0:
        v = v.with_effects([vfx.MultiplySpeed(speed)])
        start /= speed
    avail = v.duration - start
    if avail >= dur:
        return fit(v.subclipped(start, start + dur))
    body = fit(v.subclipped(start, v.duration))
    last = ImageClip(str(last_frame(path))).with_duration(dur - avail)
    return concatenate_videoclips([body, fit(last)])


def last_frame(path):
    """The source's real last frame, via ffmpeg (MoviePy's seek near the end can
    return an early frame), cached as a PNG."""
    png = BUILD / f"last_{Path(path).parent.name}_{Path(path).stem}.png"
    if not png.exists() or png.stat().st_mtime < Path(path).stat().st_mtime:
        BUILD.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-sseof", "-0.3", "-i", str(path),
                        "-update", "1", "-q:v", "1", str(png)], check=True)
    return png


def text(s, size, colour=LABEL, dur=1.0):
    """Text drawn with PIL: MoviePy's TextClip measures without descenders and
    cuts off the bottom of g, p, y."""
    font = ImageFont.truetype(FONT, size)
    lines = s.split("\n")
    ascent, descent = font.getmetrics()
    line_h = ascent + descent
    widths = [font.getlength(l) for l in lines]
    pad = size // 4
    img = Image.new("RGBA", (int(max(widths)) + 2 * pad, line_h * len(lines) + 2 * pad), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    for i, (l, w) in enumerate(zip(lines, widths)):
        draw.text(((img.width - w) / 2, pad + i * line_h), l, font=font, fill=tuple(colour) + (255,))
    rgba = np.array(img)
    clip = ImageClip(rgba[..., :3]).with_duration(dur)
    mask = ImageClip(rgba[..., 3] / 255.0, is_mask=True).with_duration(dur)
    return clip.with_mask(mask)


def card(s, dur):
    bg = ColorClip((W, H), color=(14, 16, 20)).with_duration(dur)
    t = text(s, 64, dur=dur).with_position("center")
    return CompositeVideoClip([bg, t], size=(W, H))


def labelled(clip, s):
    t = text(s, 40, dur=clip.duration)
    t = t.with_position(("center", H - t.h - 90))
    return CompositeVideoClip([clip, t], size=(W, H))


def hybrid(dur):
    """Side by side: plain raymarching, then the ground as a mesh, with frame times."""
    half_w, half_h = W // 2, H // 2
    parts = [ColorClip((W, H), color=(14, 16, 20)).with_duration(dur)]
    for i, (name, title) in enumerate([("hybrid_march", "raymarching only"),
                                       ("hybrid_mesh", "ground as a mesh")]):
        v = play(SRC[name], 0.0, dur).resized((half_w, half_h))
        x = i * half_w
        parts.append(v.with_position((x, (H - half_h) // 2)))
        t = text(title, 40, dur=dur)
        parts.append(t.with_position((x + (half_w - t.w) // 2, (H - half_h) // 2 - t.h - 20)))
        ms = text(f"{HYBRID_MS[name]:.0f} ms a frame", 40, dur=dur)
        parts.append(ms.with_position((x + (half_w - ms.w) // 2, (H + half_h) // 2 + 20)))
    return CompositeVideoClip(parts, size=(W, H))


# --- assembly ----------------------------------------------------------------

def segment(n):
    spec = SEGMENTS[n]
    ws = words(n)
    first, last = ws[0]["start"], ws[-1]["end"]
    pre, post = spec["pre"], spec["post"]
    length = pre + (last - first) + post

    def when(a):
        if isinstance(a, tuple):
            return when(a[0]) + a[1]
        if isinstance(a, str):
            return pre + find(ws, a) - first
        return pre + a

    shots = spec["shots"]
    starts = [when(s["at"]) for s in shots]
    clips = []
    for i, s in enumerate(shots):
        t0 = starts[i]
        t1 = starts[i + 1] if i + 1 < len(shots) else length
        dur = t1 - t0
        if s["src"] == "card":
            c = card(s["text"], dur)
        elif s["src"] == "hybrid":
            c = hybrid(dur)
        else:
            speed = s.get("speed", 1.0)
            src_in = s.get("in", 0.0)
            if "sync" in s:
                clip_t, word = s["sync"]
                src_in = clip_t - (when(word) - t0) * speed
            c = play(SRC[s["src"]], src_in, dur, speed)
            if "label" in s:
                c = labelled(c, s["label"])
        clips.append(c.with_start(t0))
    for tt in spec.get("titles", []):
        a, b = when(tt["at"]), when(tt["until"])
        t = text(tt["text"], 110, dur=b - a).with_start(a).with_position("center")
        clips.append(t.with_effects([vfx.CrossFadeIn(0.5), vfx.CrossFadeOut(0.5)]))

    # Narration: from just before the first word to just after the last.
    a = AudioFileClip(str(clean_audio(n)))
    lead, tail = min(0.15, first), 0.3
    voice = (a.subclipped(first - lead, min(a.duration, last + tail))
             .with_effects([afx.AudioFadeIn(0.05), afx.AudioFadeOut(0.1)]).with_start(pre - lead))
    v = CompositeVideoClip(clips, size=(W, H)).with_duration(length)
    return v.with_audio(CompositeAudioClip([voice]).with_duration(length))


MUSIC = Path(os.environ.get(
    "MUSIC", r"C:\Users\griff\Documents\GitHub\LatentSpaceAnimation\demos\demo0\assets\intolate.wav"))
# The track's music runs out at ~163 s, short of segments 1-8. Its passage at
# 84.35 s repeats 47.45 s closely (spectral match 0.83), so jumping back there once
# adds 36.9 s and lands the song's own ending on segment 9.
MUSIC_LOOP = (47.45, 84.35)
MUSIC_GAIN = -9.0   # dB, before ducking
MUSIC_FADE = 4.0    # s


def music_bed(voice, end):
    """The music, extended once at MUSIC_LOOP, faded out to silence at `end`, and
    ducked under the narration with a sidechain compressor."""
    dst = BUILD / "music.wav"
    a, b = MUSIC_LOOP
    graph = (f"[0:a]atrim=0:{b + 0.15},asetpts=N/SR/TB[x];"
             f"[0:a]atrim={a - 0.15},asetpts=N/SR/TB[y];"
             f"[x][y]acrossfade=d=0.3:c1=tri:c2=tri,atrim=0:{end:.3f},"
             f"afade=t=out:st={end - MUSIC_FADE:.3f}:d={MUSIC_FADE},volume={MUSIC_GAIN}dB,"
             f"aresample=48000[m];"
             f"[1:a]aresample=48000,pan=stereo|c0=c0|c1=c0[v];"
             f"[m][v]sidechaincompress=threshold=0.02:ratio=6:attack=30:release=600:makeup=1[out]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(MUSIC), "-i", str(voice),
                    "-filter_complex", graph, "-map", "[out]", str(dst)], check=True)
    return dst


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--final", action="store_true")
    p.add_argument("--only", type=int)
    args = p.parse_args()
    OUT.mkdir(exist_ok=True)
    nums = [args.only] if args.only else sorted(SEGMENTS)
    segs = []
    for n in nums:
        s = segment(n)
        print(f"segment {n}: {s.duration:.1f} s")
        segs.append(s)
    video = concatenate_videoclips(segs)
    print(f"total {video.duration // 60:.0f}:{video.duration % 60:04.1f}")
    if not args.only:
        music_end = sum(s.duration for s in segs[:-1])  # fade out before segment 9
        voice = BUILD / "narration.wav"
        video.audio.write_audiofile(str(voice), fps=48000, logger=None)
        bed = music_bed(voice, music_end)
        video = video.with_audio(CompositeAudioClip([video.audio, AudioFileClip(str(bed))]))
    name = f"seg{args.only}.mp4" if args.only else ("manifold.mp4" if args.final else "rough_cut.mp4")
    fps = 60 if args.final else 30
    video.write_videofile(str(OUT / name), fps=fps, codec="libx264", audio_codec="aac",
                          preset="slow" if args.final else "ultrafast",
                          ffmpeg_params=["-crf", "16" if args.final else "23"],
                          threads=8, logger=None)
    print("wrote", OUT / name)


if __name__ == "__main__":
    main()
