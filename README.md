# NexoVision Desktop

**Visor RTSP local para Windows x64** · 1.1.0 · Español / English · [Licencia MIT](LICENSE)

Una sola ventana para ver hasta cuatro cámaras IP o canales de un grabador. Cada panel se puede ampliar, pausar y reconectar por separado. Funciona en la red local, sin servidor intermedio ni cuenta de NexoVision.

**Novedad en 1.1.0** · [Grabaciones desde microSD](docs/playback.md) para cámaras Tapo compatibles. Las demás marcas conservan la vista en vivo.

![NexoVision Desktop con dos señales sintéticas de laboratorio](docs/visor-demo.png)

## Descargas para Windows x64

| Formato | Qué hacer |
| --- | --- |
| [Instalador 1.1.0](https://github.com/Fabiox176/nexovision-desktop/releases/download/v1.1.0/NexoVision-1.1.0-Setup-x64.exe) | Recomendado para uso diario. Instalá para tu usuario y abrí el visor desde Inicio. |
| [Portable 1.1.0](https://github.com/Fabiox176/nexovision-desktop/releases/download/v1.1.0/NexoVision-1.1.0-Portable-x64.zip) | Extraé todo en una carpeta nueva con permisos de escritura y abrí `NexoVision.exe`. |
| [SHA256SUMS.txt](https://github.com/Fabiox176/nexovision-desktop/releases/download/v1.1.0/SHA256SUMS.txt) | Comprobá la integridad del EXE o del ZIP antes de abrirlo. |

**Primer inicio.** Los paquetes incluyen el lanzador y el código del visor. Con tu aprobación, el lanzador obtiene 33 componentes de Python, PyPI, VideoLAN y GitHub (291 MiB), comprueba sus SHA-256 y prepara el entorno dentro de la carpeta del programa. Reservá 1,5 GiB de espacio. No hace falta instalar Python ni VLC por separado. Después podés ver tus cámaras sin Internet. [Preparación sin conexión](#preparación-sin-conexión).

Usá Windows x64 con .NET Framework 4.8. Los ejecutables no tienen firma Authenticode. Para comprobar el instalador ejecutá lo siguiente desde su carpeta en PowerShell y compará el resultado con la línea correspondiente de SHA256SUMS.txt. Si descargaste el portable, cambiá el nombre por el del ZIP. Ante una diferencia, descartá el archivo.

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath .\NexoVision-1.1.0-Setup-x64.exe
```

## Grabaciones de Tapo

Elegí una cámara Tapo y una fecha para consultar la actividad del día. Seleccioná un tramo en la línea de tiempo, reproducilo con audio o exportalo a MP4. Se descarga un archivo temporal por tramo de hasta tres minutos. Solo se pausa la vista en vivo de la cámara consultada.

![Reproductor de grabaciones con señales y eventos sintéticos](docs/grabaciones-demo.png)

El acceso usa PyTapo y la contraseña de TP-Link ID. Verificá el destino y leé la [guía de acceso y privacidad](docs/playback.md). Las dos capturas usan datos sintéticos. [Pruebas y límites por dispositivo](docs/validation.md).

### Guías de conexión

Presioná **F1** o **Guía**. Dentro de Configurar cámara se abre la ayuda del perfil elegido. La guía viene incluida en ambos paquetes y se puede leer sin Internet.

[TP-Link Tapo](docs/camaras.md#tp-link-tapo) · [Hikvision](docs/camaras.md#hikvision) · [HiLook](docs/camaras.md#hilook) · [Dahua](docs/camaras.md#dahua) · [Reolink](docs/camaras.md#reolink) · [Otra marca](docs/camaras.md#rtsp-personalizado) · [ONVIF y diagnóstico](docs/camaras.md#onvif-y-diagnóstico)

**Actualización desde 1.0.x o 1.1.0-rc.1** · Cerrá el visor anterior y abrí 1.1.0 desde Inicio o una carpeta nueva. Se reutiliza el perfil de Windows. Conservá la versión anterior hasta comprobar la imagen, las grabaciones y la reapertura.

[Primeros pasos](#primeros-pasos) · [Compilar](#compilar-para-windows-x64) · [Bitácora](CHANGELOG.md) · [English](#english)

## Primeros pasos

1. Completá la preparación inicial. Si hay un perfil anterior de NexoVision se reutiliza automáticamente. Los ZIP de código fuente de GitHub están destinados al desarrollo.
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
- Se admite la reproducción de grabaciones Tapo desde microSD. Quedan fuera la grabación continua en PC, el control PTZ, el acceso por nube y la búsqueda de dispositivos en otras redes.

## Privacidad

Usá una red de confianza y una cuenta con permisos de visualización. RTSP convencional no cifra el video. No expongas el puerto a Internet. Nunca escribas claves ni tokens en la ruta.

Los dos formatos comparten `%LOCALAPPDATA%\NexoVision\cameras.json` con nombres, direcciones y rutas en texto claro. Los accesos recordados se almacenan en el Administrador de credenciales de Windows. Se ofrece importar un perfil de TapoVision si existe y aún no hay configuración de NexoVision. La importación requiere aprobación y deja intacto el perfil anterior. La desinstalación conserva los datos del usuario. [LEEME.txt](LEEME.txt) explica cómo eliminarlos.

## Arquitectura

- [ui.py](ui.py) mantiene una grilla Qt con uno a cuatro paneles. [language.py](language.py) conserva el idioma elegido.
- [playback.py](playback.py) usa un hilo de reproducción por fuente. Entrega a Qt el cuadro más reciente y limita los reintentos a esperas de 3, 8 y 20 segundos ante fallas consecutivas.
- [config.py](config.py) guarda preferencias mediante reemplazo atómico y separa las credenciales por panel y destino. [discovery.py](discovery.py) se activa a pedido.
- [history.py](history.py) presenta la línea de tiempo y el reproductor. [recordings.py](recordings.py) prepara los intervalos, consulta la microSD y verifica el MP4.
- [Launcher.cs](Launcher.cs) gestiona el primer inicio y comprueba las descargas. [package_portable.py](package_portable.py) ensambla los componentes y limita los archivos distribuidos. [setup.nsi](setup.nsi) genera la instalación por usuario.

## Preparación sin conexión

En otro equipo conectado podés preparar el **portable completo** una vez, cerrar el visor y trasladar la carpeta completa, incluida `deps`, entre tus equipos. El perfil y las credenciales permanecen en la cuenta de Windows original.

Otra opción es bajar los 33 archivos de [checksums.txt](checksums.txt) sin cambiar sus nombres y colocarlos dentro de `downloads` junto a `NexoVision.exe`. Podés hacerlo en otra PC con Python 3.12 mediante `python app/download.py downloads` desde el portable extraído. Copiá esa carpeta al destino. Con el instalador la ubicación es `%LOCALAPPDATA%\Programs\NexoVision-1.1.0\downloads`. Para preparar en modo estrictamente local usá PowerShell en la carpeta del visor.

```powershell
$proceso = Start-Process .\NexoVision.exe -ArgumentList '--prepare-offline' -Wait -PassThru
$proceso.ExitCode
```

El código 0 indica que podés abrir el visor. El código 2 indica un error de preparación. Verificá los 33 archivos, permisos y espacio. Los archivos locales tienen prioridad y un hash incorrecto interrumpe la operación. Si una instalación preparada se daña, usá una carpeta limpia. El desinstalador respeta archivos ajenos, incluidos los de `downloads`.

## Desarrollo

En Windows usá Python 3.12 x64 y VLC de escritorio 3.x x64 para ejecutar directamente desde el código. Las pruebas unitarias usan dobles de los dispositivos y de WinCred.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe main.py
```

## Compilar para Windows x64

Con el entorno anterior, el compilador de .NET Framework de Windows x64 y NSIS 3 en el PATH, usá una carpeta de salida nueva.

```powershell
.\.venv\Scripts\python.exe download.py
.\.venv\Scripts\python.exe package_portable.py downloads dist/NexoVision-1.1.0 --makensis makensis
```

El ensamblador verifica los archivos de origen y genera un inventario de desinstalación. Omití `--makensis makensis` para crear solo la carpeta portable. El flujo [Windows x64](.github/workflows/windows.yml) genera los paquetes, los comprueba y calcula los hashes.

[Cómo colaborar](CONTRIBUTING.md) · [Seguridad](SECURITY.md) · [Reportar un error o proponer una mejora](https://github.com/Fabiox176/nexovision-desktop/issues/new/choose)

## Mantenimiento

La rama estable 1.1.x queda en mantenimiento. Se priorizan problemas de seguridad, regresiones reproducibles y correcciones de compatibilidad que afecten a las funciones actuales. Las funciones nuevas quedan en pausa. [Validación y reproducción de pruebas](docs/validation.md).

## Licencia

Copyright © 2026 Fabio Romero.

El código y la documentación propios de NexoVision Desktop se publican bajo la [licencia MIT](LICENSE). Podés usarlos, modificarlos, distribuirlos y vender copias. Incluí el aviso de copyright y el texto de la licencia en todas las copias o partes sustanciales del software.

Los [componentes de terceros](THIRD_PARTY.md) conservan sus respectivas licencias. Antes de redistribuir un paquete de Windows, revisá también las condiciones de las bibliotecas y los módulos que contiene.

## English

NexoVision's own code and documentation are available under the [MIT License](LICENSE), including commercial use. [Third-party components](THIRD_PARTY.md) retain their own licenses.

Windows x64 desktop viewer for up to four local RTSP streams. Version 1.1.0 includes microSD playback and MP4 export for compatible Tapo cameras. Press **F1** to read the [device guide](docs/cameras.md). [Review playback instructions](docs/playback.md) and compare the file hash with SHA256SUMS.txt. Packages are unsigned. On first launch, allow the viewer to prepare 33 verified dependencies (291 MiB). No separate VLC or Python install is needed. For offline setup, put the 33 files listed in checksums.txt in a downloads folder next to NexoVision.exe and run it with --prepare-offline. Click **EN**, select **Connect**, choose a profile and enter the device's private IPv4 address, port and credentials. ONVIF discovery is optional. Verify addresses before use. Only use trusted networks and devices you are authorized to access. Paths are stored in clear text. Keep secrets out of URLs. No continuous recording. See [field and automated tests](docs/validation.md) for Tapo C310 coverage. Other hardware profiles await field validation.

---

Proyecto independiente. Sin afiliación con Nexwell Engineering, NexoVision+ Cam, TP-Link, VideoLAN ni los fabricantes mencionados. Consultá los [avisos de terceros](THIRD_PARTY.md).
