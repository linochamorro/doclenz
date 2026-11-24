# IMP-T01 — Dictamen del Tester independiente

- **Tarea:** `IMP-T01` — Fix `F05-T04-B01` + modelo `receipts`/`receipt_items` + clasificador/extractor SUNAT + lote + búsqueda + *Evals*.
- **Bloque / paquete:** `P-05-IMP` · `docs/sdd/packages/P-05-IMP-receipts-auth-ux.md` · **Criterios asignados:** `CA-01`..`CA-04`.
- **Rol:** Tester independiente — único rol que emite `PASSED` / `NO-PASSED`. No edita código, pruebas, contratos ni reportes ajenos.
- **Fecha:** `2026-11-23` · **Tooling:** workdir `<PROJECT_ROOT>/backend` · uv 0.11.22 · Python 3.12.13.
- **Higiene:** `0 findings (P4=0, no secrets or prohibited indexed files)` ejecutado antes de escribir evidencias y tras cada escritura; rutas normalizadas a `<PROJECT_ROOT>` y `<VENV>`. Sin Git de escritura, sin `%TEMP%`, sin Docker, sin LLM reales.
- **Evidencias propias:** `reports/implementation/IMP/evidence/IMP-T01-tester-{collect,suites,audit-scope}.txt`.

---

## 1. Dictamen final

> ## **NO-PASSED**

**Desglose por criterio:**

| Criterio | Resultado funcional | Conteo efectivo verificado | Dictamen por criterio |
|---|---|---|---|
| `CA-01` | Auditor PRE + POST + addendum de cierre; `READY_WITH_CONCERNS`; 9/9 PRE atendidos; `POST-01 RESUELTO`; 0 bloqueantes; 0 `G-10` / `RIESGO ACEPTADO` | n/a (documental) | **SATISFECHO** |
| `CA-02` | Helper SQLite compartido, migración dual idempotente, CASCADE, catálogo exacto de 2 perfiles, escritura de perfiles → `403` | **13 ≥ 6**, 0 fallos | **SATISFECHO** |
| `CA-03` | Solo PDF/imágenes por magic bytes (`.txt`/`.md` → `415` individual y lote), clasificador SUNAT, rechazo sin persistir (0 filas/0 objetos), RUC módulo-11 como warning, cabecera/emisor/cliente/montos/ítems | **45 ≥ 20**, 0 fallos | **SATISFECHO** |
| `CA-04` | `PATCH .../receipt` con `extra="forbid"` y sin deriva de `profile_id`, `GET .../receipts/summary`, búsqueda por RUC/serie/producto, Evals; orden canónico e invertido | **20**, 0 fallos (sin umbral numérico) | **SATISFECHO** |

**Motivo del `NO-PASSED` global:** el gate obligatorio `uv run ruff check .` incluido en la verificación de esta tarea **falla con 1 error `E501`** en un archivo nuevo de `IMP-T01` (TES-01, §6). El contrato de rol exige que *todos* los criterios **y gates** asignados estén satisfechos con evidencia propia para emitir `PASSED`. Los cuatro criterios funcionales están satisfechos, pero el gate de lint no lo está; además, el informe del Developer registra `ruff check app` (alcance parcial) como si fuera el gate completo, por lo que la afirmación documental no acredita el comando contractual. No hay aserciones de ausencia, regresiones ni aritmética no verificada en los criterios funcionales.

**Consecuencia:** se abre el loop 1/3 sobre `TES-01`. Con una corrección de una sola línea (partir la línea 74 del archivo indicado) y una nueva reejecución de `uv run ruff check .` → 0 errores, este dictamen pasará a `PASSED` sin necesidad de repetir las suites funcionales (ya verificadas en ambos órdenes y sin cambios de código funcional).

---

## 2. Re-collect aritmético y desglose `archivo::test` (sin duplicar entre CA)

Re-collect independiente con `uv run python -m pytest <paths> -q --collect-only`. Listado completo en `IMP-T01-tester-collect.txt`. La suite completa collecta **415** pruebas en ambos órdenes (= 412 passed + 3 skipped).

### CA-02 — 13 pruebas efectivas (≥ 6)
| Origen | Tests |
|---|---:|
| `tests/unit/test_sqlite_url_normalization.py` | 10 |
| `tests/unit/test_profile_catalog.py` | 2 |
| `tests/integration/ingestion/test_receipt_endpoints.py::test_delete_document_cascades_receipt_and_items` | 1 |
| **TotalCA-02** | **13** |

