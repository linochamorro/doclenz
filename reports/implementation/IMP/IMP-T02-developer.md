# IMP-T02 — Entrega del Developer (contratos unificados)

- **Tarea:** `IMP-T02` — Regeneración de contratos OpenAPI/TS tras `IMP-T01` (parte de contratos; la UX de Auth/Header/Footer/Navegación/Inicio es competencia del Designer en paralelo).
- **Bloque / paquete:** `P-05-IMP` · `docs/sdd/packages/P-05-IMP-receipts-auth-ux.md` · **Criterio cubierto:** `CA-05` (sin drift, guardia SHA-256 en verde).
- **Rol:** Developer — no emite dictamen de verificación (competencia del Tester). No edita `STATE.md`, `tasks.md`, código de `frontend/src/**` (salvo el artefacto generado `schema.ts`), `backend/app/**` ni informes ajenos.
- **Fecha:** `2026-11-23` · **Higiene:** rutas normalizadas a `<PROJECT_ROOT>` / `<VENV>`; P4 = 0 en código, artefactos, evidencia y reporte.
- **Estado:** `DONE` — entregable completo y verificado; sin incidencias bloqueantes.

---

## 1. Resumen ejecutivo

Tras `IMP-T01` la API v1 incorporó comprobantes (`receipts`, `receipt_items`, `PATCH /api/v1/documents/{document_id}/receipt`, `GET /api/v1/receipts/summary`, catálogo de 2 perfiles) y dejó de aceptar `.txt`/`.md`. Se regeneraron **una sola vez** los tres artefactos contractuales con el exportador oficial `tools/scripts/export-contracts.py`, sin edición manual y sin cambios en la lógica del exportador:

| Artefacto | SHA-256 final |
|---|---|
| `docs/architecture/openapi-v1.json` | `8008eab46724a8c843deff151afd43e51d3cb7528b931b3dbc552302bad8a590` |
| `frontend/src/shared/api/schema.ts` | `3e6f47308094f841624ecec2703ec6fc58a3a9d1b2b18c446ad69709260417d2` |
| `docs/architecture/contracts-manifest.json` | `a23b46d4306aa41ad56cb5624074e298158acb934f60424e5f6f0065c3ad3bd` |

El manifiesto registra los dos primeros hashes en `artifacts`; el tercero es el hash del propio manifiesto (no listado por diseño del exportador) y se reporta como referencia de integridad.

---

## 2. Comando ejecutado y criterio de unicidad

- **Línea base (solo lectura):** `export-contracts.py --check` → exit 1 con `Drift detectado: docs/architecture/openapi-v1.json`. El drift era esperado: `IMP-T01` modificó el código de la API pero no los artefactos.
- **Regeneración (única escritura de artefactos):** `uv run --project backend python tools/scripts/export-contracts.py` → exit 0, `Contratos exportados y hashes validados`.
- **Sin edición manual:** los tres archivos fueron escritos por la herramienta oficial. No se tocó `export-contracts.py` ni `contract_integrity.py`: no existió fallo real demostrado que exigiera documentar 7 campos de cambio de lógica.

---

## 3. Verificación (CA-05)

| Comprobación | Resultado | Exit / conteo |
|---|---|---|
| `export-contracts.py --check` | `Contratos sincronizados y hashes válidos`, 0 drift | 1/1, exit 0 |
| `test_contract_guard.py` (`-v -c backend/pyproject.toml`) | 4 items, 4/4 en verde, 0 failed | 4/4 |
| DTOs de comprobante en `schema.ts` | `CurrencyTotal`, `ReceiptItemInput`, `ReceiptItemResponse`, `ReceiptPatchRequest`, `ReceiptResponse`, `ReceiptSummaryResponse`, `RecentReceipt` + `receipt?` en `DocumentDetailResponse` y `DocumentSummaryResponse` | 9/9 |
| Superficie nueva en OpenAPI | `PATCH /api/v1/documents/{document_id}/receipt`, `GET /api/v1/receipts/summary`, códigos `UNSUPPORTED_MEDIA_TYPE`/`NOT_A_RECEIPT`/`UNREADABLE_RECEIPT` | 3/3 |
| Coherencia SHA-256 | `verify_contract_hashes` sobre openapi + TS; `Get-FileHash` confirma bytes en disco de los tres artefactos | 3/3 |
| **Total CA-05** | **0 fallos** | **20/20** |

**Higiene:** `check-hygiene.py` → 0 findings (P4 = 0) tras la escritura de la evidencia y tras la escritura de este reporte.

