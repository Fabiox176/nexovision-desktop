# Componentes de terceros

La [licencia MIT](LICENSE) cubre el código y la documentación propios de NexoVision Desktop. Cada dependencia conserva sus condiciones. Esta revisión describe la distribución de la versión 1.1.0 y sus límites.

## Qué se publica

- El portable contiene el lanzador compilado, los archivos del proyecto enumerados en [package_portable.py](package_portable.py), las guías, el manifiesto y los avisos. El instalador agrega el código de instalación y desinstalación de [NSIS](https://nsis.sourceforge.io/License), con compresión zlib. El compilador de NSIS se usa durante la construcción.
- El lanzador utiliza .NET Framework 4.8 del sistema. Los paquetes públicos no incorporan Python, los paquetes de PyPI ni el motor de VideoLAN. Los videos de prueba e imageio-ffmpeg se usan en el laboratorio de integración.
- Para la instalación individual, el lanzador verifica los 33 archivos de [checksums.txt](checksums.txt) y el ensamblador vuelve a validarlos. Se pueden aportar localmente o descargar con autorización. Se conservan las bibliotecas dinámicas por separado.

## Componentes preparados en el equipo

| Componente | Procedencia y avisos |
| --- | --- |
| CPython 3.12.10 para Windows x64 | [Distribución y fuentes](https://www.python.org/ftp/python/3.12.10/) · [Licencia y avisos](https://docs.python.org/3.12/license.html). Se conserva `deps/runtime/LICENSE.txt` y se ajusta `python312._pth` para cargar la aplicación. |
| PySide6 Essentials y Shiboken 6.8.3 | [Qt for Python](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.8.3/) · Los metadatos de los paquetes informan LGPLv3, GPLv2 o GPLv3. Se seleccionan los enlaces usados por el visor y se conservan sus metadatos. |
| Qt 6.8.3 | [Fuentes](https://download.qt.io/archive/qt/6.8/6.8.3/) · [Condiciones de Qt](https://www.qt.io/development/open-source-lgpl-obligations) · [LGPLv3](licenses/LGPL-3.txt) · [GPLv3](licenses/GPL-3.txt). El visor utiliza bibliotecas dinámicas y los complementos de plataforma de Windows y de pruebas. Revisá las condiciones de cada módulo y de las bibliotecas de soporte incluidas en los paquetes originales. |
| python-vlc 3.0.21203 | [Distribución y fuentes](https://pypi.org/project/python-vlc/3.0.21203/). LGPLv2.1 o posterior. Se extrae el paquete con su licencia en `deps/runtime`. |
| pywin32 311 | [Fuentes](https://github.com/mhammond/pywin32/tree/b311). Se usa WinCred con sus módulos auxiliares y se conserva el aviso de Mark Hammond en `deps/runtime/pywin32-license.txt`. |
| VideoLAN 3.0.24 | [Distribución y fuentes](https://download.videolan.org/pub/videolan/vlc/3.0.24/) · [Dependencias](https://download.videolan.org/pub/videolan/contrib/) · [Licencias de VLC y LibVLC](https://github.com/videolan/vlc/blob/master/README.md). En `deps/engine` se seleccionan LibVLC, el núcleo y módulos de reproducción, junto con los avisos del archivo original. La licencia de LibVLC no se extiende automáticamente a todos los módulos y códecs. |

## Modificación y redistribución

Para reemplazar bibliotecas compatibles, cerrá el visor y conservá las rutas de `deps/runtime` y `deps/engine`. Se permite modificar las bibliotecas bajo LGPL y depurar los cambios. La verificación se aplica a los archivos de preparación. El lanzador no sobrescribe las bibliotecas en cada arranque.

Si publicás una variante con `downloads` o `deps`, estarás redistribuyendo componentes adicionales. Antes de hacerlo, revisá las licencias, avisos y obligaciones de entrega de fuentes correspondientes a cada binario, incluidas las dependencias transitivas y los módulos de video. Esta revisión no certifica una redistribución de esos binarios.

## Reproducción de la microSD

El equipo descarga [PyTapo 3.4.46](https://pypi.org/project/pytapo/3.4.46/) (MIT) y dependencias de PyPI identificadas por versión, URL y SHA-256 en checksums.txt. La instalación local conserva sus avisos de distribución en las carpetas dist-info. [FFmpeg y FFprobe 9.1](https://github.com/GyanD/codexffmpeg/releases/tag/9.1) se extraen del paquete Essentials de Gyan (GPLv3) en deps/video y se ejecutan como procesos externos. [Fuentes y licencias de FFmpeg](https://ffmpeg.org/legal.html). El instalador y el ZIP portable se distribuyen sin esos binarios.