El núcleo declarado por el Developer (10 + 2 = 12) se confirma; se añade la prueba de CASCADE. Las 10 pruebas de normalización incluyen `test_alembic_migration_and_bootstrap_share_the_same_file_from_backend_cwd` y `test_migration_is_idempotent_on_an_existing_database`, que demuestran el fix `F05-T04-B01` con `cwd=backend/` y `sqlite:///data/doclenz.db` apuntando al mismo archivo.

### CA-03 — 45 pruebas efectivas (≥ 20)
| Origen | Tests |
|---|---:|
| `tests/unit/ingestion/test_receipt_classifier.py` | 23 |
| `tests/unit/ingestion/test_document_validation.py` | 14 |
| `tests/integration/ingestion/test_folder_import_api.py` (2 seleccionados: rechazo sin persistir) | 2 |
| `tests/integration/ingestion/test_receipt_endpoints.py` (extracción/rechazo/confianza) | 6 |
| **TotalCA-03** | **45** |

Incluye los casos negativos exigidos: `test_empty_text_is_unreadable`, `test_noise_without_letters_is_unreadable`, `test_short_blurry_text_is_unreadable`, `test_letter_without_receipt_signals_is_not_a_receipt`, `test_medical_record_mentioning_factura_is_not_a_receipt`, `test_engagement_letter_with_digits_is_not_a_receipt`, `test_rejects_text_formats_as_unsupported_media_type[txt|md]`, `test_not_a_receipt_rejects_without_objects_or_rows`, `test_unreadable_receipt_rejects_without_objects_or_rows` y `test_invalid_ruc_check_digit_is_only_a_warning`. Cobertura adicional no contada para evitar duplicidad: `test_ingestion_api.py` (415 individual, magic bytes, `profile_id` legacy) y los 2 seleccionados de lote, todos en verde.

### CA-04 — 20 pruebas efectivas (0 fallos)
| Origen | Tests |
|---|---:|
| `tests/integration/ingestion/test_receipt_endpoints.py` (PATCH/summary/search/chunk/POST-01) | 8 |
| `tests/integration/ingestion/test_document_list_route.py` | 1 |
| `tests/evals/test_eval_harness.py` | 11 |
| **TotalCA-04** | **20** |

Incluye `test_patch_rejects_identity_fields_and_invalid_values` (`extra="forbid"`/mass-assignment), `test_summary_is_authenticated_and_acotado`, `test_search_by_ruc_serie_and_product_with_revalidable_citations`, `test_patch_refreshes_structured_chunk_without_drift` y la regresión `POST-01` `test_patch_changes_type_syncs_profile_id_and_type_filter`.

### Aritmética declarada vs. efectiva
El Developer declaró `CA-03 = 53` (23 + 14 + 2 + 14) y `CA-04 = 26` (14 + 1 + 11), contando los **14** tests de `test_receipt_endpoints.py` en **ambos** criterios. Tras `POST-01` ese archivo tiene 15 tests. Al eliminar la duplicidad y asignar cada prueba a un único criterio, el conteo efectivo es **13 / 45 / 20**. Todos superan los umbrales (`CA-02 ≥ 6`, `CA-03 ≥ 20`) y `CA-04` exige solo 0 fallos. La discrepancia es de contabilidad, no de cobertura: no se perdió ninguna prueba y todas pasan.

---

## 3. Reejecución independiente en ambos órdenes

| Corrida | Comando | Resultado |
|---|---|---|
| Canónica | `uv run python -m pytest ../tests/unit ../tests/integration ../tests/evals -q` | **412 passed, 3 skipped, 0 failed** (227.18 s) |
| Invertida | `uv run python -m pytest ../tests/evals ../tests/integration ../tests/unit -q` | **412 passed, 3 skipped, 0 failed** (230.78 s) |

Baterías focalizadas: CA-02 `12 passed`; CA-03 `45 passed`; CA-04 `8 + 12 = 20 passed`; regresión POST-01 `1 passed`. Total coherente con la suite completa. Sin fallos, sin regresiones, sin aserciones de ausencia usadas como `PASSED` (los rechazos sin persistir se verifican con pruebas de `0 filas`/`0 objetos` sobre el efecto, no sustituyendo la comprobación de persistencia positiva, que también existe y pasa).

Detalle de avisos (normalizados y no bloqueantes) en `IMP-T01-tester-suites.txt`.

---

## 4. CA-01 — Verificación documental del Auditor

Lee `reports/audits/IMP/IMP-T01-auditor.md` íntegro (PRE, POST y addendum de cierre):

