"""Persist only a small allowlist of preferences. Secrets live in WinCred."""
from dataclasses import dataclass, field, asdict, replace
from language import tr
from sources import PROFILES, RECORDERS, is_local, route
import json
import os
from pathlib import Path
import tempfile

VERSION = "1.0.0-rc.2"
MAX_CAMERAS = 4
# Preview builds must never modify the stable viewer's preferences or logins.
PROFILE = "NexoVision"
BASE = Path(os.environ.get("LOCALAPPDATA", Path.home())) / PROFILE
PREFS = BASE / "cameras.json"
SEED = None


@dataclass(frozen=True)
class Camera:
    name: str
    ip: str = ""
    stream: int = 1
    remember: bool = False
    enabled: bool = True
    profile: str = "tapo"
    port: int = 554
    channel: int = 1
    path: str = ""
    anonymous: bool = False

    def __post_init__(self):
        if type(self.enabled) is not bool or (not self.enabled and (self.ip or self.remember)):
            raise ValueError("Una posición desactivada no admite datos de acceso.")
        if not isinstance(self.name, str) or not 1 <= len(self.name.strip()) <= 28:
            raise ValueError("Nombre inválido")
        if not isinstance(self.ip, str) or (self.ip and not is_local(self.ip)):
            raise ValueError("IP")
        if self.profile not in PROFILES or type(self.port) is not int or not 1 <= self.port <= 65535:
            raise ValueError("profile or port")
        if type(self.channel) is not int or not 1 <= self.channel <= 256:
            raise ValueError("channel")
        if self.profile not in RECORDERS and self.channel != 1:
            raise ValueError("channel")
        if self.profile != "custom" and self.path != "":
            raise ValueError("path")
        if type(self.anonymous) is not bool or self.anonymous and self.remember:
            raise ValueError("anonymous")
        if type(self.stream) is not int or self.stream not in (1, 2) or type(self.remember) is not bool:
            raise ValueError("Opciones inválidas")

        route(self.profile, self.channel, self.stream, self.path)

    @property
    def source_id(self):
        # One panel per input, independent of the chosen video quality.
        return self.ip, self.port, self.profile, self.channel, self.path

    @property
    def endpoint(self):
        return f"{self.ip}:{self.port}"

    @property
    def url(self):
        if not self.ip:
            raise ValueError("Falta IP")
        return f"rtsp://{self.endpoint}" + route(self.profile, self.channel, self.stream, self.path)


@dataclass(frozen=True)
class Login:
    user: str = field(repr=False)
    password: str = field(repr=False)

    def __post_init__(self):
        if not self.user.strip() or not self.password or any(
                c in self.user + self.password for c in "\r\n\x00"):
            raise ValueError("Completá usuario y contraseña de cámara.")


def validate(cameras):
    if not 1 <= len(cameras) <= MAX_CAMERAS or any(type(c) is not Camera for c in cameras):
        raise ValueError("Se necesitan de una a cuatro posiciones.")
    hosts = [cam.source_id for cam in cameras if cam.ip]
    if len(hosts) != len(set(hosts)):
        raise ValueError("La misma fuente ya está en otro panel.")
    if not any(c.enabled for c in cameras):
        raise ValueError("Se necesita al menos un panel visible.")


def load(path=PREFS, seed=SEED):
    if not path.exists() and (seed is None or not seed.exists()):
        return [Camera(tr(f"Cámara {i}", f"Camera {i}")) for i in (1, 2)]
    first = not path.exists()
    rows = json.loads((seed if first else path).read_text(encoding="utf-8-sig"))
    if not isinstance(rows, list) or len(rows) > MAX_CAMERAS:
        raise ValueError("Configuración inválida.")
    result = [Camera(**row) for row in rows]
    validate(result)
    if first and any(c.remember for c in result):
        raise ValueError("Inicio sin credenciales.")
    return result


