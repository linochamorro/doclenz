# F02-T03 — informe Developer (recuperación)

Estado: IMPLEMENTADO PARCIALMENTE — NO-PASSED; falta el modelo OCR de idioma Latin/EN para cumplir la cobertura española con tildes y ñ exigida por P-02/ADR-002.

## Alcance implementado

- Se añadió `LocalOcrAdapter` bajo `backend/app/adapters/ocr/`: extracción de PDF digital con PyMuPDF, OCR de imágenes y PDF escaneado con RapidOCR ONNX CPU en carga perezosa, y extracción UTF-8 de `.txt`/`.md`.
- El motor ONNX se comparte entre instancias tras la primera carga. Se validan dimensiones raster antes de copiar imágenes y antes de renderizar páginas PDF; límite observado/codificado: 40 MP por imagen renderizada, máximo 100 páginas.
- El endpoint de ingesta persiste `document_pages` y `document_chunks` con offsets por página, `ocr_status` y `ocr_engine`. Los triggers existentes de SQLite sincronizan FTS5 al guardar chunks. No se cambiaron modelos, migraciones, OpenAPI ni contratos F01.
- La API ejecuta extracción OCR de forma síncrona dentro del endpoint async de carga. Esto puede bloquear el event loop durante OCR/modelo; queda recomendada su ejecución en threadpool o trabajador local antes de aceptar concurrencia de producción.

## Evidencia RED → GREEN → REFACTOR

1. RED inicial: faltaba `app.adapters.ocr` (`F02-T03-red-import.txt`). La salida de diagnóstico de invocación con `PYTHONPATH` incompleto se conserva como `F02-T03-red-initial.txt`; no se usa como fallo funcional.
2. GREEN unitario: 9 pruebas de extracción/chunking y OCR real (`F02-T03-unit-green.txt`). La integración confirma páginas/chunks, offsets reconstructivos, consulta FTS5 para “Suiza Labs”, PNG con OCR local y PDF digital multipágina.
3. Iteraciones RED preservadas: fallos de inicialización perezosa/metadata y la expectativa previa de `pages == []` (`F02-T03-targeted-red-iteration1.txt`, `F02-T03-focused-red-iteration2.txt`). Se aisló la prueba `/health` en un proceso nuevo y se actualizó el resultado de PDF vacío a una página persistida vacía.
4. Revisión de seguridad: dos tests sintéticos detectaron render/copia antes del límite de píxeles (`F02-T03-oversize-red.txt`). El guard se movió antes de `Image.copy()` y `Page.get_pixmap()`; ambos tests pasan (`F02-T03-oversize-green.txt`).
5. Suite focal posterior al guard: 34 passed, 0 failed (`F02-T03-focused-final.txt`). Suite global F00+F01+F02: 181 passed, 3 skipped, 0 failed; esta ejecución ocurrió antes del último ajuste del guard de píxeles (`F02-T03-global-pytest.txt`), por lo que Tester debe repetirla sobre el estado final.
6. La carga perezosa de RapidOCR se verificó con import y `/api/v1/health` en proceso limpio (`F02-T03-health-isolated.txt`). El runtime observado informó `CPU`.

## Límite de cobertura de idioma — decisión pendiente

El paquete instalado `rapidocr-onnxruntime` trae únicamente modelos `ch_PP-OCRv4_det` / `ch_PP-OCRv4_rec`; la configuración no tiene selector de idioma ni archivos `en`/`latin`. Se buscó en el wheel instalado, `.venv` y cachés locales disponibles; no se encontró un modelo Latin/EN. No se descargó ni instaló ningún recurso adicional porque el G-8 de F02 autoriza las dependencias RapidOCR/PyMuPDF/Pillow, pero no autoriza explícitamente un asset de modelo adicional.

La ejecución real con fixtures de Pillow en tamaños 32, 48, 64 y 80 px produjo “Suiza Labs”, pero perdió caracteres acentuados: p. ej. `atención` → `atencin`, `niño` → `nio`/`niB` (`F02-T03-ocr-language-observation.txt`, `F02-T03-ocr-font-observations.txt`). Esto no demuestra soporte español completo ES/EN; Auditor emitió NO-PASSED por esta limitación. Requiere decisión CTO sobre ampliar G-8 para autorizar modelo/diccionario Latin compatible y local, o cambiar la estrategia OCR aprobada. No se registra como riesgo aceptado.

## Medición local observada

En proceso Python aislado, una imagen sintética de una página tardó 3.749 s incluyendo la primera carga del modelo; working set del proceso aumentó 61,956,096 bytes (84,594,688 → 146,550,784), y el heap Python trazado alcanzó 153,819,012 bytes. Es una sola observación, no un benchmark representativo; heap Python y working set son mediciones distintas. Evidencia: `F02-T03-ocr-metrics.txt`.

