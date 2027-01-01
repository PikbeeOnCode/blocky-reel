# Blocky Reel project handoff

**Prepared:** 2027-01-01
**Purpose:** Git-based context for Claude joining the Blocky Reel development team.
**Scope:** Documentation and Git handoff. This document records the inspected state and does not authorize production implementation.

## Project vision

Blocky Reel is a Python-driven production workflow for vertical 9:16 Nepali story reels. It draws blocky characters and environments, aligns shots to owner-provided voice files, and composites Devanagari captions and number badges. A local Blender background renderer is an optional path for more dimensional lighting and the existing character models. The longer-term goal is a reusable, reliable story-production system with expressive characters and recognizable, reusable places while keeping the current visual identity and practical render workflow.

The current repository is a reel-making pipeline, not a game engine. The KYOS open-world work described below is scratch environment exploration; streaming, navigation, and game-world behavior are not established production capabilities.

## Production architecture and current environment

### Implemented production pipeline

- The skill project lives under `.agents/skills/blocky-reel/`. Its Python modules construct scenes and provide a flat renderer; a local Blender background adapter is optional.
- Episode inputs are shot JSON plus supplied audio. Audio duration drives shot timing. Python produces frames and composites captions/badges; FFmpeg is used by the render workflow for video/audio assembly.
- Characters and sets are defined by the Python world data/functions. Existing Blender models are `krish.blend`, `putali.blend`, and `priya.blend` under `.agents/skills/blocky-reel/assets/models/`; they are separate from the flat box/decal representation.
- Blender is invoked locally in background mode. Blender MCP is not connected or implemented.
- The project skill documents dependency setup in `requirements.txt` and the read-only preflight in `scripts/doctor.py`. The requirements list `pillow`, `uharfbuzz`, `freetype-py`, and `imageio-ffmpeg`.

### Observed machine environment

Mission 015–020 scratch reports identify Blender **5.3.1**, build `6dba84d904e6`, at `D:\Program Files\blender.exe`. The M019 and M020 environment renders used EEVEE, 32 samples, ray tracing off, and 1280×720. These are observed local settings, not a portable dependency lock. The current shell resolves `python` to the Windows Apps launcher; a Python version was not verified in this audit. Scratch reports used separate local Python installs for packaging, so do not assume their absolute paths exist on another machine.

## Team roles

- **GPT:** technical lead; architecture direction and review.
- **Codex:** implementation and verification within authorized scope; preserve existing work and report evidence/limits.
- **Claude:** independent engineering review and implementation support; review evidence before treating an experiment as production architecture.
- **Antigravity:** focused independent visual QA, especially review of rendered character/environment evidence.
- **Owner:** final creative decisions and approval of production direction.

These are the requested collaboration roles, not automated permission grants. Existing project preservation rules still apply.

## Git branch and repository state

At audit start, the repository was on `codex/m1-actor-state`, HEAD `798cfcb4d1460c493074d94f2cc8c815cdc266aa` (`Accept M1 snapshots and add M2 rig inventory`), one commit ahead of `origin/codex/m1-actor-state`. `main` and `origin/main` pointed to `6b4f7e4` at that observation. No fetch was performed, so remote freshness was not revalidated.

Pre-existing work at audit start:

- Modified: `.agents/skills/blocky-reel/scripts/anim.py`.
- Untracked: `M2_ANIMATION_ARCHITECTURE_SPIKE_PLAN.md`.
- Untracked: `M2_VARIANT_COMPATIBILITY_REPORT.md`.

Those files were not used as handoff staging targets and must remain intact. `M2_CHARACTER_RIG_INVENTORY.md` is already tracked. The handoff branch is `codex/claude-handoff-2027-01-01`, created from the audited HEAD above. The only intended additions on that branch are this handoff and the listed Mission 019 evidence files.

## M1 actor-state architecture

**Implemented:** M1 adds a pure per-frame actor-state resolver in `.agents/skills/blocky-reel/scripts/anim.py`. `reel.build()` in the skill project resolves root position/yaw, locomotion, pose, limb angles, head, face, props, bob/easing, and speaking state, then passes state to the drawing path. Shot JSON remains unchanged. The legacy `world.character(...)` call remains supported.

