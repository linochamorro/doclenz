# IMP11-T01 — Developer · columna «Fecha de carga» en Excel y contratos

- **Bloque:** `P-05-IMP11` · **Tarea:** `IMP11-T01` (parte backend/Excel, §2.1) · **Rol:** `developer` · **Fecha:** `2026-12-03`
- **Base Git:** `e611c05` (`docs(P-05-IMP10): cierra zoom, editado, reextraer, parser y seleccion multiple`), sin commit ni `git push`.
- **Alcance ejecutado:** solo `backend/app/modules/receipts/export.py` y pruebas backend (`tests/unit/`, `tests/integration/ingestion/`). Sin tocar `frontend/`, `tests/e2e/`, `tests/frontend/`, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, `temporary/`, `data/` ni contratos congelados.
- **P4 = 0** · 100 % datos sintéticos · Sin dependencias nuevas · Sin Docker · Sin LLM reales · Sin `G-10`.
- **Estado:** `DONE`.

## 1. Objetivo y decisión de diseño de la columna

`CA-03` exige exponer la fecha de carga del documento (`documents.created_at`) en la hoja **«Comprobantes»** de `export.xlsx` con formato `YYYY-MM-DD HH:MM`.

**Posición elegida: última columna (22), inmediatamente después de «Editado manualmente».** Razones:

1. `Fecha de carga` es un metadato del **documento**, no del comprobante SUNAT; el bloque de datos del comprobante (índices 1–21) queda intacto.
2. No se desplaza ninguna columna existente, por lo que **no cambian** los índices de formato ya usados: fechas en columnas 5 (`Fecha de emisión`) y 7 (`Vencimiento`) y montos en 16–20 (`Subtotal`, `IGV`, `Descuentos`, `Otros cargos`, `Total`).
3. Consumidores actuales del Excel (y las pruebas de `IMP6`) conservan sus posiciones; el cambio es estrictamente aditivo.

**Formato:** celda de texto con `strftime("%Y-%m-%d %H:%M")` (sin segundos ni zona horaria), tal como pide `CA-03`. `created_at` nulo produce **celda vacía** (`None`), no texto `—`, para no contaminar filtros/orden.

## 2. Cambios implementados

| Archivo | Cambio |
|---|---|
| `backend/app/modules/receipts/export.py` | `COMPROBANTES_HEADERS` + `Fecha de carga` (última); `_COMPROBANTES_WIDTHS` + `18`; `query_receipts` con `selectinload(Receipt.document)`; helper `_timestamp_text`; valor `document.created_at` en la fila |
| `tests/unit/test_imp11_export_upload_date.py` | **Nuevo** (3 pruebas): posición/anchos, formato `YYYY-MM-DD HH:MM`, nulo tolerado |
| `tests/integration/ingestion/test_export_xlsx.py` | Contrato de cabecera actualizado, `_seed` con `created_at` sintético determinista y 2 pruebas nuevas: valor por fila y guardia anti-N+1 |

Detalle del código productivo:

- `selectinload(Receipt.items)` + `selectinload(Receipt.document)`: una sola consulta adicional para documentos, independiente del número de comprobantes (sin N+1).
- `_timestamp_text(value: datetime | None) -> str | None`: devuelve `None` si falta y `value.strftime("%Y-%m-%d %H:%M")` en caso contrario. No aplica `sanitize_text` porque el resultado siempre empieza por dígito y no puede activar Formula Injection.
- No se modificó `ITEMS_HEADERS`, la hoja «Ítems», el orden determinista, los filtros, la neutralización de fórmulas ni la cabecera `Content-Disposition`.

## 3. TDD — RED → GREEN

### 3.1 RED real (antes del cambio productivo)

```text
uv run --project backend python -m pytest -c backend/pyproject.toml \
  tests/unit/test_imp11_export_upload_date.py \
  tests/integration/ingestion/test_export_xlsx.py -q --no-header
```

**5 failed / 9 passed** (`11.18 s`, exit 1). Fallos por comportamiento, no por error de importación:

| Prueba | Fallo RED |
|---|---|
| `test_upload_date_header_is_last_and_widths_stay_aligned` | `assert 'Editado manualmente' == 'Fecha de carga'` |
| `test_upload_date_formats_document_created_at_as_minutes` | `ValueError: 'Fecha de carga' is not in list` |
| `test_upload_date_is_empty_when_created_at_is_missing` | `ValueError: 'Fecha de carga' is not in list` |
| `test_export_returns_two_sheet_workbook_with_safe_headers` | la cabecera real tiene una columna menos |
| `test_export_includes_upload_date_for_each_confirmed_receipt` | la cabecera real tiene una columna menos |

Evidencia: `reports/implementation/IMP11/evidence/IMP11-T01-dev-export-red.txt`.

### 3.2 GREEN (cambio mínimo)

Mismo comando: **14 passed / 0 failed** (`10.48 s`, exit 0). Evidencia: `IMP11-T01-dev-export-green.txt`.

### 3.3 Falsificación de la guardia anti-N+1

La prueba `test_export_loads_documents_without_per_receipt_queries` cuenta sentencias `SELECT` reales con `before_cursor_execute` y exige el **mismo número** con 1 y con 4 comprobantes. Para demostrar que la guardia no es vacua, se retiró temporalmente `selectinload(Receipt.document)` y se ejecutó la prueba:

- **Resultado:** `assert 7 == 4` → **1 failed** (4 SELECT con 1 comprobante; 7 con 4, es decir +1 por carga perezosa).
- El comportamiento productivo se restauró en el mismo paso y el diff final conserva `selectinload(Receipt.document)`.