- **PRE:** `READY_WITH_CONCERNS`; 0 `CRITICAL`; 9 condiciones `REMEDIATE` (PRE-01..PRE-09, 5 HIGH + 3 MEDIUM + 1 LOW) y 1 `DEFER` (PRE-10, `INFO`, fuera de alcance por binding loopback).
- **POST:** `READY_WITH_CONCERNS`; **9/9 PRE `ATENDIDO`** demostradas en ejecución (reejecución propia del Auditor de `79 passed, 0 failed` más evidencia RED/GREEN/REFACTOR); 0 `CRITICAL`, 0 `HIGH`; hallazgos nuevos `POST-01` (`MEDIUM/REMEDIATE`) y `POST-02` (`INFO/DEFER`).
- **Addendum de cierre:** `POST-01` = **`RESUELTO`** con `document.profile_id = payload.receipt_type` en `apply_receipt_patch()`; 3 pruebas focalizadas del Auditor en verde; conservación de `extra="forbid"`, `updated_by`, `is_manually_edited` y warnings recalculados; `_upsert_summary_chunk()` refrescado tras el cambio de tipo. Conclusión final `READY_WITH_CONCERNS` sin hallazgos bloqueantes.
- **0** `PROPONER_G10`, **0** `RIESGO ACEPTADO`, **0** invocación de `G-10`.

Confirmado además por reejecución propia de la regresión `POST-01` (`1 passed`). `CA-01` queda **SATISFECHO**.

---

## 5. Gates, alcance y separación de activos

| Verificación | Resultado |
|---|---|
| `uv run ruff check .` | **1 error `E501`** → ver TES-01 (§6) |
| `uv run mypy --strict` | `Success: no issues found in 82 source files` (0) |
| `uv audit` / `uv audit --project backend` | 72 paquetes, `Found no known vulnerabilities` (0) |
| `uv run --project backend python tools/scripts/check-hygiene.py` | `0 findings (P4=0)` tras cada escritura |
| Contratos congelados y `frontend/` | Sin entradas en `git status --short` (intactos) |
| `temporary/` | Presente; 0 archivos en disco y 0 versionados; sin `G-11` |
| Git | `git remote -v` vacío → 0 push; `git log` sigue en `e08c036`; sin escrituras Git propias |
| LLM | `LLM_ENABLED=false` (`.env.example` y `config.py`); 0 llamadas reales |
| Procesos propios | Ningún servidor/puerto iniciado; teardown limpio |

---

## 6. Problema encontrado — `TES-01`

1. **ID:** `TES-01`.
2. **Severidad:** `MEDIUM` (gate de tooling obligatorio incumplido; sin impacto funcional ni de seguridad).
3. **Descripción:** `uv run ruff check .`, comando contractual de verificación de esta tarea, devuelve `1 error`: `E501 Line too long (101 > 100)` en `<PROJECT_ROOT>/backend/alembic/versions/c1d2e3f4a5b6_receipts_and_receipt_catalog.py:74`, sobre la columna `is_manually_edited` de la tabla `receipts`.
4. **Causa raíz:** el Developer ejecutó `uv run ruff check app`, que excluye el directorio `alembic/`, y reportó `All checks passed!` como si acreditara el gate completo. El archivo es nuevo en `IMP-T01` y contiene una línea de 101 caracteres; la configuración de Ruff (`line-length = 100`, sin `per-file-ignores` para `alembic/`) la rechaza.
5. **Solución propuesta:** partir la línea 74 en dos o más líneas respetando la indentación, p. ej. `sa.Column("is_manually_edited", sa.Boolean(),` / `server_default=sa.false(), nullable=False),`, y reejecutar `uv run ruff check .` desde `<PROJECT_ROOT>/backend` hasta `All checks passed!`. Corrección táctica de una línea: no toca contratos, DDL semántico, pruebas ni `frontend/`. Actualizar el informe del Developer para que el gate registrado sea `ruff check .` y no solo `ruff check app`.
6. **Verificación:** tras el cambio, `uv run ruff check .` → 0 errores; `check-hygiene.py` → `0 findings`; no es necesario repetir las suites (ya en verde en ambos órdenes y sin cambios funcionales).
7. **Alcance:** `<PROJECT_ROOT>/backend/alembic/versions/c1d2e3f4a5b6_receipts_and_receipt_catalog.py` y el apartado «Checks ejecutados» de `reports/implementation/IMP/IMP-T01-developer.md`. No modificado por este Tester. Sin `G-10` ni `RIESGO ACEPTADO`.

---

## 7. Cierre

Emito **NO-PASSED** para `IMP-T01` por el gate `TES-01`. Los criterios `CA-01`, `CA-02`, `CA-03` y `CA-04` están funcionalmente satisfechos con evidencia propia (412/3/0 en orden canónico e invertido; 13/45/20 pruebas efectivas sin duplicidad; Auditor `READY_WITH_CONCERNS` con `POST-01 RESUELTO`), pero la regla de este rol impide `PASSED` mientras un gate asignado falle. Architect integra el dictamen y coordina la corrección de una línea; este Tester reverificará en el loop 1/3 y conservará el presente dictamen en modo append-only.

