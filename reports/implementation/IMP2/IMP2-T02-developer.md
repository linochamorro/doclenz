# IMP2-T02 — Entrega del Developer (contratos, `CA-04`)

- **Tarea:** `IMP2-T02` — Contratos OpenAPI/TS regenerados tras `IMP2-T01` · **Rol:** Developer (parte de contratos; la parte Visor/frontend corresponde al Designer).
- **Bloque / paquete:** `P-05-IMP2` · `docs/sdd/packages/P-05-IMP2-sunat-parser-viewer.md` · **Criterio:** `CA-04` (sin drift y guardia SHA-256 4/4).
- **Fecha:** `2026-11-24` · **Riesgo:** 2 · **Higiene:** rutas normalizadas a `<PROJECT_ROOT>` / `<VENV>`; **P4 = 0** tras cada escritura.
- **Estado:** `DONE` — entregable de contratos completo y verificado. No se emite `PASSED`/`NO-PASSED` (dictamen del Tester en `IMP2-T02-tester.md`).

---

## 1. Resumen ejecutivo

Tras `IMP2-T01` la API expone `POST /api/v1/documents/{document_id}/reextract` (`admin` y `user`), documentado en `backend/app/modules/ingestion/routes.py` con `response_model=DocumentDetailResponse`. Los artefactos congelados seguían en la versión previa: la línea base de `export-contracts.py --check` terminó con `EXIT_CODE=1` y `Drift detectado: docs/architecture/openapi-v1.json`.

Se ejecutó **`tools/scripts/export-contracts.py` una sola vez** (sin `--check`, sin edición manual) y regeneró los tres artefactos: `docs/architecture/openapi-v1.json`, `frontend/src/shared/api/schema.ts` y `docs/architecture/contracts-manifest.json`. La lógica del exportador **no se modificó** porque no hubo fallo demostrado: el script ya produce los tres archivos y valida los hashes internally.

Verificación posterior: `--check` sin drift (`EXIT_CODE=0`), guardia `test_contract_guard.py` **4/4** sin fallos, hashes SHA-256 coherentes con el manifiesto y DTO de reextract expuesto en el TypeScript generado.

---

## 2. Archivos modificados

| Archivo | Cambio |
|---|---|
| `docs/architecture/openapi-v1.json` | Regenerado. Nueva ruta `POST /api/v1/documents/{document_id}/reextract` (operationId `reextract_document_api_v1_documents__document_id__reextract_post`), respuesta `200` con referencia local a `DocumentDetailResponse`. |
| `docs/architecture/contracts-manifest.json` | Regenerado. Nuevo hash del OpenAPI; el hash de `schema.ts` permanece estable porque el endpoint reutiliza un DTO ya existente. |
| `frontend/src/shared/api/schema.ts` | Regenerado por el exportador (sin edición manual). Expone `"DocumentDetailResponse"` en `components.schemas`, DTO usado como respuesta de reextract. |
| `reports/implementation/IMP2/IMP2-T02-developer.md` | Este reporte. |
| `reports/implementation/IMP2/evidence/IMP2-T02-contracts.txt` | Evidencia normalizada de línea base, regeneración y verificación. |

**No modificados:** `tools/scripts/export-contracts.py`, cualquier otro archivo de `frontend/src/**` (dominio del Designer), `backend/**`, `tests/**`, `STATE.md`, `docs/sdd/tasks.md`, `temporary/`. Sin Git push (`G-12`).

---

## 3. Checks ejecutados (desglose)

| # | Check | Resultado aritmético | Exit |
|---|---|---:|---:|
| 1 | `export-contracts.py --check` (línea base) | Drift en 1 artefacto (OpenAPI) — esperado | 1 |
| 2 | `check-hygiene.py` (línea base) | 0 findings | 0 |
| 3 | `export-contracts.py` (regeneración única) | 3 artefactos escritos, hashes validados | 0 |
| 4 | `export-contracts.py --check` (post) | 0 drift, 3 artefactos comparados | 0 |
| 5 | `pytest tests/unit/test_contract_guard.py -v` | 4 recolectados, 4 ok, 0 fallos | 0 |
| 6 | Comparación SHA-256 (3 artefactos) | 2/2 hashes del manifiesto coinciden; manifiesto es fuente de verdad | 0 |
| 7 | DTO de reextract en artefactos | 1 ruta nueva en OpenAPI + 1 DTO en `schema.ts` | — |
| 8 | `check-hygiene.py` tras evidencia | 0 findings | 0 |
| 9 | `check-hygiene.py` tras reporte | 0 findings | 0 |

