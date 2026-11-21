# Índice de decisiones de arquitectura (ADRs) — DocLenz

| ID | Título | Estado | Fecha |
|---|---|---|---|
| [ADR-001](ADR-001-dual-storage-sqlite-and-pgvector.md) | Persistencia y búsqueda híbrida dual: SQLite + FTS5 local sin Docker y adaptador PostgreSQL + `pgvector` en servidor/CI | Aprobado por Lino (`G-1`) | 2026-11-21 |
| [ADR-002](ADR-002-local-ocr-and-hybrid-search.md) | OCR local CPU (`RapidOCR` + `PyMuPDF`), embeddings locales (`fastembed`) y Python 3.12 aislado con `uv` | Aprobado por Lino (`G-1`) | 2026-11-21 |
| [ADR-003](ADR-003-optional-llm-adapters-and-privacy.md) | Adaptadores LLM opcionales (Gemini, OpenAI, DeepSeek) desactivados por defecto con envío exclusivo de fragmentos | Aprobado por Lino (`G-1`) | 2026-11-21 |
