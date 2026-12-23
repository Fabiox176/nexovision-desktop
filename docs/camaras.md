# Cómo conectar tu cámara o grabador

Elegí tu marca. Los ejemplos usan datos ficticios. Cada panel admite una cámara o un canal. Los menús varían según el modelo y el firmware.

## Primeros pasos

1. Conectá la PC y el equipo a una red local de confianza. Comprobá que el modelo admita RTSP. Buscá la IPv4 privada y el puerto RTSP en el equipo o su aplicación.
2. En un panel vacío pulsá **Conectar**. En uno activo usá **Configurar**. Poné un nombre, elegí el perfil e ingresá la IP sin barras. El puerto inicial es 554. Cambialo si tu equipo indica otro.
3. Para un grabador usá su dirección y elegí un canal habilitado. Para una cámara IP directa usá su propia dirección. Elegí **Alta** o **Liviana**.
4. Escribí las credenciales locales del equipo en los campos separados. Elegí una cuenta con permiso de visualización. Usá **Sin autenticación** solo si la fuente ya es abierta y está autorizada.
5. Marcá **Recordar en Windows** si querés reconexión al abrir. Pulsá **Conectar**. Cuando aparece **En vivo**, el visor guarda la configuración. Para sumar otra fuente usá el siguiente panel o **Agregar cámara**.

Doble clic amplía el video. **Esc** vuelve a la grilla, **F11** muestra solo video y **M** silencia todo. El ícono de cámara guarda una captura manual. Cada panel tiene pausa, audio y reconexión.

## TP-Link Tapo

1. En Tapo abrí la vista de la cámara. Tocá el engranaje y entrá en **Configuración avanzada → Cuenta de cámara**. Creá o verificá la cuenta local de esa cámara. El correo y la clave de TP-Link ID corresponden a la nube.
2. Consultá la IP en los detalles del dispositivo o en la lista DHCP del router. En NexoVision pulsá **Conectar**, elegí **TP-Link Tapo** y completá IP y puerto RTSP, habitualmente **554**.
3. Con **Alta** el visor usa `/stream1`. Con **Liviana** usa `/stream2`. Ingresá la cuenta de cámara, elegí si querés recordarla y conectá.
4. Repetí el proceso para cada cámara con su propia IP. Si falla, cerrá otros visores y probá Liviana. Verificá las limitaciones de RTSP del modelo, especialmente si funciona a batería.

**Referencia de campo** — Dos Tapo C310 funcionaron en Windows con RC2 y recuperaron imagen al abrir el visor nuevamente.