**Verified in the tracked M1 documentation:** snapshots compare exactly against the Phase 0.1 output for `shots.json`, `shots_1to5.json`, and `all_features.json` (zero output differences). Existing checked-in baselines for the latter two already differed from Phase 0.1 before M1; they were not edited to mask that.

**Limitations:** `knee`, `elbow`, and prop `grip` are reserved placeholders resolving to `None`; current renderers ignore them. M1 does not add articulated pivots or change character assets. Hand attachment, model-scale mismatch, distance-based walking, moving-speaker look-at, and rigid sitting legs remain unresolved. M1 is a state refactor, not a motion-quality solution.

## Missions 015–020

The original reports for 015, 017, and 018 were found under `%TEMP%` and read for this summary. Mission 016 was not found in the searched temporary project folders. No Mission 016 result is inferred or fabricated.

### Mission 015 — architecture comparison

**Experimentally tested, scratch only:** compared procedural Empty controls (A), sparse Blender Actions/NLA over Empty controls (B), and a shared-armature/Actions fixture (C1) on disposable Krish and Putali copies. All three showed readable direction and arm/leg opposition and deterministic shuffled-frame evaluation in the fixture. All three failed planted walking contact and had sit/stand floor penetration. C1 produced a torso lean, not a grounded crouch. B demonstrated repeated sparse Action timing and same-channel interruption. No production winner was selected; the report says independent Antigravity review was pending. This does not approve Actions, NLA, or armatures as production architecture.

### Mission 016 — unavailable evidence

**Not established:** no report or result was located. Keep this gap visible until the owner or team supplies the report.

### Mission 017 — articulated rig feasibility

**Experimentally tested, scratch only:** a disposable two-link leg/knee and foot-target setup measured near-zero stance drift and floor penetration within its tolerance; sequential versus shuffled evaluation matched. It showed knee bending and a lowered pelvis. It did not establish stool/seat contact, natural finished gait, full Action-driven animation, or skirt clearance. Putali's skirt/leg overlap remained, motion was mechanical, and the root paths were short. The report explicitly treats this as feasibility evidence, not production readiness or an architecture decision.

### Mission 018 — character design audit

**Experimentally tested, read-only audit:** neutral diagnostic renders and geometry/hierarchy inspection of existing Krish and Putali assets. The report recommends preserving their recognizable heads, palettes, and costume identities while selectively improving hands/joint transitions and testing skirt clearance. It finds mitten-like hands, no elbow/wrist/finger/knee/ankle controls, and a rigid Putali skirt. Its hybrid blocky-cartoon direction and hand/forearm comparisons are recommendations, not approved redesigns. No production asset was edited.

### Mission 019 — KYOS environment blockout

**Experimentally tested, scratch only; report and metrics preserved in Git:** a connected low-poly valley/town blockout with west residential, central market, east community area, road branches, surrounding hills, vegetation, street furniture, five cameras, and shared day/night geometry. Blender reopened the saved scene headlessly; five 1280×720 EEVEE renders were produced. This is a feasibility blockout, not a production town, playable world, or approved visual design.

Measured scene: 795 objects (696 meshes), 9,039 vertices, 8,004 polygons, 10 collections, 36 materials; five measured render times were 4.586 s, 0.501 s, 0.413 s, 0.486 s, and 0.474 s. Build plus renders took about 28.356 s. The sampled peak working set was 989,880,320 bytes (~944.0 MiB, 108 samples). The wrapper did not capture an exit code; the log completion marker, all five images, and Blender quit marker were present. These are one-workstation observations.

Persistent evidence: [`MISSION019_KYOS_ENVIRONMENT_REPORT.md`](reports/MISSION019_KYOS_ENVIRONMENT_REPORT.md), [`MISSION019_performance_metrics.json`](reports/MISSION019_performance_metrics.json), [`MISSION019_process_memory.json`](reports/MISSION019_process_memory.json), and [`MISSION019_contact_sheet.jpg`](reports/MISSION019_contact_sheet.jpg). The original `%TEMP%\blocky-reel-mission019` scratch directory was left intact. The `.blend`, five source renders, scripts, and logs were not copied into Git.

The report's modular assets, district scenes, shot-based inclusion/LOD, interiors, and controlled weather/time variants are **proposed**, not implemented architecture.

### Mission 020 — newer scratch environment result

