DocLenz — Instalacion local en Windows
=======================================

Requisitos
- Windows 10 u 11 (64 bits) con PowerShell 5.1 o superior.
- No requiere permisos de administrador ni Node.js en el equipo.
- La primera vez necesita internet para descargar uv 0.13.15 (fijado y
  verificado por SHA-256), Python 3.12 aislado y las dependencias del
  backend dentro de la carpeta elegida.
- El instalador tambien descarga y verifica los modelos locales de OCR
  (PP-OCRv6 en data/models/ocr) y el modelo de busqueda semantica FastEmbed
  (data/models/embeddings). La primera actualizacion tambien puede necesitar
  internet para aprovisionar esos modelos si faltan.
- Los modelos OCR son obligatorios: si faltan y no hay red, la instalacion o
  la actualizacion se detiene con un error claro. El modelo de embeddings es
  opcional: si no se puede descargar, DocLenz continua en modo lexico hasta
  que la cache local este disponible.

Instalacion
1. Descomprime el instalador en una carpeta temporal.
2. Ejecuta Instalar-DocLenz.bat.
3. Elige una carpeta destino (por defecto %LOCALAPPDATA%\DocLenz) que no sea
   una raiz del sistema ni una carpeta de desarrollo existente.
4. El asistente instala DocLenz de forma independiente, crea la base de datos,
   el archivo .env local con secretos aleatorios, aplica las migraciones,
   aprovisiona los modelos OCR y de embeddings locales, y pide usuario,
   nombre visible, email opcional y contrasena (minimo 12 caracteres,
   dos veces) para crear el administrador inicial (hasta 3 intentos). Despues
   crea Iniciar-DocLenz.bat y los accesos directos "DocLenz" (inicio
   silencioso sin consola) y "Detener DocLenz" en el Menu Inicio.
5. Al terminar, ya puedes iniciar sesion con el administrador inicial que
   creaste. Abre DocLenz desde el acceso directo "DocLenz" del Escritorio o
   del Menu Inicio. La aplicacion queda en http://127.0.0.1:8000 y se inicia
   en segundo plano sin mostrar ninguna ventana de consola.

Funcionamiento diario
- "DocLenz" inicia el servidor en segundo plano (sin ventana negra) y abre el
  navegador salvo que se pase --no-browser.
- "Detener DocLenz" (Menu Inicio, grupo DocLenz) detiene solo el servidor de
  esta instalacion (backend/.venv); nunca cierra otros procesos de Python.
- Los registros del servidor se escriben en data/logs/doclenz.log (se
  reinician automaticamente si superan 5 MB).
- Los modelos locales viven en data/models/ocr y data/models/embeddings.

Actualizaciones
- Guarda tus actualizaciones como doclenz-update-v<version>.zip.
- Entra a Configuracion -> Sistema -> Actualizacion del sistema (solo admin),
  inspecciona el archivo y aplica la actualizacion.
- El actualizador verifica SHA-256, crea un respaldo preventivo, conserva tus
  comprobantes, usuarios, data/, .env y .backups/, y aplica con rollback.
- La actualizacion v1.0.2 a v1.0.3 aprovisiona automaticamente los modelos OCR
  si faltan, agrega FASTEMBED_CACHE_PATH al .env sin alterar tus valores,
  migra los accesos directos al inicio silencioso y reinicia DocLenz sin
  mostrar consola.
- Las actualizaciones v1.0.4, v1.0.5, v1.0.6 y v1.0.7 aplican el actualizador
  verificado del paquete, agregan la busqueda exacta sensible a tildes, el
  progreso de actualizacion con barra 15/40/45-90/100 %, la recarga automatica
  del navegador y el selector "Buscar en" por campo; este instalador limpio
  corresponde a DocLenz v1.0.0.
- Si la descarga del modelo de embeddings falla por falta de red, la
  actualizacion continua y DocLenz buscara en modo lexico.

Datos y respaldo
- Los datos viven en la carpeta destino: data\, .env y .backups\.
- No muevas ni borres esas carpetas si quieres conservar tus comprobantes.
