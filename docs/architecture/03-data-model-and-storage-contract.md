# DocLenz — Modelo de datos y contrato de almacenamiento (`03-data-model-and-storage-contract`)

**Estado:** `APROBADO POR LINO (G-1 — 2026-11-21)`

## 1. Entidades principales

```text
users (máx. 4 activos: 1 admin + <= 3 users)
  | 1:N (uploaded_by)
  v
documents  <--- N:1 ---  document_profiles (5 base editables + perfiles propios ilimitados)
  | 1:N                     | 1:N
  +-- document_pages        +-- profile_fields (schema tipado + validaciones generales/específicas)
  +-- document_chunks (texto + offsets + vector embedding + índice FTS)
  +-- document_field_values (valor extraído, valor corregido, fuente, updated_by, updated_at)

eval_runs --- 1:N ---> eval_case_results (OCR CER/WER, extracción, Recall@K/MRR, grounding citas)
system_settings (singleton: storage_path, quota_bytes, llm_enabled, llm_provider, semantic_enabled)
```

## 2. Reglas de dominio de persistencia

1. **`users`:**
   - Campos: `id`, `username` (único), `email` (único opcional/requerido en login), `display_name`, `password_hash`, `role` (`admin` | `user`), `is_active`, `preferred_language` (`es` | `en`), `preferred_theme` (`light` | `dark`), `created_at`, `updated_at`.
   - Invariante transaccional: `COUNT(users WHERE is_active = true) <= 4` y `COUNT(users WHERE role = 'admin' AND is_active = true) >= 1`.
2. **`document_profiles` y `profile_fields`:**
   - Un perfil define `slug`, `name_es`, `name_en`, `description`, `is_system_default`, `fields[]` (`key`, `label_es`, `label_en`, `field_type`, `required`, `general_validator`, `profile_rule_json`, `display_order`).
   - Tipos de campo permitidos: `text`, `date`, `time`, `number`, `currency`, `identity_doc`, `boolean`, `enum`.
   - Eliminar un perfil en uso está bloqueado (`409 PROFILE_IN_USE`) salvo reasignación explícita.
3. **`documents`, `document_pages` y `document_chunks`:**
   - `documents`: `id`, `profile_id`, `uploaded_by` (FK `users.id`, clave para validar permiso de borrado de `user`), `title`, `original_filename`, `mime_type`, `detected_format`, `size_bytes` (`<= 52428800`), `sha256`, `storage_rel_path`, `document_date`, `ocr_status` (`pending` | `processing` | `ready` | `failed`), `ocr_engine`, `page_count`, `created_at`, `updated_at`.
   - `document_chunks`: `id`, `document_id`, `page_number`, `chunk_index`, `content`, `char_start`, `char_end`, `bbox_json` (nullable), `embedding_vector` (nullable si modo solo-léxico).
4. **`document_field_values`:**
   - Guarda `extracted_value`, `corrected_value`, `is_manually_edited`, `validation_status`, `validation_errors_json`, `source_chunk_id` (nullable), `updated_by`, `updated_at`.
   - El valor efectivo es `corrected_value ?? extracted_value`, permitiendo a la persona corregir cualquier campo sin perder la referencia de extracción.

## 3. Contrato de almacenamiento en disco (`StoragePort`)

- **Directorio raíz:** configurable por `admin` en `system_settings.storage_path` (por defecto `data/documents`, consistente con `.env.example`).
- **Estructura interna:** `<storage_path>/objects/<yyyy>/<mm>/<document_id>.<ext>` (nombres normalizados por UUID, jamás el nombre crudo del usuario en la ruta de disco).
- **Seguridad de ruta:** resolución canónica (`Path.resolve()`) verificando que el destino final queda estrictamente dentro de `storage_path` y rechazando rutas del sistema protegidas o sin permiso de escritura.
- **Contrato de cuota:**
  - `MIN_QUOTA_BYTES = 512 * 1024 * 1024` (512 MB).
  - `SYSTEM_FREE_RESERVE_BYTES = 2 * 1024 * 1024 * 1024` (2 GB libres obligatorios en el volumen destino).
  - `MAX_FILE_BYTES = 50 * 1024 * 1024` (50 MB).
  - `WARNING_THRESHOLD = 0.85` (alerta al 85 %).
  - Antes de persistir una subida: verificar `used_bytes + incoming_size <= quota_bytes` y `disk_free_bytes - incoming_size >= SYSTEM_FREE_RESERVE_BYTES`; si falla, responder `413` (`STORAGE_QUOTA_EXCEEDED` o `DISK_RESERVE_PROTECTED`) y limpiar cualquier archivo temporal incompleto.

## 4. Dualidad SQLite vs. PostgreSQL (`ADR-001`)

| Capacidad | Adaptador `sqlite` (local por defecto) | Adaptador `postgres` (servidor / CI) |
|---|---|---|
| Tablas relacionales | SQLite 3 (WAL mode, foreign keys ON) | PostgreSQL 16 |
| Índice léxico | Tabla virtual `FTS5` sincronizada con `document_chunks` | Columna `tsvector` + índice `GIN` |
| Índice vectorial | `sqlite-vec` (o almacenamiento binario float32 + coseno NumPy vectorizado para escala local) | Extensión `pgvector` (`vector(384)` + índice HNSW/IVFFlat) |
| Fusión híbrida | RRF determinista en dominio (`k = 60`) | RRF determinista en dominio (`k = 60`) |
