"""Translations for controls and player status. User-provided names stay unchanged."""
from PySide6.QtCore import QLocale, QSettings

current = "es"
EN = {
    "Más opciones": "More options", "Activar o silenciar audio": "Toggle audio",
    "Guardar captura PNG": "Save PNG snapshot", "Reconectar": "Reconnect",
    "Pausar cámara": "Pause camera", "Reanudar cámara": "Resume camera",
    "Ampliar o restaurar": "Expand or restore", "Configurar cámara": "Camera settings",
    "Diagnóstico": "Diagnostics", "Quitar cámara": "Remove camera",
    "Conectar": "Connect", "Configurar": "Settings", "Alta": "High", "Liviana": "Low",
    "Cancelar": "Cancel", "Revisar credencial": "Check login", "Desconectando": "Disconnecting",
    "Sin configurar": "Not set up", "En pausa": "Paused", "En vivo": "Live",
    "Conectando": "Connecting", "Sin señal": "No signal", "Error de reproducción": "Playback error",
    "Listo para conectar": "Ready", "Conectá una cámara de tu red": "Connect a local camera",
    "Ingresá la cuenta de cámara": "Enter the camera login",
    "Conexión en pausa": "Connection paused", "Silenciar todas las cámaras (M)": "Mute all (M)",
    "Solo video (F11)": "Video only (F11)", "Agregar una cámara": "Add a camera",
    "Agregar cámara": "Add camera", "Red local": "Local network",
    "Doble clic para ampliar    ·    F11 solo video    ·    Esc para volver":
        "Double-click to expand    ·    F11 video only    ·    Esc to return",
    "Esc o doble clic para volver": "Esc or double-click to return",
    "Guardar captura": "Save snapshot", "Captura": "Snapshot",
    "No se pudo guardar la imagen.": "Could not save the snapshot.",
    "Preferencias": "Preferences", "Cámaras": "Cameras", "Credenciales": "Credentials",
    "Cerrando": "Closing", "Cerrando las conexiones…": "Closing connections…",
    "Revisá la conexión y la cuenta del dispositivo": "Check network and device login",
}


def tr(es, en=None):
    if current == "es":
        return es
    if es.startswith("Reintento en "):
        return es.replace("Reintento en ", "Retry in ")
    return en if en is not None else EN.get(es, es)


def initialize():
    global current
    default = "es" if QLocale.system().language() == QLocale.Language.Spanish else "en"
    value = QSettings("NexoVision", "Desktop").value("language", default)
    current = value if value in ("es", "en") else default


def toggle():
    global current
    current = "en" if current == "es" else "es"
    QSettings("NexoVision", "Desktop").setValue("language", current)
