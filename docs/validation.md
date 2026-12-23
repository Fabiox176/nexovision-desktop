# Validación de la candidata 1.0.0-rc.2

## Evidencia reproducible

Pruebas realizadas en Linux, Qt en modo offscreen y LibVLC 3.0.24. La pantalla de demostración muestra señales sintéticas. Las pruebas automatizadas usan credenciales ficticias y no requieren cámaras.

| Prueba | Resultado observado |
| --- | --- |
| unittest discover | 60 pruebas aprobadas, incluidos perfiles, rutas, credenciales simuladas, importación, selección de canal, cambios de idioma y respuestas ONVIF sintéticas |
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

## Pendiente antes de declarar estable la versión 1.0.0

- [ ] Probar el instalador y el portable en Windows x64 sin VLC instalado, con un usuario estándar. Verificar inicio, accesos directos, perfil compartido y desinstalación.
- [ ] Probar importación aceptada y rechazada. Confirmar que el perfil de origen se conserva y que WinCred funciona al reiniciar.
- [ ] Verificar video RTSP real en las dos calidades, silencio inicial, sonido, captura y reconexión tras una interrupción.
- [ ] Probar descubrimiento con una interfaz activa, con dos interfaces y sin respuestas. Verificar manualmente cada dirección.
- [ ] Probar dos canales de un mismo DVR/NVR y documentar fabricante, modelo y firmware cuando exista evidencia.
- [ ] Medir consumo y estabilidad en una sesión prolongada. Revisar firma, licencias de módulos y fuentes antes de publicar instaladores.

Al reportar un problema, incluí versión de Windows, perfil, calidad y pasos. Omití IP, rutas privadas, credenciales, capturas reales y archivos de configuración.
