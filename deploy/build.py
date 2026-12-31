"""Produce one deterministic Kiln package from the public mod directory."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "enshrouded-ultra.kiln"


def build(source, output, number):
    if not re.fullmatch(r"0|[1-9][0-9]*", number):
        raise ValueError("Expected a numeric build number")
    manifest = json.loads((source / "kiln.mod.json").read_bytes())
    if manifest["id"] != PACKAGE[:-5]:
        raise ValueError("Keep the public package ID stable")
    version = manifest["version"] + "-preview." + number
    manifest["version"] = version
    output.mkdir(parents=True, exist_ok=True)
    path = output / PACKAGE
    seen = set()
    with ZipFile(path, "w") as archive:
        for file in sorted(source.rglob("*")):
            if file.is_symlink():
                raise ValueError(f"Unexpected link {file}")
            if file.is_dir():
                continue
            key = file.relative_to(source).as_posix()
            if key.casefold() in seen or any(x.startswith(".") for x in key.split("/")):
                raise ValueError(f"Duplicate or hidden file {key}")
            seen.add(key.casefold())
            data = file.read_bytes()
            if key.endswith(".json"):
                json.loads(data)
            if key == "kiln.mod.json":
                data = json.dumps(manifest, indent=2).encode()
            archive.writestr(ZipInfo(key), data, compress_type=ZIP_DEFLATED)
    if path.stat().st_size >= 2**31:
        raise ValueError("Package exceeds GitHub's per-file limit")
    with path.open("rb") as stream:
        digest = sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    info = {"version": version, "sha256": digest.hexdigest(), "size": path.stat().st_size}
    (output / "latest.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
    return info


if __name__ == "__main__":
    print(build(ROOT / "mod", ROOT / "dist", sys.argv[1] if len(sys.argv) > 1 else "0"))
