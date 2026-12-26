import os
from pathlib import Path
import sys


def main():
    if sys.platform == "win32":
        video = Path(sys.executable).resolve().parent.parent / "video"
        if video.is_dir():
            os.chdir(video)
            os.environ["PATH"] = str(video) + os.pathsep + os.environ["PATH"]
        os.environ["NO_PROXY"] = os.environ["no_proxy"] = "*"
        plugins = Path(sys.executable).parent / "PySide6" / "plugins"
        if plugins.exists():
            os.environ["QT_PLUGIN_PATH"] = str(plugins)
            os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = str(plugins / "platforms")
    from PySide6.QtWidgets import QApplication, QMessageBox
    from PySide6.QtCore import QLockFile
    from config import BASE, PREFS, load, previous_profile, import_settings
    from playback import load_vlc
    from ui import STYLE, Window
    app = QApplication(sys.argv)
    from language import initialize, tr
    initialize()
    app.setApplicationName("NexoVision")
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    try:
        vlc = load_vlc()
    except (Exception, SystemExit):
        QMessageBox.critical(None, "NexoVision", tr(
            "No se pudo cargar LibVLC. Volvé a extraer el paquete completo o reinstalá la aplicación.",
            "LibVLC could not load. Extract the entire package or reinstall the app."))
        return 1
    try:
        BASE.mkdir(parents=True, exist_ok=True)
        lock = QLockFile(str(BASE / "viewer.lock"))
        lock.setStaleLockTime(0)
        if not lock.tryLock(0):
            QMessageBox.information(None, "NexoVision", tr(
                "Perfil ocupado. Revisá si NexoVision ya está abierto.",
                "Profile locked. Check whether NexoVision is already running."))
            return 1
        prior = previous_profile()
        imported = None
        if prior and QMessageBox.question(
                None, tr("Configuración anterior", "Previous settings"),
                tr(f"Se encontró el perfil {prior.parent.name}. ¿Querés copiar las cámaras y "
                "probar sus accesos recordados? Solo se guardarán las claves que reciban video. "
                "El perfil anterior quedará intacto.",
                   f"Import cameras and try saved logins from {prior.parent.name}? "
                   "Only logins that receive video will be saved. The old profile stays unchanged."),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            cameras, previous, source = import_settings(prior)
            imported = (previous, source)
        else:
            cameras = load()
    except (TypeError, ValueError, OSError):
        QMessageBox.critical(None, "NexoVision", tr(f"No se pudo leer o guardar el perfil. Revisá {PREFS} "
                             "y los permisos de la carpeta. Si elegiste importar, probá sin importar.",
                             f"Cannot access {PREFS}. Check permissions or skip import."))
        return 1
    window = Window(vlc, cameras)
    window.show()
    window.start_saved(imported)
    return app.exec()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        if sys.platform != "win32":
            raise
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, "Error de inicio. Extraé todo el ZIP y revisá LEEME.txt.",
                                        "NexoVision", 16)
        sys.exit(1)
