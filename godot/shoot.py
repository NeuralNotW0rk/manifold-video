"""Record and render camera shots in the Manifold Godot demo.

  python godot/shoot.py record NAME     fly the demo; K adds a key to godot/shots/NAME.json,
                                        Backspace removes the last, Enter previews the path
  python godot/shoot.py render NAME     Movie Maker at a fixed frame rate, then trimmed
                                        to footage/godot/NAME.mp4
        [--res 1920x1080] [--fps 60] [--keep-avi]

Uses the Godot project at MANIFOLD_GODOT_PROJECT (default: manifold-core's
hosts/godot/project) and the Godot at GODOT (default: the 4.7.2 install).
Build the extension in Release first (cmake --build --preset godot-release),
and run demo.tscn once so its erosion bakes are cached in res://bakes.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
PROJECT = Path(os.environ.get("MANIFOLD_GODOT_PROJECT",
                              "C:/Users/griff/Documents/GitHub/manifold-core/hosts/godot/project"))
GODOT = os.environ.get("GODOT") or str(
    Path(os.environ["LOCALAPPDATA"]) / "Programs/Godot/Godot_v4.7.2-stable_win64_console.exe")


def ffmpeg():
    found = shutil.which("ffmpeg")
    if found:
        return found
    winget = Path(os.environ["LOCALAPPDATA"]) / "Microsoft/WinGet/Packages"
    for exe in winget.glob("Gyan.FFmpeg*/ffmpeg-*/bin/ffmpeg.exe"):
        return str(exe)
    sys.exit("ffmpeg not found: winget install Gyan.FFmpeg")


def install_scripts():
    """Copies the scripts into the project and checks they compile: a script
    that fails to load would leave Movie Maker recording an empty window."""
    dest = PROJECT / ".godot" / "video"
    dest.mkdir(parents=True, exist_ok=True)
    for name in ("flythrough.gd", "shot_driver.gd"):
        shutil.copy2(HERE / name, dest / name)
    check = subprocess.run([GODOT, "--headless", "--path", str(PROJECT), "--check-only",
                            "-s", "res://.godot/video/flythrough.gd"],
                           capture_output=True, text=True)
    errors = [line for line in (check.stdout + check.stderr).splitlines() if "SCRIPT ERROR" in line]
    if errors:
        sys.exit("the shot scripts don't compile:\n" + "\n".join(errors))


@contextmanager
def movie_size(res):
    """Movie Maker records at the project's viewport size, not --resolution:
    override it for this run only with override.cfg, removed afterwards."""
    cfg = PROJECT / "override.cfg"
    if cfg.exists():
        sys.exit(f"{cfg} already exists; not touching it")
    w, h = res.split("x")
    cfg.write_text(f"[display]\n\nwindow/size/viewport_width={w}\nwindow/size/viewport_height={h}\n")
    try:
        yield
    finally:
        cfg.unlink(missing_ok=True)


def godot_cmd(shot_path, extra_godot, user_args):
    shot = json.loads(shot_path.read_text()) if shot_path.exists() else {}
    return [GODOT, "--path", str(PROJECT), "-s", "res://.godot/video/flythrough.gd", *extra_godot,
            "--", "--shot", str(shot_path), *user_args, *shot.get("args", [])]


def record(name):
    shot_path = HERE / "shots" / f"{name}.json"
    shot_path.parent.mkdir(exist_ok=True)
    if not shot_path.exists():
        shot_path.write_text(json.dumps({"keys": []}, indent=2))
    install_scripts()
    subprocess.run(godot_cmd(shot_path, [], ["--record"]), check=False)


def render(name, res, fps, keep_avi):
    shot_path = HERE / "shots" / f"{name}.json"
    if not shot_path.exists():
        sys.exit(f"no shot {shot_path}; record it first")
    install_scripts()
    out_dir = REPO / "footage" / "godot"
    out_dir.mkdir(parents=True, exist_ok=True)
    avi = out_dir / f"{name}.avi"
    meta = out_dir / f"{name}.meta.json"
    meta.unlink(missing_ok=True)
    # A hard cap on frames, so a shot that never finishes can't fill the disk:
    # settle timeout + pre-roll + path + post-roll, plus a margin.
    shot = json.loads(shot_path.read_text())
    seconds = (shot.get("settle_timeout", 20.0) + shot.get("pre_roll", 1.0)
               + max(k["t"] for k in shot["keys"]) + shot.get("post_roll", 1.0) + 5.0)
    cmd = godot_cmd(shot_path, ["--write-movie", str(avi), "--fixed-fps", str(fps),
                                "--resolution", res, "--quit-after", str(int(seconds * fps))],
                    ["--meta", str(meta)])
    print(" ".join(cmd))
    with movie_size(res):
        subprocess.run(cmd, check=False)
    if not meta.exists():
        sys.exit("the shot didn't finish (no meta file); see Godot's output above")
    start = json.loads(meta.read_text())["start_frame"]
    mp4 = out_dir / f"{name}.mp4"
    subprocess.run([ffmpeg(), "-v", "error", "-y", "-i", str(avi),
                    "-vf", f"trim=start_frame={start},setpts=PTS-STARTPTS", "-an",
                    "-c:v", "libx264", "-crf", "16", "-preset", "slow", "-pix_fmt", "yuv420p",
                    str(mp4)], check=True)
    if not keep_avi:
        avi.unlink()
    print(f"wrote {mp4} (trimmed {start} settling frames)")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("mode", choices=["record", "render"])
    p.add_argument("name")
    p.add_argument("--res", default="1920x1080")
    p.add_argument("--fps", type=int, default=60)
    p.add_argument("--keep-avi", action="store_true")
    a = p.parse_args()
    if a.mode == "record":
        record(a.name)
    else:
        render(a.name, a.res, a.fps, a.keep_avi)
