# Development status — 29 December 2026

## Current baseline

- Python scene construction and flat rendering are implemented.
- An optional local Blender background renderer is implemented.
- Existing `.blend` character assets are present for Krish, Priya and Putali.
- Shot timing is driven by supplied audio files; Devanagari captions and number badges are composited by the Python pipeline.
- The sample episode contains five shots and references its own `audio/` directory.
- Town/environment design and character movement are actively being developed by the project owner.

## Protected areas

Until the project owner says otherwise, treat these as active/in-progress and do not replace or broadly refactor them:

1. `scripts/world.py` — town, environment, character placement and movement behavior.
2. `scripts/engine.py` — geometry and flat rendering primitives.
3. `scripts/blender_scene.py` — local Blender scene construction and rendering.
4. Existing `.blend` character files and episode shot files.

A proposed change to these files should be isolated, explained, and tested against the current episode before it is accepted.

## Work added in this maintenance pass

- Added this status/ownership document so future coding agents know what is active work.
- Added a read-only `scripts/doctor.py` preflight utility. It checks Python dependencies, FFmpeg availability, optional Blender availability, model assets, shot JSON parsing and referenced audio files. It does not modify project files.
- Added an explicit future integration boundary for Blender MCP. No MCP package, server, bridge or connection is installed or claimed by this skill.

## Suggested order after town and movement stabilize

1. Lock down the coordinate conventions and actor movement contract.
2. Add a small regression scene covering each existing set and movement type.
3. Improve character animation transitions and action timing without changing character identity/model assets.
4. Improve camera blocking and continuity between adjacent shots.
5. Add production-level audio mixing and sound-effect tracks.
6. Design optional Blender MCP integration only after deciding which Blender operations genuinely need remote control.

## Definition of done for engine changes

- Existing sample episode still passes `doctor.py` and `reel.py check`.
- Stills are generated and visually inspected at start, middle and end of each affected shot.
- Flat rendering remains usable without Blender.
- Local Blender rendering remains usable when Blender is installed.
- No generated media, character assets or user audio are deleted as cleanup.
