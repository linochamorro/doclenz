# IMP23-T02 — Designer: mensajes ES/EN de `OCR_MODEL_UNAVAILABLE` + fallback de versión `1.0.3`

- **Paquete:** `docs/sdd/packages/P-05-IMP23-silent-launcher-and-ocr-model-provisioning.md` (`CA-02`, `CA-04`) · **Auditoría base:** `reports/audits/IMP23/IMP23-clean-install-audit.md` (`H-02`, `H-03`, `H-06`).
- **Base:** `HEAD d8892c9` + cambios en árbol de `IMP23-T01` (`frontend/package.json` en `1.0.3`; backend `503 {"error":{"code":"OCR_MODEL_UNAVAILABLE"}}` / stream `{"type":"error","code":"OCR_MODEL_UNAVAILABLE"}`). **Sin commit ni push.** **Fecha:** `2026-12-17`.
- **Estado:** `COMPLETADO` — TDD RED → GREEN, suites frontend, typecheck, lint y build en verde; higiene `0 findings (P4=0)`.

## 1. Archivos modificados (solo ámbito IMP23-T02)

| Archivo | Cambio |
|---|---|
| `frontend/src/shared/i18n/dictionaries.ts` | Claves ES/EN con paridad tipada: `receipt.error.OCR_MODEL_UNAVAILABLE`, `library.importFolder.reason.OCR_MODEL_UNAVAILABLE`, `library.importFolder.error.ocrUnavailable`, `viewer.receipt.reextractError.ocrUnavailable`, `evals.run.error.ocrUnavailable`. Mensaje accionable: ES «El motor OCR local no está disponible. Reinstala o actualiza DocLenz para aprovisionar los modelos.» / EN «The local OCR engine is unavailable. Reinstall or update DocLenz to provision the required models.». |
| `frontend/src/features/receipts/receiptModel.ts` | `uploadErrorKey` mapea `OCR_MODEL_UNAVAILABLE` → `receipt.error.OCR_MODEL_UNAVAILABLE`; nuevos helpers `isOcrModelUnavailable` y `reextractErrorKey` (genérico para otros códigos). |
| `frontend/src/features/library/importFolder.ts` | `REASON_KEYS["OCR_MODEL_UNAVAILABLE"]` para ítems fallidos y `REQUEST_ERROR_KEYS["OCR_MODEL_UNAVAILABLE"]` para error HTTP 503 / evento de stream con `code`. |
| `frontend/src/shared/api/hooks.ts` | `OCR_MODEL_UNAVAILABLE` añadido a `GLOBAL_BATCH_FAILURE_CODES`: si el primer archivo del lote secuencial falla por modelos OCR ausentes, el lote se detiene y el diálogo muestra el mensaje accionable (sin navegar a revisión ni etiquetar archivos como ilegibles). |
| `frontend/src/features/viewer/ReceiptEditor.tsx` | La re-extracción captura el error y usa `reextractErrorKey`: `503 OCR_MODEL_UNAVAILABLE` muestra el mensaje específico ES/EN; el resto conserva `viewer.receipt.reextractError`. |
| `frontend/src/features/evals/EvalsView.tsx` | La alerta de corrida usa clave específica `evals.run.error.ocrUnavailable` si `isOcrModelUnavailable(error)`; otros errores conservan `evals.run.error`. |
| `tests/frontend/imp23-t02-upload-folder.test.tsx` | 9 pruebas: claves ES/EN y mapeos; carga individual 503 ES/EN sin navegar a `/unreadable-review`; regresión `UNREADABLE_RECEIPT` → `/unreadable-review`; stream NDJSON y HTTP 503 de carpeta; lote secuencial; ítem fallido con `reason` OCR. |
| `tests/frontend/imp23-t02-reextract.test.tsx` | 3 pruebas: re-extracción 503 ES/EN con mensaje específico; error genérico conservado. |
| `tests/frontend/imp23-t02-evals.test.tsx` | 3 pruebas: corrida 503 ES/EN con mensaje específico; error genérico conservado. |
| `tests/frontend/imp23-t02-footer.test.tsx` | 5 pruebas: `package.json` en `1.0.3`, sin versiones viejas hardcodeadas en `Footer.tsx`; fallback `DocLenz v1.0.3` con `/health` cargando/fallando en ES/EN; estilos de Footer/Login sin gradientes, una pantalla y 360 px. |

`Footer.tsx` no requirió cambios funcionales: ya importa `frontend/package.json` como fallback de build y toma `useHealthVersion()` cuando `api/v1/health` responde; con el bump de T01 muestra `DocLenz v1.0.3`. No quedan `1.0.0`/`1.0.1`/`1.0.2` hardcodeados en el fallback. No se modificaron hojas de estilo ni `frontend/package.json` ni `vite.config.ts`.

## 2. Cobertura funcional (`CA-02` / `CA-04`)