[Guía de TP-Link para RTSP y ONVIF](https://www.tp-link.com/cac/support/faq/2680/)

## Hikvision

1. En la configuración de red de la cámara o grabador consultá **Puerto RTSP**. Según la configuración puede ser **554** o **10554**. Usá el valor que informa el equipo y mantené habilitada la autenticación.
2. Elegí **Hikvision / HiLook**. Para una cámara independiente probá el canal 1. En un DVR o NVR usá la IP del grabador, su usuario local con permiso de video en vivo y el canal deseado.
3. Para el canal 2, **Alta** genera `/Streaming/Channels/201` y **Liviana** genera `/Streaming/Channels/202`. Ingresá el número **2** en el campo Canal. Pulsá **Conectar**.
4. Si aparece otro video, verificá la asignación de canales en el grabador. Si el firmware exige otra capitalización, usá **RTSP personalizado** con la ruta exacta del manual, por ejemplo `/Streaming/channels/201`.

[Formato RTSP de Hikvision](https://supportusa.hikvision.com/support/solutions/articles/17000129064-how-do-i-get-my-rtsp-stream-)

## HiLook

1. Si tenés cámaras analógicas conectadas por cable al DVR, la dirección que necesitás es la del grabador. En un NVR compatible revisá **Configuración → Red → General → Más ajustes** o la sección de puertos del modelo. Anotá la IP de red local y el puerto RTSP.
2. Elegí **Hikvision / HiLook**, cargá esos datos y el acceso local del grabador. Confirmá que la cuenta tenga permiso para ver el canal.
3. Para el canal 1 elegí **Alta** y comprobá la ruta `/Streaming/Channels/101`. Pulsá **Conectar**. Para el canal 2 repetí la IP y el puerto en otro panel, cambiá el canal a 2 y elegí la calidad.
4. Si un canal funciona y otro no, comprobá primero que tenga señal en el propio grabador, revisá los permisos y probá el flujo secundario. Esta plantilla comparte la convención de Hikvision. Confirmala en el manual del modelo.

[Manual de ejemplo para HiLook NVR, sección 6.2.4](https://assets.hikvision.com/prd/public/all/doc/m000141869/UD34769B_Baseline_HiLook_Network-Video-Recorder_User-Manual_V4.76.000_20240604.PDF#page=56)

## Dahua

1. En la interfaz local del equipo consultá **Red → Conexión** o **Puerto**. Anotá la IPv4 y el valor de **RTSP**, habitualmente **554**. El puerto HTTP se usa para la interfaz web.
2. Elegí **Dahua**, ingresá esos datos y usá la cuenta del dispositivo al que te conectás. Elegí canal 1 para una cámara independiente o el canal habilitado en el DVR/NVR.
3. Para el canal 2, **Alta** genera `/cam/realmonitor?channel=2&subtype=0` y **Liviana** usa `/cam/realmonitor?channel=2&subtype=1`. El visor completa la ruta. Pulsá **Conectar**.
4. Si solo funciona Alta, comprobá que el flujo secundario del canal esté habilitado y que la cuenta pueda verlo.

[Manual de red de Dahua](https://dahuawiki.com/images/Files/Manuals/IPC/Dahua%2BNetwork%2BCamera%2BWeb3.0%2BOperation%2BManual_V1.0.0.pdf#page=72) · [Parámetros RTSP](https://dahuawiki.com/images/7/76/IVSS_User%27s_Manual_V3.0.1.pdf#page=64)

## Reolink

1. Verificá que el modelo admita RTSP. En Reolink Client revisá **Network → Advanced → Server Settings**. En un NVR buscá **Network → Advanced → Port Settings**. Activá RTSP si corresponde y anotá su puerto.
2. Elegí **Reolink**, completá la IP del equipo que entrega el video y su cuenta local. Para una cámara directa usá canal 1. Para un NVR elegí el canal visible en el grabador.
3. El canal 1 genera `/Preview_01_main` o `/Preview_01_sub`. El canal 2 genera `/Preview_02_main` o `/Preview_02_sub`. Elegí la calidad y pulsá **Conectar**.
4. Si no ves video, verificá que el servicio esté activo en el NVR si usás su IP. Probá **Liviana** y comprobá la compatibilidad del equipo y del flujo.

[Puertos de Reolink](https://support.reolink.com/articles/900000621783-How-to-Configure-Reolink-Ports-Settings/) · [Formato RTSP](https://support.reolink.com/articles/900000630706-Introduction-to-RTSP/)

## RTSP personalizado

1. Buscá en el manual de tu equipo la ruta RTSP precisa. Elegí **RTSP personalizado**. Por ejemplo, para `rtsp://10.44.0.9:8554/live` ingresá IP `10.44.0.9`, puerto `8554` y ruta `/live`.
2. También podés pegar la URL completa sin usuario, clave ni tokens en el campo de ruta. Si cambia el destino, el visor limpia el acceso y pide confirmación. Verificá los datos y completá las credenciales por separado.
3. Pulsá **Conectar**. En este modo la ruta elige el flujo y la calidad cambia el tamaño de salida. Para otro canal usá la ruta que indique el fabricante.

Se admiten IPv4 privadas, rutas simples y algunos selectores numéricos como `?channel=2&subtype=1`. Las rutas se guardan en texto claro. Evitá secretos, enlaces web, direcciones públicas, dominios y URLs de nube.

## ONVIF y diagnóstico

- **Búsqueda**. En Configurar cámara elegí **Buscar ONVIF**, seleccioná la interfaz local y pulsá **Buscar**. Tras cuatro segundos, verificá el resultado y pulsá **Usar dirección**. Seleccioná el perfil, puerto RTSP y canal manualmente. La detección solo completa la IP.
- **Sin resultados**. Verificá que el dispositivo admita ONVIF y que el servicio esté activo. El multicast puede estar aislado entre redes. Podés conectar por IP aunque la búsqueda no encuentre la cámara.
- **Sin señal**. Usá el menú de tres puntos y abrí **Diagnóstico**. Revisá IP, puerto RTSP, canal, calidad y permisos. Probá Liviana y **Reconectar**. Si la clave es dudosa, verificala en el equipo antes de reintentar.
- **Al volver a abrir**. Si te pide la clave, comprobá Recordar en Windows y esperá a ver imagen antes de salir. Si cambió la IP, actualizala en Configurar.
- **Privacidad**. No abras puertos a Internet. Para reportar fallas, compartí modelo, firmware, calidad y síntoma. Omití claves, direcciones, capturas reales y archivos de configuración.
