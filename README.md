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

Estos son los requisitos con los que he diseñado la aplicación. Lo que viene ahora no es una estimación: son tiempos medidos en mi equipo, repitiendo cada operación varias veces y quedándome con la mediana y el rango.

**Equipo donde he medido:** Windows 11 (10.0.26300), AMD Ryzen 5 3500U (4 núcleos y 8 hilos lógicos), 9,9 GB de RAM, Python 3.12.13, Node 26.13 y pnpm 12.15. Los modelos son los que ya trae el proyecto: RapidOCR con PP-OCRv6 rec small sobre ONNX en CPU y fastembed con paraphrase-multilingual-MiniLM-L12-v2 de 384 dimensiones. El corpus de búsqueda y *Evals* es el sintético del proyecto y el OCR usa textos en español con tilde y eñe, además de PDFs digitales y escaneados.

| Operación medida | Mediana | Rango observado | Repeticiones |
|---|---|---|---|
| OCR de PDF digital (1 página) | 4,7 ms | 4,6–5,1 ms | 7 |
| OCR de imagen PNG en español | 1,20 s | 1,13–1,22 s | 7 |
| OCR de PDF escaneado (1 página, solo imagen) | 1,21 s | 1,19–1,32 s | 5 |
| OCR de PDF escaneado (3 páginas, solo imagen) | 3,54 s | 3,52–3,58 s | 3 |
| OCR de PDF escaneado (100 páginas) | 128–159 s | dos corridas reales previas | 2 |
| Búsqueda, frase exacta «Suiza Labs» | 0,54 ms | 0,53–0,61 ms | 7 |
| Búsqueda híbrida con filtros combinados | 8,9 ms | 8,9–9,0 ms | 7 |
| Búsqueda semántica pura | 7,3 ms | 7,2–7,5 ms | 7 |
| Búsqueda semántica con respaldo léxico | 0,53 ms | 0,51–0,60 ms | 7 |
| Importación de carpeta mixta sin recursión | 0,21 s | 0,16–0,26 s | 3 |
| Importación de carpeta mixta con recursión | 0,33 s | 0,32–0,36 s | 3 |
| Corrida completa de *Evals* (18 casos) | 4,81 s | 4,69–6,09 s | 3 |

El pico de memoria que he registrado con `tracemalloc` ha sido de unos 90 MB para una imagen suelta y de algo más de 100 MB para un PDF escaneado de tres páginas o una corrida de *Evals*; es memoria del montón de Python, no el consumo total del proceso. La importación por lote se ha movido en torno a 1 MB de pico. La primera llamada al OCR tarda más porque carga el modelo —unos 3 s frente a los 1,2 s de las siguientes—, así que las cifras de arriba son con el modelo ya cargado. El caso de 100 páginas viene de dos corridas reales anteriores y no lo he extrapolado. Las muestras completas están en `reports/implementation/F05/evidence/F05-T03-benchmark.txt`.

## Documentación

- [Visión general de la arquitectura](docs/architecture/00-overview.md)
- [Arquitectura de la API y contratos de componentes](docs/architecture/04-api-and-component-contract.md)
- [Índice de decisiones técnicas (ADR)](docs/decisions/index.md)
- [Flujo de desarrollo local](docs/runbooks/development-workflow.md)
- [Especificación funcional](docs/sdd/spec.md)

## Licencia

DocLenz se distribuye bajo licencia MIT.