A Mission 020 report was present in the IDE context and scratch folder. It records a disposable expansion of the M019 copy with layered ridges, a river, and a bridge, plus six renders and local performance measurements. It remains a scratch visual blockout; it is not in this repository handoff and is not production integration. This updates the schedule: “mountains, river and bridge” has scratch evidence already, while review/acceptance and any production integration remain open. Do not imply streaming, collision, navigation, hydrology, moving water, weather, or timeline-driven day/night are implemented.

## Current characters and movement-quality problems

**Implemented:** three checked-in `.blend` character assets and their model-building scripts; the current Blender adapter expects named root/head/arm/leg controls and expression groups. The rig inventory and variant report state that the inspected assets have no armatures, Actions, shape keys, constraints, or independent elbow/knee/wrist/neck controls. Expression groups are visibility-switched assemblies. The flat renderer is a separate representation and does not consume the Blender hierarchy.

**Observed limitations:** coarse single-pivot limb movement; rigid legs in sitting; blunt mitten-like hand silhouettes; no wrist/finger articulation; Putali's rigid skirt can overlap bent legs; props are not reliably attached to hands; walking is time-based and can slide; speaker look-at uses the start position. Mission 015's three approaches did not solve planted contact. Mission 017 improved stance measurements in a separate disposable rig but left skirt, naturalness, and seat-contact questions open. These experiments do not silently amend M1 or the production rig.

## Next work and status labels

- **Implemented:** M1 actor-state refactor; existing Python/Blender rendering paths; M019 and M020 scratch prototypes only.
- **Experimentally tested:** M015 A/B/C1 comparison; M017 articulated feasibility fixture; M018 character audit; M019 blockout; M020 ridges/river/bridge blockout.
- **Proposed:** decide whether to run a targeted character/rig comparison after independent review; explore a character population system; improve articulation; develop reusable environment assets; explore day/night and weather controls. These require evidence and owner/technical-lead direction before becoming architecture.
- **Not approved:** production adoption of M015 A, B, or C1; wholesale character redesign; importing either KYOS scratch scene into production; streaming/LOD architecture.
- **Not implemented:** production M020 environment integration; character population; new production articulation; reusable environment asset library; weather system; automated/timeline-driven day/night; gameplay navigation/collision/world streaming.

The next environment task should begin with review of M020's existing ridge/river/bridge blockout, then an owner decision on whether it merits a production-safe integration plan. It should not be described as an unbuilt Mission 020 prototype.

## Performance constraints and preservation rules

- M019's 795-object scene used about 944 MiB peak sampled working set. M020's scratch report records about 1,088 MiB. M015's C1 scratch run recorded about 2.21 GB and roughly 4.10 s/frame versus about 0.47 s/frame for A/B; the report cautions that C1 wall time is an uncontrolled local observation. Treat all as single-run measurements, not budgets or cross-machine benchmarks.
- Keep flat rendering usable without Blender; Blender remains optional and local. Do not claim Blender MCP exists.
- Until the owner says otherwise, protect `scripts/world.py`, `scripts/engine.py`, `scripts/blender_scene.py`, existing `.blend` assets, and episode shot files from replacement or broad refactors. Isolate changes, explain them, and preserve current behavior/evidence.
- Never overwrite or discard pre-existing work. Keep scratch experiments disposable and separate from production assets. Do not update snapshots to make a new experiment pass. Preserve original proportions and character identity unless the owner approves a design change.
- Distinguish measured results, visual judgments, proposals, and untested claims. Recheck relevant shots and inspect rendered frames before claiming a visual or motion fix.

## Evidence locations

- `DEVELOPMENT_STATUS.md` — baseline, protected areas, and change expectations.
- `docs/animation_M0.md`, `docs/animation_M1.md` — animation architecture history and M1 behavior.
- `M2_CHARACTER_RIG_INVENTORY.md` — tracked model hierarchy inventory.
- `M2_VARIANT_COMPATIBILITY_REPORT.md` and `M2_ANIMATION_ARCHITECTURE_SPIKE_PLAN.md` — pre-existing untracked reports/proposal at audit start; inspect their working-tree status before using them as durable Git context.
- `docs/reports/` — persisted Mission 019 report, metrics, memory record, and compact contact sheet.
- `%TEMP%\blocky-reel-mission015`, `mission017`, `mission018`, and `mission020` — original scratch evidence. Mission 019 scratch files also remain untouched.
