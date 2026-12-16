DocLenz — Instalacion local en Windows
=======================================

Requisitos
- Windows 10 u 11 (64 bits) con PowerShell 5.1 o superior.
- No requiere permisos de administrador ni Node.js en el equipo.
- La primera vez necesita internet para descargar uv 0.13.15 (fijado y
  verificado por SHA-256), Python 3.12 aislado y las dependencias del
  backend dentro de la carpeta elegida.

Instalacion
1. Descomprime el instalador en una carpeta temporal.
2. Ejecuta Instalar-DocLenz.bat.
3. Elige una carpeta destino (por defecto %LOCALAPPDATA%\DocLenz) que no sea
   una raiz del sistema ni una carpeta de desarrollo existente.
4. El asistente instala DocLenz de forma independiente, crea la base de datos,
   el archivo .env local con secretos aleatorios, aplica las migraciones y pide
   usuario, nombre visible, email opcional y contrasena (minimo 12 caracteres,
   dos veces) para crear el administrador inicial (hasta 3 intentos). Despues
   crea Iniciar-DocLenz.bat y los accesos directos "DocLenz" en el Escritorio y
   el Menu Inicio.
5. Al terminar, ya puedes iniciar sesion con el administrador inicial que
   creaste. Abre DocLenz desde el acceso directo o ejecutando
   Iniciar-DocLenz.bat. La aplicacion queda en http://127.0.0.1:8000.

Actualizaciones
- Guarda tus actualizaciones como doclenz-update-v<version>.zip.
- Entra a Configuracion -> Sistema -> Actualizacion del sistema (solo admin),
  inspecciona el archivo y aplica la actualizacion.
- El actualizador verifica SHA-256, crea un respaldo preventivo, conserva tus
  comprobantes, usuarios, data/, .env y .backups/, y aplica con rollback.

Datos y respaldo
- Los datos viven en la carpeta destino: data\, .env y .backups\.
- No muevas ni borres esas carpetas si quieres conservar tus comprobantes.
