# Future Blender MCP integration — design only

**Status: NOT IMPLEMENTED.** The current skill invokes a local Blender executable with `blender -b ... -P scripts/blender_scene.py`. It does not connect to Blender through MCP, and it must not tell users that it does.

## Why consider MCP?

MCP may be useful when an agent needs to inspect or manipulate an open Blender session interactively: inspect collections/objects, adjust a scene, preview a camera, or ask Blender to perform a focused operation. It is not automatically better for deterministic batch rendering.

## Keep two execution paths

- **Batch path (existing, required):** shot JSON → serialized frame job → local Blender background process → PNG frames. This is reproducible, scriptable and suitable for rendering many frames.
- **Interactive path (future, optional):** agent → MCP tool → running Blender session. This can support scene inspection, setup/debugging and artist-in-the-loop changes.

Do not replace the batch path with MCP. The skill must remain usable when Blender MCP is absent or disconnected.

## Candidate MCP capabilities

Only add tools that the selected MCP server actually exposes. Potential operations to map are:

1. Check connection and Blender version.
2. Inspect current scene, collections, objects and active camera.
3. Import/link a character or environment asset.
4. Set or inspect object transforms and animation actions.
5. Configure camera, lights and render settings.
6. Render a single preview frame or a short preview range.
7. Return a clear error when the Blender session is unavailable.

These are requirements to evaluate, not claims about an existing server's API.

## Adapter contract

If MCP is adopted, isolate it behind a new adapter, for example `scripts/blender_mcp_adapter.py`. The adapter should:

- expose project-level operations, not arbitrary free-form code execution;
- accept validated, typed scene/preview requests;
- use stable object/collection names and avoid relying on Blender's auto-suffixed names;
- report connection state, Blender version, operation status and errors;
- never silently claim a render succeeded without a returned output path/result;
- keep the current local CLI renderer as the fallback;
- avoid making MCP mandatory for ordinary episode rendering.

## Decision gate before implementation

Choose the exact MCP server/extension and verify its maintained documentation, supported Blender versions, installation steps, tool schemas, security model and whether it supports background/headless Blender. Then build a tiny proof of concept: connect, inspect a scene, move one test object, render one preview, and disconnect. Do not wire it into `reel.py` until that proof is reliable.

## Non-goals for the first MCP pass

- Rewriting the animation engine.
- Replacing shot JSON as the source of truth.
- Moving all rendering into an interactive session.
- Giving an agent unrestricted access to arbitrary Blender Python execution.
