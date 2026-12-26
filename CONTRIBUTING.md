# Colaborar con NexoVision Desktop

**Mantenimiento de 1.1.x** · Priorizamos errores reproducibles, seguridad y compatibilidad de las funciones actuales. El desarrollo de nuevas funciones queda en pausa.

1. Revisá los [issues abiertos](https://github.com/Fabiox176/nexovision-desktop/issues) y la [guía por fabricante](docs/camaras.md). Para problemas de seguridad seguí [SECURITY.md](SECURITY.md).
2. Trabajá en una rama de tu fork a partir de `main`. Usá el entorno de Python 3.12 del [README](README.md).
3. Mantené el cambio acotado. Para una corrección agregá una prueba de regresión. Para un perfil nuevo aportá una referencia oficial, rutas sintéticas y ejemplos en español e inglés. Separá resultados de laboratorio de pruebas con hardware real.
4. Ejecutá `python -B -m unittest discover -v`. Si tocás reproducción, repetí las pruebas con señales sintéticas de [validación](docs/validation.md). Si agregás un recurso de ejecución, actualizá la lista explícita de archivos en `package_portable.py`.
5. En el pull request explicá problema, cambio, pruebas, limitaciones y cualquier impacto en privacidad. Mantené documentación y bitácora al día. Verificá que puedas aportar el código bajo la [licencia MIT](LICENSE) y conservá los avisos ajenos.

Nunca subas credenciales, IP de tu red, videos reales, certificados, paquetes de terceros o perfiles de usuario. Los parámetros de conexión de ejemplo deben ser ficticios. Una actualización de componentes requiere revisar origen, licencia y SHA-256, además de probar la preparación limpia y sin conexión.
