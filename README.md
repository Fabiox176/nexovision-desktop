# NexoVision Desktop

**Visor RTSP local para Windows x64** · 1.0.0 · Español / English · [Licencia MIT](LICENSE)

Una sola ventana para ver hasta cuatro cámaras IP o canales de un grabador. Cada panel se puede ampliar, pausar y reconectar por separado. Funciona en la red local, sin servidor intermedio ni cuenta de NexoVision.

![NexoVision Desktop con dos señales sintéticas de laboratorio](docs/visor-demo.png)

**v1.0.0 estable para visualización local.** El repositorio distribuye el código fuente y los scripts de compilación. Las dos señales de la imagen son sintéticas. La prueba de campo se hizo en RC2 con Tapo C310. Las demás marcas tienen plantillas documentadas, con validación física pendiente. Ver [alcance de las pruebas](docs/validation.md).

### Guías de conexión

Presioná **F1** o **Guía**. Dentro de Configurar cámara se abre la ayuda del perfil elegido. La guía viene incluida en ambos paquetes y se puede leer sin Internet.

[TP-Link Tapo](docs/camaras.md#tp-link-tapo) · [Hikvision](docs/camaras.md#hikvision) · [HiLook](docs/camaras.md#hilook) · [Dahua](docs/camaras.md#dahua) · [Reolink](docs/camaras.md#reolink) · [Otra marca](docs/camaras.md#rtsp-personalizado) · [ONVIF y diagnóstico](docs/camaras.md#onvif-y-diagnóstico)

**Actualización desde RC2.** Cerrá el visor anterior, instalá la versión nueva y abrí NexoVision Desktop 1.0.0. Las dos versiones comparten el perfil de Windows. Verificá el video al iniciar y al volver a abrir. Podés desinstalar RC2 una vez que lo confirmes. Conservá los datos del perfil.

[Primeros pasos](#primeros-pasos) · [Compilar](#compilar-para-windows-x64) · [Bitácora](CHANGELOG.md) · [English](#english)

## Primeros pasos

1. Si tenés un paquete para Windows, extraé todo el ZIP y ejecutá el instalador o abrí `NexoVision.exe` dentro de la carpeta portable. Ambos incluyen LibVLC. Para usar el código del repositorio seguí las instrucciones de desarrollo de abajo.
2. En **Conectar** elegí un perfil. Escribí la IPv4 privada o seleccioná **Buscar ONVIF**, elegí la interfaz de red y pulsá **Buscar**. Confirmá que la dirección pertenece a tu equipo.
3. Verificá el puerto RTSP, la calidad y el canal. Ingresá la cuenta local de cámara o grabador. Usá **Sin autenticación** únicamente para una fuente abierta que estés autorizado a ver.
4. Elegí **Recordar en Windows** si querés recuperar el acceso al iniciar. El visor espera el primer cuadro antes de guardar una conexión nueva.
5. Para sumar otro canal del mismo grabador, repetí la dirección y cambiá el canal. Si el equipo se sobrecarga, probá el flujo secundario.

| Control | Función |
| --- | --- |
| Doble clic · Esc | Ampliar un panel y volver a la grilla |
| F11 · M | Alternar la vista de solo video y silenciar todas las fuentes |
| Menú de tres puntos | Editar, consultar el diagnóstico o quitar la fuente |
| Cámara fotográfica | Guardar manualmente el cuadro visible en PNG |
| EN / ES | Cambiar el idioma sin cerrar el visor |

## Perfiles y límites

Las plantillas generan rutas habituales. La compatibilidad depende del modelo, el firmware, el códec, la configuración RTSP y los permisos de la cuenta. Un perfil disponible no garantiza que el equipo funcione.

| Perfil | Ejemplo principal | Ejemplo secundario |
| --- | --- | --- |
| [TP-Link Tapo](https://www.tp-link.com/ar/support/faq/2680/) | `/stream1` | `/stream2` |
| [Hikvision / HiLook](https://supportusa.hikvision.com/support/solutions/articles/17000129064-how-do-i-get-my-rtsp-stream-) · canal 2 | `/Streaming/Channels/201` | `/Streaming/Channels/202` |
| [Dahua](https://dahuawiki.com/Remote_Access/Embed_Video_Feed_On_Website) · canal 2 | `/cam/realmonitor?channel=2&subtype=0` | `/cam/realmonitor?channel=2&subtype=1` |
| [Reolink](https://support.reolink.com/articles/900000630706-Introduction-to-RTSP/) · canal 2 | `/Preview_02_main` | `/Preview_02_sub` |
| Personalizado | `rtsp://10.44.0.9:8554/live` | La ruta determina el flujo |

- Se aceptan IPv4 privadas RFC 1918 y puertos del 1 al 65535. La ruta personalizada admite un conjunto limitado de selectores numéricos definidos en [sources.py](sources.py). Al pegar una URL con un destino distinto, el formulario borra el acceso y pide confirmación.
- La detección ONVIF usa WS-Discovery durante cuatro segundos. Presenta los dispositivos que responden en la subred elegida. No sigue direcciones anunciadas ni configura el equipo. Si falla, se puede ingresar la IP manualmente.
- El alcance es visualización local y capturas manuales. Quedan fuera la grabación, el control PTZ, el acceso por nube y la búsqueda de dispositivos en otras redes.

## Privacidad

Usá una red de confianza y una cuenta con permisos de visualización. RTSP convencional no cifra el video. No expongas el puerto a Internet. Nunca escribas claves ni tokens en la ruta.

Los dos formatos comparten `%LOCALAPPDATA%\NexoVision\cameras.json` con nombres, direcciones y rutas en texto claro. Los accesos recordados se almacenan en el Administrador de credenciales de Windows. Se ofrece importar un perfil de TapoVision si existe y aún no hay configuración de NexoVision. La importación requiere aprobación y deja intacto el perfil anterior. La desinstalación conserva los datos del usuario. [LEEME.txt](LEEME.txt) explica cómo eliminarlos.

## Arquitectura

- [ui.py](ui.py) mantiene una grilla Qt con uno a cuatro paneles. [language.py](language.py) conserva el idioma elegido.
- [playback.py](playback.py) usa un hilo de reproducción por fuente. Entrega a Qt el cuadro más reciente y limita los reintentos a esperas de 3, 8 y 20 segundos ante fallas consecutivas.
- [config.py](config.py) guarda preferencias mediante reemplazo atómico y separa las credenciales por panel y destino. [discovery.py](discovery.py) se activa a pedido.
- [package_portable.py](package_portable.py) verifica los insumos, copia una lista explícita de archivos y compila el lanzador nativo. [setup.nsi](setup.nsi) genera la instalación por usuario.

## Desarrollo

En Windows usá Python 3.12 x64 y VLC de escritorio 3.x x64 para ejecutar directamente desde el código. Las pruebas unitarias usan dobles de los dispositivos y de WinCred.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe main.py
```

## Compilar para Windows x64

Con el entorno anterior, Zig 0.13.0 y NSIS 3.11 en el PATH, ejecutá desde la raíz del proyecto. Usá una carpeta de salida nueva.

```powershell
.\.venv\Scripts\python.exe download.py
.\.venv\Scripts\python.exe package_portable.py downloads dist/NexoVision-1.0.0 --makensis makensis
```

El primer paso descarga seis archivos y comprueba sus SHA-256 contra [checksums.txt](checksums.txt). El segundo genera la carpeta portable y el instalador. Omití `--makensis makensis` para generar solo la carpeta. Los binarios carecen de firma digital. La compilación cruzada desde Linux usa Qt con `QT_QPA_PLATFORM=offscreen`.

## Licencia

Copyright © 2026 Fabio Romero.

El código y la documentación propios de NexoVision Desktop se publican bajo la [licencia MIT](LICENSE). Podés usarlos, modificarlos, distribuirlos y vender copias. Incluí el aviso de copyright y el texto de la licencia en todas las copias o partes sustanciales del software.

Los [componentes de terceros](THIRD_PARTY.md) conservan sus respectivas licencias. Antes de redistribuir un paquete de Windows, revisá también las condiciones de las bibliotecas y los módulos que contiene.

## English

NexoVision's own code and documentation are available under the [MIT License](LICENSE), including commercial use. [Third-party components](THIRD_PARTY.md) retain their own licenses.

Windows x64 desktop viewer for up to four local RTSP streams. Stable release for local viewing. Press **F1** to read the [device guide](docs/cameras.md). The repository contains source and build scripts. Run the development commands above with Python 3.12 and desktop VLC 3.x, or build with Zig and NSIS to bundle LibVLC. Click **EN**, select **Connect**, choose a profile and enter the device's private IPv4 address, port and credentials. ONVIF discovery is optional. Verify addresses before use. Only use trusted networks and devices you are authorized to access. Paths are stored in clear text. Keep secrets out of URLs. No continuous recording. Two Tapo C310 devices were tested on Windows with RC2. Other hardware profiles await field validation.

---

Proyecto independiente. Sin afiliación con Nexwell Engineering, NexoVision+ Cam, TP-Link, VideoLAN ni los fabricantes mencionados. Consultá los [avisos de terceros](THIRD_PARTY.md).
