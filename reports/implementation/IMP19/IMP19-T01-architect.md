# IMP19-T01 — Cierre del Architect — Backend: stream, orden y Excel

- **Bloque:** `P-05-IMP19` · **Tarea:** `IMP19-T01` · **Riesgo:** 3
- **Base:** `fb4eb68` · **Commit:** `9f2a60e` · **Fecha:** `2026-12-12` · **P4 = 0**
- **Dictamen:** **`PASSED`**

## Resultado
- **`CA-02`:** `POST /api/v1/documents/import-folder/stream` (`operationId=import_folder_stream`) emite NDJSON con `progress` (`0..N`, nombres saneados) y `complete` (`FolderImportResponse`). Conserva `current_user`, CSRF, `resolve_import_root`, cuotas, límites (200/50 MB/512 MB/5) y `O_NOFOLLOW`; valida/enumera antes del primer byte y devuelve los mismos errores JSON (403/422/413/503). El generador abre su propia sesión con `session_factory`, revalida `id`/`is_active`/`session_version` y cierra la sesión del request para no retener el lock SQLite. `import-folder` sigue retrocompatible.
- **`CA-04`:** `list_documents` ordena por `COALESCE(Receipt.issue_date, Document.document_date)` DESC con `CASE` para nulos al final y desempate `created_at DESC, id DESC`, portable SQLite/PostgreSQL.
- **`CA-03`:** Excel con `DD-MM-YYYY` en emisión/vencimiento y `DD-MM-AAAA HH:MM` en «Fecha de carga», conservando anti Formula Injection y orden determinista.
- **TDD:** RED `16 failed, 5 passed` → GREEN focal `53 passed`; 15 pruebas nuevas (7 stream, 4 orden, 3 contratos, 1 formato).
- **Calidad:** backend **988 + 988** (+3 skipped); `ruff`/`mypy --strict` (92) 0; contratos **0 drift**, guardia **4/4**, **44 `operationId`** únicos; higiene 0.

## Residuales (`P-05b`, sin `G-10`)
- `L02` LOW (parcial): faltan pruebas dedicadas del stream para 401/403/503, revocación de sesión, parada por cuota/disco/tiempo y carpeta vacía (esta última sí la cubre el E2E `S102`). Sonda del Auditor cubrió 401/403/503 y límite de archivos.
- INFO: enumeración completa antes del primer byte en árboles enormes; excepciones inesperadas del stream sin log; `storage.metrics()` doble.

- Architect: `architect` (OpenCode Harness) · `2026-12-12`
