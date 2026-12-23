"""Collect the six pinned upstream archives without installing them."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
SOURCES = {"python-3.12.10-embed-amd64.zip": "https://www.python.org/ftp/python/3.12.10/",
           "vlc-3.0.24-win64.zip": "https://download.videolan.org/pub/videolan/vlc/3.0.24/win64/"}


def collect(dest):
    dest.mkdir(parents=True, exist_ok=True)
    expected = dict(reversed(row.split()) for row in (ROOT / "checksums.txt").read_text().splitlines())
    if any(not (dest / name).exists() for name in expected if name.endswith(".whl")):
        subprocess.run([sys.executable, "-m", "pip", "download", "--only-binary=:all:", "--no-deps",
                        "--platform", "win_amd64", "--python-version", "3.12", "--implementation", "cp",
                        "--abi", "cp312", "-d", str(dest), "PySide6-Essentials==6.8.3", "shiboken6==6.8.3",
                        "python-vlc==3.0.21203", "pywin32==311"], check=True)
    for name, digest in expected.items():
        file = dest / name
        if not file.exists() and name in SOURCES:
            with urlopen(SOURCES[name]+name, timeout=120) as source:
                data = source.read()
            if sha256(data).hexdigest() != digest:
                raise ValueError(f"SHA-256 mismatch for download {name}")
            file.write_bytes(data)
        if sha256(file.read_bytes()).hexdigest() != digest:
            raise ValueError(f"SHA-256 mismatch for {file}")
        print("OK", name)


if __name__ == "__main__":
    collect(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "downloads")
