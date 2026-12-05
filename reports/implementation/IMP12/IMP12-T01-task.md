# IMP12-T01 — Backend: pick-folder nativo, preview, export filtrado y bulk-update

- **Bloque:** `P-05-IMP12` · **Tarea:** `IMP12-T01` · **Riesgo:** 3
- **Base:** `e1bfcd3` · **Fecha:** `2026-12-05` · **P4 = 0**
- **Paquete:** `docs/sdd/packages/P-05-IMP12-impeccable-ui-bulk-edit-native-picker.md`

## Alcance (solo `backend/` + `tests/` backend + contratos)

### 1. `POST /api/v1/system/pick-folder` (CA-02)
- Autenticado (`current_user`) + `require_cookie_write_origin(request, app_settings)`.
- Solo intenta diálogo nativo si: petición local (`127.0.0.1`/`::1`), `DOCLENZ_DISABLE_NATIVE_PICKER` no activo y hay entorno gráfico (`tkinter` importable; Windows, o `DISPLAY`/`WAYLAND_DISPLAY` en Linux; macOS según disponibilidad).
- `tkinter.filedialog.askdirectory` en hilo aislado (endpoint `def` o `run_in_threadpool`) con `root.withdraw()`/`destroy` en `finally`; **nunca** propaga excepciones ni devuelve 500.
- Respuesta `{ supported: bool, cancelled: bool, folder_path: str | None }`. Headless/CI/remoto o deshabilitado → `{supported: false, cancelled: false, folder_path: null}`.
- No registrar ni devolver stack traces; la ruta elegida se valida con `path_policy` en preview/import.

### 2. `POST /api/v1/documents/import-folder/preview` (CA-02)
- Body `{ folder_path, recursive }`; autenticado + CSRF; valida existencia, directorio, `path_policy` y límites (200/50 MB/512 MB/5 niveles) reutilizando la lógica de `import-folder`.
- Respuesta sin rutas absolutas: `{ folder_name, supported_count, ignored_count, files: list[str] (nombres saneados), issues: [{name, reason}] }`; errores con códigos estables (`PATH_OUTSIDE_ROOT`, `FOLDER_UNREADABLE`, etc.) sin `str(exc)`.

### 3. `GET /api/v1/receipts/export.xlsx?document_ids=...` (CA-04)
- `document_ids` opcional repetido y/o separado por comas; deduplicar preservando orden, tope 200, ignorar ids desconocidos/ajenos al filtro.
- Mantener `JOIN receipts`, solo `confirmed`, filtros existentes, anti Formula Injection, 2 hojas y `Fecha de carga` local.

### 4. `POST /api/v1/receipts/bulk-update` (CA-05)
- Cookie + CSRF; Pydantic `extra="forbid"`; `document_ids` 1..200; `fields` con `issuer_ruc`, `issuer_name`, `issuer_address`, `payment_method`, `currency`, `customer_doc_type`, `customer_doc_number`, `customer_name`, `customer_address` (todos opcionales, al menos uno).
- Solo actualiza campos enviados; **nunca** montos, ítems, serie, correlativo, tipo ni fechas.
- RBAC: `admin` cualquiera; `user` solo `uploaded_by == user.id`; ajenos → `forbidden_ids` sin modificar; inexistentes → `not_found_ids`.
- Marca `is_manually_edited=True`, `updated_by=user.id`, `updated_at`, sincroniza `Document.title`, regenera el chunk resumen y re-indexa embeddings con `adapter_for_request`.
- Un commit; rollback ante error. Devuelve `{updated_ids, forbidden_ids, not_found_ids}` en orden de entrada.

### 5. Contratos
- Regenerar `docs/architecture/openapi-v1.json`, `frontend/src/shared/api/schema.ts` y manifiesto: 0 drift, guardia 4/4, `operationId` únicos.

## TDD y verificación
- RED→GREEN en `tests/unit`/`tests/integration`: picker headless `supported:false` sin 500; preview sin rutas y con límites; export filtrado (ids, duplicados, desconocidos); bulk-update campos parciales, RBAC, flags, reindexado y payload inválido.
- Backend canónico e invertido; `ruff` 0; `mypy --strict` 0; contratos; `check-hygiene.py = 0`.
- Reporte `reports/implementation/IMP12/IMP12-T01-developer.md` + evidencias `IMP12-T01-*`. Sin commit ni push.

## Prohibiciones
`frontend/`, `tests/e2e/`, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`; `temporary/`; Docker; LLM reales; datos reales; rutas de host. No te auto-apruebes.

- Architect: `architect` · `2026-12-05`
