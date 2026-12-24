# Bitácora de NexoVision Desktop

## Cambios posteriores a 1.0.0

- Se publica el código y la documentación propios bajo la [licencia MIT](LICENSE) a nombre de Fabio Romero. Se mantienen los avisos de terceros.
- Las próximas compilaciones del portable y del instalador incluirán `app/LICENSE` y el copyright en las propiedades de los ejecutables.

## 1.0.0 · 23 de diciembre de 2026

Primera versión estable del visor local para Windows x64.

- Se conserva el motor de reproducción de RC2, la configuración por usuario y el almacén de credenciales.
- Se incorpora una guía sin conexión en español e inglés, accesible con F1 o desde el perfil. Cubre cinco marcas, RTSP personalizado, ONVIF y diagnóstico.
- Se mejora la visibilidad de las casillas de autenticación y se agregan seis pruebas de ayuda y distribución.
- El instalador tiene su propio directorio y acceso directo para permitir una transición desde RC2.
- La validación física disponible corresponde a dos Tapo C310 en la versión RC2. Consultá la [matriz de pruebas](docs/validation.md) antes de elegir otros modelos.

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
