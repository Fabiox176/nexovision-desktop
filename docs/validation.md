# Validación de NexoVision Desktop

## 1.1.0 · Grabaciones y paquetes para Windows

| Entorno | Evidencia y alcance |
| --- | --- |
| Dos Tapo C310 con microSD y detección de movimiento | En el laboratorio 0.2 se confirmó consulta, descarga, reproducción externa con audio y horarios coincidentes con Tapo. En Windows se confirmó el funcionamiento de la versión integrada 1.1.0-rc.1. No hubo una verificación física individual de todos los controles de la versión final. |
| Linux con Qt sin pantalla, LibVLC, FFmpeg y FFprobe | 88 pruebas superadas con `NV_MEDIA_TEST=1 python -B -m unittest discover -v`. Se simulan los dispositivos y el almacén de credenciales. |
| Ciclos de reproducción local | 40 aperturas y cierres con un MP4 sintético, al menos 15 cuadros distintos por ciclo y comprobación del cierre del reproductor y borrado del directorio temporal. Pico de memoria residente del proceso de 221,3 MiB en esta ejecución. No mide descargas reales ni uso prolongado. |
| Windows Server 2022 | El [flujo de publicación](../.github/workflows/windows.yml) exige comprobar los dos [paquetes](../tools/windows_qa.py), incluidas las pruebas con video, antes de publicar. [Ejecuciones en GitHub Actions](https://github.com/Fabiox176/nexovision-desktop/actions/workflows/windows.yml). |

Para repetir los ciclos en Linux, usá `QT_QPA_PLATFORM=offscreen python -B -m tests.recording_cycles video.mp4 40` con un MP4 de prueba de varios segundos. La salida indica ciclo, segundos acumulados, memoria residente y máximo en MiB.

La regresión sintética se ejecuta con `NV_MEDIA_TEST=1`, Qt en modo offscreen, FFmpeg, FFprobe y LibVLC disponibles. Cubre autenticación simulada, separación de claves, cambio de cámara, calendario, reproducción de un evento sintético con pista de audio, pausa, velocidad, salto, exportación y limpieza. No comprueba que un usuario escuche el audio por sus parlantes.

## 1.0.1 · Distribución para Windows x64

En la [prueba previa en Windows Server 2022](https://github.com/Fabiox176/nexovision-desktop/actions/runs/51491716130) pasaron 70 pruebas unitarias. El [flujo de publicación](../.github/workflows/windows.yml) repite la construcción y los controles sobre los archivos que se distribuyen. [Código de las verificaciones](../tools/windows_qa.py).

| Prueba | Resultado de la ejecución previa |
| --- | --- |
| Portable extraído en una ruta con espacios | Rechazó un archivo local alterado antes de generar el entorno. Con los seis archivos correctos completó la preparación sin Internet y reutilizó el entorno al repetirla. |
| Instalador por usuario | La instalación silenciosa creó el acceso en Inicio y el desinstalador. Se verificaron los archivos y la preparación con descargas de los proveedores. |
| Apertura desde NexoVision.exe en ambos formatos | Con un perfil nuevo, se detectó la ventana con el título esperado. Se cerró y liberó el bloqueo del perfil. |
| Reproducción sintética en ambos entornos | Cuatro paneles en el portable con pausa, reanudación, foco y cierre. Dos paneles simultáneos y ampliación en la instalación por usuario. |
| Desinstalación silenciosa | Retiró el acceso directo y los archivos instalados. Conservó un archivo ajeno creado como control. |

El instalador usó el modo silencioso y el lanzador recibió instrucciones explícitas de preparación. Los diálogos interactivos, las cuentas de cámaras y la calidad visual requieren una prueba manual. Las señales de laboratorio provienen de archivos locales y la reproducción se probó con Qt en modo offscreen.

## Medición de laboratorio en Linux

Durante 300 segundos se reprodujo el mismo video sintético local de 640 × 360 a 20 fps en dos decodificadores independientes. Con PySide6 6.8.3 y LibVLC 3.0.24 se observaron 5.839 y 5.837 cambios de imagen. La mayor espera observada entre sondeos sin cambio fue de 0,309 y 0,269 segundos por panel. Se midieron 80,29 segundos de CPU del proceso y 214,9 MiB de memoria residente máxima. El control falla si un panel deja de avanzar durante más de cinco segundos.

Estos valores corresponden a una sola ejecución en Linux con Qt fuera de pantalla. Los cambios de imagen muestreados no equivalen al recuento de cuadros decodificados. El ensayo no mide latencia de red, consumo en Windows ni estabilidad durante una jornada.

Para repetirla con Linux, Python 3.12, las dependencias del proyecto, LibVLC 3.x y FFmpeg, ejecutá lo siguiente.

```sh
ffmpeg -f lavfi -i testsrc2=size=640x360:rate=20 -t 10 -c:v mpeg4 patron.mp4
ffmpeg -stream_loop 39 -i patron.mp4 -t 380 -c copy movimiento.mp4
QT_QPA_PLATFORM=offscreen python -B -m tests.benchmark movimiento.mp4 300
```

## Antecedentes de 1.0.0 y RC2

El alcance estable es la visualización local por RTSP. La versión 1.0.0 conserva el motor de RC2. Se actualizan la interfaz de ayuda, las guías y los paquetes.

| Entorno | Versión | Evidencia |
| --- | --- | --- |
| Windows x64, dos TP-Link Tapo C310 | RC2 | El usuario confirmó instalación, video en ambas cámaras y recuperación al cerrar y volver a abrir la aplicación |
| Laboratorio Linux con Qt y LibVLC | 1.0.0 | Pruebas de lógica, guías, interfaz y reproducción sintética |
| Hikvision, HiLook, Dahua y Reolink | 1.0.0 | Plantillas y ejemplos contrastados con documentación. Pendiente prueba con hardware |
| ONVIF | 1.0.0 | Análisis de respuestas simuladas. Pendiente verificar multicast en una LAN física |

La prueba de RC2 no verifica el instalador final, un reinicio completo de Windows ni una sesión prolongada.

### Evidencia reproducible de 1.0.0

Pruebas realizadas en Linux, Qt en modo offscreen y LibVLC 3.0.24. La pantalla de demostración muestra señales sintéticas. Las pruebas automatizadas usan credenciales ficticias y no requieren cámaras.

| Prueba | Resultado observado |
| --- | --- |
| unittest discover | 66 pruebas aprobadas, incluidos perfiles, rutas, credenciales simuladas, importación, selección de canal, cambios de idioma y respuestas ONVIF sintéticas |
| smoke_video | Dos videos simultáneos, cuadros nuevos en las dos salidas y ampliación |
| smoke_grid | Cuatro paneles, pausa de uno sin detener el segundo, reanudación, pantalla completa, restauración y cierre |

Para repetir las pruebas de reproducción, generá dos videos con FFmpeg o usá dos archivos locales de al menos ocho segundos. Desde la raíz, con las dependencias instaladas y LibVLC 3.x disponible, ejecutá lo siguiente.

```sh
ffmpeg -f lavfi -i testsrc2=size=1280x720:rate=20 -t 12 -c:v mpeg4 prueba-a.mp4
ffmpeg -f lavfi -i smptebars=size=640x360:rate=20 -t 12 -c:v mpeg4 prueba-b.mp4
python -m unittest discover -v
python -m tests.smoke_video prueba-a.mp4 prueba-b.mp4
python -m tests.smoke_grid prueba-a.mp4 prueba-b.mp4
```

## Pruebas de campo pendientes para ampliar la cobertura

- [ ] Recorrer los diálogos del instalador y del portable en una PC Windows x64 sin VLC instalado, con un usuario estándar. Verificar inicio, accesos directos, perfil compartido y desinstalación.
- [ ] Probar importación aceptada y rechazada. Confirmar que el perfil de origen se conserva y que WinCred funciona al reiniciar.
- [ ] Verificar video RTSP real en las dos calidades, silencio inicial, sonido, captura y reconexión tras una interrupción.
- [ ] Probar descubrimiento con una interfaz activa, con dos interfaces y sin respuestas. Verificar manualmente cada dirección.
- [ ] Probar dos canales de un mismo DVR/NVR y documentar fabricante, modelo y firmware cuando exista evidencia.
- [ ] Medir consumo y estabilidad con cámaras reales durante una jornada en Windows.

Al reportar un problema, incluí versión de Windows, perfil, calidad y pasos. Omití IP, rutas privadas, credenciales, capturas reales y archivos de configuración.
