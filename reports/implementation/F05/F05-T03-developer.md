# F05-T03 — Developer: benchmark real medido

- **Fase:** `P-05a` / `F05-T03` · **Riesgo:** 2 · **Estado:** `DONE` · **Fecha:** `2026-11-22`
- **Criterio trabajado:** `CA-11` (benchmark medido, sin extrapolar). Los puntos de `CA-12` que no son de este rol (`STATE.md`, `docs/sdd/tasks.md`, `reports/verification/F05a-architect.md` y commits) quedan en manos del Architect/Tester.
- **Ámbito respetado:** solo evidencias bajo `reports/implementation/F05/evidence/`, `docs/architecture/00-overview.md`, `README.md` y este reporte. Cero líneas en `backend/`, `frontend/`, contratos, `STATE.md` ni `tasks.md`.

---

## 1. Resultado ejecutivo

| Concepto | Desglose aritmético | Resultado |
|---|---|---|
| Mediciones | **11 mediciones · 59 repeticiones cronometradas** = OCR 22 (7+7+5+3) + búsqueda 28 (4×7) + lote 6 (3+3) + *Evals* 3 | Completas |
| Aritmética | **11/11 verificaciones** recalculan mediana y rango desde las muestras guardadas, con **0 fallos** (`F05-T03-refactor.txt`) | Verificado |
| Escala temporal | 6,7 kB de evidencia JSON con todas las muestras, mediana, rango y N por medición | Registrado |
| Higiene | `check-hygiene.py = 0` tras cada escritura de evidencia y tras los dos documentos | 0 hallazgos |
| Regresión | backend **368 passed / 3 skipped / 0 failed** en orden canónico e invertido; frontend **95/95**; guardia de contratos **4/4**; ruff, mypy, typecheck, lint, build, `uv audit` y `pnpm audit` a 0 | Sin incidencias nuevas |
| Teardown | 0 listeners en 8000 y 5173 · 0 procesos propios · 0 archivos propios en `%TEMP%` · 0 workdirs `bench-*` · 0 scripts de driver | Limpio |

No se emite veredicto de fase desde este rol.

---

## 2. Entorno medido

| Dato | Valor medido |
|---|---|
| Sistema operativo | Windows 11, versión `10.0.26300`, arquitectura `AMD64` |
| CPU | AMD Ryzen 5 3500U con Radeon Vega Mobile Gfx · 4 núcleos físicos / **8 hilos lógicos** (`os.cpu_count()`) |
| RAM total | **10.153,8 MiB** (`GlobalMemoryStatusEx` de `ctypes`, a lo que `Get-CimInstance Win32_ComputerSystem` redondea en 10.154 MB) |
| Python / Node / pnpm / uv | `3.12.13` / `v26.13.0` / `12.15.0` / `0.11.22` |
| Librerías | `rapidocr-onnxruntime 1.4.4`, `onnxruntime 1.32.0`, `fastembed 0.9.1`, `pymupdf 1.28.2`, `numpy 2.5.5`, `pillow 13.0.0`, `sqlalchemy 2.0.58` |
| Modelos | `PP-OCRv6_rec_small.onnx` (RapidOCR v3.10.0, SHA-256 `6f327246...`, detector y clasificador del wheel local) · `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` sobre la fuente ONNX `Qdrant/paraphrase-multilingual-MiniLM-L12-v2-onnx-Q`, 384 dimensiones |
| Corpus | OCR: PDF digital de 1 página y PDFs de 1 y 3 páginas con solo imágenes ES · búsqueda: **8 documentos / 12 chunks** del corpus sintético `synthetic-evals-v1` · lote: **6 archivos / 188 bytes** mixtos · *Evals*: **18 casos** (OCR 4, extracción 7, recuperación 5, citas 2) |
| Instrumentación | `time.perf_counter` para tiempo, `tracemalloc` para el pico de heap Python (no RSS), `platform` y `os.cpu_count()` para entorno. N repeticiones tras warmup, mediana y rango. Sin dependencias nuevas. |

Sin Docker, sin GPU y sin llamadas a LLM externos.

