# Architecture and module boundaries

## 1. World layer — `scripts/world.py`

Owns the scene vocabulary: character definitions, sets/environments, poses, moods, props, world-space placement and the current procedural movement behavior. This is an active design area. Keep environment construction separate from episode-specific dialogue and shot timing.

## Animation state module - `scripts/anim.py`

Resolves one immutable `ActorState` per actor and frame from existing shot fields and timeline. It resolves root interpolation and current procedural pose values without drawing geometry or changing the episode JSON schema. `world.character()` keeps its Phase 0.1 argument interface and can also draw an explicit state. The reserved `knee`, `elbow`, and prop `grip` fields remain unset and are ignored by current renderers.

## 2. Geometry/render layer — `scripts/engine.py`

Owns reusable geometry primitives, camera projection, text rendering and the lightweight Python renderer. It should not decide story meaning or which character speaks.

## 3. Blender adapter — `scripts/blender_scene.py`

Runs inside a local Blender process. It receives a serialized frame job from `reel.py`, creates Blender objects/materials/lights/camera, loads `.blend` character assets and renders PNG frames. It should remain a renderer adapter rather than becoming the home of story logic.

## 4. Production/orchestration layer — `scripts/reel.py`

Reads shot JSON, resolves audio duration, coordinates per-frame actor state through `anim.py`, creates frame jobs, composites captions/badges, invokes the selected renderer and assembles the final video with FFmpeg.

## 5. Episode data

An episode owns its `shots.json`, audio files and generated output. Character/environment definitions belong in the skill, not copied into every episode. Preserve original audio filenames exactly; existing projects may contain historical typos in filenames.

## Data flow

```text
Episode shots.json + audio
          |
          v
   reel.py (timeline / shot orchestration)
          |
          v
 world.py (sets / actors / poses / movement)
          |
          v
 engine.py scene representation
          |
          +----------------------+
          |                      |
          v                      v
   Python renderer       Blender adapter
          |                      |
          +----------+-----------+
                     v
          captions + badges + FFmpeg
                     |
                     v
                final reel.mp4
```

## Coordinate contract to document before expanding movement

The current world code uses `(x, y, z)` with `y` as vertical and `z` as depth; actor placement in episode JSON uses `[x, z]`. The Blender adapter maps world coordinates into Blender's `(x, z, -y)`-style axis arrangement through its `B()` conversion. Do not casually change axis order, yaw direction, or actor origin. Add explicit tests and update both renderers together if this convention changes.
