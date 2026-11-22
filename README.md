<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/01-home-dark.png">
  <img alt="DocLenz — inicio: tu archivo documental local, con OCR y búsqueda con citas" src="docs/images/01-home-light.png">
</picture>

![Licencia: MIT](https://img.shields.io/badge/License-MIT-16a34a.svg)
![Python 3.12](https://img.shields.io/badge/Python-3.12-3776ab?logo=python&logoColor=white)
![React y TypeScript](https://img.shields.io/badge/React%20%2B%20TypeScript-20232a?logo=react&logoColor=61dafb)
![Sin Docker](https://img.shields.io/badge/Docker-no%20requerido-6b7280)
![Pruebas](https://img.shields.io/badge/pruebas-unitarias%20%2B%20integraci%C3%B3n%20%2B%20E2E-16a34a)

# DocLenz — tu archivo documental local, con OCR y citas verificables

DocLenz es una aplicación que he construido para equipos pequeños que quieren tener sus documentos bien ordenados sin depender de la nube. Subes PDFs, imágenes, `.txt` y `.md`; el OCR local extrae el texto, tú corriges los campos a mano y buscas por tipo, fecha o frase exacta obteniendo citas que te llevan al documento, a la página y al fragmento preciso. Todo corre en tu equipo, sin Docker y sin GPU, con una cuenta de administrador y hasta tres usuarios.

Es un proyecto de portafolio: los documentos de ejemplo son sintéticos y lo que aquí describo funciona en local. La documentación explica el código y la configuración del repositorio, sin acreditar despliegues ni servicios externos activos. El desarrollo lo he llevado con una combinación de SDD y TDD, orquestando varios agentes que revisan, implementan y verifican cada pieza; este código y esta documentación son el resultado de ese trabajo.

## Funcionalidades

- **OCR local de verdad:** PDFs digitales y escaneados, imágenes, `.txt` y `.md` de hasta 50 MB validados por su firma real, con `PyMuPDF` y `RapidOCR` sobre ONNX en CPU. Reconoce tildes y `ñ` en español e inglés, sin Tesseract ni GPU.
- **Perfiles y campos corregibles:** cinco perfiles iniciales editables y perfiles nuevos ilimitados creados por el administrador. Los campos extraídos se pueden revisar y corregir siempre, y las reglas de validación solo se aplican al perfil al que pertenecen.
- **Búsqueda híbrida con citas:** combinación de coincidencia léxica exacta y embeddings locales en una fusión RRF, con filtros por tipo, fecha exacta, rango y frases como `"Suiza Labs"`. Devuelve todas las coincidencias pertinentes, con fragmentos resaltados y una cita que abre el visor en la página y el trozo correctos.
- **Consulta local con LLM opcional:** por defecto la respuesta es una síntesis extractiva determinista hecha solo con los fragmentos recuperados y sus citas. Si tú lo activas, puedes conectar Gemini, OpenAI o DeepSeek; solo se envían esos fragmentos, con confirmación explícita y un botón para volver al modo local al instante.
- ***Evals* reales:** un panel para medir OCR, extracción, relevancia de la recuperación y exactitud de las citas sobre un corpus sintético reproducible. Lo ejecuta el administrador; los usuarios pueden consultar los resultados.
- **Permisos claros y trabajo en equipo:** un administrador y hasta tres usuarios comparten los documentos. Los usuarios pueden subir (también por lote desde una carpeta local), leer, buscar, corregir y descargar, pero solo borran los documentos que ellos subieron; la gestión de perfiles, cuentas y configuración queda en manos del administrador.
- **Español e inglés, claro y oscuro:** interfaz sobria, sin gradientes y con contraste accesible. El idioma y el tema se recuerdan entre sesiones, y la ruta y la cuota de almacenamiento se configuran desde la aplicación.
- **Importación por carpeta:** desde la biblioteca indicas una carpeta local y DocLenz procesa por lote los archivos compatibles, con opción recursiva, resumen de importados/omitidos/fallidos y las mismas validaciones de seguridad que la subida individual.

La vista general del sistema está en [docs/architecture/00-overview.md](docs/architecture/00-overview.md).

## Tecnología y estructura

El backend es Python 3.12 aislado con `uv` (FastAPI, SQLAlchemy 2.0, Alembic, PyMuPDF, RapidOCR y fastembed sobre ONNX CPU); el frontend es React 19 + TypeScript con Vite y Tailwind. Por defecto se usa SQLite con FTS5 e índice vectorial local, y el adaptador de PostgreSQL con `pgvector` se comprueba en la integración continua.

| Ruta | Contenido |
|---|---|
| `backend/` | API y lógica del producto: dominio, puertos y adaptadores (SQLite/FTS5, PostgreSQL/`pgvector`, OCR, embeddings, almacenamiento y LLM), módulos de la API v1 y migraciones Alembic. |
| `frontend/` | Interfaz React + TypeScript: autenticación, biblioteca, importación por carpeta, perfiles, búsqueda, consulta, *Evals* y configuración, en ES/EN y Claro/Oscuro. |
| `tests/` | Pruebas permanentes: `unit/`, `integration/`, `evals/`, `frontend/` y `e2e/`. |
| `tools/scripts/` | Utilidades de desarrollo: exportación y comprobación de contratos y `check-hygiene.py`. |
| `docs/` | Documentación canónica: `sdd/`, `architecture/`, `decisions/`, `runbooks/` e `images/`. |
| `data/` | Base SQLite, documentos y modelos locales. Está ignorado por Git y se crea al arrancar. |

## Inicio local

Necesitas `uv`, Node.js con `pnpm` y un Python 3.12 que `uv` gestiona por ti dentro de `backend/`. No hace falta Docker ni GPU. Todo se ejecuta desde la raíz del repositorio salvo donde se indica entrar en una carpeta.

```bash
# 1. Copia la plantilla de entorno y dale un secreto local
cp .env.example .env
# En Windows (PowerShell): Copy-Item .env.example .env
# Edita .env y pon en DOCLENZ_AUTH_SECRET un valor aleatorio de al menos 32 caracteres.

# 2. Prepara los entornos (una sola vez por checkout)
cd backend
uv sync
cd ..
cd frontend
pnpm install
cd ..

# 3. Crea el primer administrador: prepara las migraciones y te pide usuario y contraseña
cd backend
uv run python -m app.modules.auth.bootstrap
cd ..

# 4. Arranca la API en una terminal
cd backend
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000

# 5. Arranca la interfaz en otra terminal
cd frontend
pnpm dev --host 127.0.0.1 --port 5173
```

Abre http://127.0.0.1:5173 y entra con el usuario y la contraseña que acabas de elegir en el paso 3; no hay cuentas de demostración, la contraseña la pones tú en el bootstrap y debe tener al menos 12 caracteres. Desde la pantalla de administración puedes crear hasta tres usuarios más; cada uno elige su propio idioma, tema y contraseña. La API responde en http://127.0.0.1:8000/api/v1/health.

## Comandos del proyecto

| Comando | Uso |
|---|---|
| `cd backend && uv run mypy --strict` | Comprobación estática de tipos del backend. |
| `cd frontend && pnpm run typecheck` | Comprobación estática de tipos del frontend (`tsc --noEmit`). |
| `cd backend && uv run ruff check .` | Análisis estático del backend. |
| `cd frontend && pnpm run lint` | Análisis estático del frontend con ESLint. |
| `cd backend && uv run pytest` | Pruebas del backend. |
| `cd backend && uv run python -m pytest ../tests/unit ../tests/integration ../tests/evals -q` | Suite completa del backend: dominio, API y *Evals*. |
| `cd frontend && pnpm test` | Pruebas del frontend con Vitest. |
| `cd frontend && pnpm run build` | Compilación de producción del frontend. |
| `uv audit --project backend` | Auditoría de dependencias del backend. |
| `cd frontend && pnpm audit` | Auditoría de dependencias del frontend. |
| `uv run --project backend python tools/scripts/export-contracts.py --check` | Comprueba que los contratos generados siguen siendo los vigentes. |
| `python tools/scripts/check-hygiene.py` | Revisa que no haya rutas de equipo ni secretos en el repositorio. |

El workflow de CI en `.github/workflows/ci.yml` ejecuta cuatro trabajos independientes: `check-hygiene`, `sqlite`, `pgvector` (con la imagen `pgvector/pgvector:pg16`) y `frontend`.

## Imágenes

<details open>
<summary>Tema claro</summary>

**Inicio**

![Inicio con el tema claro](docs/images/01-home-light.png)

**Biblioteca**

![Biblioteca de documentos con el tema claro](docs/images/02-library-light.png)

**Importar carpeta**

![Importación por lote desde una carpeta local con el tema claro](docs/images/03-import-folder-light.png)

**Visor y citas**

![Visor de páginas con citas enlazadas, tema claro](docs/images/04-viewer-citations-light.png)

**Búsqueda híbrida**

![Búsqueda híbrida con resultados y citas, tema claro](docs/images/05-search-light.png)

***Evals***

![Panel de Evals con el tema claro](docs/images/06-evals-light.png)

**Configuración**

![Configuración con el tema claro](docs/images/07-settings-light.png)

</details>

<details>
<summary>Tema oscuro</summary>

**Inicio**

![Inicio con el tema oscuro](docs/images/01-home-dark.png)

**Biblioteca**

![Biblioteca de documentos con el tema oscuro](docs/images/02-library-dark.png)

**Importar carpeta**

![Importación por lote desde una carpeta local con el tema oscuro](docs/images/03-import-folder-dark.png)

**Visor y citas**

![Visor de páginas con citas enlazadas, tema oscuro](docs/images/04-viewer-citations-dark.png)

**Búsqueda híbrida**

![Búsqueda híbrida con resultados y citas, tema oscuro](docs/images/05-search-dark.png)

***Evals***

![Panel de Evals con el tema oscuro](docs/images/06-evals-dark.png)

**Configuración**

![Configuración con el tema oscuro](docs/images/07-settings-dark.png)

</details>

## Hardware

| Perfil | CPU | RAM | Disco libre | GPU / Docker |
|---|---|---|---|---|
| Mínimo | 2 núcleos x64 | 4 GB | 2 GB, más la cuota de documentos que configures | No se necesitan |
| Recomendado | 4 núcleos o más x64 | 8–16 GB | 10 GB o más en SSD, más la cuota de documentos | No se necesitan |

Son los requisitos con los que he diseñado la aplicación. Las cifras reales de consumo y tiempos las iré añadiendo aquí a medida que las mida en equipo distinto del de desarrollo.

## Documentación

- [Visión general de la arquitectura](docs/architecture/00-overview.md)
- [Arquitectura de la API y contratos de componentes](docs/architecture/04-api-and-component-contract.md)
- [Índice de decisiones técnicas (ADR)](docs/decisions/index.md)
- [Flujo de desarrollo local](docs/runbooks/development-workflow.md)
- [Especificación funcional](docs/sdd/spec.md)

## Licencia

DocLenz se distribuye bajo licencia MIT.