## Verificaciones

- Suite focal final: 34 passed, 0 failed, 1 warning preexistente de Starlette/httpx (`F02-T03-focused-final.txt`).
- `mypy --strict backend/app`: `Success: no issues found in 39 source files`, exit 0 (`F02-T03-mypy-final2.txt`).
- Ruff y formato: 0 en el ámbito F02 (`F02-T03-ruff-scope-final2.txt`, `F02-T03-ruff-format-scope-final2.txt`). El chequeo global incluyó 17 errores y formato pendiente en `auth`, `contracts`, `users` y pruebas de contratos/persistencia F01; no se tocaron por el límite exclusivo de F02 (`F02-T03-ruff-global-final.txt`, `F02-T03-ruff-format-global-final.txt`).
- `uv audit --project backend --locked`: 0 vulnerabilidades conocidas / 0 estados adversos (`F02-T03-uv-audit-final.txt`).
- `check-hygiene.py`, P4, teardown y salida de procesos se registran después de este informe por Architect.

## Cambios tácticos de higiene

Se ordenaron imports/formato solo dentro de carpetas F02 y se reemplazaron dos lambdas de `tests/unit/ingestion/test_storage_adapter.py` por funciones tipadas para dejar Ruff limpio en el ámbito. No se alteraron gates, contratos ni comportamiento de T01/T02 intencionalmente.

## Límites respetados

No se usaron API externas, GPU, Docker ni fastembed. No hubo escritura Git, frontend, `main.py`, OpenAPI/manifest, STATE ni tasks. Los artifacts de pruebas usan `tests/.tmp/`; no se usó `%TEMP%`. Las rutas en evidencias se normalizan a `<PROJECT_ROOT>` / `<PYTHON_RUNTIME>`.

## Addendum Developer — ampliación G-8 aprobada y validación Latin — 2026-11-22

Estado: implementación de provisionamiento/runtime completada; F02-T03 **NO-PASSED** porque el modelo aprobado no conserva `ñ` en OCR real.

### Artefactos oficiales, procedencia y hashes

