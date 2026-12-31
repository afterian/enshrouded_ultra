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
            ultra.download_runtime(path)
        tool.chmod(0o700)
        subprocess.run([str(tool), 'bundle', 'verify', str(bundle)], check=True)
        print("Verified", ultra.BUNDLE, "using", tool.name)
        # Empty marker selects kilnctl's client installation path in a private
        # fixture. Never execute it. This checks packaging, not game support.
        game = Path(temp) / "Client Fixture"
        game.mkdir()
        (game / "enshrouded.exe").touch()
        subprocess.run([str(tool), "bundle", "install", str(bundle), "--dir", str(game)], check=True)
        for relative in ("dinput8.dll", "kiln/kiln-core.dll", "kiln/.install.json"):
            if not (game / relative).is_file():
                raise RuntimeError(f"Missing {relative}")
        subprocess.run([str(tool), "bundle", "uninstall", "--dir", str(game)], check=True)
        if (game / "dinput8.dll").exists() or (game / "kiln/kiln-core.dll").exists():
            raise RuntimeError("Unexpected files after uninstall")
        print("PASS runtime install and removal in a fixture without game binaries")


if __name__ == "__main__":
    verify()
