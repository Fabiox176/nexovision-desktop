"""Exercise the exact artifacts on an isolated Windows CI runner before release."""
from hashlib import file_digest
import os
from pathlib import Path
import shutil
import subprocess
import time
from zipfile import ZipFile, ZIP_DEFLATED

VERSION = "1.1.0"
NAME = "NexoVision-" + VERSION
ROOT = Path.cwd()
OUT = ROOT / "dist"
SOURCE = OUT / NAME
PUBLIC = OUT / "release"
SETUP = NAME + "-Setup-x64.exe"
PORTABLE = NAME + "-Portable-x64.zip"
LOCAL = Path(os.environ["LOCALAPPDATA"]) / "Programs" / NAME
RUN = OUT / "Prueba portable"


def digest(file):
    with file.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def run(*args, expected=0, timeout=120, env=None):
    result = subprocess.run(args, timeout=timeout, env=env)
    if result.returncode != expected:
        raise RuntimeError(f"{args[0]} exited with {result.returncode}, expected {expected}")


def compare(folder):
    for item in SOURCE.rglob("*"):
        if item.is_file():
            name = item.relative_to(SOURCE)
            if digest(item) != digest(folder / name):
                raise RuntimeError(name)
    for name in ("app/LICENSE", "app/THIRD_PARTY.md", "app/docs/camaras.md", "app/docs/cameras.md"):
        assert (folder / name).is_file()


def check_window(folder, mode):
    """Launch the packaged application with an empty profile on the CI desktop."""
    profile = OUT / ("profile-" + mode)
    profile.mkdir()
    env = dict(os.environ, LOCALAPPDATA=str(profile), QT_QPA_PLATFORM="windows",
               VIEWER_EXE=str(folder / "deps/runtime/pythonw.exe"), APP_VERSION=VERSION)
    run(folder / "NexoVision.exe", env=env, timeout=30)
    run("pwsh", "-NoProfile", "-NonInteractive", "-Command", """
        $ErrorActionPreference = 'Stop'
        for ($i=0; $i -lt 80; $i++) {
            $app = Get-Process -Name pythonw -ErrorAction SilentlyContinue |
                Where-Object { $_.Path -eq $env:VIEWER_EXE }
            if ($app -and $app.MainWindowTitle -like "NexoVision Desktop*$env:APP_VERSION") {
                if (!$app.CloseMainWindow() -or !$app.WaitForExit(15000)) { throw 'Close failed' }
                exit 0
            }
            Start-Sleep -Milliseconds 250
        }
        throw 'Viewer window did not appear'
    """, env=env, timeout=45)
    assert (profile / "NexoVision").is_dir()
    assert not (profile / "NexoVision/viewer.lock").exists()
    print("OK: viewer window opened and closed", mode, flush=True)


def smoke(folder, mode):
    check_window(folder, mode)
    runtime = folder / "deps/runtime"
    env = os.environ.copy()
    env["QT_PLUGIN_PATH"] = str(runtime / "PySide6/plugins")
    env["QT_QPA_PLATFORM_PLUGIN_PATH"] = str(runtime / "PySide6/plugins/platforms")
    py = runtime / "python.exe"
    run(py, "-B", "-c", "import win32cred, guide; assert len(guide.chapters('es')) == 8", env=env)
    env["PATH"] = str(folder / "deps/video") + os.pathsep + env["PATH"]
    env["NV_MEDIA_TEST"] = "1"
    # Load only tests shipped in this exact package, including the media test.
    run(py, "-B", "-c",
        "import unittest,sys,pathlib,tests; "
        "root=pathlib.Path(tests.__file__).parent; "
        "suite=unittest.defaultTestLoader.discover(str(root),top_level_dir=str(root.parent)); "
        "r=unittest.TextTestRunner().run(suite); "
        "sys.exit(0 if r.wasSuccessful() and not r.skipped and r.testsRun >= 88 else 1)", env=env)
    run(py, "-B", "-m", "tests.smoke_" + mode, ROOT / "a.mp4", ROOT / "b.mp4", env=env)


def validate():
    assert os.environ.get("GITHUB_ACTIONS") == "true" and not LOCAL.exists()
    PUBLIC.mkdir()
    shutil.copy2(OUT / SETUP, PUBLIC / SETUP)
    with ZipFile(PUBLIC / PORTABLE, "w", ZIP_DEFLATED) as package:
        for path in sorted(SOURCE.rglob("*")):
            if path.is_file():
                if path.name != 'NexoVision.exe':
                    assert path.suffix.lower() not in {'.exe','.pyd','.dll','.zip','.whl','.json','.mp4','.pyc'}
                package.write(path, path.relative_to(OUT))
    with ZipFile(PUBLIC / PORTABLE) as package:
        assert package.testzip() is None
        package.extractall(RUN)
    viewer = RUN / NAME
    compare(viewer)
    print("Testing failed setup, recovery and offline preparation", flush=True)
    cache = viewer / "downloads"
    cache.mkdir()
    first = "python-3.12.10-embed-amd64.zip"
    (cache / first).write_bytes(b"invalid")
    run(viewer / "NexoVision.exe", "--prepare-offline", expected=2)
    assert not (viewer / "deps").exists() and not list(viewer.glob(".prepare-*"))
    shutil.copytree(ROOT / "downloads", cache, dirs_exist_ok=True)
    run(viewer / "NexoVision.exe", "--prepare-offline")
    shutil.rmtree(cache)
    run(viewer / "NexoVision.exe", "--prepare-offline")
    smoke(viewer, "grid")
    print("Testing per-user installer and first download", flush=True)
    run(PUBLIC / SETUP, "/S")
    compare(LOCAL)
    shortcut = Path(os.environ["APPDATA"]) / "Microsoft/Windows/Start Menu/Programs" / ("NexoVision Desktop " + VERSION + ".lnk")
    assert shortcut.exists() and (LOCAL / "Desinstalar.exe").exists()
    run(LOCAL / "NexoVision.exe", "--prepare", timeout=480)
    smoke(LOCAL, "video")
    print("Testing uninstall without removing unrelated files", flush=True)
    marker = LOCAL / "user-data.test"
    marker.write_text("keep")
    run(LOCAL / "Desinstalar.exe", "/S", "_?=" + str(LOCAL))
    for _ in range(30):
        if not (LOCAL / "NexoVision.exe").exists():
            break
        time.sleep(1)
    assert marker.read_text() == "keep" and not shortcut.exists()
    leftovers = [p.name for p in LOCAL.rglob("*") if p.is_file() and p.name not in ("Desinstalar.exe",marker.name)]
    if leftovers:
        raise RuntimeError("Remaining installed files: " + str(leftovers[:10]))
    manifest = "".join(digest(PUBLIC / name) + "  " + name + "\n" for name in [PORTABLE, SETUP])
    (PUBLIC / "SHA256SUMS.txt").write_bytes(manifest.encode("ascii"))
    print("Packages OK", flush=True)
    print(manifest)


if __name__ == "__main__":
    validate()