### Hashes SHA-256 finales

- `docs/architecture/openapi-v1.json` → `7b7bddae87e587fc274a690fa1461cfde66f8d040b6f25d4146e2f819568b713`
- `frontend/src/shared/api/schema.ts` → `3e6f47308094f841624ecec2703ec6fc58a3a9d1b2b18c446ad69709260417d2`
- `docs/architecture/contracts-manifest.json` → `74ceed7048f6a89a853c721776bda6aa7187bc1ef30cbbce048fbd656c9b4fa3`

Evidencia completa: `reports/implementation/IMP2/evidence/IMP2-T02-contracts.txt`.

---

## 4. Incidencias (7 campos)

### INC-01
1. **ID:** `INC-01`.
2. **Severidad:** `INFO`.
3. **Descripción:** `export-contracts.py --check` falló en la línea base con drift en `docs/architecture/openapi-v1.json`.
4. **Causa raíz:** `IMP2-T01` añadió la ruta `reextract` al OpenAPI en memoria, pero los artefactos congelados quedaron fuera de su ámbito de escritura (corresponden a `IMP2-T02`).
5. **Solución:** regeneración única con el exportador oficial; sin manualidades ni cambios de lógica.
6. **Verificación:** `--check` post-regeneración con `EXIT_CODE=0` y salida «Contratos sincronizados y hashes válidos».
7. **Alcance:** `docs/architecture/openapi-v1.json`, `docs/architecture/contracts-manifest.json`, `frontend/src/shared/api/schema.ts` — regenerados.

### INC-02
1. **ID:** `INC-02`.
2. **Severidad:** `INFO`.
3. **Descripción:** el hash de `frontend/src/shared/api/schema.ts` no cambió respecto a la línea base (`3e6f4730…`) pese a la nueva ruta.
4. **Causa raíz:** el exportador sólo serializa `components.schemas`; `reextract` reutiliza `DocumentDetailResponse`, DTO ya presente. La novedad real es la ruta en el OpenAPI, no un tipo nuevo.
5. **Solución:** ninguna; se documenta para evitar interpretar el hash estable como ausencia de regeneración. El DTO se comprobó en la línea 37 del TS generado.
6. **Verificación:** ruta en `openapi-v1.json` línea 3252 con `$ref` a `DocumentDetailResponse` línea 3272; `"DocumentDetailResponse"` en `schema.ts` línea 37.
7. **Alcance:** `frontend/src/shared/api/schema.ts` — regenerado por el exportador, sin edición manual.

### INC-03
1. **ID:** `INC-03`.
2. **Severidad:** `LOW` (preexistente, no funcional; ya reportada como OBS-03 por el Architect en `IMP2-T01`).
3. **Descripción:** la importación de la app para exportar contratos emite un `UserWarning` por *operation ID* duplicado de `delete_document`.
4. **Causa raíz:** precedencia de rutas en `app_factory.py` (F02 instalada dos veces); ajena a la regeneración y sin efecto en los artefactos.
5. **Solución:** si se decide corregir, asignar `operation_id` explícito a la copia oculta (`include_in_schema=False`) en una tarea de higiene de API; no se toca en `IMP2-T02` por estar fuera de ámbito.
6. **Verificación:** warning idéntico en línea base y tras la regeneración; `--check` y los 4 tests del guardia terminaron sin fallos.
7. **Alcance:** `backend/app/modules/ingestion/app_factory.py` — **no modificado**.

---

## 5. Datos sintéticos y límites

- **0 datos reales:** la evidencia contiene únicamente rutas relativas, hashes y identificadores de operación; ningún comprobante, RUC real ni credencial. Rutas del host normalizadas a `<PROJECT_ROOT>` / `<VENV>` en todo volcado.
- Sin Docker (`G-7`), sin LLM reales (`G-5`), sin dependencias nuevas (`G-8`), sin `git push` (`G-12`), sin borrado de `temporary/` (`G-11`), sin `%TEMP%` y sin `RIESGO ACEPTADO` sin `G-10`.
- No se tocaron `STATE.md`, `docs/sdd/tasks.md` ni archivos de `frontend/src/**` ajenos a `shared/api/schema.ts`. No se inició `IMP2-T03`.
- Sin commit: requiere cierre formal del bloque y revisión del Architect.
