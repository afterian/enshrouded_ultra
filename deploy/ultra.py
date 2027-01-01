"""Enshrouded Ultra installer and Steam launch wrapper. Python 3.9+ on Deck."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
from http.client import IncompleteRead
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from zipfile import ZipFile

WINDOWS = sys.platform == "win32"
FROZEN = getattr(sys, "frozen", False)
HOME = Path(os.environ["LOCALAPPDATA"]) / "EnshroudedUltra" if WINDOWS else Path.home() / ".local/share/enshrouded-ultra"
FEED = "https://github.com/afterian/enshrouded_ultra/releases/download/test-latest/"
PACKAGE = "enshrouded-ultra.kiln"
PROFILE = "enshrouded-ultra"
KILN = "0.2.0-dev.33.47"
KILN_RELEASE = f"https://github.com/Kiln-Team/kiln/releases/download/v{KILN}/"
KILN_MIRROR = f"https://frostdev.io/kiln/downloads/{KILN}/runtime/"
BUNDLE = f"kiln-runtime-{KILN}.zip"
CTL = "kilnctl.exe" if WINDOWS else "kilnctl"
ASSETS = {
    BUNDLE: BUNDLE,
    "kilnctl.exe": f"kilnctl-{KILN}-windows-x86_64.exe",
    "kilnctl": f"kilnctl-{KILN}-linux-x86_64",
}
CHECKSUMS = {
    "kilnctl.exe": "5303bbfd7f47c27aaf1c63eb5238b8e71dc78ea164b2fc518b29515afd5186ac",
    "kilnctl": "2483bfdf1f5fbcd388a871e108cafcd8e8d9e356bf046a78dcff88884e00b9bd",
    BUNDLE: "ed9d1b81000f85de4d6e0b2e2947f64299661317b9b77632b86bb90bb88af9c9",
}


def log(message):
    print(message, flush=True)
    try:
        path = HOME / "update.log"
        if path.exists() and path.stat().st_size > 256000:
            path.replace(HOME / "previous.log")
        with path.open("a", encoding="utf-8") as file:
            print(time.strftime("%Y-%m-%d %H:%M:%S"), message, file=file)
    except OSError:
        pass


def download(url, path, expected, size=None):
    digest = hashlib.sha256()
    request = Request(url, headers={"User-Agent": "EnshroudedUltra/1.0 (+https://github.com/afterian/enshrouded_ultra)"})
    with urlopen(request, timeout=25) as response, path.open("xb") as output:
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            if output.tell() + len(chunk) > (size or 512 * 1024**2):
                raise ValueError("Oversize download")
            output.write(chunk)
            digest.update(chunk)
    if (size and path.stat().st_size != size) or digest.hexdigest() != expected:
        raise ValueError("Download failed size or SHA-256 check")


def download_kiln(path, *, github_only=False):
    name = path.name
    sources = [("GitHub", KILN_RELEASE + ASSETS[name])]
    if not github_only:
        sources.append(("frostdev.io", KILN_MIRROR + name))
    errors = []
    for source, url in sources:
        log(f"Downloading {name} from {source}...")
        try:
            download(url, path, CHECKSUMS[name])
            return
        except (URLError, TimeoutError, ConnectionError, IncompleteRead) as error:
            # A broken connection can leave an incomplete file in our private staging folder.
            if isinstance(error, HTTPError):
                error.close()
            path.unlink(missing_ok=True)
            errors.append(f"{source}: {error}")
            log(f"{name} download failed on {source}: {error}")
    raise RuntimeError(f"Cannot download {name} ({' / '.join(errors)})")


def verified_runtime(directory, *, github_only=False):
    bundle = directory / BUNDLE
    tool = directory / CTL
    for path in (bundle, tool):
        download_kiln(path, github_only=github_only)
    tool.chmod(0o700)
    subprocess.run([str(tool), "bundle", "verify", str(bundle)], check=True)
    return tool, bundle


def ensure_runtime(game):
    if (game / "kiln/.install.changing").exists():
        raise RuntimeError("Repair the interrupted Kiln installation first.")
    proxy = game / "dinput8.dll"
    core = game / "kiln/kiln-core.dll"
    if proxy.is_file() and core.is_file():
        log("Using existing Kiln installation.")
        return
    if proxy.exists() or core.exists():
        raise RuntimeError("Another loader or partial Kiln install found. Resolve it with Kiln first.")
    log(f"Installing Kiln {KILN}. Downloading about 180 MB...")
    with tempfile.TemporaryDirectory(dir=HOME) as tmp:
        tool, bundle = verified_runtime(Path(tmp))
        subprocess.run([str(tool), "bundle", "install", str(bundle), "--dir", str(game), "--real"], check=True)
        if not proxy.is_file() or not core.is_file():
            raise RuntimeError("Kiln install incomplete")
        tool.replace(HOME / CTL)


def update(game, feed=FEED):
    mods = game / "kiln/mods"
    target = mods / PACKAGE
    if target.is_symlink() or (mods / "enshrouded-ultra/kiln.mod.json").exists():
        raise RuntimeError("A development copy is present. Leaving it alone.")
    with urlopen(feed + "latest.json", timeout=6) as response:
        info = json.loads(response.read(4096))
    version, digest, size = (info[k] for k in ("version", "sha256", "size"))
    if not re.fullmatch("[0-9a-f]{64}", digest) or not 0 < size < 2**31:
        raise ValueError("Invalid release info")
    if target.is_file() and target.stat().st_size == size:
        h = hashlib.sha256()
        with target.open("rb") as src:
            for block in iter(lambda: src.read(1024 * 1024), b""):
                h.update(block)
        if h.hexdigest() == digest:
            log(f"Ultra {version} is current.")
            return False
    log(f"Downloading Ultra {version}...")
    mods.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=mods) as stage:
        asset = Path(stage) / "download.tmp"
        download(feed + PACKAGE, asset, digest, size)
        with ZipFile(asset) as package:
            if package.getinfo("kiln.mod.json").file_size > 4 * 1024**2:
                raise ValueError("Oversize manifest")
            manifest = json.loads(package.read("kiln.mod.json"))
            if manifest["id"] != "enshrouded-ultra" or manifest["version"] != version:
                raise ValueError("Wrong package or version")
        if target.exists():
            backup = Path(stage) / "previous"
            shutil.copyfile(target, backup)
            backup.replace(mods / (PACKAGE + ".bak"))
        asset.replace(target)
    log(f"Installed Ultra {version}.")
    return True


def managed_profile(game, package, tool, env, version, force):
    """Import and activate Ultra before calling the profile-only cook command.

    Keep our library separate from the player's other launcher profiles. Never
    silently replace an existing unrelated profile or hide other legacy mods.
    """
    meta = HOME / "kiln-data" / "profiles" / PROFILE / "meta.json"
    active_file = game / "kiln/profile.json"
    active = json.loads(active_file.read_text(encoding="utf-8")) if active_file.exists() else None
    if active is not None and (active.get("id") != PROFILE or not meta.is_file()):
        raise RuntimeError("Another Kiln profile is active. Switch it off with Kiln first; Ultra will not change it.")
    if active is None:
        for item in package.parent.iterdir():
            if item == package or item.name == PACKAGE + ".bak":
                continue
            if item.suffix.lower() in (".kiln", ".zip") or (item / "kiln.mod.json").is_file():
                raise RuntimeError("Other legacy Kiln mods are installed. Use Kiln's launcher to combine them with Ultra.")
    selected = (active or {}).get("mods", {}).get("kiln", [])
    if not force and any(mod.get("id") == PROFILE and mod.get("version") == version for mod in selected):
        return False
    def run(*args):
        subprocess.run([str(tool), *args], check=True, env=env)
    log("Registering Enshrouded Ultra in Kiln's mod library...")
    run("library", "import", str(package))
    if not meta.is_file():
        run("profile", "create", "Enshrouded Ultra")
    run("profile", "add", PROFILE, f"kiln:{PROFILE}@{version}")
    run("profile", "enable", PROFILE, f"kiln:{PROFILE}")
    run("client", "activate", PROFILE, "--dir", str(game), "--real")
    activated = json.loads(active_file.read_text(encoding="utf-8"))
    if activated.get("id") != PROFILE or not any(
        mod.get("id") == PROFILE and mod.get("version") == version
        for mod in activated.get("mods", {}).get("kiln", [])
    ):
        raise RuntimeError("Kiln did not activate the expected Ultra version.")
    return True


def prepare_assets(game, force=False):
    """Activate the package and cook final exports on this player's device."""
    package = game / "kiln/mods" / PACKAGE
    if not package.is_file():
        return
    with ZipFile(package) as archive:
        has_models = any(name.lower().endswith(".glb") for name in archive.namelist())
        version = json.loads(archive.read("kiln.mod.json"))["version"]
    # Legacy installers never configured a profile. Once our managed profile
    # exists, keep it updated even if a later package has no models.
    if not has_models and not (HOME / "kiln-data" / "profiles" / PROFILE / "meta.json").is_file():
        return
    tool = HOME / CTL
    if not tool.is_file() or hashlib.sha256(tool.read_bytes()).hexdigest() != CHECKSUMS[CTL]:
        HOME.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=HOME) as tmp:
            downloaded = Path(tmp) / CTL
            download_kiln(downloaded)
            downloaded.chmod(0o700)
            downloaded.replace(tool)
    env = dict(os.environ, KILN_DATA_DIR=str(HOME / "kiln-data"))
    activated = managed_profile(game, package, tool, env, version, force)
    if not has_models:
        return
    args = [str(tool), "cook", "--dir", str(game)]
    status = subprocess.run(args + ["--check"], check=False, env=env).returncode
    if status == 0 and not (activated or force):
        return
    if status not in (0, 1):
        raise RuntimeError("Kiln could not check model cooking. Check your active Kiln profile.")
    log("Preparing Enshrouded Ultra models on this device...")
    subprocess.run(args + ["--mod", PROFILE, "--real"], check=True, env=env)
    subprocess.run(args + ["--check"], check=True, env=env)
    log("Ultra model cooking finished.")


