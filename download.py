"""Prepare a verified offline cache, independent of pip and of the viewer."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest
from pathlib import Path
from shutil import copyfileobj
import sys
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent


def collect(dest):
    dest.mkdir(parents=True, exist_ok=True)

    def fetch(line):
        digest, url = line.split()
        name = url.rsplit("/", 1)[1]
        target = dest / name
        tmp = None
        try:
            if not target.exists():
                with NamedTemporaryFile(dir=dest, delete=False) as handle:
                    tmp = Path(handle.name)
                    with urlopen(url, timeout=120) as response:
                        if not response.url.startswith("https://"):
                            raise ValueError("HTTPS required")
                        copyfileobj(response, handle)
            with (tmp or target).open("rb") as stream:
                if file_digest(stream, "sha256").hexdigest() != digest:
                    raise ValueError("SHA-256 mismatch for " + name)
            if tmp:
                tmp.replace(target)
            print("OK", name)
        finally:
            if tmp:
                tmp.unlink(missing_ok=True)

    with ThreadPoolExecutor(3) as pool:
        list(pool.map(fetch, (ROOT / "checksums.txt").read_text().splitlines()))


if __name__ == "__main__":
    collect(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "downloads")
