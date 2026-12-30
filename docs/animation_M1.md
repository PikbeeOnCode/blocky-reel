# Animation M1: normalized actor state

M1 adds a pure per-frame resolver in `scripts/anim.py`. `reel.build()` resolves root movement and current animation values for each actor, applies the existing speaker look-at calculation, then passes the resulting state to `world.character()` for drawing.

## Active state

- `root`: resolved world position and yaw.
- `locomotion`: `walk`, `sit`, or `stand`, with the existing walk phase.
- `upper_body`: the legacy pose name, used by the existing pose behavior.
- `legs` and `arms`: current hip and shoulder angles.
- `head`: pitch and yaw, including the existing look-at and idle motion.
- `face`: expression, eye open/closed state, and mouth level.
- `props`: current prop id and existing hand assignment where applicable.
- `bob`, `pose_ease`, and `speaking`: current procedural values needed by the drawing code.

## Reserved fields

`knee`, `elbow`, and prop `grip` are placeholders for a future articulated rig. They resolve to `None`; current renderers ignore them. M1 does not add joint pivots or alter character assets.

## Compatibility

Shot JSON is unchanged. The existing `world.character(scene, name, pos, yaw, pose, mood, t, ...)` call remains supported and resolves an equivalent state internally. Generated scene snapshots from the Phase 0.1 commit and M1 compare exactly across `shots.json`, `shots_1to5.json`, and `all_features.json` (zero output differences). The checked-in baselines for the last two inputs already differed from their Phase 0.1 output before M1; expected snapshots were not edited.

## Intentionally unchanged

M1 does not address hand attachment, model scale, distance-based walking, moving-speaker look-at, or rigid sitting legs. These are behavior changes outside the state refactor.