def steam_root():
    if WINDOWS:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
            return Path(winreg.QueryValueEx(key, "SteamPath")[0])
    for path in (".local/share/Steam", ".steam/steam", ".steam/root"):
        root = Path.home() / path
        if (root / "steamapps").is_dir():
            return root.resolve()
    raise RuntimeError("Start Steam in Desktop Mode once, then try again.")


def find_game(root):
    libraries = [root]
    vdf = root / "steamapps/libraryfolders.vdf"
    if vdf.exists():
        for value in re.findall(r'"path"\s*"([^"]+)"', vdf.read_text(encoding="utf-8"), re.I):
            libraries.append(Path(value.replace("\\\\", "\\")))
    for library in libraries:
        game = library / "steamapps/common/Enshrouded"
        if (game / "enshrouded.exe").is_file():
            return game
    raise RuntimeError("Can't find Enshrouded. Install it in Steam, then run the game once.")


# Keep localconfig byte-for-byte outside the single launch option. Reject
# ambiguous blocks and preserve existing custom commands for manual merging.
APP = ("userlocalconfigstore", "software", "valve", "steam", "apps", "1203620")
TOKEN = re.compile(r'\s+|//[^\n]*|"(?:\\.|[^"\\])*"|[{}]|[^\s{}"]+')


