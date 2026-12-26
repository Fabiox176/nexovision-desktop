"""Authenticated retrieval of one bounded recording at a time, independent of RTSP."""
import asyncio
from ipaddress import IPv4Address, IPv4Network
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from PySide6.QtCore import QThread, Signal
from pytapo import Tapo
from pytapo.media_stream.downloader import Downloader

from config import Vault

TOOLS = Path(sys.executable).resolve().parent.parent / "video"


class RecordingVault(Vault):
    def retire(self, old, remaining):
        # A second Tapo panel on another RTSP port may use the same SD login.
        if old.profile != "tapo" or not valid_host(old.ip):
            return
        if any(c.enabled and c.profile == "tapo" and c.ip == old.ip for c in remaining):
            return
        self.forget(0, old)

    def key(self, index, cam):
        if not valid_host(cam.ip) or cam.profile != "tapo":
            raise ValueError("Tapo")
        return "NexoVision/Playback/Tapo/" + cam.ip


PRIVATE = [IPv4Network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")]
LIMIT = 180


def valid_host(host):
    try:
        addr = IPv4Address(host)
        return any(addr in n and addr not in (n.network_address, n.broadcast_address) for n in PRIVATE)
    except ValueError:
        return False


class Issue(Exception):
    """Only fixed, non-sensitive messages are passed to the interface."""


def clips(raw):
    if not isinstance(raw, list):
        raise Issue("SD-03")
    # Avoid constructing a huge list of UI rows from a malformed response.
    if len(raw) > 10000:
        raise Issue("SD-03")
    events = set()
    parts = 0
    for row in raw:
        if not isinstance(row, dict):
            continue
        for entry in (row, *row.values()):
            if not isinstance(entry, dict):
                continue
            try:
                start, end = int(entry["startTime"]), int(entry["endTime"])
            except (KeyError, TypeError, ValueError, OverflowError):
                continue
            if 946684800 <= start < end < 4102444800 and end - start <= 86400:
                if (start, end) not in events:
                    parts += (end-start+LIMIT-1)//LIMIT
                    if parts > 10000:
                        raise Issue("SD-03")
                    events.add((start, end))
    if raw and not events:
        raise Issue("SD-03")
    # Bound memory in PyTapo, which buffers the entire MPEG stream in RAM.
    return sorted({(t, min(t + LIMIT, end)) for start, end in events
                   for t in range(start, end, LIMIT)}, reverse=True)


def check_mp4(path):
    if not path.is_file() or path.stat().st_size < 100:
        raise Issue("MP4-02")
    packaged = sys.platform == "win32" and Path(sys.executable).parent.name == "runtime"
    probe = str(TOOLS / "ffprobe.exe") if packaged else "ffprobe"
    result = subprocess.run([probe, "-v", "error", "-select_streams", "v:0",
                             "-show_entries", "stream=duration", "-of", "csv=p=0", str(path)],
                            capture_output=True, timeout=20, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    try:
        duration = float(result.stdout.strip())
    except ValueError:
        duration = 0
    if result.returncode or not math.isfinite(duration) or duration <= 0:
        raise Issue("MP4-03")
    return duration


async def receive(camera, interval, correction, folder, notify):
    start, end = interval
    if not 0 < end - start <= LIMIT:
        raise Issue("SD-04")
    if time.time() - correction - end < 60:
        raise Issue("SD-05")
    job = Downloader(camera, start, end, correction, str(folder), padding=0,
                     overwriteFiles=False, window_size=50, fileName="evento.mp4", stall_timeout=35)
    async with asyncio.timeout(240):
        async for state in job.download():
            action = state.get("currentAction")
            if action == "Camera busy":
                raise Issue("SD-06")
            if action in ("Giving up", "Skipping", "Recording in progress"):
                raise Issue("MP4-01")
            notify("convert" if str(action).startswith("Converting") else "fetch")


def download(camera, interval, dest, notify):
    if dest.exists() or dest.suffix.lower() != ".mp4":
        raise Issue("MP4-04")
    correction = int(camera.getTimeCorrection() or 0)
    with tempfile.TemporaryDirectory(dir=dest.parent, prefix=".nv-") as folder:
        asyncio.run(receive(camera, interval, correction, folder, notify))
        tmp = Path(folder) / "evento.mp4"
        seconds = check_mp4(tmp)
        if dest.exists():
            raise Issue("MP4-04")
        tmp.rename(dest)
    return seconds


class Task(QThread):
    progress = Signal(str)
    def __init__(self, host, password, day, connection, event=None, dest=None, remember=False):
        super().__init__()
        self.host, self.secret, self.day = host, password, day
        self.camera, self.interval, self.dest = connection, event, dest
        self.result, self.error = None, None
        self.remember = remember
        self.verified = ""

    def run(self):
        phase = "AUTH-01"
        try:
            if not valid_host(self.host):
                raise Issue("IP-01")
            if self.camera is None:
                self.camera = Tapo(self.host, "admin", self.secret, cloudPassword=self.secret,
                                   printDebugInformation=False, printWarnInformation=False)
            if self.interval is None:
                phase = "SD-01"
                self.result = clips(self.camera.getRecordings(self.day))
                if self.remember:
                    self.verified = self.secret
            else:
                phase = "MP4-05"
                self.result = download(self.camera, self.interval, self.dest, self.progress.emit)
        except Issue as error:
            self.error = str(error).split()[0]
        except (TimeoutError, asyncio.CancelledError):
            self.error = "RED-01"
        except Exception:
            self.error = phase.split()[0]
        finally:
            self.secret = ""
