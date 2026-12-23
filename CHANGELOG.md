# Bitácora de NexoVision Desktop

## 1.0.0-rc.2 · 23 de diciembre de 2026

Primera publicación del código de NexoVision Desktop. La numeración continúa la etapa de pruebas de TapoVision.

- Se incorporaron las plantillas de rutas para Tapo, Hikvision/HiLook, Dahua y Reolink, el puerto configurable y el modo RTSP personalizado.
- Se identifica cada fuente por dirección, puerto, perfil, canal y ruta. Así se pueden ver varios canales de un mismo grabador.
- Se agregó la búsqueda ONVIF bajo demanda con selección de interfaz y confirmación manual del equipo.
- Se incluyó LibVLC en ambos formatos de Windows para evitar la dependencia de una instalación externa.
- La interfaz permite elegir español o inglés y guarda esa preferencia por usuario.
- Se mantuvieron la grilla de uno a cuatro paneles, las capturas manuales, el audio por panel y los reintentos limitados.
- La importación opcional conserva el perfil anterior. Solo se copian accesos después de recibir imagen.

La validación de Windows y equipos físicos figura en el [plan de pruebas](docs/validation.md).
