# Mission 019 — KYOS Open-World Foundation & Environment Blockout

## Result

A disposable, low-poly KYOS geography blockout was built and rendered with Blender 5.3.1. It provides a first visual check of district relationships, a connected (though intentionally simple) road layout, surrounding terrain, and a day/night lighting pair. It is an environment feasibility prototype, not a production-ready town or a playable open world.

All mission outputs are under `%TEMP%\blocky-reel-mission019`. No production files were intentionally written. The repository remains on `codex/m1-actor-state` at `798cfcb4d1460c493074d94f2cc8c815cdc266aa`; the pre-existing modified `anim.py` and two untracked M2 reports remain as they were.

## What was built

- A single connected terrain grid with a mostly level central valley and rising peripheral hills.
- Faceted mountain silhouettes around the town.
- A connected set of main and branch roads, including a route beyond the town edge.
- A west-side residential area with small lanes and courtyard-like open space.
- A central market street with two rows of simple shops and a tea-stall placeholder.
- An eastern community area with an open square, timber pavilion/chautari, and water-feature placeholder.
- Reusable low-poly vegetation, street furniture, lamps, and five cameras.
- One saved scene and one shared geometry set for daytime and nighttime lighting.

The scene uses 795 objects, including 696 mesh objects, 9,039 vertices, 8,004 polygons, 10 collections, and 36 materials. Fifty-four tree objects share a mesh datablock. These counts describe the built scene, not a measure of final production complexity.

## Layout and scene organization

The map uses Blender Z-up, with town geography on X/Y. The residential district is west of the market; the market occupies the central valley; the community square branches east; and the larger roads lead toward the surrounding natural terrain. The roads and districts are intended to make this feel like one connected place rather than isolated building props. The top-down render is the best view for checking that relationship.

The scene is organized in collections for terrain, mountain silhouettes, roads, residential buildings, market, community, vegetation, street furniture, cameras, and lighting. Collections are organization only; they do not implement streaming, automatic visibility management, or gameplay navigation.

## Day and night proof

Both lighting versions render from the same saved scene geometry. Day uses sunlight and clear ambient visibility. Night uses a dark blue environment, moon/fill lighting, warm window emission, and local streetlight pools. Lighting and material emission are switched by the scratch render script; there is no timeline-driven time-of-day system.

The street views make the warm window contrast easy to inspect. The aerial views show where the lit districts sit in the geography. The night aerial is intentionally dark enough to read as night, but the outer terrain and some roads become difficult to distinguish. The daytime street camera shows the market corridor; its current framing leaves substantial open space beyond the town and would need a deliberate shot-design pass for story use.

## Performance measurements

Rendering used Blender 5.3.1, EEVEE, 32 temporal samples, ray tracing disabled, and 1280×720 output at 100% scale.

| Render | Measured Blender render time |
| --- | ---: |
| Day aerial | 4.586 s |
| Day street | 0.501 s |
| Top-down layout | 0.413 s |
| Night aerial | 0.486 s |
| Night street | 0.474 s |

Blender reported approximately 28.356 seconds for build plus all five render jobs. A separate process sampler recorded a peak working set of 989,880,320 bytes (about 944.0 MiB) across 108 samples. The wrapper did not capture a process exit code; the Blender log contains the completion marker, all five image files exist, and Blender logged `Blender quit`. These are workstation observations, not guaranteed performance on other machines.

## Reproduction

From PowerShell, with Blender 5.3.1 installed at the path below:

```powershell
$root = Join-Path $env:TEMP 'blocky-reel-mission019'
& 'D:\Program Files\blender.exe' -b --python "$root\Scripts\reproduce_blockout.py" -- $root
```

The script clears only Blender's in-memory startup scene, builds the scratch scene, saves `KYOS_BLOCKOUT.blend`, and writes five PNG renders plus `Reports\performance_metrics.json` under `$root`. It does not import or edit project assets. Running it again replaces outputs inside the Mission 019 scratch folder.

