# IMP23-T02 — Designer: mensajes ES/EN de `OCR_MODEL_UNAVAILABLE` en carga individual, lote, visor y Evals + fallback de versión `1.0.3`

- **Paquete:** `docs/sdd/packages/P-05-IMP23-silent-launcher-and-ocr-model-provisioning.md` · **Auditoría base:** `reports/audits/IMP23/IMP23-clean-install-audit.md` (`H-02`, `H-03`, `H-06`).
- **Base:** `HEAD d8892c9` (T01 se ejecuta antes; al arrancar T02, `frontend/package.json` y `VERSION` ya están en `1.0.3`) · **Riesgo:** 2 · **Fecha:** `2026-12-17`.
- **Ámbito exclusivo de escritura:** `frontend/src/` (p. ej. `features/library/uploadWorkflow.ts`, `features/library/importFolder.ts`, `features/library/LibraryView.tsx`, `features/library/ImportFolderDialog.tsx`/`ImportReviewView.tsx` si aplica, `features/receipts/receiptModel.ts`, `features/viewer/DocumentView.tsx`, `features/evals/EvalsView.tsx`, `features/shell/Footer.tsx`, `shared/i18n/dictionaries.ts`, `shared/api/hooks.ts`/`client.ts` si aplica, `styles.css`), `tests/frontend/`, `reports/implementation/IMP23/IMP23-T02-*` y `reports/implementation/IMP23/evidence/IMP23-T02-*`.
- **No tocar:** `backend/`, `tools/`, `VERSION`, `frontend/package.json` (bump lo hace T01), `frontend/src/shared/api/schema.ts`, `pnpm-lock.yaml`, `tests/unit/`, `tests/integration/`, `tests/e2e/`, `docs/sdd/`, `STATE.md`, `reports/audits/`, `reports/audits`/`IMP23-AUDIT-*`, `reports/implementation/IMP23/IMP23-T01-*`, `reports/verification/`, `dist-releases/`, `temporary/`, `.pi/`, paquete `P-05-IMP23`.

## Gates obligatorios
- **NO tocar la instalación real del usuario** en disco `C:` (`<CLEAN_INSTALL_ROOT>`). `temporary/` y `tests/.tmp/` ausentes al cierre; sin scratch en `%TEMP%`; `G-12` cerrado (sin commit ni push); sin Docker (`G-7`), sin LLM reales (`G-5`), datos sintéticos.
- **P4 = 0:** en reportes/evidencias evita rutas absolutas del host y rutas API multi-segmento con `/` inicial (escribe `api/v1/...`); usa placeholders `<PROJECT_ROOT>`, `<CLEAN_INSTALL_ROOT>`, `<USER_HOME>`. Ejecuta `uv run --project backend python tools/scripts/check-hygiene.py` (o `backend/.venv/Scripts/python.exe -B tools/scripts/check-hygiene.py`) tras cada escritura y al cierre: `0 findings (P4=0)`.
- **TDD real RED → GREEN** en `tests/frontend/`; sin debilitar pruebas existentes.

## Requisitos detallados

### CA-02 — Traducción y presentación clara de `OCR_MODEL_UNAVAILABLE`
- Contrato backend (T01): los errores HTTP `503` tienen código estable `OCR_MODEL_UNAVAILABLE` (el cliente `ApiError.code` lo transporta) y el stream NDJSON de importación de carpeta puede emitir un evento de error con ese código. Nunca debe mostrarse como «Archivo ilegible», «comprobante corrupto» ni redirigir a `/unreadable-review`.
- **`dictionaries.ts`:** añade claves ES/EN para `OCR_MODEL_UNAVAILABLE` con mensaje accionable, p. ej. ES: «El motor OCR local no está disponible. Reinstala o actualiza DocLenz para aprovisionar los modelos.»; EN: «The local OCR engine is unavailable. Reinstall or update DocLenz to provision the required models.». Reutiliza/centraliza la clave (p. ej. `receipt.error.OCR_MODEL_UNAVAILABLE` y/o `library.importFolder.reason.OCR_MODEL_UNAVAILABLE`/`evals.run.error.ocrUnavailable`), manteniendo paridad tipada ES/EN.
- **Carga individual** (`uploadWorkflow.ts` y componentes que muestran el error en Library): mapear `ApiError.code === "OCR_MODEL_UNAVAILABLE"` al mensaje claro; no navegar a `/unreadable-review`; conservar el resto de rechazos (`NOT_A_RECEIPT`, `UNREADABLE_RECEIPT`, cuota, etc.).
- **Importación de carpeta / lote** (`importFolder.ts`, `hooks.ts`, `ImportFolderDialog`/`LibraryView`/`ImportReviewView` según aplique): mapear `OCR_MODEL_UNAVAILABLE` tanto para el error de la petición/stream como para ítems fallidos si el backend lo expone con ese código; mostrar mensaje claro sin listarlo como archivo ilegible; no romper el resto de razones.
- **Visor** (`DocumentView.tsx`, reextracción): si la reextracción devuelve `OCR_MODEL_UNAVAILABLE`, mostrar el mensaje específico ES/EN en lugar del genérico «No se pudo re-extraer…».
- **Evals** (`EvalsView.tsx`): si `POST api/v1/evals/runs` devuelve `OCR_MODEL_UNAVAILABLE`, mostrar el mensaje específico en la alerta (no el genérico «No se pudo ejecutar la corrida.»); mantener el resto de errores.

### CA-04 — Fallback de versión del Footer sincronizado a `1.0.3`
- `Footer.tsx` ya usa `frontend/package.json` como fallback de build; verifica que con `frontend/package.json` en `1.0.3` muestra `DocLenz v1.0.3` cuando `api/v1/health` falla/carga, y que no queda ningún `1.0.0` hardcodeado en el fallback. Si hace falta un ajuste de tipado/inyección, resuélvelo sin tocar `frontend/package.json` (propiedad de T01) ni romper `/login` en 1 pantalla sin scroll a 1366×768/1440×900 ni 360 px Claro/Oscuro.
- Actualiza las pruebas frontend existentes que asuman versiones `1.0.1`/`1.0.0` en el fallback (sin debilitar) y añade pruebas nuevas en `tests/frontend/imp23-t02-*.test.tsx`:
  - Carga individual: 503 `OCR_MODEL_UNAVAILABLE` muestra mensaje accesible ES/EN y no navega a `/unreadable-review`.
  - Carpeta/lote: error/stream con `OCR_MODEL_UNAVAILABLE` muestra mensaje específico.
  - Visor: reextracción con 503 `OCR_MODEL_UNAVAILABLE` muestra mensaje específico.
  - Evals: corrida con 503 `OCR_MODEL_UNAVAILABLE` muestra mensaje específico.
  - Footer: fallback `DocLenz v1.0.3` cuando `/health` falla/carga; ES/EN; sin regresiones de login 1 pantalla/360.
- No añadir gradientes; conservar contraste WCAG AA y foco/teclado.

## Verificación y entregables
- TDD RED→GREEN documentado; `pnpm --dir frontend test` completo, `typecheck`, `lint`, `build` en verde; `check-hygiene.py=0`; `temporary/` y `tests/.tmp/` ausentes; sin commit ni push.
- Evidencias normalizadas `reports/implementation/IMP23/evidence/IMP23-T02-*` y reporte `reports/implementation/IMP23/IMP23-T02-designer.md` con RED/GREEN, suites/estáticos, cobertura y riesgos.

Responde con: estado, archivos, RED/GREEN, suites (archivos/pruebas), estáticos, higiene y riesgos.
