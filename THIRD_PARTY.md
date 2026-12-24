# Componentes de terceros

Las distribuciones cargan bibliotecas dinámicas. Los archivos originales se identifican por nombre y SHA-256 en [checksums.txt](checksums.txt). La [licencia MIT](LICENSE) cubre el código y la documentación propios de NexoVision Desktop. Los componentes de terceros mantienen sus respectivas licencias y avisos.

| Componente | Referencia y avisos |
| --- | --- |
| CPython 3.12.10 para Windows | [Fuentes de CPython](https://www.python.org/ftp/python/3.12.10/) y texto en `runtime/LICENSE.txt` |
| PySide6 Essentials, Shiboken y Qt 6.8.3 | [Qt](https://download.qt.io/archive/qt/6.8/6.8.3/) y [Qt for Python](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.8.3/). Véanse [LGPLv3](licenses/LGPL-3.txt) y [GPLv3](licenses/GPL-3.txt) |
| python-vlc 3.0.21203 | [Distribución y fuentes](https://pypi.org/project/python-vlc/3.0.21203/), código y licencia en `runtime` |
| pywin32 311 | [Fuentes](https://github.com/mhammond/pywin32/tree/b311) y `runtime/pywin32-license.txt` |
| LibVLC, núcleo y módulos de VideoLAN 3.0.24 | [Distribución y fuentes](https://download.videolan.org/pub/videolan/vlc/3.0.24/), [contribuciones](https://download.videolan.org/pub/videolan/contrib/). Se incluyen COPYING, AUTHORS, THANKS, NEWS y README en `engine`. Los módulos pueden tener licencias diferentes. |

Para sustituir bibliotecas compatibles, cerrá la aplicación y reemplazá los archivos correspondientes en `runtime` o `engine` conservando sus rutas. Se permite modificar las bibliotecas bajo LGPL y depurar los cambios. Para reconstruir los paquetes consultá [README](README.md) y el ensamblador. Revisá los avisos, las fuentes correspondientes y las condiciones de cada componente antes de redistribuir binarios.
