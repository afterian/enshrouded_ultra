# Enshrouded Ultra

## Blender in new sessions

- For live work, read the Blender MCP scene path and unsaved flag first. Confirm the scene belongs to this task. Keep unrelated scenes untouched.
- For exports, batch imports, scratch files and renders, use a separate factory-startup background worker. Never create a seed scene with bpy.data.libraries.write on the live session. That operation crashed Blender 5.2 while copying a view layer.
- Start with `python tools/art/blender_job.py` from this repository. The probe must report a Blender version, child PID and a nonempty GLB. Use `python tools/art/blender_job.py art/export.py` when the station source is checked out.
- When the project shell is unavailable but Blender MCP is connected, run the same helper from Blender with the [documented MCP call](docs/art/blender-workflow.md). It uses bpy.app.binary_path. Check for an existing job before retrying after a timeout.
- A background MCP error about finding 'blender' means the connector cannot locate its executable. Test the helper independently. A project shell setup error happens before Blender starts.
- Keep local review scenes, game-derived files and recovery files out of Git. Check project instructions and the current branch before publishing.
