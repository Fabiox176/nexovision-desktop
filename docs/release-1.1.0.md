## Grabaciones desde la microSD de Tapo

Elegí una cámara y una fecha para consultar los eventos, recorrer la línea de tiempo, reproducir con audio a velocidades de 0,5× a 4× y exportar un tramo a MP4. La vista en vivo de las demás cámaras sigue disponible.

- Se validó el acceso a grabaciones en dos Tapo C310. La compatibilidad depende del firmware y de PyTapo, una biblioteca no oficial. Los demás perfiles conservan la vista RTSP en vivo.
- Cada tramo se descarga temporalmente y dura hasta tres minutos. El acceso usa la contraseña de TP-Link ID, separada de la cuenta RTSP. Confirmá la IP antes de ingresar la clave. Guardarla en Windows es optativo.
- [Guía de grabaciones](https://github.com/Fabiox176/nexovision-desktop/blob/v1.1.0/docs/playback.md) · [Pruebas y límites](https://github.com/Fabiox176/nexovision-desktop/blob/v1.1.0/docs/validation.md)

## Instalación o actualización en Windows x64

Cerrá el visor anterior. Elegí **Setup** para uso diario o extraé el **Portable** en una carpeta nueva. Se conserva el perfil de Windows. Mantené la versión anterior hasta verificar la actualización. El primer inicio prepara 33 componentes con tu permiso (291 MiB). Reservá 1,5 GiB. [Preparación sin conexión](https://github.com/Fabiox176/nexovision-desktop/blob/v1.1.0/README.md#preparación-sin-conexión).

Los archivos se publican sin firma Authenticode. Compará el SHA-256 con el de tu archivo en **SHA256SUMS.txt** antes de abrirlo.

```powershell
Get-FileHash -Algorithm SHA256 .\NexoVision-1.1.0-Setup-x64.exe
```

La serie 1.1.x queda en mantenimiento para correcciones de seguridad, regresiones y compatibilidad.
