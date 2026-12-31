"""Verify the pinned runtime with the platform tool. No Steam or game writes."""
from pathlib import Path
import subprocess
import tempfile

import ultra


def verify():
    with tempfile.TemporaryDirectory() as temp:
        tool = Path(temp) / ultra.CTL
        bundle = Path(temp) / ultra.BUNDLE
        for path in (tool, bundle):
            ultra.download(ultra.RUNTIME + path.name, path, ultra.CHECKSUMS[path.name])
        tool.chmod(0o700)
        subprocess.run([str(tool), 'bundle', 'verify', str(bundle)], check=True)
        print("Verified", ultra.BUNDLE, "using", tool.name)


if __name__ == "__main__":
    verify()