---

## 3. Tabla de mediciones

Todas las cifras son mediana de N repeticiones; el rango es mínimo–máximo observado. El desglose completo de muestras está en `F05-T03-benchmark.json`.

| Operación | N | Mediana | Rango | Pico `tracemalloc` |
|---|---:|---:|---:|---:|
| OCR de PDF digital (1 página) | 7 | 4,741 ms | 4,632–5,096 ms | — |
| OCR de imagen PNG ES (1200×360) | 7 | 1.195,4 ms | 1.127,2–1.216,9 ms | 89,51 MiB |
| OCR de PDF escaneado (1 página, solo imagen) | 5 | 1.209,3 ms | 1.187,0–1.317,5 ms | — |
| OCR de PDF escaneado (3 páginas, solo imagen) | 3 | 3.541,8 ms | 3.518,1–3.584,1 ms | 103,51 MiB |
| OCR de PDF escaneado (100 páginas) | 2 | 128,179 s y 158,6 s | dos corridas reales previas | no medido en esta corrida |
| Búsqueda frase exacta «Suiza Labs» (léxico, 5 hits) | 7 | 0,544 ms | 0,525–0,612 ms | — |
| Búsqueda híbrida con filtros combinados (2 hits) | 7 | 8,935 ms | 8,898–8,989 ms | 0,09 MiB |
| Búsqueda semántica pura, sin rama léxica (12 hits) | 7 | 7,251 ms | 7,168–7,465 ms | — |
| Búsqueda semántica con respaldo léxico (1 hit) | 7 | 0,532 ms | 0,514–0,598 ms | — |
| Importación de carpeta mixta, `recursive=false` | 3 | 209,75 ms | 156,43–254,96 ms | 1,08 MiB |
| Importación de carpeta mixta, `recursive=true` | 3 | 329,46 ms | 317,82–359,22 ms | 1,08 MiB |
| Corrida completa de *Evals* (18 casos) | 3 | 4.812,9 ms | 4.689,2–6.087,4 ms | 106,74 MiB |

**Caso de 100 páginas.** Es una referencia **medida** en la batería E2E de `F05-T02` (registro `S22` de `F05-T02-benchmark-input.json`, 128,179 s; y 158,6 s en el reporte del Developer de `F05-T02`). No se ha repetido ni se ha calculado multiplicando el caso de 3 páginas. La inversión del archivo CORPUS queda registrada en el JSON como procedencia explícita.

**Resúmenes reales de importación por lote.** Con `recursive=false`: `total_found=5`, `imported=2`, `skipped=1` (`UNSUPPORTED_EXTENSION`), `failed=2` (`UNSUPPORTED_MEDIA_TYPE`, `INVALID_UPLOAD`). Con `recursive=true`: `total_found=6`, `imported=3`, `skipped=1`, `failed=2`. En ambos casos `imported + skipped + failed = total_found`. El archivo anidado solo se procesa con recursión.

**Lectura de la memoria.** `tracemalloc` mide el pico del montón de Python durante la llamada, no el RSS del proceso; la RAM total del equipo sí es una medición del sistema. La primera inferencia OCR tardó **3,058 s** frente a **1,214 s** de mediana en caliente en la calibración RED: las cifras de OCR de arriba se toman con el motor ya inicializado, y esa diferencia se documenta en lugar de ocultarse.

---

## 4. Evidencia

- `reports/implementation/F05/evidence/F05-T03-benchmark.txt`: salida íntegra de la corrida GREEN con entorno, todas las mediciones y procedencia del caso de 100 páginas.
- `reports/implementation/F05/evidence/F05-T03-benchmark.json`: **6,7 kB** con mediana, rango, N, todas las muestras `all_ms`, resúmenes reales de lote y metadatos de entorno.
- `reports/implementation/F05/evidence/F05-T03-red.txt`: calibración que detectó la distorsión de la medición en frío (2,5×) y motivó warmup + N repeticiones.
- `reports/implementation/F05/evidence/F05-T03-refactor.txt`: recálculo de las 11 medianas y rangos, coherencia de los 2 resúmenes de lote, comprobación de procedencia, autocomprobación P4 y re-medicion breve de estabilidad (mediana 0,500 ms para la frase exacta).
- `reports/implementation/F05/evidence/F05-T03-checks.txt`: verificaciones finales.
- Documentación actualizada: `docs/architecture/00-overview.md` (sección 5) y `README.md` (sección Hardware), con la misma matriz medida y sin tocar el orden de los bloques ni los 14 enlaces de imagen.