def patch_options(data, options):
    source = data.decode("utf-8", errors="surrogateescape")
    encoded = '"' + options.replace("\\", "\\\\").replace('"', '\\"') + '"'
    stack, edits = [], []
    key = None
    pos = 1 if source.startswith("\ufeff") else 0
    has_options = False
    while pos < len(source):
        match = TOKEN.match(source, pos)
        if not match:
            raise ValueError("Unreadable Steam config")
        pos = match.end()
        token = match.group()
        if token.isspace() or token.startswith("//"):
            continue
        if token == "}":
            if key is not None or not stack:
                raise ValueError("Invalid Steam block")
            if tuple(stack) == APP and not has_options:
                newline = "\r\n" if "\r\n" in source else "\n"
                edits.append((match.start(), match.start(),
                              '\t"LaunchOptions"\t\t' + encoded + newline + "\t" * (len(APP) - 1)))
            stack.pop()
        elif token == "{":
            if key is None:
                raise ValueError("Missing Steam key")
            stack.append(key)
            key = None
            if tuple(stack) == APP:
                has_options = False
        elif key is None:
            key = token.strip('"').lower()
        else:
            if tuple(stack) == APP and key == "launchoptions":
                if token not in ('""', encoded):
                    raise ValueError("Custom launch options found")
                edits.append((match.start(), pos, encoded))
                has_options = True
            key = None
    if key is not None or stack or len(edits) != 1:
        raise ValueError("Expected one Enshrouded entry. Start the game once first.")
    start, end, value = edits[0]
    return (source[:start] + value + source[end:]).encode("utf-8", errors="surrogateescape")


