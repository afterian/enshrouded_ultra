# Running Blender for Enshrouded Ultra

## Pick the right process

Use live Blender MCP for reading the current scene or editing the intended review file. Start with the scene path, current mode and dirty flag. Never clear or replace a working scene to start a batch job. A connected add-on and a background executable are separate capabilities.

Run the following from the project root with Python 3.10+ for a clean worker. Blender can be closed. The first command makes a temporary GLB from the factory scene, validates its header and removes the temporary directory. The second command runs the station exporter when that source exists.

```powershell
python tools/art/blender_job.py
python tools/art/blender_job.py art/export.py
```

The worker uses the connected Blender's executable when called inside Blender. Outside Blender it checks ULTRA_BLENDER, then BLENDER_PATH, the standard Blender 5.2 Windows location, other Windows installs, and PATH. Each job has a new process, factory settings, disabled automatic script execution and an explicit Python error exit code. Only run reviewed project scripts. A separate process protects the current scene, but a script can still write files.

## Blender MCP when the project shell cannot start

Run this through the live Blender Python API. The absolute project path works even if the current scene is unnamed or lives in another project.

```python
import runpy
worker = runpy.run_path("E:/Projects/enshrouded_ultrapack/tools/art/blender_job.py")
result = worker["check"]()
```

For a longer task, launch once and return the log path. Only use a script that exists in the checkout. Do not block the UI waiting for a render.

```python
import runpy, bpy
worker = runpy.run_path("E:/Projects/enshrouded_ultrapack/tools/art/blender_job.py")
job, log = worker["start"]("art/export.py")
bpy.app.driver_namespace["ultra_job_" + str(job.pid)] = job
result = {"pid": job.pid, "log": str(log)}
```

Use the reported PID in a later call to inspect the job. A null exit code means it is running. Verify the files and log after exit code zero. If the live scene was changed or reopened, the job handle may have gone away. Check the job log before starting another instance.

```python
import bpy
job = bpy.app.driver_namespace.get("ultra_job_" + str(pid))  # set pid from the launch result
result = {"exit": job.poll()} if job else {"state": "check log"}
```

## Troubleshooting

| Symptom | Action |
| --- | --- |
| Live socket unavailable | Start Blender with its MCP add-on enabled for interactive work. For a batch job use the Python helper directly. |
| Background MCP cannot find blender | Configure BLENDER_PATH for the process that starts the MCP server, then restart that server. This PC uses `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe`. Setting it only inside the GUI will not configure an already-running connector. The project worker works independently. |
| Windows command setup fails before execution | Use the live MCP call above when connected. Report this separately from a Blender executable or scene failure. |
| Blender disappears during a request | Preserve the crash report and available autosave before retrying. Avoid scene library writes on the live instance. Open recovery copies only in a separate process. |
| No shell and no live MCP connection | Neither entry point is available. Restore one of them before starting a local job. |
