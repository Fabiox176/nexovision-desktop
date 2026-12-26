# Grabaciones de Tapo · 1.1.0

La consulta no requiere cambiar el modo de grabación de la cámara. El visor recupera los intervalos de la microSD y reproduce uno a la vez.

## Probar en Windows

1. Confirmá la IP actual en Tapo y buscá un evento de ayer con imagen y audio. Cerrá la reproducción del celular y la versión anterior del visor.
2. Ejecutá NexoVision Desktop 1.1.0. Las versiones comparten el perfil por usuario. Si necesitás volver atrás, cerrá 1.1.0 y abrí 1.0.1. No borres el perfil.
3. Seleccioná **Grabaciones** en la barra o en el menú de la cámara. Se ofrecen los canales configurados con el perfil TP-Link Tapo. El resto conserva la visualización en vivo.
4. Elegí la cámara y la fecha. Ingresá la contraseña de TP-Link ID. Usá **Consultar** y verificá la IP antes de aprobar. Se pausa la fuente en vivo seleccionada. El visor no envía la clave de video RTSP para consultar la tarjeta.
5. La barra de 24 horas marca actividad en verde y el tramo seleccionado en amarillo. Un clic elige el intervalo más cercano. La lista muestra la hora local de la PC, en orden de más reciente a más antiguo. Un mismo evento puede generar varios tramos de hasta tres minutos para limitar la memoria de descarga.
6. Pulsá **Reproducir evento** o hacé doble clic en la lista. El visor primero prepara un MP4 temporal. Probá el control de tiempo, pausa, velocidades de 0,5× a 4×, volumen y silencio. **Exportar MP4** guarda una copia del tramo en un archivo nuevo. Usá una carpeta privada.
7. Cambiar de cámara, desconectar o volver al vivo cierra la sesión y reanuda las fuentes que el diálogo puso en pausa. Las fuentes que ya estaban en pausa se mantienen así. Esperá a que termine la descarga antes de cerrar.

## Credenciales y datos

Se usa PyTapo, una biblioteca comunitaria no oficial que depende del modelo y firmware. Trabajá en una red de confianza. Ante cambios de IP verificá siempre el destino. El acceso es optativo. **Recordar en Windows** queda desmarcado inicialmente y guarda la clave tras una consulta válida, en una entrada separada por IP. Para volver a usarla elegí **Usar guardada** y confirmá la cámara. **Olvidar** borra solo la clave de grabaciones de esa dirección. Al quitar o reemplazar el último panel Tapo de esa IP, el visor intenta borrar la clave. Antes de reasignar la dirección usá **Olvidar** o eliminá la entrada NexoVision/Playback/Tapo/ correspondiente en el Administrador de credenciales de Windows.

El visor intenta retirar el MP4 temporal al cambiar de tramo, día o cámara y al cerrar normalmente. Una interrupción o un bloqueo del archivo puede dejar restos locales en la carpeta temporal. Las exportaciones quedan en el destino elegido. No compartas credenciales, identificadores, capturas personales, videos ni archivos de configuración.

## Diagnóstico

- AUTH-01 indica que no se pudo establecer la sesión. Revisá IP y cuenta antes de reintentar.
- SD-01 o SD-03 indican un problema al leer o interpretar el historial. Comprobá esa fecha en Tapo.
- SD-05 indica que todavía no pasó un minuto desde el final del evento.
- SD-06 indica que la cámara está ocupada. Cerrá otras reproducciones.
- RED-01 o MP4 indican que no se completó la transferencia o la validación. Verificá red, espacio libre y permisos.
- Si el visor no arranca, extraé el portable en una carpeta nueva con permisos de escritura y una ruta corta.

## Recordings · English

Close the older viewer and mobile playback first. Verify the camera IP in Tapo. Choose **Recordings**, a saved Tapo camera and a date. Enter your TP-Link ID password on a trusted LAN. Optional Windows credential storage is separate from live RTSP. To reuse it choose **Use saved** and confirm the device. Use **Forget** before removing a camera or reassigning its IP.

Select a segment on the 24-hour bar or in the list, then choose **Play event**. Long recordings are split into segments of up to three minutes. Playback downloads a temporary MP4 before opening it inside the viewer. Use **Export MP4** to keep a copy. Wait for the operation to finish before closing. On normal exit temporary clips are removed when possible. Exported files remain. Return to live view to resume the selected feed.