- **Carga individual (Biblioteca):** `503 OCR_MODEL_UNAVAILABLE` se traduce a `receipt.error.OCR_MODEL_UNAVAILABLE`; no navega a `/unreadable-review`; `NOT_A_RECEIPT`/`UNREADABLE_RECEIPT`/cuota conservan su comportamiento.
- **Revisión de lote / archivo ilegible:** `UnreadableReviewView` e `ImportReviewView` comparten `uploadErrorKey`, por lo que el mapeo global sirve en ambos contextos sin mostrar «Archivo ilegible» para el 503.
- **Carpeta / lote:** `importRequestErrorKey` cubre el `ApiError` con `code` `OCR_MODEL_UNAVAILABLE` tanto de HTTP 503 como del evento de stream (`ApiError(502, code)`); `reasonTranslationKey` cubre ítems fallidos con ese `reason`. El mensaje se muestra en el diálogo con `role="alert"` (accesible y anunciado).
- **Visor:** la re-extracción con `503 OCR_MODEL_UNAVAILABLE` muestra el mensaje accionable ES/EN; otros fallos conservan el genérico.
- **Evals:** la alerta de corrida muestra el mensaje accionable ES/EN ante `503 OCR_MODEL_UNAVAILABLE`; otros errores conservan el genérico.
- **Footer/versión:** `DocLenz v1.0.3` como fallback mientras `api/v1/health` carga o falla, con etiqueta accesible ES (`Versión de DocLenz: v1.0.3`) y EN (`DocLenz version: v1.0.3`).
- **UI:** sin gradientes; se conservan contraste WCAG AA, foco/teclado y estilos existentes de Login 1 pantalla (`1366×768`/`1440×900`) y 360 px Claro/Oscuro (pruebas heredadas `imp16`/`imp17`/`imp12` verdes).

## 3. TDD RED → GREEN y verificación

Evidencias normalizadas:
- `reports/implementation/IMP23/evidence/IMP23-T02-tdd-red-green.txt`
- `reports/implementation/IMP23/evidence/IMP23-T02-suites.txt`
- `reports/implementation/IMP23/evidence/IMP23-T02-static.txt`
- `reports/implementation/IMP23/evidence/IMP23-T02-hygiene.txt`

| Verificación | Comando | Resultado |
|---|---|---|
| RED dirigido | `pnpm --dir frontend exec vitest run` (4 archivos nuevos) | 4 archivos fallidos · 13 fallidas / 7 pasadas (20) |
| GREEN dirigido | `pnpm --dir frontend exec vitest run` (4 archivos nuevos) | 4 archivos · 20/20 pasadas |
| Suites frontend completas | `pnpm --dir frontend test` | **97 archivos · 805/805 pruebas** |
| Typecheck | `pnpm --dir frontend typecheck` | exit 0 |
| Lint | `pnpm --dir frontend lint` | exit 0 |
| Build | `pnpm --dir frontend build` | exit 0 (aviso informativo de chunk > 500 kB preexistente) |
| Higiene | `backend/.venv/Scripts/python.exe -B tools/scripts/check-hygiene.py` | `0 findings (P4=0)` |

Pruebas existentes relevantes verificadas dentro de la suite completa: `imp-t03-receipts-ui`, `imp5-t03-lote`, `imp8-t01-workflow`, `imp8-t01-import-dialog`, `imp9-t01-import-origins`, `imp10-t02-viewer`, `imp10-t02-reextract-confirm`, `imp19-t02-import-stream`, `imp20-*`, `imp22-t02-footer`, `i18n`, `imp16`/`imp17` (login) — todas verdes y sin debilitamiento. No hubo pruebas existentes que asumieran `1.0.0`/`1.0.1` en el fallback del Footer (`imp22-t02-footer.test.tsx` ya lee `package.json` dinámicamente).

## 4. Gates y límites

- **No** se tocó la instalación real en disco `C:` (`<CLEAN_INSTALL_ROOT>`).
- **No** se tocaron `backend/`, `tools/`, `VERSION`, `frontend/package.json`, `frontend/vite.config.ts`, `frontend/src/shared/api/schema.ts`, `pnpm-lock.yaml`, `tests/unit/`, `tests/integration/`, `tests/e2e/`, `docs/sdd/`, `STATE.md`, `reports/audits/`, `IMP23-T01-*`, `reports/verification/`, `dist-releases/`, `temporary/`, `.pi/` ni el paquete `P-05-IMP23`.
- `temporary/` y `tests/.tmp/` ausentes al cierre; sin scratch en `%TEMP%`; **sin commit ni push** (`G-12` cerrado); sin Docker (`G-7`); sin LLM reales (`G-5`); datos sintéticos.
- `frontend/dist` generado por el build está ignorado por Git (`git status` no lo muestra).

## 5. Riesgos / observaciones

- **Bajo — prueba heredada `imp9-t01-session-return`:** en una corrida completa intermedia falló por timeout una prueba existente no relacionada (`imp9-t01-session-return`, sin cambios en esta tarea); al re-ejecutarla pasó 10/10 y la corrida completa final quedó 805/805. No se modificó esa prueba.
- **Bajo — `OCR_MODEL_UNAVAILABLE` en lote secuencial:** se decidió abortar el lote en el primer fallo (como cuota/almacenamiento) para evitar subir el resto con el mismo error; si el backend llegara a devolver el código en un ítem posterior, `reasonTranslationKey` ya lo muestra con el mensaje accionable.
- **Ninguno crítico:** sin cambios de dependencias, contrato OpenAPI ni estilos; sin `CRITICAL`/`HIGH`/`MEDIUM` abiertos por esta tarea.