To check that the saved file opens headlessly:

```powershell
& 'D:\Program Files\blender.exe' -b "$root\KYOS_BLOCKOUT.blend" --python-expr "import bpy; print('M19_OPEN_OK', len(bpy.data.objects), len(bpy.data.collections), bpy.context.scene.camera.name if bpy.context.scene.camera else None)"
```

Observed result: `M19_OPEN_OK 795 10 Camera_Day_Aerial`, Blender 5.3.1, process exit code 0.

## Current limitations

- Geometry, signs, roads, houses, vegetation, and landmarks are blockout placeholders. There are no detailed architectural or cultural assets.
- The town is sparse. Several road branches and open areas are visually broad, and the aerial camera crops some surrounding ridge forms at the frame edges.
- No buildings have interiors; windows are surface geometry/emission only.
- The terrain and roads are static meshes. There is no road graph, collision system, character pathing, or navigation validation.
- There is no LOD system, camera-based culling, district loading, weather system, or automated day/night cycle.
- Current night visibility is strongest around the market and lamps; distant road/terrain readability needs more work.
- Existing character models are not part of this environment scene and were not modified or used as environment assets.
- Blender collections provide scene organization but do not by themselves provide game-engine-style world streaming.

## Expandable-world architecture proposal (not implemented)

For a later storytelling pipeline, keep reusable building, vegetation, road-prop, and landmark assets as separately authored modules with consistent origins, scale, materials, and metadata. Assemble those assets into district scenes or collections, then compose only the districts required by a shot. Use linked instances for repeated vegetation and props. Add camera-frustum or shot-based inclusion at the scene assembly/render layer, with explicit low-detail proxies for distant terrain and buildings. Keep interiors as separate reusable sets that can be loaded for interior shots. Model day/night and weather as controlled scene variants or render-time state, sharing geometry wherever appearance allows.

This proposal should be validated with actual shot loading and render measurements before it becomes production architecture. No automatic streaming or LOD capability is claimed here.

## Recommended next environment milestone

Review these stills for map scale, district placement, road continuity, and camera language first. If the geography is accepted, build one representative market block and one residential courtyard to a slightly higher visual standard, then stage a single short story shot with the existing characters. Use that shot to test scale, navigation clearance, lighting, and whether the town reads at character level before expanding the full district set.

## Evidence and output index

- Blender scene: `KYOS_BLOCKOUT.blend`
- Required renders: `Renders\day_aerial.png`, `Renders\day_street.png`, `Renders\night_aerial.png`, `Renders\night_street.png`, `Renders\top_down_layout.png`
- Contact sheet: `Renders\contact_sheet.jpg` (also retained in `Renders\contact_sheets\KYOS_contact_sheet.jpg`)
- Performance data: `Reports\performance_metrics.json`
- Build/render log: `Reports\blender_build_render.log`
- Blender stderr: `Reports\blender_stderr.log` (only Blender 6.0 deprecation warnings for node-enable properties)
- Memory sampling: `Reports\process_memory.json`
- Reproduction script: `Scripts\reproduce_blockout.py`
- Finalization helper for contact sheet and memory metadata: `Scripts\finalize_outputs.py`

The reproduction script SHA-256 at report time is `77719191E5659907804DEF2DF6B31C33201C5628BEE91E83998583EBE174153D`.

## Capability status

| Status | Evidence |
| --- | --- |
| Implemented | Connected geographic blockout, district placeholders, five cameras, shared day/night geometry, scratch render script. |
| Tested | Five real 1280×720 Blender renders; saved `.blend` reopened headlessly in Blender 5.3.1; object counts and process/render timings recorded. |
| Proposed | Modular asset library, reusable district scenes, shot-based visibility, explicit LOD proxies, separate interiors, controlled weather/time variants. |
| Not implemented | Production environment integration, world streaming, gameplay navigation, interiors, weather, animated time-of-day, detailed final assets. |
