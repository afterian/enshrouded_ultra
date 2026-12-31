"""Package a development build using Kiln's own SDK and exercise the real updater."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile

if __package__:
    from . import ultra
else:
    import ultra

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / 'src/Ultra'


def build(number, destination):
    version = f'0.2.0-preview.{int(number)}'
    destination.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        subprocess.run(['dotnet', 'build', 'Ultra.csproj', '-c', 'Release', '-t:KilnPack',
                        f'-p:Version={version}', f'-p:KilnPackageOutputPath={work}'],
                       cwd=PROJECT, check=True)
        source = Path(work) / f'enshrouded-ultra-{version}.kiln'
        with ZipFile(source) as z:
            manifest = json.loads(z.read("kiln.mod.json"))
            if (manifest["id"], manifest["version"], manifest["side"], manifest["clients"]) != (
                    'enshrouded-ultra', version, 'both', 'mod'):
                raise ValueError(manifest)
            for name in ['Ultra.dll', 'blocks/forestry.json', 'assets/cook.json',
                         'assets/src/press.glb', 'assets/src/press-far.glb',
                         'icons/press.png', 'icons/amber.png']:
                if not z.getinfo(name).file_size:
                    raise ValueError(name)
            if any(n.startswith('assets/cooked/') or n.lower().endswith(('.blob', '.exe'))
                   or n.lower().startswith('kiln.') and n.endswith('.dll') for n in z.namelist()):
                raise ValueError("Private cook outputs or runtime in package")
        package = destination / ultra.PACKAGE
        shutil.copyfile(source, package)
    metadata = dict(version=version, sha256=hashlib.sha256(package.read_bytes()).hexdigest(),
                    size=package.stat().st_size)
    (destination/'latest.json').write_text(json.dumps(metadata, indent=2)+'\n', encoding='utf-8')
    print(metadata)


def exercise(number, artifacts=None):
    with tempfile.TemporaryDirectory() as scratch:
        tmp = Path(scratch)
        a, b, game = tmp/'first', tmp/'second', tmp/'game'
        if artifacts is None:
            build(number, a)
            build(number + 1, b)
        else:
            a, b = artifacts/'first', artifacts/'second'
            print('Checking shared package:', json.loads((b/'latest.json').read_bytes()))
        original_home = ultra.HOME
        try:
            ultra.HOME = tmp
            target = game/'kiln/mods'/ultra.PACKAGE
            marker = game/'kiln/data/enshrouded-ultra/test-marker'
            marker.parent.mkdir(parents=True)
            marker.write_bytes(b'untouched')
            for feed in (a, b, b):
                ultra.update(game, feed.as_uri()+'/')
                if target.read_bytes() != (feed/ultra.PACKAGE).read_bytes():
                    raise ValueError("Installed package mismatch")
            if target.with_suffix('.kiln.bak').read_bytes() != (a/ultra.PACKAGE).read_bytes():
                raise ValueError("Rollback copy mismatch")
            if marker.read_bytes() != b'untouched':
                raise ValueError("Package update changed data directory")
            print("PASS two SDK builds, install, update, no-op and backup. No game was launched.")
        finally:
            ultra.HOME = original_home
        if artifacts is not None:
            return
        for src in (a, b):
            shutil.copytree(src, ROOT/'build/phase1'/src.name, dirs_exist_ok=True)


if __name__ == '__main__':
    if sys.argv[1:2] == ['--verify-feed']:
        exercise(None, Path(sys.argv[2]).resolve())
    else:
        exercise(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
