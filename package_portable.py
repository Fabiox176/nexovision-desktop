"""Assemble the Windows directory from verified, unmodified upstream archives."""
import argparse
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile
from hashlib import sha256

ROOT = Path(__file__).resolve().parent


def extract(archive, out, wanted):
    with ZipFile(archive) as z:
        for path in z.namelist():
            if wanted(path):
                z.extract(path, out)


# Avoid including local test media, preferences or scratch files by accident.
APP_FILES = (
    "tests/recording_cycles.py", "docs/grabaciones-demo.png",
    "history.py", "recordings.py", "tests/test_recordings.py", "docs/playback.md",
    "SECURITY.md", "CONTRIBUTING.md", "tests/test_distribution.py",
    "guide.py", "docs/camaras.md", "docs/cameras.md", "tests/test_guide.py",
    "visual.py", "windows_icon.py", "Launcher.cs", "setup.nsi", "tests/test_desktop.py",
    "tests/smoke_grid.py", "docs/validation.md", "sources.py", "language.py", "discovery.py",
    "main.py", "config.py", "playback.py", "ui.py", "package_portable.py",
    "LICENSE", "README.md", "CHANGELOG.md", "checksums.txt", "requirements.txt", ".gitignore", "LEEME.txt",
    "tests/__init__.py", "tests/test_core.py", "tests/smoke_video.py", "tests/test_audit.py",
    "tests/benchmark.py", "licenses/GPL-3.txt", "licenses/LGPL-3.txt",
    "docs/visor-demo.png", "THIRD_PARTY.md", "tests/test_nexo.py", "download.py",
)


def copy_app(root, app):
    for name in APP_FILES:
        target = app / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / name, target)


def assemble(cache, out):
    """Create private dependencies in a fresh directory, never in the release payload."""
    if out.exists():
        raise FileExistsError(out)
    runtime = out / "runtime"
    for row in (ROOT / "checksums.txt").read_text().splitlines():
        digest, url = row.split()
        name = url.rsplit("/", 1)[1]
        if sha256((cache / name).read_bytes()).hexdigest() != digest:
            raise ValueError(name)
    extract(cache / "python-3.12.10-embed-amd64.zip", runtime, lambda f: True)
    (runtime / "python312._pth").write_text("python312.zip\n.\n../../app\nimport site\n", encoding="ascii")
    for wheel in ("PySide6_Essentials-6.8.3-cp39-abi3-win_amd64.whl",
                  "shiboken6-6.8.3-cp39-abi3-win_amd64.whl"):
        def required(f):
            name = Path(f).name
            return (".dist-info/" in f and name in ("METADATA", "LicenseRef-Qt-Commercial.txt")
                    or f.startswith("shiboken6/") and f.endswith((".py", ".pyd", ".dll"))
                    or f.startswith("PySide6/support/") and f.endswith(".py")
                    or f.startswith("PySide6/plugins/platforms/") and name in ("qwindows.dll", "qoffscreen.dll")
                    or Path(f).parent == Path("PySide6") and
                    (name.endswith(".py") or name.startswith(("msvcp", "vcruntime", "concrt"))
                     or name in ("QtNetwork.pyd", "Qt6Network.dll", "QtSvg.pyd", "Qt6Svg.dll", "QtCore.pyd", "QtGui.pyd", "QtWidgets.pyd", "pyside6.abi3.dll",
                                 "Qt6Core.dll", "Qt6Gui.dll", "Qt6Widgets.dll")))
        extract(cache / wheel, runtime, required)
    extract(cache / "python_vlc-3.0.21203-py3-none-any.whl", runtime, lambda f: True)
    with ZipFile(cache / "pywin32-311-cp312-cp312-win_amd64.whl") as z:
        for f in ("win32/win32cred.pyd", "pywin32_system32/pywintypes312.dll",
                  "win32/_win32sysloader.pyd", "win32/lib/pywintypes.py", "win32/license.txt"):
            name = "pywin32-license.txt" if f.endswith(".txt") else Path(f).name
            (runtime / name).write_bytes(z.read(f))
    # The first six archives are the base runtime and live viewer.
    for row in (ROOT / "checksums.txt").read_text().splitlines()[6:]:
        archive = cache / row.split()[1].rsplit("/",1)[1]
        if archive.suffix == ".whl":
            with ZipFile(archive) as package:
                if any(".data/" in name or name.endswith(".pth") for name in package.namelist()):
                    raise ValueError("Unexpected install step")
                package.extractall(runtime)
        elif archive.name == "ffmpeg-9.1-essentials_build.zip":
            video = out / "video"
            video.mkdir()
            with ZipFile(archive) as package:
                for exe in ("ffmpeg.exe", "ffprobe.exe"):
                    with package.open("ffmpeg-9.1-essentials_build/bin/" + exe) as src:
                        with (video/exe).open("wb") as dst:
                            shutil.copyfileobj(src,dst)
        else:
            raise ValueError(archive.name)
    engine = out / "engine"
    with ZipFile(cache / "vlc-3.0.24-win64.zip") as z:
        for item in z.namelist():
            name = item.removeprefix("vlc-3.0.24/")
            if name in {"libvlc.dll", "libvlccore.dll", "COPYING.txt", "AUTHORS.txt",
                        "NEWS.txt", "README.txt", "THANKS.txt"} or (
                    name.startswith("plugins/") and name.endswith(".dll")
                    and not name.startswith(("plugins/gui/", "plugins/visualization/"))):
                dest = engine / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(z.read(item))
    for plugin in ("access/liblive555", "codec/libavcodec", "keystore/libmemory_keystore"):
        if not (engine / "plugins" / (plugin + "_plugin.dll")).is_file():
            raise FileNotFoundError(plugin)


