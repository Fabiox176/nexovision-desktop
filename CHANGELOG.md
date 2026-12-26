# Bitácora de NexoVision Desktop

## 1.1.0 · 26 de diciembre de 2026

- Se integran consultas por cámara y fecha, línea de tiempo, reproducción con controles y exportación MP4 para Tapo.
- Cada descarga se limita a un intervalo de hasta 180 segundos porque PyTapo mantiene el video en memoria. Las copias de reproducción son temporales.
- El acceso opcional en WinCred se separa del usuario local RTSP y requiere confirmación del destino.
- Las otras marcas mantienen la visualización en vivo. Se conserva el perfil de 1.0.1.
- Al retirar el último panel Tapo de una IP se intenta borrar su credencial de grabaciones. Se descartan transferencias incompletas y se limita el tamaño de las respuestas del historial.
- Se inicia el mantenimiento de 1.1.x. Se priorizan seguridad, regresiones y compatibilidad. Los ejecutables se publican sin firma Authenticode.

## 1.0.1 · 23 de diciembre de 2026

- Se publican un instalador por usuario y un portable para Windows x64, junto con sus sumas SHA-256. El código y la documentación propios incluyen la [licencia MIT](LICENSE) a nombre de Fabio Romero.
- Para separar la distribución del visor de las bibliotecas de terceros, el lanzador prepara las dependencias al primer inicio. Acepta archivos locales o descarga los que faltan con autorización. Verifica los seis archivos antes de extraerlos. [Decisión y alcance](THIRD_PARTY.md).
- Se mantiene el perfil de Windows de 1.0.0 y el motor de reproducción. Se incorpora una comprobación automatizada de los paquetes en Windows, con casos de integridad, preparación sin Internet, reproducción y desinstalación.
- Se documentan la [política de seguridad](SECURITY.md), el [proceso de contribución](CONTRIBUTING.md) y las [pruebas](docs/validation.md). Se agregan plantillas para informar problemas y proponer cambios.
- Los ejecutables se publican sin firma Authenticode.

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
