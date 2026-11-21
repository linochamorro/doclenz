# ADR-002: OCR local CPU (`RapidOCR` + `PyMuPDF`), embeddings locales (`fastembed`) y Python 3.12 aislado con `uv`

**Fecha:** 2026-11-21  
**Estado:** `APROBADO POR LINO (G-1 — 2026-11-21)`

## Contexto

DocLenz debe ejecutar OCR local real sobre imágenes y PDFs escaneados, procesar PDFs digitales, `.txt` y `.md` hasta **50 MB**, y ofrecer búsqueda híbrida (léxica + semántica) en equipos CPU sin GPU (mínimo 2 núcleos / 4 GB RAM; recomendado 4+ núcleos / 8–16 GB RAM). Además, el equipo de desarrollo cuenta con Python 3.14 global, donde varios paquetes nativos ONNX/visión aún no ofrecen wheels precompilados estables.

## Decisión

1. **Entorno aislado Python 3.12 con `uv`:** crear `.venv` en `backend/` fijando Python 3.12 vía `uv`, sin modificar el Python global del sistema.
2. **Extracción documental y OCR local (`OcrPort`):**
   - `PyMuPDF` para extracción nativa de texto en PDFs digitales y renderizado controlado de páginas sin capa de texto.
   - `RapidOCR` (`rapidocr-onnxruntime`) sobre ONNX Runtime CPU para OCR local en español e inglés (incluyendo tildes y `ñ`), sin exigir instalación manual de Tesseract en el sistema operativo.
   - Validación por *magic bytes* en streaming hasta **50 MB** por archivo y límites de seguridad contra PDF/image bombs.
3. **Búsqueda híbrida 100 % local (`EmbeddingPort` + RRF):**
   - Búsqueda léxica exacta/BM25 siempre activa (garantiza recuperación exacta de frases como `"Suiza Labs"`, fechas, códigos y documentos de identidad).
   - Embeddings multilingües ligeros locales en CPU mediante `fastembed` (ONNX, ~100–130 MB), cargados de forma perezosa (*lazy load*) y combinados con la capa léxica mediante **Reciprocal Rank Fusion (RRF)**.
   - Degradación limpia a modo solo-léxico (`NullEmbeddingAdapter`) si el `admin` desactiva semántica o en equipos de RAM muy ajustada.

## Consecuencias

- **Positivas:** operación 100 % local determinista, sin GPU, sin APIs externas, sin PyTorch pesado y reproducible en Windows/Linux/macOS.
- **Compromisos:** primera descarga/caché local de modelos ONNX ligeros sujeta a `G-8` y documentada explícitamente en el runbook de desarrollo.