def build(out, compiler):
    if out.exists():
        raise FileExistsError(out)
    app = out / "app"
    app.mkdir(parents=True)
    copy_app(ROOT, app)
    for name in ("LEEME.txt", "LICENSE"):
        shutil.copy2(ROOT / name, out)
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        make_icon(work)
        subprocess.run([compiler, "/nologo", "/target:winexe", "/platform:x64", "/optimize+",
                        "/codepage:65001", "/win32icon:NexoVision.ico",
                        "/reference:System.IO.Compression.FileSystem.dll",
                        "/reference:System.IO.Compression.dll", "/reference:System.Windows.Forms.dll",
                        "/reference:System.Drawing.dll",
                        "/resource:" + str(ROOT / "checksums.txt") + ",archives",
                        "/out:" + str(out / "NexoVision.exe"), str(ROOT / "Launcher.cs")],
                       cwd=work, check=True)


def make_icon(work):
    subprocess.run([sys.executable, "-B", str(ROOT / "windows_icon.py"),
                    str(work / "NexoVision.ico")], check=True)


def build_installer(out, makensis, cache):
    # Work on a private copy of a fresh build and delete only listed files on uninstall.
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        payload = work / "payload"
        shutil.copytree(out, payload)
        make_icon(work)
        shutil.copy2(ROOT / "setup.nsi", work)
        # Compute a precise uninstall list without including the libraries in Setup.
        reference = work / "reference"
        assemble(cache, reference / "deps")
        files = [item.relative_to(base) for base in (payload, reference) for item in base.rglob("*")]
        files.sort(key=lambda p: (-len(p.parts), p.as_posix()))
        with (work / "remove-files.nsh").open("w", encoding="utf-8") as script:
            for item in files:
                relative = str(item).replace("/", chr(92))
                action = "RMDir" if (payload / item).is_dir() or (reference / item).is_dir() else "Delete"
                print(f'{action} "$INSTDIR{chr(92)}{relative}"', file=script)
        subprocess.run([makensis, "-V2", "setup.nsi"], cwd=work, check=True)
        installer, = work.glob("*-Setup-x64.exe")
        shutil.copy2(installer, out.parent / installer.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("downloads", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--compiler", default=str(Path(os.environ.get("WINDIR", "C:/Windows"))
                        / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"))
    parser.add_argument("--makensis", help="NSIS 3 compiler, optional")
    parser.add_argument("--assemble", action="store_true", help="Prepare local dependencies only")
    opts = parser.parse_args()
    output = opts.output.resolve()
    if opts.assemble:
        assemble(opts.downloads, output)
    else:
        build(output, opts.compiler)
        if opts.makensis:
            build_installer(output, opts.makensis, opts.downloads)
