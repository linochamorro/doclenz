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

## Addendum `2026-11-22` — Modelo de reconocimiento multilingüe para español/inglés (`G-8` puntual)

- Durante `F02-T03` se comprobó que ni el modelo embebido por defecto (`ch_PP-OCRv4`) ni el primer candidato evaluado (`latin_PP-OCRv3_rec_mobile`) preservaban de forma consistente la `ñ` y tildes en español.
- Con aprobación puntual de `G-8`, se adoptó el modelo oficial de RapidOCR **`PP-OCRv6_rec_small.onnx`** (`SHA-256: 6f327246b50388f3c176ae304bd95767ea6dc0c9ae92153ef8cbe210b3c14884`) junto con su diccionario oficial correspondiente (`ppocrv6_dict.txt`), reutilizando el wrapper `rapidocr-onnxruntime` ya instalado sin añadir paquetes nuevos.
- Ambos artefactos residen en `data/models/ocr/` (ignorados por Git bajo `/data/`), se provisionan con verificación de hash y operan 100 % offline en runtime (verificado con red bloqueada sobre PNG y PDF escaneado en ES con tildes/`ñ` y EN). Se conserva la reserva documental de Auditor sobre que el aviso de licencia de modelos de RapidOCR excluye el diccionario individual.

## Addendum `2026-11-22` — Modelo de embeddings locales para búsqueda semántica (`F03-T01`, `G-8`)

- **Decisión:** usar `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` a través de `fastembed` **0.9.1**, con fuente ONNX oficial de fastembed `Qdrant/paraphrase-multilingual-MiniLM-L12-v2-onnx-Q`. Se descartó `intfloat/multilingual-e5-small` porque **no está en el catálogo nativo** de `fastembed` 0.9.1; el modelo elegido sí es multilingüe, es de **384 dimensiones** (coincide con `VECTOR_DIMENSIONS` en `app/adapters/db/types.py`) y es el ligero soportado por el runtime.
- **Licencia:** `apache-2.0` (declarada por el modelo y por el catálogo de `fastembed`). **Procedencia:** repositorio oficial del modelo vía el wrapper ONNX cuantizado de Qdrant; snapshot `faf4aa4225822f3bc6376869cb1164e8e3feedd0`.
- **Tamaño:** ONNX `model_optimized.onnx` de **235.052.644 bytes** (~224 MiB); caché completa **252.141.277 bytes** (~240 MiB) contando tokenizador y configuración. `fastembed` lo cataloga como 0,22 GB.
- **Ubicación y provisioning:** `data/models/embeddings/` (ignorado por Git bajo `/data/`). La ruta se resuelve desde la raíz del proyecto; el directorio se crea automáticamente en la primera carga.
- **Carga:** `FastEmbedAdapter` importa `fastembed` **dentro** de `_ensure_model` (lazy load) e implementa `__enter__`/`__exit__` y `close()`; en reposo no hay ONNX en memoria ni descarga de red.
- **Fallback:** `NullEmbeddingAdapter` devuelve vectores vacíos, señala `available() == False` y la fusión degrada limpiamente a solo-léxico. `make_embedding_adapter(semantic_enabled=False)` o un fallo de carga del modelo seleccionan este fallback sin interrumpir `POST /api/v1/search`.
- **Instalación y auditoría:** `uv add --project backend fastembed` (13 paquetes; ONNX Runtime CPU, sin PyTorch/CUDA); `uv audit --project backend` resolvió 73 paquetes y reportó **0 vulnerabilidades conocidas y 0 estados adversos** en 72 paquetes. Evidencia: `reports/implementation/F03/evidence/F03-T01-model.txt` y `F03-T01-refactor.txt`.
