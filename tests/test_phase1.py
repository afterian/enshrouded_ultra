from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from deploy import ultra


class RuntimeChecks(unittest.TestCase):
    def test_report_distinguishes_server_client_and_missing(self):
        report = ('verified client build 12360f808cd3 (steam build 27093864)\n'
                  'verified server build 12360f808cd3 (steam build 1)')
        ultra.check_client(report, '27093864')
        for build in ('1', '2709', '9999'):
            with self.assertRaises(RuntimeError):
                ultra.check_client(report, build)
        with self.assertRaises(RuntimeError):
            ultra.check_client('', '1')

    def test_mirror_keeps_digest(self):
        failure = HTTPError(ultra.RUNTIME, 403, 'forbidden', {}, None)
        with tempfile.TemporaryDirectory() as tmp, patch.object(ultra, 'HOME', Path(tmp)), \
                patch.object(ultra, 'download', side_effect=[failure, None]) as fetch:
            target = Path(tmp) / ultra.BUNDLE
            ultra.download_runtime(target)
            url, path, digest = fetch.call_args.args
            self.assertEqual(url, f'https://github.com/Kiln-Team/kiln/releases/download/v{ultra.KILN}/{ultra.BUNDLE}')
            self.assertEqual(path, target)
            self.assertEqual(digest, ultra.CHECKSUMS[ultra.BUNDLE])

    def test_stage_copies_without_changing_steam(self):
        from deploy import lab
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            steam = root/'steamapps'
            client = steam/'common/Enshrouded'
            client.mkdir(parents=True)
            manifest = steam/'appmanifest_1203620.acf'
            manifest.write_text('"buildid" "27410447" "StateFlags" "4"')
            for name in ('enshrouded.exe', 'enshrouded.kfc'):
                (client/name).write_bytes(b'fixture')
            (client/'savegame').mkdir()
            (client/'savegame/world').write_bytes(b'untouched')
            with patch.object(lab, 'LAB', root/'lab'), patch.object(ultra, 'HOME', root), \
                    patch.object(ultra, 'ensure_runtime') as install:
                lab.stage(client)
                install.assert_called_once_with(root/'lab/client', steam_build='27410447')
                self.assertFalse((root/'lab/client/savegame').exists())
                (root/'lab/client/enshrouded.exe').write_bytes(b'changed')
                self.assertEqual((client/'enshrouded.exe').read_bytes(), b'fixture')
                with self.assertRaises(FileExistsError):
                    lab.stage(client)
                self.assertEqual(install.call_count, 1)
