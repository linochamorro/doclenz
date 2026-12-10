# IMP16-T01 — Developer: tupla SUNAT editada en `check-duplicates` (`M01`)

- **Bloque:** `P-05-IMP16` · **Tarea:** `IMP16-T01` · **Riesgo:** 2
- **Rol:** Developer (sesión hija independiente, sin suplantación)
- **Base Git:** `9d17982` (producto auditado `72cd552`) · **Fecha:** `2026-12-09` · **P4 = 0**
- **Alcance:** `backend/app/modules/ingestion/schemas.py`, `backend/app/modules/ingestion/routes.py`, `tests/integration/ingestion/test_duplicate_detection_api.py`, `tests/unit/test_imp16_contracts.py`, contratos generados (`docs/architecture/openapi-v1.json`, `frontend/src/shared/api/schema.ts`, `docs/architecture/contracts-manifest.json`), este reporte y las evidencias `IMP16-T01-loop1-*`.
- **Fuera de alcance:** `frontend/` (salvo `schema.ts` generado), `tests/e2e/`, `tests/frontend/`, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/` y `temporary/` (`G-11`). Sin commit ni `git push`. Sin autoaprobación.
- **Estado:** `DONE` (Loop 1) bajo TDD RED → GREEN.

## 1. Defecto `M01` y objetivo del loop

Al editar `receipt_type`/`series`/`correlative` en el visor sin guardar, el cliente reenviaba
`check-duplicates` solo con `{ document_ids: [id] }`; el backend releía la tupla **persistida** y no
veía el duplicado, por lo que `Guardar` podía confirmar un comprobante con la misma tupla SUNAT.

Este loop entrega la parte backend: el contrato acepta la tupla editada como `candidates` y el
endpoint calcula con ella la tupla efectiva, las coincidencias confirmadas y los duplicados
intra-lote, manteniendo intacto el comportamiento de los clientes que no lo envían.

## 2. Contrato retrocompatible

| Elemento | Cambio |
|---|---|
| `DuplicateCandidate` | Nuevo DTO cerrado (`extra="forbid"`): `document_id: str` obligatorio; `receipt_type: Literal["boleta","factura"] \| None`; `series: str \| None`; `correlative: str \| None`. |
| `DuplicateCheckRequest` | `document_ids` permanece obligatorio (1–200) y se añade `candidates: list[DuplicateCandidate] = []` con `max_length=200`. Un cliente que no lo envía conserva el comportamiento previo. |
| `check_duplicates` | Si el id solicitado y accesible tiene candidato, usa su tupla normalizada (tipo `lower`, serie `upper`, correlativo `strip`; vacío → `None`) para la tupla efectiva, `matches` y `batch_duplicate_ids`, y devuelve esos valores normalizados. Sin candidato lee la tupla persistida como antes. |
| Seguridad | Los candidatos de ids no solicitados, inexistentes, ya confirmados, sin `Receipt` o ajenos se ignoran: la iteración solo recorre los documentos accesibles del usuario y solo se indexan candidatos de `document_ids`. |

Los artefactos generados se regeneraron con `tools/scripts/export-contracts.py`; el manifiesto de
hashes queda consistente (0 drift).

## 3. TDD RED → GREEN

- **RED real:** `5 failed, 11 passed` en las suites focalizadas; los fallos son de comportamiento
  ausente (el candidato se ignoraba, no existía `DuplicateCandidate` y los campos desconocidos se
  aceptaban con `200`). Evidencia: `reports/implementation/IMP16/evidence/IMP16-T01-loop1-red.txt`.
- **GREEN focalizado:** `16 passed` (12 de integración + 4 de contrato) y, con la guardia de
  contratos y la consistencia de rutas, `24 passed`. Evidencia:
  `reports/implementation/IMP16/evidence/IMP16-T01-loop1-green-focused.txt`.

## 4. Pruebas añadidas

| Caso | Prueba |
|---|---|
| Candidato editado encuentra el duplicado confirmado | `test_candidate_tuple_detects_confirmed_duplicate_of_an_unsaved_edit` (incluye normalización ` f001 ` → `F001`, ` 00012345 ` → `00012345`) |
| Candidato con tupla distinta no encuentra duplicado | `test_candidate_with_a_different_tuple_reports_no_duplicate` |
| Sin `candidates` (u omitido) se mantiene la tupla persistida | `test_without_candidates_the_persisted_tuple_is_used` |
| Candidato de otro id/inexistente/ajeno se ignora | `test_candidates_only_apply_to_requested_and_accessible_ids` |
| Validación del DTO | `test_rejects_unknown_candidate_fields_and_invalid_receipt_type` (campo extra, `receipt_type` inválido y 201 candidatos → `422`) |
| Contrato actualizado, cierre de `DuplicateCandidate` y `operationId` único | `tests/unit/test_imp16_contracts.py` (4 pruebas) |

## 5. Suites y verificaciones

Desglose aritmético: línea base de `P-05-IMP15` **905** + **9** pruebas nuevas (5 de integración + 4 de contrato) = **914 passing**; los **3 skipped** son preexistentes.

| Comprobación | Resultado | Evidencia |
|---|---|---|
| Backend canónico (`tests/unit`, `tests/integration`, `tests/evals`) | **914 passed, 3 skipped, 0 failed** | `IMP16-T01-loop1-backend-canonical.txt` |
| Backend invertido (`tests/evals`, `tests/integration`, `tests/unit`) | **914 passed, 3 skipped, 0 failed** | `IMP16-T01-loop1-backend-inverted.txt` |
| `ruff check` (backend + suites tocadas) | 0 | `IMP16-T01-loop1-static-backend.txt` |
| `mypy --strict app` | 0 (92 archivos) | `IMP16-T01-loop1-static-backend.txt` |
| `export-contracts.py --check` | 0 drift | `IMP16-T01-loop1-contracts-hygiene.txt` |
| Guardia de contratos | 4/4 | `IMP16-T01-loop1-contracts-hygiene.txt` |
| `operationId` únicos | 42/42 | `IMP16-T01-loop1-contracts-hygiene.txt` |
| `check-hygiene.py` | 0 findings (P4 = 0) | `IMP16-T01-loop1-contracts-hygiene.txt` |

## 6. §Addendum Loop 1 — `M01` (7 campos obligatorios)

| ID | Severidad | Síntoma | Causa raíz | Corrección | Regresión | Evidencia |
|---|---|---|---|---|---|---|
| `M01` | MEDIA | Al editar tipo/serie/correlativo sin guardar, `ReceiptEditor` reenviaba `check-duplicates` con solo `document_ids`; el backend releía la tupla persistida, no detectaba el duplicado y `Guardar` podía confirmar uno nuevo con la misma tupla. | El contrato de `check-duplicates` no transportaba la tupla editada y el endpoint calculaba siempre la clave desde `receipts` en base de datos. | Se añadió `DuplicateCandidate` y `DuplicateCheckRequest.candidates` (retrocompatible); el endpoint prioriza el candidato del id solicitado y accesible, normaliza tipo/serie/correlativo y lo usa para la tupla efectiva, `matches` y `batch_duplicate_ids`. Los candidatos ajenos, no solicitados o inaccesibles se ignoran. Contratos regenerados. | `test_candidate_tuple_detects_confirmed_duplicate_of_an_unsaved_edit`, `test_candidate_with_a_different_tuple_reports_no_duplicate`, `test_without_candidates_the_persisted_tuple_is_used`, `test_candidates_only_apply_to_requested_and_accessible_ids`, `test_rejects_unknown_candidate_fields_and_invalid_receipt_type` y las 4 pruebas de `test_imp16_contracts.py`. | `IMP16-T01-loop1-red.txt`, `IMP16-T01-loop1-green-focused.txt`, `IMP16-T01-loop1-backend-canonical.txt`, `IMP16-T01-loop1-backend-inverted.txt`, `IMP16-T01-loop1-contracts-hygiene.txt` |

## 7. Límites y handoff (sin autoaprobación)

- Este loop habilita y prueba el **backend**; el envío de `candidates` desde el visor pertenece al
  loop de frontend y no se valida aquí. El defecto queda cerrado de extremo a extremo solo cuando
  ese envío se verifique con pruebas de UI.
- No se tocaron `frontend/` (salvo `schema.ts` generado), `tests/e2e/`, `tests/frontend/`,
  `STATE.md`, `docs/sdd/tasks.md` ni `docs/images/`. `temporary/` permanece intacto (`G-11`).
- Sin commit ni `git push`. La conformidad de `IMP16-T01` corresponde al Tester/Auditor/CTO.

## 8. Evidencias

En `reports/implementation/IMP16/evidence/`:

- `IMP16-T01-loop1-red.txt` — RED focalizado (`5 failed, 11 passed`).
- `IMP16-T01-loop1-green-focused.txt` — GREEN focalizado + guardia (`24 passed`).
- `IMP16-T01-loop1-backend-canonical.txt` — suite canónica.
- `IMP16-T01-loop1-backend-inverted.txt` — suite invertida.
- `IMP16-T01-loop1-static-backend.txt` — `ruff` + `mypy --strict`.
- `IMP16-T01-loop1-contracts-hygiene.txt` — contratos 0 drift, guardia 4/4, `operationId` y `check-hygiene`.
