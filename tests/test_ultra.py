import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from deploy import ultra
from deploy.build import build, ROOT


class InstallerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="Steam Test ")
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.game = self.base / "SD card/steamapps/common/Enshrouded"
        self.game.mkdir(parents=True)
        (self.game / "enshrouded.exe").touch()
        self.package = self.game / "kiln/mods" / ultra.PACKAGE
        self.dist = self.base / "dist"
        self.feed = self.dist.as_uri() + "/"
        home = patch.object(ultra, "HOME", self.base)
        home.start()
        self.addCleanup(home.stop)

    def test_external_drive(self):
        root = self.base / "Steam"
        (root / "steamapps").mkdir(parents=True)
        (root / "steamapps/libraryfolders.vdf").write_text(
            '"path" ' + json.dumps(str(self.base / "SD card"), ensure_ascii=False), encoding="utf-8")
        self.assertEqual(ultra.find_game(root), self.game)

    def test_install_update_and_backup(self):
        first = build(ROOT / "mod", self.dist, "1")
        self.assertEqual(first, build(ROOT / "mod", self.dist, "1"))
        ultra.update(self.game, self.feed)
        original = self.package.read_bytes()
        with ZipFile(self.package) as archive:
            self.assertEqual(json.loads(archive.read("kiln.mod.json"))["version"], first["version"])
            self.assertIsNone(archive.testzip())
        with patch.object(ultra, "download", side_effect=AssertionError):
            ultra.update(self.game, self.feed)
        other = self.package.parent / "another.kiln"
        other.write_bytes(b"other")
        build(ROOT / "mod", self.dist, "2")
        ultra.update(self.game, self.feed)
        self.assertNotEqual(original, self.package.read_bytes())
        self.assertEqual(original, Path(str(self.package) + ".bak").read_bytes())
        self.assertEqual(other.read_bytes(), b"other")

    def test_broken_update(self):
        build(ROOT / "mod", self.dist, "1")
        ultra.update(self.game, self.feed)
        original = self.package.read_bytes()
        build(ROOT / "mod", self.dist, "2")
        asset = self.dist / ultra.PACKAGE
        asset.write_bytes(b"x" * asset.stat().st_size)
        with self.assertRaises(ValueError):
            ultra.update(self.game, self.feed)
        self.assertEqual(self.package.read_bytes(), original)

    def test_steam_config(self):
        path = self.base / "localconfig.vdf"
        original = (b'// Keep me\r\n"UserLocalConfigStore" { "Software" { "Valve" { "Steam" { "Apps" {'
                    b'"413150" { "LaunchOptions" "unchanged" } "1203620" { "Playtime" "20" } } } } } }')
        path.write_bytes(original)
        command = r'"C:\Path With Spaces\Ultra.exe" --launch %command%'
        ultra.set_options(path, command)
        updated = path.read_bytes()
        self.assertIn(b'"LaunchOptions" "unchanged"', updated)
        self.assertIn(b'--launch %command%', updated)
        self.assertEqual(Path(str(path) + ".ultra.bak").read_bytes(), original)
        self.assertEqual(ultra.patch_options(updated, command), updated)
        with self.assertRaises(ValueError):
            ultra.set_options(path, "something else")
        self.assertEqual(updated, path.read_bytes())
        with self.assertRaises(ValueError):
            ultra.patch_options(original[:-1], command)

    def test_offline_launch(self):
        cmd = ["game path", "-flag", "two words"]
        with patch.object(ultra, "steam_root", side_effect=OSError("offline")), \
                patch.object(ultra, "WINDOWS", True), \
                patch.object(ultra.subprocess, "call", return_value=42) as run:
            self.assertEqual(ultra.launch(cmd), 42)
            run.assert_called_once_with(cmd)
        with patch.object(ultra, "steam_root", side_effect=OSError("offline")), \
                patch.object(ultra, "WINDOWS", False), patch.dict(ultra.os.environ), \
                patch.object(ultra.os, "execvp", side_effect=SystemExit) as run:
            with self.assertRaises(SystemExit):
                ultra.launch(cmd)
            run.assert_called_once_with(cmd[0], cmd)
            self.assertIn("dinput8=n,b", ultra.os.environ["WINEDLLOVERRIDES"])

    def model_fixture(self):
        self.package.parent.mkdir(parents=True, exist_ok=True)
        with ZipFile(self.package, "w") as archive:
            archive.writestr("models/stormbraid.glb", b"fixture")
            archive.writestr("kiln.mod.json", json.dumps({"id": ultra.PROFILE, "version": "0.1.0-preview.3"}))
        tool = self.base / ultra.CTL
        tool.write_bytes(b"fixture tool")
        import hashlib
        digest = hashlib.sha256(tool.read_bytes()).hexdigest()
        return tool, digest

    def test_asset_cook_on_update_and_check(self):
        tool, digest = self.model_fixture()
        from types import SimpleNamespace
        args = [str(tool), "cook", "--dir", str(self.game)]
        with patch.dict(ultra.CHECKSUMS, {ultra.CTL: digest}), \
                patch.object(ultra, "managed_profile", return_value=True), \
                patch.object(ultra.subprocess, "run", return_value=SimpleNamespace(returncode=0)) as run:
            ultra.prepare_assets(self.game, force=True)
            self.assertEqual([c.args[0] for c in run.call_args_list], [args + ["--check"], args + ["--mod", ultra.PROFILE, "--real"], args + ["--check"]])
        with patch.dict(ultra.CHECKSUMS, {ultra.CTL: digest}), \
                patch.object(ultra, "managed_profile", return_value=False), \
                patch.object(ultra.subprocess, "run", return_value=SimpleNamespace(returncode=0)) as run:
            ultra.prepare_assets(self.game)
            self.assertEqual(run.call_count, 1)
            run.reset_mock()
            run.side_effect = [SimpleNamespace(returncode=1), SimpleNamespace(returncode=0), SimpleNamespace(returncode=0)]
            ultra.prepare_assets(self.game)
            self.assertEqual(run.call_count, 3)
            run.reset_mock()
            run.side_effect = None
            run.return_value = SimpleNamespace(returncode=2)
            with self.assertRaises(RuntimeError):
                ultra.prepare_assets(self.game)

    def test_registration_repairs_failed_install_of_current_package(self):
        tool, digest = self.model_fixture()
        from types import SimpleNamespace
        meta = self.base / "kiln-data/profiles" / ultra.PROFILE / "meta.json"
        active = self.game / "kiln/profile.json"
        commands = []
        def run(args, **kw):
            self.assertEqual(kw["env"]["KILN_DATA_DIR"], str(self.base / "kiln-data"))
            commands.append(args[1:])
            if args[1:3] == ["profile", "create"]:
                meta.parent.mkdir(parents=True)
                meta.write_text("{}")
            elif args[1:3] == ["client", "activate"]:
                active.write_text(json.dumps({"id": ultra.PROFILE, "mods": {"kiln": [{"id": ultra.PROFILE, "version": "0.1.0-preview.3"}]}}))
            elif args[1] == "cook":
                self.assertTrue(active.exists(), "cook must follow profile activation")
            return SimpleNamespace(returncode=0)
        with patch.dict(ultra.CHECKSUMS, {ultra.CTL: digest}), patch.object(ultra.subprocess, "run", side_effect=run):
            ultra.prepare_assets(self.game, force=False)
            self.assertEqual([c[:2] for c in commands[:5]], [["library", "import"], ["profile", "create"], ["profile", "add"], ["profile", "enable"], ["client", "activate"]])
            self.assertEqual(commands[-1][-1], "--check")
            commands.clear()
            ultra.prepare_assets(self.game)
            self.assertEqual(len(commands), 1)
            self.assertEqual(commands[0][-1], "--check")

    def test_existing_unrelated_profile_is_not_replaced(self):
        tool, digest = self.model_fixture()
        active = self.game / "kiln/profile.json"
        active.write_text('{"id":"other"}')
        with patch.dict(ultra.CHECKSUMS, {ultra.CTL: digest}), patch.object(ultra.subprocess, "run") as run:
            with self.assertRaisesRegex(RuntimeError, "Another Kiln profile"):
                ultra.prepare_assets(self.game)
            run.assert_not_called()
        self.assertEqual(json.loads(active.read_text())["id"], "other")

    def test_plain_package_does_not_cook(self):
        build(ROOT / "mod", self.dist, "1")
        ultra.update(self.game, self.feed)
        with patch.object(ultra.subprocess, "run") as run:
            ultra.prepare_assets(self.game, force=True)
            run.assert_not_called()

    def test_cook_failure_does_not_launch_game(self):
        with patch.object(ultra, "steam_root", return_value=self.base), \
                patch.object(ultra, "find_game", return_value=self.game), \
                patch.object(ultra, "update", return_value=True), \
                patch.object(ultra, "prepare_assets", side_effect=RuntimeError("cook failure")), \
                patch.object(ultra.subprocess, "call") as launch:
            self.assertEqual(ultra.launch(["game"]), 1)
            launch.assert_not_called()

    def test_setup_from_download(self):
        root = self.base / "Steam"
        config = root / "userdata/1234/config/localconfig.vdf"
        config.parent.mkdir(parents=True)
        config.write_bytes(b'"UserLocalConfigStore" { "Software" { "Valve" { "Steam" {'
                           b'"Apps" { "1203620" { } } } } } }')
        (self.game / "kiln").mkdir()
        (self.game / "kiln/kiln-core.dll").touch()
        (self.game / "dinput8.dll").touch()
        build(ROOT / "mod", self.dist, "9")
        real_update = ultra.update
        with patch.object(ultra, "steam_root", return_value=root), \
                patch.object(ultra, "find_game", return_value=self.game), \
                patch.object(ultra, "running", return_value=False), \
                patch.object(ultra, "update", side_effect=lambda game: real_update(game, self.feed)):
            ultra.install()
            ultra.install()
        self.assertTrue(self.package.is_file())
        self.assertEqual((self.base / "ultra.py").read_bytes(), Path(ultra.__file__).read_bytes())
        self.assertEqual(config.read_bytes().count(b"--launch %command%"), 1)

    def test_runtime_403_retries_mirror_with_clean_destination(self):
        from urllib.error import HTTPError

        for name, asset in ((ultra.BUNDLE, f"kiln-runtime-{ultra.KILN}.zip"),
                            ("kilnctl.exe", f"kilnctl-{ultra.KILN}-windows-x86_64.exe"),
                            ("kilnctl", f"kilnctl-{ultra.KILN}-linux-x86_64")):
            path = self.base / name
            urls = []

            def attempt(url, destination, checksum):
                self.assertEqual(ultra.CHECKSUMS[name], checksum)
                self.assertFalse(destination.exists())
                urls.append(url)
                if len(urls) == 1:
                    destination.write_bytes(b"partial")
                    raise HTTPError(url, 403, "Forbidden", None, None)
                destination.write_bytes(b"complete")

            with patch.object(ultra, "download", side_effect=attempt):
                ultra.download_kiln(path)
            self.assertEqual(urls, [ultra.KILN_RELEASE + asset, ultra.KILN_MIRROR + name])
            self.assertEqual(path.read_bytes(), b"complete")

    def test_both_sources_denied(self):
        from urllib.error import HTTPError

        with patch.object(ultra, "urlopen", side_effect=HTTPError("url", 403, "Forbidden", None, None)), \
                patch.object(ultra.subprocess, "run") as run:
            with self.assertRaisesRegex(RuntimeError, r"kiln-runtime-.*GitHub: .*403.*frostdev.io: .*403"):
                ultra.ensure_runtime(self.game)
            run.assert_not_called()

    def test_bad_runtime_download(self):
        with patch.object(ultra, "download", side_effect=ValueError("invalid checksum")), \
                patch.object(ultra.subprocess, "run") as run:
            with self.assertRaises(ValueError):
                ultra.ensure_runtime(self.game)
            run.assert_not_called()
        self.assertFalse((self.game / "dinput8.dll").exists())

    def test_conflict(self):
        (self.game / "dinput8.dll").write_bytes(b"other loader")
        with self.assertRaises(RuntimeError):
            ultra.ensure_runtime(self.game)
        self.assertEqual((self.game / "dinput8.dll").read_bytes(), b"other loader")


if __name__ == "__main__":
    unittest.main()
