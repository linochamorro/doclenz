# DocLenz — Revisión de decisiones técnicas y compromisos (`02-technical-decisions-review`)

**Estado:** `APROBADO POR LINO (G-1 — 2026-11-21)`

## 1. Compromisos principales de diseño

| Decisión | Compromiso elegido | Alternativa descartada | ADR |
|---|---|---|---|
| **BD local sin Docker + portafolio pgvector** | Dual Ports & Adapters: `SQLite + FTS5 + vector local` por defecto en local; `PostgreSQL + pgvector` en servidor/CI Linux | Obligar Docker Desktop a usuarios finales o usar `.dll` no oficiales en Windows | [ADR-001](../decisions/ADR-001-dual-storage-sqlite-and-pgvector.md) |
| **OCR y embeddings en CPU** | `RapidOCR` (ONNX) + `PyMuPDF` + `fastembed` (ONNX CPU) con fallback solo-léxico | Exigir GPU/PyTorch (2+ GB) o depender de Tesseract externo instalado manualmente | [ADR-002](../decisions/ADR-002-local-ocr-and-hybrid-search.md) |
| **LLM opcional con privacidad** | `LlmProviderPort` apagado por defecto; envío exclusivo de fragmentos recuperados bajo confirmación visible | LLM obligatorio o envío de documentos completos al proveedor | [ADR-003](../decisions/ADR-003-optional-llm-adapters-and-privacy.md) |
| **Permisos de `user`** | Documentos compartidos, edición de campos permitida, borrado **solo de documentos propios**, sin editar perfiles ni configuración del sistema | Dar borrado global a `user` o bloquearle toda escritura | `spec.md §2` |
| **Límite de subida** | **50 MB** por archivo con lectura en streaming y verificación de *magic bytes* | Confiar en la extensión del nombre o cargar archivos arbitrarios en memoria | `spec.md §3 RF-02` |
| **Cuota de disco** | Mínimo **512 MB**, alerta al **85 %**, reserva mínima de **2 GB libres** en el disco del sistema | Permitir llenar el 100 % del disco del equipo | `spec.md §3 RF-09` |

## 2. Riesgos técnicos mitigados desde arquitectura

1. **Memoria RAM acotada (~2.6 GB libres en desarrollo):** carga perezosa (*lazy load*) del motor OCR y del modelo de embeddings, procesamiento secuencial controlado por worker ligero en proceso (sin colas Redis/Celery ni Docker) y liberación explícita de buffers de páginas PDF grandes.
2. **Desincronización frontend/backend en fases paralelas (`F02`–`F04`):** contratos OpenAPI congelados en `F01` con prueba de hash aprobado; ningún módulo paralelo muta el esquema global sin acuerdo CTO.
3. **Alucinaciones o citas rotas:** la capa de citas valida que `(document_id, page_number, chunk_index, char_start..char_end)` corresponda a un fragmento persistido real antes de devolverlo al cliente; el panel de *Evals* mide `Citation Grounding Accuracy`.
4. **Fugas de seguridad/higiene (`G-6b` abierto):** `check:hygiene` automático desde Fase 0, separación estricta entre `.env.example` y `.env`, y modelo de amenazas revisado por Auditor en `F01`, `F02` y `F05`.
