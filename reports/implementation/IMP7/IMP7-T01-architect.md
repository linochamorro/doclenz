# IMP7-T01 — Cierre del Architect — Backend duplicados + reemplazo seguro

- **Bloque:** `P-05-IMP7` · **Tarea:** `IMP7-T01` · **Riesgo:** 3
- **HEAD:** `f3598a6` · **Base:** `719f644` · **Fecha:** `2026-12-02` · **P4 = 0**
- **Dictamen:** **`PASSED`** (backend de `CA-03` y contratos para `CA-04`)

## Resultado
- Normalización pura `(receipt_type.lower(), series.strip().upper(), correlative.strip())`; solo marca duplicado con los tres campos presentes.
- `POST /api/v1/documents/check-duplicates`: borradores propios/admin, coincidencias confirmadas con `document_id`, `receipt_number`, `issuer_name`, `issue_date`, `total_amount`, `can_replace`, y `batch_duplicate_ids` intra-lote; sin filtrar OCR, rutas ni documentos ajenos; CSRF/`Origin` obligatorio.
- `confirm-batch` con `replace_pairs`: validación atómica previa (estado, propiedad, RBAC `403` sin efectos), borrado en cascada + archivo físico tolerante a `FileNotFoundError`, confirmación del nuevo y respuesta retrocompatible (`confirmed`, `document_ids`, `ignored_ids`).
- Contratos regenerados: 35 operaciones, 0 `operationId` duplicados, `--check = 0`, guardia **4/4**.
- **20 pruebas nuevas** (RED 14 fallos reales → GREEN 24/24 focalizado). Backend **687+687** canónico/invertido; `ruff` 0; `mypy --strict` 0 (87); `uv audit` 0 (74); higiene 0.

## Residuales (diferidos a `P-05b`, sin `G-10`)
- Borrado físico *best-effort* post-commit (`A07`): un fallo de disco puede dejar un archivo huérfano; nunca revierte la confirmación. Requiere barrido/registro en `P-05b`.
- Verificación del adaptador PostgreSQL/pgvector queda para CI Linux (`IMP7-T03` no ejecuta Postgres local).

## Handoff
`IMP7-T02` consume el endpoint y los tipos generados para la UI de duplicados y el reemplazo por lote.

- Architect: `architect` (OpenCode Harness) · `2026-12-02`
