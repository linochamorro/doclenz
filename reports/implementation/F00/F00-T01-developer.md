# F00-T01 — Reporte de Developer

**Estado:** `DONE`  
**Fecha:** `2026-11-21`  
**Tarea:** setup Git local, exclusiones y configuración local de entorno  
**Riesgo:** `2`

## 1. Objetivo y alcance

Completado el setup local autorizado de F00-T01 para el proyecto `doclenz`: Git en rama `main`, `.gitignore` estricto, plantilla de variables sin credenciales y `.env` local con defaults no secretos. No se configuró remoto ni se hizo push.

## 2. Cambios realizados

- Añadido `.gitignore` para secretos y `.env` real, entornos/caches de Python y Node, builds, datos locales y bases SQLite, `.local/`, `temporary/`, logs y material de claves privadas; `.env.example` queda exceptuado de `.env.*`.
- Añadido `.env.example` con configuración local SQLite, `LLM_ENABLED=false` y proveedor `disabled`, host/puerto/prefijo API, ruta/cuota de almacenamiento y nivel de log. No contiene credenciales.
- Creado `.env` local con los defaults equivalentes, sin claves externas ni secretos.
- Inicializado el repositorio Git local en `main`, sin remoto.

## 3. Evidencia y verificación

- Inspección inicial: no había `.git`, `.gitignore`, `.env` ni `.env.example`.
- `git init --initial-branch=main`: repositorio vacío inicializado; salida normalizada: `Initialized empty Git repository`.
- `git branch --show-current`: `main`.
- `git remote -v`: salida vacía; no existe remoto configurado.
- `git check-ignore -v .env`: `.gitignore:2:.env    .env`.
- `git check-ignore .env`: salida `.env`, código de salida `0`.
- `git status --short --branch`: `## No commits yet on main`; `.env` no figura. `.env.example` y `.gitignore` figuran sin seguimiento como corresponde antes de commit.
- Revisión de `.env.example`: todas las variables declaradas usan valores locales y no incluyen claves/credenciales reales.

## 4. Criterios de aceptación

- `CA-01`: satisfecho por el addendum de paso 0 en `F00-T01-task.md`.
- `CA-02`: evidencia local confirma repo en `main`, `.env` existe e ignorado, `.env.example` documentado sin secretos y sin remoto.
- No se creó commit: falta `check-hygiene = 0` y no están completos los reportes oficiales de F00.

## 5. Límites y riesgos pendientes

- No se instalaron dependencias ni se modificó código de producto.
- La interpretación de variables de entorno corresponde a F00-T02; este reporte registra el contrato base previsto por P-00.
- `check-hygiene.py` aún no existe; la verificación integral de P4 y secretos corresponde a F00-T03.
- No se usó Docker, APIs externas ni `%TEMP%`.
- P4 de los archivos creados: cero rutas absolutas del host; `.env` está ignorado y no se muestra su contenido.

## 6. Siguiente paso

Esperar verificación independiente de Tester para CA-02. Con `PASSED`, avanzar autónomamente a F00-T02.
