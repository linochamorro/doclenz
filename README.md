<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/imp-02-home-summary-dark.png">
  <img alt="DocLenz — tu archivo local de boletas y facturas, con OCR y citas verificables" src="docs/images/imp-02-home-summary-light.png">
</picture>

![Licencia MIT](https://img.shields.io/badge/License-MIT-16a34a.svg)
![Versión 1.0.0](https://img.shields.io/badge/versi%C3%B3n-1.0.0-1d4ed8.svg)
![Python 3.12](https://img.shields.io/badge/Python-3.12-3776ab?logo=python&logoColor=white)
![React + TypeScript](https://img.shields.io/badge/React%20%2B%20TypeScript-20232a?logo=react&logoColor=61dafb)
![SQLite + pgvector](https://img.shields.io/badge/SQLite%20%2B%20pgvector-003b57?logo=sqlite&logoColor=white)

# DocLenz — tu archivo local de boletas y facturas, con OCR y citas verificables

DocLenz es una aplicación local que construí para emprendedores que necesitan organizar sus comprobantes de pago y compra —especialmente boletas de venta y facturas— sin subir información sensible a la nube ni pagar servicios externos.

Está especializada en boletas de venta y facturas del Perú: subes un PDF o una imagen, o importas una carpeta entera, y DocLenz reconoce si es boleta o factura, extrae el emisor y su RUC, el cliente, el subtotal, el IGV, el total y la tabla de ítems. Tú revisas y corriges lo que haga falta en el visor, y después buscas por RUC, razón social, serie o producto, con citas que te llevan al comprobante, a la página y al fragmento. Todo corre en tu equipo, sin GPU, con una cuenta de administrador y hasta tres usuarios.

Solo entran PDFs e imágenes de hasta 50 MB, validados por su firma real. Un `.txt`, un `.md` o un archivo que no sea una boleta ni una factura se rechaza con un mensaje claro y no se guarda. Es un proyecto de portafolio: los comprobantes de ejemplo son sintéticos y lo que aquí describo funciona en local. El desarrollo lo he llevado con una combinación de SDD y TDD, orquestando varios agentes que revisan, implementan y verifican cada pieza; este código y esta documentación son el resultado de ese trabajo.

## Por qué construí este proyecto

El diseño de DocLenz como parte de mi portafolio busca mostrar el uso y manejo práctico de **Python (FastAPI)**, **React + TypeScript** y **PostgreSQL (`pgvector` + Full-Text Search)** / **SQLite (FTS5)**, así como mi forma de trabajar en arquitectura, pruebas y entrega de un producto completo:

- Recuperación híbrida real (vectorial + léxica RRF con embeddings locales `FastEmbed` sobre ONNX y citas clicables verificables).
- OCR y extracción determinista a coste $0 (`RapidOCR` ONNX en CPU + `PyMuPDF`, sin GPU ni APIs externas).
- Evaluación cuantitativa (*Evals*) en TDD sobre un corpus sintético reproducible.
- Arquitectura portable (puertos y adaptadores SQLite local / PostgreSQL `pgvector` en CI) + instalador silencioso en Windows y actualización segura por `.zip` con SHA-256 y rollback.

## Funcionalidades

- **Clasificación y lectura de comprobantes:** PDFs digitales y escaneados e imágenes de hasta 50 MB validados por su firma real, con `PyMuPDF` y `RapidOCR` sobre ONNX en CPU. Reconoce tildes y `ñ` en español e inglés, distingue boleta de factura y rechaza con un mensaje claro tanto los archivos que no son comprobantes (`NOT_A_RECEIPT`) como los que están demasiado borrosos para leerse (`UNREADABLE_RECEIPT`); ninguno de los dos se guarda.
- **Datos estructurados que puedes corregir:** de cada comprobante guarda la cabecera (serie, correlativo, fecha, moneda, forma de pago), el emisor con su RUC, el cliente, los montos —subtotal, IGV, descuentos, otros cargos y total— y la tabla de ítems con cantidad, unidad, descripción, precio e importe. Todo se revisa y edita en el visor, con re-extracción, zoom, guardado de borradores y confirmación en lote; los cambios persisten.
- **Revisión de lotes y duplicados:** cada lote nace como borrador, se revisa en `/import-review` y se confirma cuando está listo. Detecta duplicados por tipo, serie y correlativo, permite conservar ambos o reemplazar el anterior y muestra el estado de edición de cada comprobante.
- **Búsqueda híbrida con citas:** combina coincidencia léxica (SQLite FTS5) y embeddings locales de `fastembed` en una fusión RRF, con citas que abren el visor en la página y el fragmento correctos. La pantalla de búsqueda incluye «Buscar en:» con siete opciones —Todos los campos, Razón social del emisor, RUC del emisor, Nombre del cliente, Documento del cliente, N.º de comprobante y Productos / ítems—, la casilla «Búsqueda exacta (distingue tildes)» para comparar de forma literal sobre el campo elegido, filtros de Tipo de comprobante, rango de fechas y rango de montos, y el botón «Limpiar filtros» para dejar la consulta lista sin lanzar una nueva búsqueda.
- **Importación por carpeta:** desde la biblioteca o desde Inicio eliges una carpeta local con el selector nativo (o escribes la ruta manualmente), opcionalmente con subcarpetas hasta 5 niveles. El procesamiento expone progreso real archivo por archivo mediante `import-folder/stream` (NDJSON), acepta hasta 200 archivos, 50 MB por archivo y 512 MB por lote, y muestra un resumen con importados, omitidos y fallidos explicando cada rechazo.
- **Biblioteca y exportación:** listado ordenado por fecha de emisión (con la fecha de carga como respaldo), paginación, selección múltiple para editar o borrar en lote, y exportación a Excel (`.xlsx`) con dos hojas, formato de moneda y fechas, y neutralización de fórmulas.
- **Panel de evaluaciones (*Evals*):** un panel para medir OCR, clasificación y rechazo de comprobantes, extracción de campos e ítems, relevancia de la recuperación y exactitud de las citas sobre un corpus sintético reproducible. Lo ejecuta el administrador; los usuarios pueden ver los resultados.
- **Respaldos y actualización local:** desde Configuración → Sistema, el administrador puede crear, descargar, restaurar y eliminar respaldos locales, y aplicar una actualización empaquetada como `.zip`. DocLenz inspecciona el manifiesto y los SHA-256, crea un respaldo preventivo, conserva tus datos y aplica la actualización con rollback si algo falla. La barra de progreso muestra `15 %` al validar y crear el respaldo, `40 %` al aplicar y reiniciar, `45–90 %` mientras espera la reconexión y `100 %` al completar; al terminar, el navegador se recarga solo y muestra el banner «Actualización aplicada. Nueva versión: vX.Y.Z.».
- **Entrada limpia y trabajo en equipo:** al entrar sin sesión aparece una pantalla de acceso dedicada, sin menú lateral, con el selector de idioma en el pie de página. Ya dentro, el cabecero muestra tu nombre con un menú para ir a Configuración o cerrar sesión. Un administrador y hasta tres usuarios comparten los comprobantes: todos pueden subir, importar, leer, buscar, corregir y descargar, pero cada usuario solo borra los que él subió.
- **Español e inglés, claro y oscuro:** interfaz sobria, sin gradientes y con contraste accesible WCAG AA. El idioma y el tema se recuerdan entre sesiones, y la ruta y la cuota de almacenamiento se configuran desde la aplicación (mínimo 512 MB, reserva de 2 GB, alerta al 85 % y bloqueo al 100 %).

La vista general del sistema está en [docs/architecture/00-overview.md](docs/architecture/00-overview.md).

## Tecnología y estructura

El backend es Python 3.12 aislado con `uv` (FastAPI, SQLAlchemy 2.0, Alembic, PyMuPDF, RapidOCR y fastembed sobre ONNX CPU); el frontend es React 19 + TypeScript con Vite y Tailwind. La persistencia sigue el patrón de puertos y adaptadores: por defecto SQLite con FTS5 e índice vectorial local, y el adaptador de PostgreSQL con `pgvector` se verifica en la integración continua. No requiere GPU y no envía datos a servicios externos.

| Ruta | Contenido |
|---|---|
| `backend/` | API y lógica del producto: dominio, puertos y adaptadores (SQLite/FTS5, PostgreSQL/`pgvector`, OCR, embeddings y almacenamiento), clasificación y extracción de comprobantes, módulos de la API v1, actualizador y migraciones Alembic. |
| `frontend/` | Interfaz React + TypeScript: acceso, inicio con resumen, biblioteca de comprobantes, importación por carpeta, visor con datos e ítems, revisión de lotes, búsqueda con citas, *Evals* y configuración, en ES/EN y Claro/Oscuro. |
| `tests/` | Pruebas permanentes: `unit/`, `integration/`, `evals/`, `frontend/` y `e2e/`. |
| `tools/scripts/` | Utilidades de desarrollo: empaquetado de releases (`build-release.py`), exportación y comprobación de contratos y `check-hygiene.py`. |
| `tools/dist/` | Instalador Windows (`Instalar-DocLenz.bat`, `install-doclenz.ps1`), lanzador silencioso `Iniciar-DocLenz.vbs` + `Iniciar-DocLenz.bat`, parada `Detener-DocLenz.bat`, actualizador `apply-update.ps1`, guía de instalación y el lanzador local `Generar-Release.bat`. |
| `docs/` | Documentación canónica: `sdd/`, `architecture/`, `decisions/`, `runbooks/` e `images/`. |
| `data/` | Base SQLite, comprobantes y modelos locales. Está ignorado por Git y se crea al arrancar. |

## Requisitos

| Uso | CPU | RAM | Disco libre | GPU |
|---|---|---|---|---|
| Mínimo | 2 núcleos x64 | 4 GB | 2 GB, más la cuota de comprobantes que configures | No se necesita |
| Recomendado | 4 núcleos o más x64 | 8–16 GB | 10 GB o más en SSD, más la cuota de comprobantes | No se necesita |

- **Instalación en Windows:** Windows 10 u 11 de 64 bits con PowerShell 5.1 o superior. No hace falta Node.js, permisos de administrador ni un `uv` global: el instalador descarga su propio `uv` fijado y Python 3.12 aislado dentro de la carpeta destino. La primera vez necesita conexión a internet para descargar esas herramientas, las dependencias del backend y los modelos locales de OCR (`data/models/ocr`); el modelo opcional de embeddings locales FastEmbed (`data/models/embeddings`) se precarga y, si falla por red, DocLenz continúa con la búsqueda híbrida disponible en local.
- **Desarrollo:** `uv` (gestiona Python 3.12 dentro de `backend/`), Node.js y `pnpm` para `frontend/`. No hace falta GPU.
- **Navegador:** versión reciente de Chrome, Edge o Firefox con soporte de `fetch` en streaming para el progreso en vivo de la importación por carpeta.

## Desarrollo local

Todo se ejecuta desde la raíz del repositorio salvo donde se indica entrar en una carpeta.

```bash
# 1. Copia la plantilla de entorno y dale un secreto local
cp .env.example .env
# En Windows (PowerShell): Copy-Item .env.example .env
# Edita .env y pon en DOCLENZ_AUTH_SECRET un valor aleatorio de al menos 32 caracteres.
# La plantilla ya trae DOCLENZ_DB_BACKEND=sqlite, DOCLENZ_DB_URL=sqlite:///data/doclenz.db
# y DOCLENZ_STORAGE_PATH=data/documents: la base y los comprobantes viven en data/.

# 2. Prepara los entornos (una sola vez por checkout)
cd backend
uv sync
cd ..
cd frontend
pnpm install
cd ..

# 3. Crea el primer administrador: aplica migraciones y pide usuario y contraseña
cd backend
uv run python -m app.modules.auth.bootstrap
cd ..

# 4. Arranca la API en una terminal
cd backend
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000

# 5. Arranca la interfaz de desarrollo en otra terminal
cd frontend
pnpm dev --host 127.0.0.1 --port 5173
```

Abre http://127.0.0.1:5173 y entra con el usuario y la contraseña que acabas de elegir en el paso 3; no hay cuentas de demostración, la contraseña la pones tú en el bootstrap y debe tener al menos 12 caracteres. Desde la pantalla de administración puedes crear hasta tres usuarios más; cada uno elige su propio idioma, tema y contraseña. La API responde en http://127.0.0.1:8000/api/v1/health.

## Modo producción local (`http://127.0.0.1:8000`)

DocLenz puede servir la interfaz compilada y la API desde el mismo origen local en `http://127.0.0.1:8000`, sin Vite ni servidor de desarrollo:

```bash
# 1. Compila el frontend en frontend/dist
pnpm --dir frontend build

# 2. Arranca la API con el frontend compilado
cd backend
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Abre http://127.0.0.1:8000 en el navegador. La aplicación lee la versión canónica de `VERSION` y sirve las rutas de la SPA desde `frontend/dist`; las rutas `/api/v1/*` siguen viviendo en la API. Si necesitas que la carpeta de la interfaz esté en otra ubicación, configura `DOCLENZ_FRONTEND_DIST` en el entorno.

## Instalación en Windows con `Instalar-DocLenz.bat`

El paquete de instalación se genera previamente (ver [Generar paquetes](#generar-paquetes-de-instalación-y-actualización)). Para instalar:

1. Descomprime `doclenz-installer-v1.0.0.zip` en una carpeta temporal y ejecuta `Instalar-DocLenz.bat`.
2. Elige la carpeta destino en el diálogo (por defecto `%LOCALAPPDATA%\DocLenz`). No puede ser la raíz de una unidad, una carpeta del sistema ni una carpeta de desarrollo existente; tampoco sobrescribe una instalación ya existente (para actualizar se usa la actualización ZIP desde la aplicación).
3. El instalador verifica el manifiesto y los SHA-256 del paquete, descarga siempre `uv` **0.13.15** desde su release oficial, comprueba su SHA-256 antes de extraerlo y recrea `tools/uv/` desde el ZIP verificado para localizar `uv.exe`. Después instala Python 3.12 aislado y las dependencias del backend con `uv sync --no-dev` (sin dependencias de desarrollo).
4. Crea `data/documents`, genera `.env` con un secreto aleatorio de 32 bytes para la sesión, `FASTEMBED_CACHE_PATH` confinado en `data/models/embeddings` y aplica las migraciones Alembic. A continuación aprovisiona los modelos OCR locales de forma obligatoria (`data/models/ocr`) y precarga el modelo FastEmbed de embeddings locales (si falla por red, avisa sin abortar). Después ejecuta el bootstrap interactivo para crear el administrador inicial: pide usuario, nombre visible, email opcional y contraseña (mínimo 12 caracteres, escrita dos veces), con hasta 3 intentos si hay algún error. Crea `Iniciar-DocLenz.bat` y los accesos directos **DocLenz** (Escritorio y Menú Inicio, inicio silencioso vía `Iniciar-DocLenz.vbs`) y **Detener DocLenz** (Menú Inicio).
5. Al terminar, ya puedes iniciar sesión con el administrador inicial que creaste. Abre DocLenz desde el acceso directo **DocLenz**: se inicia en segundo plano sin ventana de consola, escribe los registros en `data/logs/doclenz.log`, comprueba el servicio en `api/v1/health` y abre `http://127.0.0.1:8000` en el navegador. Para detenerlo usa **Detener DocLenz**, que solo cierra el servidor de esta instalación (`backend/.venv`).

Tus datos quedan en la carpeta destino: `data/` (base y comprobantes), `.env` y `.backups/`. No los muevas ni los borres si quieres conservarlos. La guía abreviada también viaja en el paquete como `README-INSTALACION.txt`.

## Puesta al día con actualización ZIP

La actualización se hace desde la propia aplicación, sin tocar a mano la carpeta instalada:

1. Inicia sesión con el usuario administrador y entra en **Configuración → Sistema → Actualización del sistema**.
2. Selecciona el archivo `doclenz-update-vX.Y.Z.zip` (por ejemplo, `doclenz-update-v1.0.0.zip` si partes de una instalación anterior compatible). DocLenz inspecciona el manifiesto, la versión y los SHA-256 de cada archivo antes de aplicar nada.
3. Confirma la aplicación. El actualizador crea un respaldo preventivo en `.backups/`, conserva `data/`, `.env` y tus respaldos, aplica los archivos nuevos y reinicia el servicio con rollback automático si algo falla. La barra de progreso avanza por etapas: `15 %` al validar y crear el respaldo, `40 %` al aplicar y reiniciar, `45–90 %` mientras espera la reconexión y `100 %` al completar.
4. Al llegar al `100 %`, DocLenz muestra el banner «Actualización aplicada. Nueva versión: vX.Y.Z.» y recarga el navegador automáticamente una sola vez para que la interfaz quede al día sin recargar a mano. Comprueba en la misma pantalla que la versión mostrada coincide con la del paquete aplicado.

La actualización está restringida al administrador y usa el mismo formato de manifiesto (`format_version: 1`) que verifica `build-release.py`.

## Generar paquetes de instalación y actualización

Desde una copia de desarrollo con `uv` y `pnpm` disponibles:

- **Doble clic:** ejecuta `tools/dist/Generar-Release.bat`. Pide la versión (si pulsas Intro usa la de `VERSION`), ejecuta `uv run --project backend python tools/scripts/build-release.py --version "<VER>"`, abre `dist-releases/` al terminar y, si algo falla, pausa y devuelve el código de error. Es un lanzador solo para desarrollo local: no se incluye en los ZIP generados.
- **Terminal:**

```bash
uv run --project backend python tools/scripts/build-release.py --version 1.0.0
```

El script compila el frontend (salvo `--skip-build`), exige la lista blanca de archivos del backend, migraciones, `frontend/dist`, `VERSION`, `.env.example`, `Iniciar-DocLenz.bat`, `Iniciar-DocLenz.vbs`, `Detener-DocLenz.bat` y `apply-update.ps1`, valida que las versiones fuente estén sincronizadas y genera en `dist-releases/` (ignorada por Git):

- `doclenz-update-v1.0.0.zip`: actualización con `manifest.json` (formato 1, versión, fecha y SHA-256/tamaño por archivo) y sin `data/`, `.env`, usuarios, comprobantes, pruebas, reportes ni `temporary/`.
- `doclenz-installer-v1.0.0.zip`: `Instalar-DocLenz.bat`, `scripts/install-doclenz.ps1`, `README-INSTALACION.txt` y el ZIP de actualización embebido como payload.

## Comandos del proyecto

| Comando | Uso |
|---|---|
| `cd backend && uv run mypy --strict` | Comprobación estática de tipos del backend. |
| `cd frontend && pnpm run typecheck` | Comprobación estática de tipos del frontend (`tsc --noEmit`). |
| `cd backend && uv run ruff check .` | Análisis estático del backend. |
| `cd frontend && pnpm run lint` | Análisis estático del frontend con ESLint. |
| `cd backend && uv run pytest` | Pruebas unitarias del backend. |
| `cd backend && uv run python -m pytest ../tests/unit ../tests/integration ../tests/evals -q` | Suite completa del backend: dominio, API y *Evals*. |
| `cd frontend && pnpm test` | Pruebas del frontend con Vitest. |
| `cd frontend && pnpm run build` | Compilación de producción del frontend. |
| `uv audit --project backend` | Auditoría de dependencias del backend. |
| `cd frontend && pnpm audit` | Auditoría de dependencias del frontend. |
| `uv run --project backend python tools/scripts/export-contracts.py --check` | Comprueba que los contratos generados siguen siendo los vigentes. |
| `python tools/scripts/check-hygiene.py` | Revisa que no haya rutas de equipo ni secretos en el repositorio. |

El workflow de CI en [.github/workflows/ci.yml](.github/workflows/ci.yml) ejecuta cuatro trabajos independientes: `check-hygiene`, `sqlite` (lint, tipos, contratos y pruebas del backend sobre SQLite local), `pgvector` (adaptador PostgreSQL 16 con `pgvector`) y `frontend` (typecheck, lint, pruebas y build).

## Imágenes

<details open>
<summary>Tema claro</summary>

**Acceso**

![Pantalla de acceso con el tema claro](docs/images/imp-01-login-light.png)

**Inicio y resumen**

![Inicio con el resumen de comprobantes, tema claro](docs/images/imp-02-home-summary-light.png)

**Biblioteca de comprobantes**

![Biblioteca de boletas y facturas con el tema claro](docs/images/imp-03-library-receipts-light.png)

**Importar carpeta**

![Importación por lote desde una carpeta local con el tema claro](docs/images/imp-04-import-folder-light.png)

**Visor: datos e ítems**

![Visor de un comprobante con su ficha editable y la tabla de ítems, tema claro](docs/images/imp-05-viewer-receipt-items-light.png)

**Búsqueda y citas**

![Búsqueda por comprobantes con citas enlazadas al visor, tema claro](docs/images/imp-06-search-citations-light.png)

**Panel de evaluaciones (*Evals*)**

![Panel de evaluaciones con el tema claro](docs/images/imp-07-evals-light.png)

**Configuración y equipo**

![Configuración y gestión del equipo con el tema claro](docs/images/imp-08-settings-team-light.png)

</details>

<details>
<summary>Tema oscuro</summary>

**Acceso**

![Pantalla de acceso con el tema oscuro](docs/images/imp-01-login-dark.png)

**Inicio y resumen**

![Inicio con el resumen de comprobantes, tema oscuro](docs/images/imp-02-home-summary-dark.png)

**Biblioteca de comprobantes**

![Biblioteca de boletas y facturas con el tema oscuro](docs/images/imp-03-library-receipts-dark.png)

**Importar carpeta**

![Importación por lote desde una carpeta local con el tema oscuro](docs/images/imp-04-import-folder-dark.png)

**Visor: datos e ítems**

![Visor de un comprobante con su ficha editable y la tabla de ítems, tema oscuro](docs/images/imp-05-viewer-receipt-items-dark.png)

**Búsqueda y citas**

![Búsqueda por comprobantes con citas enlazadas al visor, tema oscuro](docs/images/imp-06-search-citations-dark.png)

**Panel de evaluaciones (*Evals*)**

![Panel de evaluaciones con el tema oscuro](docs/images/imp-07-evals-dark.png)

**Configuración y equipo**

![Configuración y gestión del equipo con el tema oscuro](docs/images/imp-08-settings-team-dark.png)

</details>

## Documentación

- [Visión general de la arquitectura](docs/architecture/00-overview.md)
- [Arquitectura de la API y contratos de componentes](docs/architecture/04-api-and-component-contract.md)
- [Índice de decisiones técnicas (ADR)](docs/decisions/index.md), con la [decisión sobre almacenamiento dual](docs/decisions/ADR-001-dual-storage-sqlite-and-pgvector.md) y la [decisión sobre OCR local y búsqueda híbrida](docs/decisions/ADR-002-local-ocr-and-hybrid-search.md)
- [Flujo de desarrollo local](docs/runbooks/development-workflow.md)
- [Especificación funcional](docs/sdd/spec.md)

## Licencia

DocLenz se distribuye bajo licencia MIT. El texto completo está en [LICENSE](LICENSE).

Copyright (c) 2026 Lino Chamorro.
