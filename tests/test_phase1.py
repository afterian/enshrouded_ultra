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