Evidencia: `IMP11-T01-dev-nplus1-falsification.txt`.

### 3.4 Cobertura añadida (5 pruebas)

**Unitarias** (`tests/unit/test_imp11_export_upload_date.py`, sin base de datos, con objetos ORM transitorios):

1. `Fecha de carga` es la última cabecera, `len(headers) == len(widths)` y ancho ≥ 16.
2. `created_at = 2026-03-04 15:07:59` → celda `"2026-03-04 15:07"`, tipo texto y `data_type != "f"` (no fórmula).
3. `created_at = None` → celda vacía, sin excepción.

**Integración** (`test_export_xlsx.py`, SQLite real vía `f02_api`):

4. Cada fila confirmada exporta su propio `created_at` (4 filas con fecha/hora distintas, longitud 16), y la cabecera coincide con `COMPROBANTES_HEADERS`.
5. Anti-N+1: el número de `SELECT` no crece con el número de comprobantes.

No se relajó ni se parcheó ninguna prueba existente; solo se actualizó la constante de cabecera que el propio contrato `CA-03` modifica y se hizo determinista la fecha sintética de siembra.

## 4. Contratos

| Comprobación | Resultado |
|---|---|
| `DocumentSummaryResponse.created_at` | **Ya expuesto** (`backend/app/modules/ingestion/schemas.py:46`, `datetime \| None`) — no requirió cambio |
| `uv run --project backend python tools/scripts/export-contracts.py --check` | **0 drift** · «Contratos sincronizados y hashes válidos» |
| Regeneración de OpenAPI/`schema.ts` | **No necesaria** (no hubo cambios de esquema) |
| `tests/unit/test_contract_guard.py` | **4 passed / 4** |

Evidencia: `IMP11-T01-dev-contracts-hygiene.txt`.

## 5. Suites backend

| Orden | Comando | Resultado |
|---|---|---|
| Canónico | `uv run --project backend python -m pytest -c backend/pyproject.toml tests/unit tests/integration tests/evals -q --no-header` | **723 passed, 3 skipped, 0 failed** (`489.90 s`) |
| Invertido | `... tests/evals tests/integration tests/unit ...` | **723 passed, 3 skipped, 0 failed** (`501.19 s`) |

Desglose: 718 pruebas de la línea base `P-05-IMP10` + **5 nuevas** (`3` unitarias + `2` de integración) = **723**. Los `3 skipped` son preexistentes y ajenos a esta tarea.

Evidencias: `IMP11-T01-dev-backend-canonical.txt`, `IMP11-T01-dev-backend-inverted.txt`.

## 6. Estáticos e higiene

| Comprobación | Resultado |
|---|---|
| `uv run ruff check .` (workdir `backend/`) | **0** — «All checks passed!» |
| `uv run mypy --strict app` (workdir `backend/`) | **0** — «no issues found in 87 source files» |
| `python tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** |
| Rutas de host en evidencias | normalizadas a `<PROJECT_ROOT>` o relativas; 0 rutas absolutas |

Evidencias: `IMP11-T01-dev-static-backend.txt`, `IMP11-T01-dev-contracts-hygiene.txt`.

## 7. Archivos tocados por este Developer

| Archivo | Cambio |
|---|---|
| `backend/app/modules/receipts/export.py` | Columna 22 `Fecha de carga`, ancho 18, `selectinload(Receipt.document)`, `_timestamp_text` |
| `tests/unit/test_imp11_export_upload_date.py` | 3 pruebas nuevas RED→GREEN |
| `tests/integration/ingestion/test_export_xlsx.py` | Cabecera contractual, siembra con `created_at`, 2 pruebas nuevas |
| `reports/implementation/IMP11/IMP11-T01-developer.md` | Este reporte |
| `reports/implementation/IMP11/evidence/IMP11-T01-dev-*` | RED, GREEN, falsificación N+1, suites, estáticos, contratos e higiene |

Sin cambios en `docs/architecture/`, `docs/decisions/` ni `docs/runbooks/`: el contrato OpenAPI no cambió y la semántica del Excel se limita a una columna adicional documentada aquí.

## 8. Residuales y notas para verificación

1. **Zona horaria:** se formatea el valor tal como lo entrega la base, sin conversión de zona. En SQLite local se lee naive; en PostgreSQL (CI) puede llegar con `tzinfo`, y `strftime` imprime el reloj de sesión de la base. Si se exigiera hora local del usuario, habría que definir la política de conversión (fuera de `CA-03`).
2. **Nulo defensivo:** `Document.created_at` es `NOT NULL` con `server_default` en el modelo, así que una fila real no puede quedar nula; el caso nulo se cubre con objetos ORM transitorios para blindar `build_workbook` ante datos legados/parciales.
3. **Tipo de celda:** la fecha de carga se exporta como **texto** `YYYY-MM-DD HH:MM` (no fecha nativa de Excel) para garantizar el formato exacto pedido; el orden lexicográfico de ese formato coincide con el cronológico.
4. **E2E pendiente (Tester):** la aserción de Excel debe buscar la cabecera `Fecha de carga` en la **última columna** de `Comprobantes` y el valor `YYYY-MM-DD HH:MM` de `documents.created_at`; la hoja «Ítems» no cambia.
5. **Alcance frontend:** `CA-01` (drag-to-pan) y `CA-02` (botón único «Guardar») son del Designer; este reporte no los valida. La columna `Fecha de carga` en el visor/Biblioteca también es frontend y queda fuera de este handoff.
6. **Sin auto-aprobación:** este reporte es autoevaluación del Developer; la validación corresponde al Architect/Auditor/Tester.

- Developer (OpenCode Harness, sesión hija) · `2026-12-03`