- Modelo: `latin_PP-OCRv3_rec_mobile.onnx`, URL oficial del registro RapidAI/RapidOCR v3.10.0: `https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/onnx/PP-OCRv4/rec/latin_PP-OCRv3_rec_mobile.onnx`.
- SHA-256 esperado por el registro y verificado en el archivo local: `e9d7a33667e8aaa702862975186adf2012e3f390cc0f9422865957125f8071cf`; tamaño 8,978,191 bytes.
- Licencia/atribución del modelo: Apache-2.0 según el [aviso oficial de RapidOCR](https://rapidai.github.io/RapidOCRDocs/main/en/model_licenses/); pesos atribuidos a PaddleOCR/Baidu y distribuidos por RapidOCR.
- Diccionario: `latin_dict.txt`, fuente oficial indicada por el registro RapidOCR para `latin_PP-OCRv3_rec_mobile`: `https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/paddle/PP-OCRv4/rec/latin_PP-OCRv3_rec_mobile/latin_dict.txt`.
- SHA-256 calculado y fijado localmente porque el registro no publica uno para `dict_url`: `8e6d4e3629788c35c31f7e530287d6147b549bb7a265bd6708bb281134429e2c`; 468 bytes. El diccionario de 185 símbolos coincide en orden exacto con la metadata `character` del ONNX. El recurso diccionario se atribuye a PaddleOCR, proyecto Apache-2.0 ([licencia upstream](https://github.com/PaddlePaddle/PaddleOCR/blob/main/LICENSE)); el aviso RapidOCR distingue los diccionarios como recursos no-modelo.
- Ambos archivos quedaron en `data/models/ocr/`, verificados por `git check-ignore`; no se incluirán en Git.

### Provisionamiento y runtime

Se añadió `backend/app/adapters/ocr/model_assets.py` como mecanismo reproducible, restringido a las dos URL oficiales fijas. Descarga en `.part` bajo `data/models/ocr/`, calcula SHA-256 mientras escribe, hace `fsync`, rechaza hash distinto y publica con `os.replace`. El runtime no descarga: `ensure_latin_model` y `ensure_latin_dictionary` verifican assets locales y fallan cerrado si faltan o están alterados. `LocalOcrAdapter` pasa ambos paths a `RapidOCR` solo al primer OCR y el ONNX se ejecuta con provider CPU. Comando reproducible: `uv run --project backend python -m app.adapters.ocr.model_assets`.

Pruebas unitarias del provisionador/configuración: 8 passed, 0 failed. La ruta `/api/v1/documents` ahora lee el archivo y ejecuta OCR vía `run_in_threadpool`, evaluando y mitigando el hallazgo LOW A-02 sin alterar contrato HTTP.

### Verificación funcional de idioma

El wrapper `rapidocr-onnxruntime` cargó correctamente el modelo/diccionario y `character` tiene 185 símbolos. El fixture inglés `Invoice: payment due July 15` se reconoce. El texto vectorial generado con Helvetica Base-14, verificado por PyMuPDF como `Suiza Labs: atención, niño y factura`, da salida de OCR con `atención` pero `niño` se reconoce como `nino`. La `ñ` permanece ausente al usar el diccionario oficial coincidente.

Se agotaron 24 variantes con el mismo artefacto autorizado: márgenes de recorte 8/20/40 pt, autocontraste, binarización, dilatación 3/5 px, upscale 2× y `rec_img_shape` widths 320/640/960. Todas dieron `nino`; no se aplicó corrección textual ni postprocesamiento inventado. Evidencia: `F02-T03-latin-model-ocr-final-probe.txt`, `F02-T03-latin-model-preprocess-probes.txt`, `F02-T03-latin-model-word-probe.txt` y `F02-T03-latin-dictionary-compare.txt`. Por requisito expreso de preservación de tildes/`ñ`, CA-07 queda **NO-PASSED**. CA-08 conserva la carga diferida, health en proceso aislado y medición previa. No iniciar T04 porque depende de T03 PASSED.

### Resultados y límites

- Provisionador/modelo/diccionario: 8 passed, 0 failed (`F02-T03-latin-model-green3.txt`).
- Pruebas focales de `tests/unit/ingestion` y `tests/integration/ingestion`: 87 passed, 2 skipped, 0 failed (`F02-T03-latin-focused-final.txt`).
- Suite backend global F00+F01+F02 (`tests/unit tests/integration`, incluye `test_contract_guard.py`): 192 passed, 3 skipped, 0 failed (`F02-T03-latin-global-final.txt`). Advertencia no bloqueante preexistente: StarletteDeprecationWarning por `httpx`/TestClient.
- `ruff check` del ámbito F02: limpio; `ruff format --check`: 21 archivos formateados. `mypy --strict backend/app`: 41 archivos, sin errores. `uv audit --project backend --locked`: 60 resueltos, cero vulnerabilidades conocidas/estados adversos; uv indica que su subcomando audit es experimental.
- No se instaló una dependencia Python nueva; no se usaron mirrors, GPU, Docker, APIs, fastembed ni `%TEMP%`. No hubo escrituras Git ni cambios de archivos congelados. Los modelos permanecen en la carpeta local ignorada `data/models/ocr/`.
- Revisión final de P4 y `check-hygiene.py` queda a cargo de Architect tras consolidar sus reportes.

### Bloqueo material pendiente

El artefacto G-8 autorizado no satisface `ñ`; la suite global de código está verde, pero la aceptación funcional CA-07 no. Se requiere otra decisión CTO: autorizar un modelo OCR local que reconozca `ñ` (u otra estrategia OCR local verificable) o revisar formalmente el criterio. No se registró riesgo aceptado.

### Addendum Developer — límites de tamaño de descargas (2026-11-22)

Se atendió la recomendación LOW del Auditor limitando la lectura antes de escribir: 20 MiB para el ONNX aprobado y 64 KiB para el diccionario. Si un stream excede el límite, el provisionador lanza `ModelProvisionError`; el manejo existente elimina el `.part` y no publica el destino. Se añadieron dos casos parametrizados para streams sobredimensionados del modelo y diccionario.

Evidencia TDD: RED en `evidence/F02-T03-latin-size-limit-red.txt` (ambos casos fallaban porque el provisionador llegaba a la comprobación de SHA-256 sin límite); GREEN en `evidence/F02-T03-latin-size-limit-green.txt` (2 passed, 8 deselected); suite del provisionador en `evidence/F02-T03-latin-size-limit-suite.txt` (10 passed). Ruff check y formato de los dos archivos modificados pasan. No se alteraron el artefacto oficial, hashes, licencia, runtime offline, fixtures OCR ni contratos.

### Addendum Developer — límites de tamaño de descargas (2026-11-22)

Se atendió la recomendación LOW del Auditor limitando la lectura antes de escribir: 20 MiB para el ONNX aprobado y 64 KiB para el diccionario. Si un stream excede el límite, el provisionador lanza `ModelProvisionError`; el manejo existente elimina el `.part` y no publica el destino. Se añadieron dos casos parametrizados para streams sobredimensionados del modelo y diccionario.

Evidencia TDD: RED en `evidence/F02-T03-latin-size-limit-red.txt` (ambos casos fallaban porque el provisionador llegaba a la comprobación de SHA-256 sin límite); GREEN en `evidence/F02-T03-latin-size-limit-green.txt` (2 passed, 8 deselected); suite del provisionador en `evidence/F02-T03-latin-size-limit-suite.txt` (10 passed; ejecutada con `--basetemp` dentro de `tests/.tmp`). Ruff check y formato de los dos archivos modificados pasan. No se alteraron el artefacto oficial, hashes, licencia, runtime offline, fixtures OCR ni contratos.

## Addendum Developer — evaluación autorizada de PP-OCRv6_rec_small — 2026-11-22

### Estado y alcance

Estado: `DONE_WITH_CONCERNS` para entrega a verificación independiente; se corrigió la limitación funcional de `ñ` de la versión v3 con el modelo v6 aprobado. No se declara T03 `PASSED`; ese dictamen corresponde a Tester/Architect. Se conservó `rapidocr-onnxruntime` instalado, su detector PP-OCRv4 y clasificador mobile v2 empaquetados; no se actualizó el runtime ni se descargaron/provisionaron otros modelos. El recurso de vocabulario v6 es el diccionario oficial inseparable del reconocedor.

### Activos, fuente y licencia

- Reconocedor `PP-OCRv6_rec_small.onnx`: fuente oficial RapidOCR v3.10.0 (`onnx/PP-OCRv6/rec/PP-OCRv6_rec_small.onnx`), SHA-256 `6f327246b50388f3c176ae304bd95767ea6dc0c9ae92153ef8cbe210b3c14884`, 21,234,383 bytes. RapidOCR declara Apache-2.0 para los modelos registrados y atribuye pesos a PaddleOCR/Baidu.
- Diccionario `ppocrv6_dict.txt`: URL oficial de `dict_url` del registro RapidOCR v3.10.0, SHA-256 fijado localmente `b5f2bfe2bdd9448429e3e82b51c789775d9b42f2403d082b00662eb77e401c5d`, 74,947 bytes. El aviso oficial excluye `dict_url` de su declaración de modelos/licencia; el repositorio upstream PaddleOCR declara Apache-2.0, por lo que se registra como atribución upstream, sin afirmar que RapidOCR publique licencia individual del archivo.
- Ambos activos se guardan en `data/models/ocr/` (ignorado por Git). El provisionador usa URL fija, límite de tamaño, SHA-256 durante escritura y reemplazo atómico. El runtime valida hash local y no descarga.
- Comando de provisionamiento reproducible: `uv run --project backend python -m app.adapters.ocr.model_assets`.
- Fuentes: registro autoritativo https://github.com/RapidAI/RapidOCR/blob/main/python/rapidocr/default_models.yaml ; licencia/atribución https://rapidai.github.io/RapidOCRDocs/main/en/model_licenses/ ; licencia upstream https://github.com/PaddlePaddle/PaddleOCR/blob/main/LICENSE .

### Evidencia cronológica y funcional

- RED v6: tests iniciales detectaron la falta de funciones/configuración v6; fixture equivalente con v3 produjo `Suiza Labs: atención, nino y factura` y no cumplía el texto requerido. Ver `evidence/F02-T03-v6-red.txt`.
- GREEN v6: inferencia ONNX real pasó exacta en fixture PNG y PDF escaneado para `Suiza Labs: atención, niño y factura` y `Invoice: payment due July 15` (4 casos).
- Offline verificado en proceso de inferencia real bloqueando `socket.connect`, `connect_ex`, `create_connection`, `getaddrinfo` y `urllib.urlopen`; un caso pasó sin conexión.
- Tests del provisionador: 13 passed. Suite focal F02 (`tests/unit/ingestion` + `tests/integration/ingestion`): 97 passed, 2 skipped, 0 failed, 1 warning preexistente de Starlette/httpx. Todas las ejecuciones pytest usaron `tests/.tmp/`.
- `mypy --strict app`: 41 archivos, sin errores. Ruff focal detectó 2 bloques de imports desordenados y 1 línea >100 caracteres en los dos tests OCR modificados; formatter marcó esos mismos dos tests pendientes. Se entrega registrado para corrección de higiene por Architect antes de handoff final.
- Evidencia resumida: `evidence/F02-T03-v6-green.txt`.

### Cambios realizados

`backend/app/adapters/ocr/model_assets.py`, `backend/app/adapters/ocr/local_ocr.py`, `tests/unit/ingestion/test_ocr_model_provision.py`, `tests/unit/ingestion/test_ocr_adapter.py` y evidencias `F02-T03-v6-{red,green}.txt`. Sin cambios en frontend, contratos congelados, STATE/tasks, Git ni archivos fuera del ámbito F02.

### Pendientes

Verificación independiente de CA-07/CA-08 por Tester y revisión del Auditor; corrección Ruff/format detectada antes de su veredicto; check-hygiene/P4 final por Architect. Este addendum supersede los addenda previos que reportaban CA-07 NO-PASSED con PP-OCRv3; se preservan como historia.
