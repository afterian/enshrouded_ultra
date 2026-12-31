"""Start a clean Blender worker. Usable from Python or a live Blender MCP connection."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
PROBE = """
import bpy, json, os, tempfile
from pathlib import Path
if not bpy.app.background or bpy.data.filepath:
    raise RuntimeError("Expected a fresh background scene")
with tempfile.TemporaryDirectory() as directory:
    path = Path(directory)/'probe.glb'
    status = bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB')
    if 'FINISHED' not in status or path.read_bytes()[:4] != b'glTF':
        raise RuntimeError('GLB export failed')
    print('ULTRA_OK=' + json.dumps(dict(version=bpy.app.version_string,
          pid=os.getpid(), binary=bpy.app.binary_path, glb_bytes=path.stat().st_size)))
"""


def binary():
    # The connected app knows its path even when the MCP server has no PATH entry.
    app = getattr(sys.modules.get("bpy"), "app", None)
    if app and app.binary_path:
        return Path(app.binary_path).resolve(strict=True)
    for key in ("ULTRA_BLENDER", "BLENDER_PATH"):
        if value := os.environ.get(key):
            candidate = Path(value.strip('"'))
            if not candidate.is_absolute() or not candidate.is_file():
                raise FileNotFoundError(f"Set {key} to the full Blender executable path")
            return candidate
    if os.name == "nt":
        folder = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Blender Foundation"
        exact = folder / "Blender 5.2" / "blender.exe"
        if exact.is_file():
            return exact
        for exe in sorted(folder.glob("Blender */blender.exe"), reverse=True):
            if exe.is_file():
                return exe
    found = shutil.which("blender")
    if not found:
        raise FileNotFoundError("Set ULTRA_BLENDER to the full path to Blender")
    return Path(found).resolve(strict=True)


def command():
    return [str(binary()), "--background", "--factory-startup", "--disable-autoexec",
            "--python-exit-code", "1"]


def options():
    return dict(cwd=str(ROOT), stdin=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def check():
    job = subprocess.run(command() + ["--python-expr", PROBE], **options(),
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         timeout=20, text=True, errors="replace")
    for line in job.stdout.splitlines():
        if line.startswith("ULTRA_OK=") and job.returncode == 0:
            return json.loads(line.split("=", 1)[1])
    raise RuntimeError(job.stdout[-2000:])


def start(script, *args):
    """Run a reviewed project art script in a fresh process. Keep MCP responsive."""
    source = (ROOT / script).resolve(strict=True)
    if (source.suffix != ".py" or not source.is_file() or
            not any(parent in source.parents for parent in (ROOT / "art", ROOT / "tools/art"))):
        raise ValueError("Expected an art/*.py or tools/art/*.py project script")
    if source == Path(__file__).resolve():
        raise ValueError("Cannot launch this helper as its own job")
    # Logs stay on the local PC. No writes to the interactive scene.
    folder = Path(tempfile.mkdtemp(prefix="UltraBlender-"))
    log = folder / "blender.log"
    with log.open("xb") as handle:
        job = subprocess.Popen(command() + ["--python", str(source), "--", *args],
                               **options(), stdout=handle, stderr=subprocess.STDOUT)
    return job, log


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("script", nargs="?")
    parser.add_argument("args", nargs=argparse.REMAINDER)
    params = parser.parse_args()
    if params.script:
        job, log = start(params.script, *params.args)
        print(log, flush=True)
        sys.exit(job.wait())
    print(json.dumps(check(), indent=2))