Ruta de este reporte: `reports/implementation/IMP/IMP-T01-tester.md`.

---

## 8. Addendum — Re-check del Tester (loop 1/3, `TES-01`) · append-only

- **Fecha:** `2026-11-23` · **Rol:** Tester independiente (idéntico, sin cambios de rol).
- **Alcance:** solo verificación. Sin edición de código, pruebas ni reportes ajenos; sin Git de escritura, sin `%TEMP%`, sin rutas de host, sin Docker ni LLM reales.
- **Regla:** las secciones 1–7 y el `NO-PASSED` original permanecen intactos; este addendum los supera en modo append-only.
- **Evidencia nueva:** `reports/implementation/IMP/evidence/IMP-T01-tester-recheck.txt`.

### 8.1 Verificación del gate `TES-01`

| # | Comprobación | Resultado |
|---|---|---|
| 1 | `uv run ruff check .` con workdir `<PROJECT_ROOT>/backend` (comando canónico, no desde la raíz) | **`All checks passed!`** → 0 errores ✅ |
| 2 | Cambio solo de formato en la migración | Confirmado ✅ (§8.2) |
| 3 | No repetir suites (ya reejecutadas 412/3/0 en ambos órdenes; 13/45/20 sin duplicidad) | No procede; sin cambios funcionales ✅ |
| 4 | `uv run --project backend python tools/scripts/check-hygiene.py` | **`0 findings (P4=0)`** ✅ |
| 5 | Teardown (0 procesos/puertos propios) | 0 ✅ |

### 8.2 Confirmación de cambio solo de formato

El archivo `<PROJECT_ROOT>/backend/alembic/versions/c1d2e3f4a5b6_receipts_and_receipt_catalog.py` es **nuevo en `IMP-T01`** (sin seguimiento, `??` en `git status --short`, ya listado como «Nueva» en el informe del Developer). Por ello `git diff -- <archivo>` devuelve salida vacía: Git no muestra diferencias de archivos no versionados, no es una anomalía.

Lectura directa de la línea 74 tras el ajuste táctico del Architect:

```python
            sa.Column(
                "is_manually_edited", sa.Boolean(), server_default=sa.false(), nullable=False
            ),
```

Mismos argumentos y mismo orden que el original de 101 caracteres (`"is_manually_edited"`, `sa.Boolean()`, `server_default=sa.false()`, `nullable=False`): solo se partió en tres líneas para cumplir `line-length = 100`. **Sin cambios de DDL, sin lógica nueva, sin tocar contratos, pruebas ni `frontend/`.** El listado de archivos `??` coincide con los artefactos propios de `IMP-T01`; **no hay archivos nuevos inesperados**. El ajuste no introdujo regresiones ni aserciones de ausencia.

### 8.3 Nota documental (no bloqueante)

El informe del Developer (`IMP-T01-developer.md`, «Checks ejecutados») sigue registrando `ruff check app` (alcance parcial). Este Tester no edita reportes ajenos; la acreditación del gate contractual la aporta directamente la salida de `uv run ruff check .` en §8.1, que sustituye la insuficiencia documental señalada en `TES-01` punto 4. Se recomienda al Architect actualizar dicho apartado al integrar el dictamen; **no impide el `PASSED`**.

### 8.4 Resolución y dictamen final

- **`TES-01 RESUELTO`** (loop 1/3): gate de lint en verde, cambio de formato puro verificado, higiene 0, teardown 0.
- Se mantienen verificados y sin cambios los cuatro criterios: `CA-01` (Auditor `READY_WITH_CONCERNS` sin hallazgos bloqueantes, 9/9 PRE `ATENDIDO`, `POST-01 RESUELTO`, 0 `G-10`/`RIESGO ACEPTADO`), `CA-02` (13 ≥ 6), `CA-03` (45 ≥ 20), `CA-04` (20, 0 fallos); 412/3/0 en orden canónico e invertido; 13/45/20 pruebas efectivas sin duplicidad. No hay gates en rojo ni aserciones de ausencia usadas como `PASSED`.

> ## **PASSED**

**Dictamen final de `IMP-T01`: `PASSED`.** `TES-01` queda resuelto en el loop 1/3; el `NO-PASSED` original se conserva íntegro y queda superado por este addendum. Higiene 0 y teardown 0 tras la escritura de esta evidencia.

Ruta del addendum: `reports/implementation/IMP/IMP-T01-tester.md` (§8).