def save(cameras, path=PREFS):
    path.parent.mkdir(parents=True, exist_ok=True)
    validate(cameras)
    payload = json.dumps([asdict(c) for c in cameras], ensure_ascii=False, indent=2)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
            tmp = Path(handle.name)
            handle.write(payload.encode("utf-8"))
        tmp.replace(path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def persist_verified(cameras, index, new, login, vault):
    """Called once on the GUI thread after the new stream delivers a frame.

    The list tracks persisted choices only. Preserve the old target until the
    file is replaced. Compensate a failed file write, even on a same-IP edit.
    Return a safe warning for partial failures, never a native error string.
    """
    old = cameras[index]
    updated = cameras.copy()
    updated[index] = new
    validate(updated)
    previous = None
    if new.remember:
        try:
            previous = vault.read(index, new)
            vault.write(index, new, login)
        except Exception:
            return tr("Windows no pudo guardar el acceso. Se mantiene la configuración anterior.",
                      "Windows could not save the login. Previous settings kept.")
    try:
        save(updated)
    except OSError:
        if new.remember:
            try:
                if previous is None:
                    vault.forget(index, new)
                else:
                    vault.write(index, new, previous)
            except Exception:
                return tr(f"No se guardaron las preferencias y falló la restauración. "
                        f"Revisá las credenciales de {PROFILE} en Windows.",
                       "Save and rollback failed. Check NexoVision credentials in Windows.")
        return tr("No se guardaron las preferencias. Revisá los permisos y el espacio en disco.",
                  "Settings could not be saved. Check permissions and disk space.")
    cameras[index] = new
    if old.remember and (not new.remember or new.endpoint != old.endpoint):
        try:
            vault.forget(index, old)
        except Exception:
            return tr(f"Se guardó la configuración pero quedó una credencial anterior. "
                    f"Revisá las credenciales de {PROFILE} en Windows.",
                       "Preferences saved. Remove stale NexoVision credentials in Windows.")
    return None


@dataclass(frozen=True)
class Anonymous:
    """Opt-in playback of an open feed. Never passed to WinCred."""


class Vault:
    def __init__(self, profile=PROFILE):
        self.profile = profile

    def target(self, index, ip):
        return f"{self.profile}/Cam{index + 1}/{ip}"

    def key(self, index, cam):
        # Legacy releases used a single fixed port.
        host = cam.ip if self.profile != PROFILE else cam.endpoint
        return self.target(index, host)

    def read(self, index, cam):
        if not cam.remember or not cam.ip:
            return None
        import win32cred as api
        try:
            item = api.CredRead(self.key(index, cam), api.CRED_TYPE_GENERIC)
        except Exception as exc:
            if getattr(exc, "winerror", None) == 1168:
                return None
            raise
        return Login(item["UserName"], item["CredentialBlob"].decode("utf-16-le"))

    def write(self, index, cam, login):
        import win32cred as api
        api.CredWrite(dict(Type=api.CRED_TYPE_GENERIC, TargetName=self.key(index, cam),
                           UserName=login.user, CredentialBlob=login.password.encode("utf-16-le"),
                           Persist=api.CRED_PERSIST_LOCAL_MACHINE), 0)

    def forget(self, index, cam):
        import win32cred as api
        try:
            api.CredDelete(self.key(index, cam), api.CRED_TYPE_GENERIC, 0)
        except Exception as exc:
            if getattr(exc, "winerror", None) != 1168:
                raise


def previous_profile(base=BASE):
    """Never import silently. Prefer the most recent candidate over 0.1."""
    if (base / "cameras.json").exists():
        return None
    for name in ("TapoVision-1-Preview", "TapoVision-Preview", "TapoVision"):
        path = base.parent / name / "cameras.json"
        if path.is_file() and path.parent != base:
            return path
    return None


def import_settings(path):
    """Import names and addresses first. Copy logins only after live video."""
    old = load(path, path)
    cameras = [replace(c, remember=False) for c in old]
    save(cameras)
    return cameras, old, Vault(path.parent.name)
