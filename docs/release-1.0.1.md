**Visor de hasta cuatro cámaras IP o canales RTSP en una ventana de Windows x64.** Incluye guías por fabricante en español e inglés, disponibles con F1.

### Elegí un formato

- **NexoVision-1.0.1-Setup-x64.exe** instala el visor para tu usuario y crea un acceso en Inicio. Recomendado para uso diario.
- **NexoVision-1.0.1-Portable-x64.zip** se extrae completo en una carpeta nueva. Abrí `NexoVision.exe`. El perfil se guarda en Windows y se comparte con el instalador.
- **SHA256SUMS.txt** contiene las dos sumas de integridad. Compará el resultado de `Get-FileHash .\NexoVision-1.0.1-Setup-x64.exe -Algorithm SHA256` o usá el nombre del ZIP. Los ejecutables carecen de firma Authenticode.

### Primer inicio y actualización

Cerrá la versión anterior. Se necesita Windows x64 con .NET Framework 4.8 y 600 MiB libres. Con tu permiso, el primer inicio descarga seis componentes de Python, PyPI y VideoLAN (169 MiB) y verifica sus sumas antes de extraerlos. También podés [prepararlos sin conexión](https://github.com/Fabiox176/nexovision-desktop/tree/v1.0.1#preparación-sin-conexión). Una vez preparado, el visor funciona en la red local sin Internet.

Si venís de 1.0.0 o RC2, comprobá tus cámaras al abrir y volver a abrir el visor antes de desinstalar la versión anterior. Conservá el perfil. Usá una red de confianza y mantené RTSP fuera de Internet.

### Alcance de la versión

Se actualizó la distribución y se mantuvo el motor de video. La validación automática cubre ambos paquetes, la preparación local y por Internet, el rechazo de archivos alterados, la reproducción sintética y la desinstalación. La prueba con dos Tapo C310 físicas corresponde a RC2. La compatibilidad de otros modelos depende del equipo y su configuración.

[Guía por fabricante](https://github.com/Fabiox176/nexovision-desktop/blob/v1.0.1/docs/camaras.md) · [Pruebas](https://github.com/Fabiox176/nexovision-desktop/blob/v1.0.1/docs/validation.md) · [Licencia MIT](https://github.com/Fabiox176/nexovision-desktop/blob/v1.0.1/LICENSE) · [Componentes de terceros](https://github.com/Fabiox176/nexovision-desktop/blob/v1.0.1/THIRD_PARTY.md)
