# blocky-reel animation: M0 report

## 1. Architecture mapping
| Component | Current location | Reusable | Missing |
|---|---|---|---|
| Root movement | `reel.build()` (`at` to `to`, linear over the shot) | path data, badge anchors | own start/stop timing |
| Locomotion | `world.character()`, `pose` walk/sit | leg swing, bob, sit drop | distance-based steps |
| Upper body | same `pose` field | 7 arm poses, easing, speaker gesture | separate layer, per-arm priority |
| Props/hands | fixed body coordinates in `character()` | prop geometry, `engine.rot` | hand anchors, grips |
| Head | `character()` + look-at in `build()` | idle turn, look-at | own function |
| Face | `face_<mood>` groups, `blender_scene.mouth()`, `reel.envelope()` | expressions, lip flap | blink; named eye/brow/mouth parts |
| Renderers | `engine.py` (flat), `blender_scene.py` | unchanged | - |

## 2. Implementation readiness
Ready for M1 (a refactor with identical output). Known defects, NOT fixed in M0:
- Props are not attached to hands (the phone sits away from the hand).
- Putali props use scale 0.58 (`CAST`) but her model uses 0.82 (`MODELS`).
- Walking is time-based, so feet slide; `walk` cannot be combined with carrying.
- Speaker look-at uses the speaker's start position `at`.
- Sitting legs look like blocks (rigid legs).

## 3. Proposed normalized structure (M1 onward)
One state per actor per frame, produced by pure functions and only drawn by `character()`:

    ActorState = {
      "who", "root": {"pos", "yaw"},
      "locomotion": {"type": "stand|walk|sit", "phase"},
      "legs": {"L": {"hip": [rx, rz], "knee": None}, "R": {...}},
      "arms": {"L": {"shoulder": [rx, rz], "elbow": None}, "R": {...}},
      "head": {"pitch", "yaw"},
      "face": {"expression", "eyes": "open", "mouth": 0.0},
      "props": [{"id", "hands": ["L"], "grip": null}]
    }

`elbow` / `knee` stay `None`; adding joints later means filling them and adding pivots to the models.
Order: root, locomotion, upper body, props, head, face. Later layers override only their own fields.
Old JSON is translated on load: `walk`/`sit` to locomotion, other poses to upper body.

## 4. Tests added
- `tests/snapshot.py`: pose, box, quad, camera, anchor and line-timing data; no Blender or real audio. Audio length and loudness are replaced by fixed values.
- `tests/fixtures/all_features.json`: every pose, mood, set, prop and main character.
- `tests/blender_check.py`: every frame through the Blender scene code without rendering.
- `tests/stills_multi.py`: four rendered frames per shot.

## 5. Compatibility and regression assessment
- JSON schema unchanged. Both sample episode files and the fixture pass.
- One code change: in `blender_scene.pose_models()` the two `mood` lines moved above the talking-mouth block. Before: shots 3 and 4 crashed (UnboundLocalError). After: all 612 frames of shots_1to5 pass.
- Visual effect of the fix: the talking character now hides the mouth of their own expression.
- The render cache hashes the scripts, so all shots re-render once.
- Asset modifications: NONE (no `.blend`, font or build script changed). Back up `.agents` before installing.
- Not covered: real audio/video muxing, Eevee / Blender 5.3, Windows. Caption sync is covered only as timeline data.

## 6. Proposed M1 file changes
| File | Change |
|---|---|
| `scripts/anim.py` (new) | resolve ActorState from shot JSON and time |
| `scripts/world.py` | `character()` draws a state; pose math moves to `anim.py` |
| `scripts/reel.py` | `build()` calls `anim.py`; movement and look-at move there |
| `tests/snapshot.py`, baselines | unchanged: M1 passes only with zero differences |

Not touched in M1: `blender_scene.py`, `engine.py`, `.blend` files, shot JSON.
