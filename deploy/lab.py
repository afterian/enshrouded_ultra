"""Stage a separate client and cook two builds there. Does not start the game or change Steam."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

if __package__:
    from .phase1 import PROJECT, ROOT, exercise
    from . import ultra
else:
    from phase1 import PROJECT, ROOT, exercise
    import ultra

LAB = ROOT / '.lab'


def stage(source):
    source = source.resolve(strict=True)
    if source.is_relative_to(ROOT) or ROOT.is_relative_to(source):
        raise ValueError('Source and lab must be separate.')
    if any((source / x).exists() for x in ('dinput8.dll', 'kiln', 'mods')):
        raise ValueError('Expected an unmodified Steam client.')
    app = source.parent.parent / 'appmanifest_1203620.acf'
    info = app.read_text(encoding='utf-8')
    build = re.search(r'"buildid"\s+"([0-9]+)"', info, re.I)
    if not build or not re.search(r'"StateFlags"\s+"4"', info):
        raise ValueError('No complete Steam build detected.')
    exe = source / 'enshrouded.exe'
    if not exe.is_file() or not (source/'enshrouded.kfc').is_file():
        raise ValueError('Missing client or archive.')
    files = []
    for path in source.rglob('*'):
        if path.is_symlink() or path.is_junction():
            raise ValueError(f'Unexpected link {path}')
        if path.is_file() and not any(part.casefold() in ('savegame', 'savedgames', 'logs', 'crashdumps')
                                      for part in path.relative_to(source).parts):
            files.append(path)
    if shutil.disk_usage(ROOT).free < sum(p.stat().st_size for p in files) + 3 * 1024**3:
        raise RuntimeError("Not enough room for an independent client copy.")
    LAB.mkdir(exist_ok=False)
    client = LAB/'client'
    for file in files:
        dst = client/file.relative_to(source)
        dst.parent.mkdir(exist_ok=True, parents=True)
        shutil.copy2(file, dst)
    if app.read_text(encoding='utf-8') != info:
        raise RuntimeError('Steam changed the install during staging. Discard this lab.')
    record = dict(build=build[1], exe=hashlib.sha256(exe.read_bytes()).hexdigest(), kiln=ultra.KILN)
    (LAB/'client.json').write_text(json.dumps(record, indent=2), encoding='utf-8')
    ultra.HOME = LAB
    ultra.ensure_runtime(client, steam_build=record["build"])
    print('Staged', record)


def cook_and_install(which, number):
    client = LAB/'client'
    if LAB.is_symlink() or LAB.is_junction() or client.resolve() != client:
        raise ValueError("Expected an isolated lab")
    record = json.loads((LAB/'client.json').read_bytes())
    if (record['exe'] != hashlib.sha256((client/'enshrouded.exe').read_bytes()).hexdigest()
            or record['kiln'] != ultra.KILN or not (client/'kiln/kiln-core.dll').is_file()):
        raise ValueError("Invalid lab or version")
    ultra.HOME = LAB
    if which == 'first':
        # Authoring cook writes portable material definitions and the asset
        # index. The SDK excludes all private game-derived cooked files.
        subprocess.run(['kiln', 'cook', str(PROJECT), '--game', str(client), '--force'], check=True)
        subprocess.run(['kiln', 'lint', str(PROJECT)], check=True)
        if not (PROJECT/'assets/assets.json').exists() or not list((PROJECT/'blocks').glob('*.materials.json')):
            raise RuntimeError('Authoring cook incomplete')
        exercise(number)
    feed = ROOT/'build/phase1'/which
    target = client/'kiln/mods'/ultra.PACKAGE
    if which == 'second' and (not target.exists() or
            target.read_bytes() != (feed.parent/'first'/ultra.PACKAGE).read_bytes()):
        raise RuntimeError('Install and test the first build before updating.')
    ultra.update(client, feed.as_uri()+'/')
    subprocess.run(['kiln', 'cook', str(target), '--game', str(client), '--force'], check=True)
    subprocess.run(['kiln', 'cook', str(target), '--game', str(client), '--check'], check=True)
    print('Cook complete. No game launched. See docs/phase1.md for save isolation.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['stage', 'first', 'second'])
    parser.add_argument('--client', type=Path)
    parser.add_argument('--number', type=int, default=1)
    args = parser.parse_args()
    if args.action == 'stage':
        stage(args.client or ultra.find_game(ultra.steam_root()))
    else:
        cook_and_install(args.action, args.number)
