"""Read-only environment and episode diagnostics for Blocky Reel.

Usage:
    python scripts/doctor.py [path/to/shots.json]

This script never edits the episode, generated media, or Blender files.
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL_ROOT = HERE.parent
DEFAULT_SHOTS = SKILL_ROOT.parents[2] / "episode" / "shots.json"
REQUIRED_MODULES = ("PIL", "imageio_ffmpeg", "uharfbuzz", "freetype")


def report(level: str, message: str) -> None:
    print(f"[{level}] {message}")


def main() -> int:
    shots_path = Path(sys.argv[1]).expanduser().resolve() if len(sys.argv) > 1 else DEFAULT_SHOTS
    errors = 0
    warnings = 0

    print("Blocky Reel — read-only diagnostics")
    print(f"Skill:   {SKILL_ROOT}")
    print(f"Episode: {shots_path}")

    for module in REQUIRED_MODULES:
        if importlib.util.find_spec(module):
            report("OK", f"Python dependency available: {module}")
        else:
            report("ERROR", f"Missing Python dependency: {module} (install requirements.txt)")
            errors += 1

    try:
        import imageio_ffmpeg
        ffmpeg = Path(imageio_ffmpeg.get_ffmpeg_exe())
        if ffmpeg.exists():
            report("OK", f"FFmpeg available through imageio-ffmpeg: {ffmpeg}")
        else:
            report("ERROR", "imageio-ffmpeg did not provide an existing FFmpeg executable")
            errors += 1
    except Exception as exc:
        report("ERROR", f"FFmpeg check failed: {exc}")
        errors += 1

    blender = os.environ.get("BLENDER") or shutil.which("blender")
    if blender:
        report("OK", f"Blender executable found: {blender}")
    else:
        report("WARN", "Blender not found on PATH or in BLENDER; the flat renderer can still be used")
        warnings += 1

    models_dir = SKILL_ROOT / "assets" / "models"
    for model in ("krish", "priya", "putali"):
        model_file = models_dir / f"{model}.blend"
        if model_file.is_file():
            report("OK", f"Character model found: {model_file.name}")
        else:
            report("WARN", f"Character model missing: {model_file.name}")
            warnings += 1

    if not shots_path.is_file():
        report("ERROR", "Shot file does not exist")
        errors += 1
    else:
        try:
            config = json.loads(shots_path.read_text(encoding="utf-8"))
            shots = config.get("shots")
            if not isinstance(shots, list) or not shots:
                report("ERROR", "Shot file must contain a non-empty 'shots' array")
                errors += 1
            else:
                report("OK", f"Shot JSON parsed: {len(shots)} shots")
                audio_dir = shots_path.parent / config.get("audio_dir", ".")
                for index, shot in enumerate(shots, 1):
                    if not isinstance(shot, dict):
                        report("ERROR", f"Shot {index} is not an object")
                        errors += 1
                        continue
                    if not shot.get("set"):
                        report("ERROR", f"Shot {index} has no set")
                        errors += 1
                    lines = shot.get("lines", [])
                    if not isinstance(lines, list):
                        report("ERROR", f"Shot {index} 'lines' must be an array")
                        errors += 1
                        continue
                    for line_index, line in enumerate(lines, 1):
                        audio_name = line.get("audio") if isinstance(line, dict) else None
                        if not audio_name:
                            report("ERROR", f"Shot {index}, line {line_index}: missing audio filename")
                            errors += 1
                        elif not (audio_dir / audio_name).is_file():
                            report("ERROR", f"Shot {index}, line {line_index}: audio not found: {audio_dir / audio_name}")
                            errors += 1
        except (OSError, json.JSONDecodeError) as exc:
            report("ERROR", f"Could not read shot JSON: {exc}")
            errors += 1

    print(f"\nResult: {errors} error(s), {warnings} warning(s)")
    if errors:
        return 1
    report("OK", "No blocking setup or file-reference errors detected")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
