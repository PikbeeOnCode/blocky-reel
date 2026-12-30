---
name: blocky-reel
description: Make vertical 9:16 Nepali story reels with blocky box characters drawn by code, timed to the user's own voice files, with Devanagari captions and number badges. Use for "In This Town" episodes or any blocky animated short.
---

# Blocky reel

Draws the whole video with Python (optionally rendered in Blender). No image or video AI, no credits. Reply in the user's casual style, short and practical.

## Setup (once)
    pip install -r requirements.txt
Run scripts from this folder, or give their full path. Before rendering a new machine/episode, run the read-only preflight:
    python scripts/doctor.py <episode>/shots.json

## Development boundaries
Read `../../../DEVELOPMENT_STATUS.md` and `docs/ARCHITECTURE.md` before changing the engine. Town/environment and movement work are active: do not replace or broadly refactor `world.py`, `engine.py`, `blender_scene.py`, existing `.blend` assets, or episode files without the project owner's explicit direction. Keep changes isolated and test both the sample episode and affected stills.

Blender currently runs locally in background mode. Blender MCP is **not connected or implemented**. See `docs/BLENDER_MCP_INTEGRATION.md` for a future optional design; never imply it is already working.

## Workflow (stop and wait for a yes after steps 1 and 3)
1. **Script and shot list.** One line = one audio file. A new shot every 2-6 s. Show it to the user.
2. **Voice.** The user makes each line as its own MP3 (ElevenLabs or any tool) and puts them in `<episode>/audio/`. Never invent audio.
3. **Stills.** Write `<episode>/shots.json`, then run
   `python scripts/reel.py check <episode>/shots.json` and `python scripts/reel.py stills <episode>/shots.json`.
   Open `out/stills.jpg` and look before showing it (3 frames per shot: start, middle, end).
4. **Render.** `python scripts/reel.py render <episode>/shots.json` -> `out/reel.mp4`. Finished shots are cached, so rerun it if it stops.
5. Watch frames from the final video. Report what you checked and what you did not.

## Blender look (soft light, real shadows, rounded blocks, blurred background)
Install Blender from blender.org, then add `"renderer":"blender"` at the top of shots.json. Same commands, no MCP needed. If Blender is not found, set the `BLENDER` environment variable to the full path of blender.exe. Optional: `"scale":0.5` for a fast preview (remove it for the final), `"engine":"CYCLES"` and `"samples":32` for slower, higher quality. The default engine is Eevee. Remove `renderer` for the flat fast version.

## Reuse for every new episode
- One folder per episode: `<episode>/shots.json` and `<episode>/audio/`. Never edit an old episode to make a new one; copy it.
- `"quality"`: `draft` (preview), `medium` (default, 720x1280, use for posting), `high` (1080x1920). Delete any `scale` key.
- `"camera"`: prefer `"medium"`, `"wide"` or `"close:krish"`. It frames the actors automatically. Mark passers-by with `"background": true` so the camera ignores them. Use `pos`/`look` numbers only for a special angle.
- Characters live in `CAST`, places in `SETS`. Reuse them; add a new one only when the story needs it.

## Lessons (add one line each time the user corrects something)
- Every shot needs something behind the actors; an empty wall looks unfinished.
- Keep faces large. Use a close shot for emotional lines.
- Audio file names must match exactly (`auido3.mp3` is a real filename in episode 1).
- After a change, run stills and look before rendering.
- Test several frames per shot, not only the first: parts can disappear on later frames.

## Character models
With the Blender renderer, `assets/models/krish.blend`, `putali.blend` and `priya.blend` are used automatically. `"models": false` goes back to boxes. The flat renderer always shows boxes, so judge models with Blender stills. A model needs parts named: `<name>` (root), `torso`, `head`, `arm_L`, `arm_R`, `leg_L`, `leg_R`, `face_<mood>`. New model: add its size to `MODELS` in `world.py`.

## shots.json
See `examples/shots.json`.

| Key | Values |
|---|---|
| set | street, home, door, courtyard |
| time | day, evening, night, warm |
| camera | `pos`, `look` [x,y,z]; optional `pos_to`, `look_to` (moves over the shot); `fov` |
| actors.who | krish, putali, priya, boy |
| actors.pose | idle, walk, sit, point, hold, hug, wave, cry, dance |
| actors.mood | neutral, happy, sad, shock, angry, cry |
| actors.prop | drawing, bags, phone (use with pose hold) |
| actors | `at` [x,z]; optional `to`, `yaw` (degrees, 0 faces camera), `head` (turn), `id` |
| badges | `over` (actor id, or a name used by one actor), `number`, optional `from`, `until` (seconds in the shot) |
| lines | `audio`, `speaker` (actor id or unique name moves its mouth; `narrator` moves none), `text` (caption) |

Shot length comes from its audio. A shot with no lines lasts 1 s and is silent.

## Actor ids and references
`speaker`, badge `over` and camera `close:...` all point at one actor **in the same shot**.

| Actors in the shot | Their ids | A reference can be |
|---|---|---|
| one `boy` | `boy` | `boy` |
| two `boy`, no `id` | `boy#1`, `boy#2` (list order) | `boy#1` or `boy#2`; plain `boy` is an error |
| `"id":"ram"` and `"id":"hari"`, both `boy` | `ram`, `hari` | `ram` or `hari`; plain `boy` is an error |

    "actors": [{"who":"boy","id":"ram","at":[-2,0]}, {"who":"boy","id":"hari","at":[2,0]}],
    "badges": [{"over":"hari","number":2}],
    "camera": "close:ram",
    "lines":  [{"audio":"a.mp3","speaker":"ram"}]

- An explicit `id` replaces the automatic one. A single actor with an `id` can still be named by its model.
- Prefer explicit ids for duplicates: `boy#1` / `boy#2` change if you reorder or add actors.
- Ids are per shot and must be unique within it.
- `narrator`, or leaving `speaker` out, moves no mouth. An off-screen voice should use `narrator`.
- An unknown or ambiguous reference stops `check`, `stills` and `render`, for example:
  `shot 2: line 1 speaker 'boy' is ambiguous, 2 actors use that model. Use one of: boy#1, boy#2`

## Audio in the final video
The shots are joined without re-encoding the video. The voice files are then placed on the episode timeline and encoded once, so sync does not drift. Each `shotNN_*.mp4` is a preview of one shot: do not join those by hand with `ffmpeg -c copy`, use `render`.
Check sync with `python ../../../tests/audio_sync.py ../../../episode/shots_1to5.json` (measures `out/reel.mp4`).

## Camera presets
- Wide: pos [0,7,27], look [0,4,0]
- Two-shot: pos [0,5.6,18], look [0,4.4,0]
- Krish face (at x=0,z=0): pos [0,5,9], look [0,4.9,0]
- Putali face (at x=0,z=0): pos [0,2.8,6], look [0,2.8,0]
Keep actors within x -3..3 at z=0, or they leave the narrow frame.

## Check in the stills
Heads not cut off; badge not covering a face; captions not covering a face; nobody overlapping; the face you care about is large.

## Adding things
New character: add to `CAST` in `scripts/world.py`. New set: write a function there and add it to `SETS`. New pose or mood: add it to the function and to `POSES`/`MOODS`. Then run stills to verify.

## Known limits
- Box characters: no bending joints or textures. Real shadows only with the Blender renderer.
- Faces are sorted by depth, so objects that pass through each other can draw wrong. Keep them apart.
- Caption timing inside a line is estimated from text length.
- No music or sound effects: add them in CapCut.
