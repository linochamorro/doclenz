# DocLenz — Modelo de datos y contrato de almacenamiento (`03-data-model-and-storage-contract`)

**Estado:** `APROBADO POR LINO (G-1 — 2026-11-21 · ACTUALIZADO P-05-IMP — 2026-11-23)`

## 1. Entidades principales

```text
users (máx. 4 activos: 1 admin + <= 3 users)
  | 1:N (uploaded_by)
  v
documents  <--- N:1 ---  document_profiles (catálogo fijo de sistema: 'boleta', 'factura')
  | 1:1
  +-- receipts (cabecera SUNAT Perú: tipo, serie-número, fechas, moneda, emisor, cliente, montos, calidad)
  |     | 1:N
  |     +-- receipt_items (líneas de compra: line_number, quantity, unit, description, unit_price, line_total)
  | 1:N
  +-- document_pages (texto por página)
  +-- document_chunks (texto OCR + bloque estructurado indexable + offsets + vector embedding + índice FTS)
  +-- document_field_values (compatibilidad / trazabilidad histórica de campos)

eval_runs --- 1:N ---> eval_case_results (OCR CER/WER, clasificación/extracción comprobantes, Recall@K/MRR, citas)
system_settings (singleton: storage_path, quota_bytes, llm_enabled, llm_provider, semantic_enabled)
```

## 2. Reglas de dominio de persistencia

1. **`users`:**
   - Campos: `id`, `username` (único), `email` (único opcional), `display_name`, `password_hash`, `role` (`admin` | `user`), `is_active`, `session_version`, `preferred_language` (`es` | `en`), `preferred_theme` (`light` | `dark`), `created_at`, `updated_at`.
   - Invariante transaccional: `COUNT(users WHERE is_active = true) <= 4` y `COUNT(users WHERE role = 'admin' AND is_active = true) >= 1`.
2. **`document_profiles` (catálogo fijo de comprobantes):**
   - Solo dos perfiles de sistema (`is_system_default = true`): `boleta` (*Boleta de Venta* / *Sales Receipt*) y `factura` (*Factura* / *Invoice*).
   - No se crean ni eliminan perfiles arbitrarios desde la interfaz.
3. **`documents`, `document_pages` y `document_chunks`:**
   - `documents`: `id`, `profile_id` (`boleta` | `factura`), `uploaded_by` (FK `users.id`), `title` (autogenerado legible si el usuario no indicó título, ej. `Factura F001-00012345 — Proveedor S.A.C.`), `original_filename`, `mime_type`, `detected_format` (solo PDF o imágenes), `size_bytes` (`<= 52428800`), `sha256`, `storage_rel_path`, `document_date` (sincronizado con `receipts.issue_date`), `ocr_status` (`pending` | `processing` | `ready` | `failed`), `ocr_engine`, `page_count`, `created_at`, `updated_at`.
   - `document_chunks`: `id`, `document_id`, `page_number`, `chunk_index`, `content`, `char_start`, `char_end`, `bbox_json` (nullable), `embedding_vector` (nullable si modo solo-léxico), `search_vector`.
4. **`receipts` (1:1 con `documents`, `ON DELETE CASCADE`):**
   - `id`, `document_id` (UNIQUE FK `documents.id`), `receipt_type` (`CHECK IN ('boleta', 'factura')`), `series` (`VARCHAR(16)`), `correlative` (`VARCHAR(32)`), `receipt_number` (`VARCHAR(64)`), `issue_date` (`DATE`), `issue_time` (`VARCHAR(16)`), `due_date` (`DATE`), `currency` (`VARCHAR(8)`, default `'PEN'`), `payment_method` (`VARCHAR(64)`).
   - Emisor: `issuer_ruc` (`VARCHAR(16)`), `issuer_name` (`VARCHAR(300)`), `issuer_address` (`Text`).
   - Cliente / Receptor: `customer_doc_type` (`VARCHAR(16)` — `'RUC'|'DNI'|'CE'|'PASAPORTE'|'SIN_DOC'`), `customer_doc_number` (`VARCHAR(32)`), `customer_name` (`VARCHAR(300)`), `customer_address` (`Text`).
   - Montos: `subtotal` (`Numeric(12, 2)`), `tax_igv` (`Numeric(12, 2)`), `discount_amount` (`Numeric(12, 2)`), `other_charges` (`Numeric(12, 2)`), `total_amount` (`Numeric(12, 2)`).
   - Calidad y auditoría: `extraction_confidence` (`Float`), `is_manually_edited` (`Boolean`), `validation_warnings_json` (`JSON`), `updated_by` (FK `users.id`, nullable), `created_at`, `updated_at`.
   - Índices útiles: `(receipt_type, issue_date)`, `issuer_ruc`, `receipt_number`.
5. **`receipt_items` (1:N con `receipts`, `ON DELETE CASCADE`):**
   - `id`, `receipt_id` (FK `receipts.id`, indexado), `line_number` (`Integer`, `>= 1`), `quantity` (`Numeric(12, 3)`), `unit` (`VARCHAR(32)`), `description` (`Text`, no vacío), `unit_price` (`Numeric(12, 2)`), `line_total` (`Numeric(12, 2)`).
   - `UniqueConstraint("receipt_id", "line_number")`.

## 3. Contrato de almacenamiento en disco (`StoragePort`)

- **Directorio raíz:** configurable por `admin` en `system_settings.storage_path` (por defecto `data/documents`, anclado a `<PROJECT_ROOT>`).
- **Resolución de SQLite relativo (`F05-T04-B01`):** todo acceso a `sqlite:///...` relativo (tanto `make_engine()`, como `bootstrap.py` y `alembic/env.py`) se resuelve de forma unificada contra `<PROJECT_ROOT>` creando su directorio padre si no existe.
- **Formatos permitidos:** exclusivamente PDF e imágenes compatibles (`.txt` y `.md` rechazados con `415 UNSUPPORTED_MEDIA_TYPE`).
- **Staging seguro antes de guardar:** si el clasificador/extractor rechaza un archivo (`422 NOT_A_RECEIPT` o `422 UNREADABLE_RECEIPT`), **no se persiste** en `documents`, `receipts` ni en `<storage_path>/objects/` (el archivo temporal en staging se elimina inmediatamente).
- **Estructura interna:** `<storage_path>/objects/<yyyy>/<mm>/<document_id>.<ext>` (nombres normalizados por UUID).
- **Contrato de cuota:**
  - `MIN_QUOTA_BYTES = 512 * 1024 * 1024` (512 MB).
  - `SYSTEM_FREE_RESERVE_BYTES = 2 * 1024 * 1024 * 1024` (2 GB libres obligatorios).
  - `MAX_FILE_BYTES = 50 * 1024 * 1024` (50 MB).
  - `WARNING_THRESHOLD = 0.85` (alerta al 85 %).

## 4. Dualidad SQLite vs. PostgreSQL (`ADR-001`)

| Capacidad | Adaptador `sqlite` (local por defecto) | Adaptador `postgres` (servidor / CI) |
|---|---|---|
| Tablas relacionales (incl. `receipts` y `receipt_items`) | SQLite 3 (WAL mode, foreign keys ON) | PostgreSQL 16 |
| Índice léxico | Tabla virtual `FTS5` sincronizada con `document_chunks` | Columna `tsvector` + índice `GIN` |
| Índice vectorial | Almacenamiento binario float32 + coseno NumPy vectorizado | Extensión `pgvector` (`vector(384)`) |
| Fusión híbrida | RRF determinista en dominio (`k = 60`) | RRF determinista en dominio (`k = 60`) |