def set_options(path, options):
    original = path.read_bytes()
    updated = patch_options(original, options)
    if original == updated:
        return
    backup = path.with_name("localconfig.vdf.ultra.bak")
    if not backup.exists():
        with backup.open("xb") as stream:
            stream.write(original)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        new = Path(tmp) / "localconfig.vdf"
        new.write_bytes(updated)
        if path.read_bytes() != original:
            raise RuntimeError("Steam changed its settings during setup")
        new.replace(path)


def running(name):
    if WINDOWS:
        result = subprocess.check_output(["tasklist.exe", "/FI", f"IMAGENAME eq {name}.exe", "/NH"])
        return (name + ".exe").encode() in result.lower()
    pattern = r"enshrouded(\.exe)?" if name == "enshrouded" else name
    return subprocess.run(["pgrep", "-u", str(os.getuid()), "-ix", pattern],
                          stdout=subprocess.DEVNULL).returncode == 0


def configure(root, options):
    steam = str(root / "steam.exe") if WINDOWS else "steam"
    restart = running("steam")
    if restart:
        log("Closing Steam to set Enshrouded launch options...")
        subprocess.Popen([steam, "-shutdown"])
        for _ in range(60):
            time.sleep(1)
            if not running("steam"):
                break
        else:
            raise RuntimeError("Steam is still open")
    try:
        configs = sorted((root / "userdata").glob("[0-9]*/config/localconfig.vdf"),
                         key=lambda file: file.stat().st_mtime, reverse=True)
        if not configs:
            raise RuntimeError("No Steam account found")
        set_options(configs[0], options)
    finally:
        if restart:
            subprocess.Popen([steam])


def install():
    root = steam_root()
    game = find_game(root)
    log(f"Found {game}")
    if running("enshrouded"):
        raise RuntimeError("Close Enshrouded first.")
    ensure_runtime(game)
    changed = update(game)
    prepare_assets(game, force=changed)
    source = Path(sys.executable if FROZEN else __file__)
    launcher = HOME / ("Ultra.exe" if FROZEN else "ultra.py")
    if source.resolve() != launcher.resolve():
        with tempfile.TemporaryDirectory(dir=HOME) as tmp:
            copy = Path(tmp) / launcher.name
            shutil.copyfile(source, copy)
            copy.replace(launcher)
    if WINDOWS:
        options = f'"{launcher}" --launch %command%'
        if not FROZEN:
            options = f'"{sys.executable}" ' + options
    else:
        options = f'python3 -I "{launcher}" --launch %command%'
    try:
        configure(root, options)
    except Exception as error:
        log(f"Installed. Manual Steam setup required ({error}).")
        log("Enshrouded > Properties > Launch Options. Merge any custom options with:")
        log(options)
        return
    log("Installed. Press Play in Steam.")


def launch(command):
    game = None
    changed = False
    try:
        game = find_game(steam_root())
        if not (HOME / "pause-updates").exists():
            changed = update(game)
    except Exception as error:
        log(f"Update skipped, keeping installed version: {error}")
    if game is not None:
        try:
            prepare_assets(game, force=changed)
        except Exception as error:
            log(f"Cannot prepare Ultra assets; game not launched: {error}")
            log("Run the updated installer with the game closed, then retry. Check update.log.")
            return 1
    if not WINDOWS:
        existing = os.environ.get("WINEDLLOVERRIDES", "")
        os.environ["WINEDLLOVERRIDES"] = (existing + ";dinput8=n,b").lstrip(";")
        os.execvp(command[0], command)
    if FROZEN:
        # Do not let the one-file launcher redirect the game's DLL search path.
        import ctypes
        ctypes.windll.kernel32.SetDllDirectoryW(None)
    return subprocess.call(command)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--launch"] and len(sys.argv) > 2:
        sys.exit(launch(sys.argv[2:]))
    try:
        HOME.mkdir(parents=True, exist_ok=True)
        install()
    except Exception as error:
        log(f"Setup failed: {error}")
        sys.exit(1)
    finally:
        if sys.stdin.isatty():
            input("Press Enter to close. ")
