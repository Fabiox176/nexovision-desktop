# Seguridad y privacidad

El mantenimiento se concentra en la última versión estable publicada en [Releases](https://github.com/Fabiox176/nexovision-desktop/releases). Usá cámaras propias o con autorización en una red de confianza.

## Informar una vulnerabilidad

Contactá al mantenedor en privado mediante el [contacto publicado en su perfil](https://github.com/Fabiox176#-contacto). Indicá versión, componente, impacto y pasos mínimos con datos de laboratorio. Usá como asunto «NexoVision · Seguridad». No publiques el problema en Issues ni adjuntes contraseñas, IP reales, archivos de perfil, tokens, capturas o video de personas. Los errores de uso sin información sensible pueden reportarse en Issues.

## Límites de protección

- RTSP convencional puede transmitir video sin cifrar. Mantené el servicio en la red local y no abras puertos públicos. Una dirección privada por sí sola no garantiza confianza.
- La búsqueda ONVIF se inicia a pedido y usa multicast en la interfaz elegida. Confirmá la identidad del dispositivo antes de ingresar una cuenta. El descubrimiento no autentica al equipo.
- Los nombres, direcciones y rutas se guardan en texto claro. Ingresá las contraseñas únicamente en el campo de acceso. Usá cuentas locales con permiso de visualización. El almacén de Windows está vinculado a tu sesión.
- Protegé las capturas y la carpeta del programa. Evitá directorios en los que otras personas puedan reemplazar el ejecutable, scripts o bibliotecas.
- Los binarios de esta versión no tienen firma Authenticode. Compará el SHA-256 de cada archivo con el publicado en la release oficial. Un hash verifica igualdad de bytes, no la identidad del editor. Si falla, descartá el archivo.
- Al preparar componentes, el lanzador usa archivos locales de `downloads` o solicita permiso para obtener los faltantes por HTTPS. Verifica las 33 sumas antes de extraer. La aplicación no necesita enviar datos de cámaras a los proveedores.
- La desinstalación conserva el perfil y las capturas personales. [LEEME.txt](LEEME.txt) explica la limpieza manual.

El acceso a grabaciones requiere consentimiento y una clave de TP-Link ID. Consultá la [guía de privacidad, limpieza y credenciales](docs/playback.md).