---

## 5. Checks finales

| Comando | Salida |
|---|---|
| `uv run ruff check .` | `All checks passed!` (exit 0) |
| `uv run mypy --strict` | `Success: no issues found in 74 source files` |
| `pytest ../tests/unit ../tests/integration ../tests/evals -q` | 368 passed, 3 skipped, 0 failed |
| `pytest ../tests/evals ../tests/integration ../tests/unit -q` (invertido) | 368 passed, 3 skipped, 0 failed |
| `pnpm test` | 21 archivos / 95 pruebas, 0 fallos |
| `pnpm run typecheck` / `pnpm run lint` / `pnpm run build` | exit 0 / exit 0 / build en 8,50 s |
| `export-contracts.py --check` | «Contratos sincronizados y hashes válidos» |
| `test_contract_guard.py` | **4 passed** (guardia 4/4) |
| `uv audit --project backend` | 0 vulnerabilidades en 72 paquetes |
| `pnpm audit` | `No known vulnerabilities found` |
| `python tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** |

---

## 6. Incidencias encontradas (7 campos cada una)

### INC-01 — La medición en frío inflaba el OCR de imagen

1. **ID / título:** `INC-01` · distorsión de arranque en la calibración.
2. **Severidad:** `MEDIUM` (invalidaba cualquier comparación de una sola muestra).
3. **Síntoma / evidencia:** `F05-T03-red.txt`: primera llamada 3,058 s frente a mediana 1,214 s de las cuatro siguientes; factor 2,5×.
4. **Causa raíz:** la primera inferencia carga el modelo ONNX y verifica los assets PP-OCRv6; el coste de carga se mezclaba con el de inferencia.
5. **Corrección:** no se tocó producto; se cambió el protocolo de medición a warmup explícito (1–2 llamadas) y N repeticiones con mediana y rango.
6. **Verificación:** GREEN con N=7/7/5/3 en OCR y N=3–7 en el resto; REFACTOR recalculó las 11 medianas desde las muestras sin ningún fallo.
7. **Estado / alcance:** `RESUELTO`. Solo afecta al método de medición; queda documentado en readme y arquitectura.

### INC-02 — Perfil inexistente en el primer intento de importación por lote

1. **ID / título:** `INC-02` · `PROFILE_NOT_FOUND` en la corrida GREEN inicial.
2. **Severidad:** `MEDIUM` (impidió completar el apartado de lote).
3. **Síntoma / evidencia:** excepción `FolderImportInputError: PROFILE_NOT_FOUND` al usar `profile_id="invoice"` en el fixture.
4. **Causa raíz:** los perfiles base reales usan slugs `general-note`, `invoice-receipt`, etc.; `invoice` es un id del corpus de *Evals*, no un perfil base.
5. **Corrección:** el fixture pasó a `profile_id="invoice-receipt"`. Además se instaló un `sys.excepthook` que sustituye rutas por `<PROJECT_ROOT>` en cualquier stack trace, para que un fallo inesperado no filtrara rutas de host en la evidencia.
6. **Verificación:** corrida GREEN definitive con 3 repeticiones por modo y resúmenes coherentes; `F05-T03-refactor.txt` reporta 0 coincidencias de ruta de host en las tres evidencias.
7. **Estado / alcance:** `RESUELTO`. Sin cambios en `backend/`; el driver era efímero y se ha eliminado.

### INC-03 — Rutas de host en la salida cruda de pytest y Vitest

1. **ID / título:** `INC-03` · P4 roto en `F05-T03-checks.txt`.
2. **Severidad:** `MEDIUM` (bloqueaba el cierre por higiene).
3. **Síntoma / evidencia:** los resúmenes de warnings de pytest y la línea `RUN` de Vitest imprimían rutas absolutas del equipo; `check-hygiene.py` devolvió 1 hallazgo.
4. **Causa raíz:** pytest y Vitest incluyen su directorio de ejecución en la salida; la redirección a archivo conservaba esas rutas.
5. **Corrección:** normalización del archivo de evidencia a `<PROJECT_ROOT>` antes de darlo por cerrado; se restauró además una URL de documentación que la expresión regular había recortado y se retiró la línea obsoleta del primer chequeo de higiene fallido.
6. **Verificación:** `check-hygiene.py = 0`, 0 coincidencias de `[A-Za-z]:[\\/]` en el archivo; todas las etiquetas de comando y sus códigos de salida siguen legibles.
7. **Estado / alcance:** `RESUELTO`. La salida en pantalla no se ha alterado; solo el registro permanente.

### INC-04 — Operation ID duplicado al exportar contratos (preexistente)

1. **ID / título:** `INC-04` · warning de `delete_document` repetido.
2. **Severidad:** `INFO` / `DEFER`.
3. **Síntoma / evidencia:** `UserWarning: Duplicate Operation ID delete_document_api_v1_documents__document_id__delete` en la exportación y en pytest; ya figuraba como OBS-03 en `F05-T02-architect.md`.
4. **Causa raíz:** dos routers registran `DELETE /documents/{id}`; el manifiesto SHA-256 sigue siendo válido.
5. **Corrección:** no aplicada: es anterior a esta tarea y cambiaría contratos congelados, fuera de este ámbito.
6. **Verificación:** `export-contracts.py --check` sin drift, guardia 4/4 y regresión completa sin fallos.
7. **Estado / alcance:** `ABIERTO (INFO/DEFER)`, sin `G-10` ni `RIESGO ACEPTADO`; se recomienda una tarea específica de contratos.

### INC-05 — `tracemalloc` no mide RSS del proceso

1. **ID / título:** `INC-05` · alcance de la métrica de memoria.
2. **Severidad:** `INFO` (limitación metodológica declarada).
3. **Síntoma / evidencia:** los picos van de 0,09 MiB (búsqueda) a 106,74 MiB (*Evals*), cifras coherentes con heap de Python pero no comparables con el consumo total del proceso.
4. **Causa raíz:** `tracemalloc` solo instrumenta asignaciones de Python; las librerías ONNX reservan memoria nativa fuera de ese contador.
5. **Corrección:** no aplicada: no hay utilidades nuevas autorizadas para medir RSS y el alcance prohíbe instalar dependencias.
6. **Verificación:** la RAM total del equipo sí se mide a nivel de sistema (`GlobalMemoryStatusEx`, contrastada con `Get-CimInstance`); la tabla distingue explícitamente ambos conceptos.
7. **Estado / alcance:** `LIMITACIÓN DOCUMENTADA`. Sin `RIESGO ACEPTADO` ni `G-10`.

---

## 7. Límites y handoff

- Una sola máquina, un solo tamaño de corpus (8 documentos / 12 chunks en búsqueda; 6 archivos en lote) y adaptador SQLite. **No se extrapolan** estas cifras a otros equipos, a PostgreSQL/`pgvector`, a corpus grandes ni a documentos reales de usuarios.
- El caso de 100 páginas es una referencia medida en `F05-T02` y no se ha vuelto a ejecutar aquí; su procedencia está grabada en la evidencia.
- La memoria es pico de heap Python, no RSS; no se ha medido consumo de GPU (no hay) ni de contenedores (no hay Docker).
- No se han tocado archivos de producto, contratos ni estado operativo. Los puntos de `CA-12` ajenos a este rol continúan con el Architect y el Tester.
- Teardown: 0 listeners en 8000 y 5173, 0 procesos propios, 0 archivos creados en `%TEMP%` por esta tarea (el único archivo reciente en esa carpeta es anterior al inicio de la medición y no se ha tocado), 0 workdirs `bench-*` y 0 scripts de driver bajo `tests/.tmp/`.