**Evidencia:** `reports/implementation/IMP/evidence/IMP-T02-contracts.txt` (volcado normalizado; sin rutas del host, secretos ni `%TEMP%`).

---

## 4. Incidencias (7 campos)

Sin incidencias funcionales que bloqueen el entregable. Se registran dos notas informativas en formato de 7 campos por continuidad con `IMP-T01`:

### INFO-01 — Aviso preexistente de FastAPI

1. **ID:** `INFO-01`.
2. **Severidad:** `INFO` (no bloqueante).
3. **Descripción:** durante la generación del OpenAPI, FastAPI emite `UserWarning: Duplicate Operation ID delete_document_api_v1_documents__document_id__delete` con una ruta del host en el mensaje, correspondiente a `<PROJECT_ROOT>/backend/app/modules/ingestion/routes.py`.
4. **Causa raíz:** condición preexistente al bloque (el `DELETE /documents/{id}` quedó expuesto en más de un router tras el traslado registrado en `F01-T03`); el exportador solo consume `app.openapi()` y no altera ese aviso.
5. **Solución propuesta:** fuera de este ámbito; si se decide corregir, unificar el `operation_id` del endpoint en `backend/app/**` en una tarea futura. No se tocó código de backend.
6. **Verificación:** el aviso no impide la exportación (`exit 0`), el `--check` posterior (`exit 0`) ni la guardia (4/4); en la evidencia la ruta del mensaje quedó normalizada a `<PROJECT_ROOT>`.
7. **Alcance:** `backend/app/modules/ingestion/routes.py` — **no modificado** por este Developer.

### INFO-02 — `profile_id` opcional y no determinante

1. **ID:** `INFO-02`.
2. **Severidad:** `INFO`.
3. **Descripción:** los DTO de ingesta conservan `profile_id` como campo opcional legado que el pipeline ignora (el tipo se deriva del clasificador SUNAT), según lo anticipado en `IMP-T01` (`INC-02`).
4. **Causa raíz:** compatibilidad con clientes de fases anteriores sin exigir cambios en `IMP-T01`.
5. **Solución:** queda documentado en los contratos regenerados (`profile_id` opcional en `FolderImportRequest` y `SearchRequest`/`QueryFilters`); el frontend de `IMP-T03` debe dejar de enviarlo en la subida y en la importación por carpeta.
6. **Verificación:** lectura de `schema.ts` regenerado y del OpenAPI; sin cambios de comportamiento en esta tarea.
7. **Alcance:** `frontend/src/**` e `IMP-T03` — **no modificado** por este Developer.

### INFO-03 — Hallazgo global de higiene en archivo concurrente fuera de ámbito

1. **ID:** `INFO-03`.
2. **Severidad:** `INFO` (fuera de ámbito; no atribuible a este entregable).
3. **Descripción:** en la comprobación final, `check-hygiene.py` global devolvió `1 finding: tests/frontend/imp-t02-auth-ux.test.tsx: host path`, archivo que se está escribiendo en paralelo en la parte de UX de `IMP-T02`.
4. **Causa raíz:** trabajo concurrente del Designer sobre `tests/frontend/`; no es uno de los seis archivos de mi ámbito exclusivo.
5. **Solución propuesta:** el Designer debe normalizar esa ruta a `<PROJECT_ROOT>` antes del cierre de `IMP-T02`; el Architect verificar el `check-hygiene.py = 0` global en su cierre.
6. **Verificación:** escaneo dirigido con `find_content_issues()` sobre mis cinco archivos escritos/generados (evidencia, este reporte, los tres artefactos) devuelve `[]` en todos; la guardia SIGUE en verde (`--check` exit 0, `test_contract_guard.py` 4/4) tras el hallazgo.
7. **Alcance:** `tests/frontend/imp-t02-auth-ux.test.tsx` — **no modificado** por este Developer.

---

## 5. Handoff

- No se emite dictamen de verificación: `CA-05` compete al Tester en `IMP-T02-tester.md`.
- Los tres artefactos están sincronizados y la guardia SHA-256 en verde; `IMP-T03` puede consumir los DTO de comprobante desde `frontend/src/shared/api/schema.ts`.
- Sin commits (requiere reportes completos y `check-hygiene = 0` globales; Gobernanza del Architect), sin `git push`, sin Docker, sin LLM reales, sin borrado de `temporary/` y sin escritura en `%TEMP%`.
