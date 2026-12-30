# Blocky Reel Phase 0.1: implementation report

Status: ready for review. Not approved; that is for ChatGPT and Antigravity.

## A. Root causes

1. **Audio drift.** Each shot had its own AAC track, joined with `concat -c copy`. Every segment's encoder priming and padding went into the final stream. Read in sample order, audio was +21 ms at shot 1 and +172 ms at shot 5.
   - ffmpeg, when it follows timestamps, read the old file within 1 ms. What you hear therefore depends on the player or editor.
   - The concat step also started the video 21 ms late (taken from the first segment's AAC priming). Frame timing was off by up to 21 ms and audio ran 34 ms longer than video.
2. **Actor references.** `load()` already rejected an *ambiguous* speaker or badge, so the report's finding applies to direct `build()` calls. The real holes were:
   - A reference to a *nonexistent* actor passed `load()` and silently did nothing.
   - `build()` did no validation.
   - Reference checks were skipped if any actor lacked `who`.
   - A bad `camera` target only failed at render time, without a shot number.
3. **CLI.** Test scripts read `sys.argv[1]` without checking it.
4. **Found during this work: a shot with no lines crashed the render** (`amix=inputs=0`), although `SKILL.md` says it lasts 1 s. Fixed.

## B. Architecture changes

**Audio.** Shot rendering is unchanged. For the final video:
1. Each shot is copied to a temporary video-only file (no re-encode).
2. Those are concatenated with an explicit duration per shot.
3. The voice files are decoded to 48 kHz float PCM and placed by sample position on one episode timeline (2000 samples per frame). A line is cut at the next line or the shot end.
4. That track is encoded to AAC once and muxed with the copied video.

`reel.mp4` is now written to a temporary file first, then renamed.

**Actors.** One function, `ref_errors()`, checks ids, speakers, badges and camera. `load()` collects all errors with shot numbers. `build()` raises `ValueError` for callers that skip `load()`.

Decisions to confirm:
- `boy#1` / `boy#2` count as ids. A plain duplicated name is an error.
- A line with no `speaker` key (or `null`) is still allowed and moves no mouth.
- **Behaviour change:** a speaker who is not in the shot is now an error. Use `narrator` for off-screen voices. The existing episodes and fixtures load.

## C. Files modified
| File (skill paths are under `.agents/skills/blocky-reel/`) | Why |
|---|---|
| `scripts/reel.py` | Audio assembly, silent-shot crash, reference validation |
| `SKILL.md` | Actor ids, reference rules, errors, examples, audio behaviour |
| `tests/captions.py`, `overlap.py`, `blender_check.py`, `stills_multi.py` | Argument and JSON handling |

`world.py`, `engine.py`, `blender_scene.py`, `.blend` files, episode files and snapshot baselines are unchanged.

## D. Files created
| File | Purpose |
|---|---|
| `tests/audio_sync.py` | Renders a synthetic 10-voiced-shot episode plus one silent shot through the real `render()`, then measures onsets by cross-correlation, frame times, length and silence. It can also measure an existing reel. |
| `tests/actors.py` | 16 checks on ids and references |
| `tests/cli.py` | 19 checks on bad command lines |
| `tests/_cli.py` | Shared argument and file handling |

## E. Test results
Linux, Python 3.12, Blender 4.0.2.

| Command | Exit | Result |
|---|---|---|
| `python tests/captions.py episode/shots_1to5.json` | 0 | CAPTION CHECK: PASS |
| `python tests/overlap.py episode/shots_1to5.json` | 0 | Shots 1-5 clear; smallest arm gaps -44, -22, -111, -132, -42 px, same as before |
| `python tests/phase0.py` | 0 | 8/8, face visibility 54/54 |
| `python tests/blender_check.py episode/shots_1to5.json` | 0 | 164, 80, 78, 149, 141 frames OK |
| `python tests/audio_sync.py` | 0 | 5/5 |
| `python tests/actors.py` | 0 | 16/16 |
| `python tests/cli.py` | 0 | 19/19 |
| `python tests/captions.py` | 2 | Usage message |
| `python tests/snapshot.py` | **1** | **Fails the same way before and after** |

`snapshot.py`: `shots_1to5.json` (72 of 77 entries differ) and `all_features.json` (108 of 117) no longer match their baselines on the untouched code. The baselines are older than the current episode and `world.py` (for example, `priya` moved from x=1.8 to 2.15). The snapshot data produced before and after this change is byte-identical.

## F. Audio measurements
The existing Blender-rendered shot files were joined the old way and the new way. No shot was re-rendered. Positive means audio is late.

| Line | Before, sample order | Before, timestamps | After, sample order | After, timestamps |
|---|---|---|---|---|
| Shot 1 | +21.4 ms | +0.1 ms | 0.0 ms | 0.0 ms |
| Shot 2 | +57.3 ms | 0.0 ms | 0.0 ms | 0.0 ms |
| Shot 3 | +94.7 ms | +0.1 ms | 0.0 ms | 0.0 ms |
| Shot 4, line 1 | +130.0 ms | 0.0 ms | 0.0 ms | 0.0 ms |
| Shot 4, line 2 | +129.0 ms | -1.0 ms | 0.0 ms | 0.0 ms |
| Shot 5 | +172.4 ms | +0.1 ms | 0.0 ms | 0.0 ms |

- Frame times: worst error 21.32 ms before, 0.00 ms after (612/612 frames).
- Audio minus video length: +34.4 ms before, +14.7 ms after (under one AAC frame).
- Decoded video frames in the new reel are identical to those in the shot files.
- Synthetic test, sample order: worst 312.0 ms before, 0.0 ms after.
- The sample-order steps match Antigravity's figures apart from a constant of about 21.7 ms.

## G. Remaining issues and limits
- Snapshot baselines are stale. Updating them needs your approval.
- Not tested on Windows or with your Blender version. I did not do a full Blender re-render.
- The `shotNN_*.mp4` previews still carry their own AAC; do not join them by hand.
- `reel.py` itself still shows a traceback for a missing or invalid JSON file.
- Caption timing within a line is still estimated (captions are unchanged).
- The code change invalidates the shot cache, so the next `render` redoes all shots.

## H. Antigravity verification
From the project root (set `BLENDER` if Blender is not found):

```
python tests/audio_sync.py
python tests/actors.py
python tests/cli.py
python tests/captions.py episode/shots_1to5.json
python tests/overlap.py episode/shots_1to5.json
python tests/phase0.py
python tests/blender_check.py episode/shots_1to5.json
python tests/audio_sync.py episode/shots_1to5.json      # old reel.mp4: should FAIL
python .agents/skills/blocky-reel/scripts/reel.py render episode/shots_1to5.json
python tests/audio_sync.py episode/shots_1to5.json      # new reel.mp4: should PASS
```
The render command overwrites `episode/out/reel.mp4`, so copy it first to keep the old one. Render settings come from the episode: Blender, quality `medium`.

## I. Change safety
Nothing was committed or pushed (the upload has no Git repository). No baselines were updated. The uploaded `episode/out/reel.mp4` is untouched in the returned project; the rebuilt reel is a separate file. `phase01.patch` holds the code, test and doc changes.
