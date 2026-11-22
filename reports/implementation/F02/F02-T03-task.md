# F02-T03 — tarea OCR local

Estado: G-8 puntual ejecutado — NO-PASSED por reconocimiento de ñ

## Alcance y criterios

Implementar `OcrPort` con extracción local de PDF digital mediante PyMuPDF, OCR local CPU para imagen y PDF escaneado mediante RapidOCR ONNX con carga perezosa, y extracción UTF-8 de `.txt`/`.md`. Persistir páginas y fragmentos con offsets coherentes y sincronizar el índice FTS5 sin modificar contratos congelados de F01.

CA-07 exige fixtures sintéticos (PNG en español con tildes/ñ y “Suiza Labs”, PDF digital multipágina, PDF escaneado, TXT y Markdown), texto verificable, páginas/chunks persistidos e indexados en FTS5, al menos 8 pruebas y cero fallos. CA-08 exige probar que RapidOCR se carga perezosamente y no bloquea imports ni `/health`; registrar observaciones de tiempo y memoria. No usar GPU, Docker, APIs externas ni fastembed.

## Verificación previa

Se releen el contrato Architect y el paquete P-02. Se utilizará Developer y Tester independientes, pasando la ruta de trabajo exacta en el prompt en memoria. Auditor no es requisito de riesgo para T03.

## Riesgo y límites

Riesgo asignado: 2. Escritura exclusiva en adaptadores OCR, módulos ingestion, dependencias backend autorizadas y pruebas unit/integration ingestion; reportes F02. Se mantienen congelados `main.py`, frontend, contratos OpenAPI/manifest, STATE, tasks y Git.

## Secuencia requerida

RED reproducible en tests; GREEN mínimo; REFACTOR; `ruff`, `mypy --strict`, suite backend completa, `uv audit`, `check-hygiene.py`; Tester independiente; evidencia P4=0 y teardown.

## Addendum de cierre Developer — 2026-11-22

Implementación local parcial y verificación focal completadas. La suite focal posterior al guard de píxeles quedó en 34 passed / 0 failed. La suite global F00+F01+F02 registró 181 passed / 3 skipped / 0 failed antes del último guard; Tester debe repetir sobre el estado final. `mypy --strict backend/app`, Ruff/formato dentro del ámbito F02, `uv audit --locked` y check-hygiene quedaron limpios.

El modelo instalado de RapidOCR es chino y no preserva tildes/ñ del fixture español. El wheel y cachés locales autorizados no contienen modelo Latin/EN. Se requiere decisión CTO para ampliar G-8 antes de bajar/instalar assets OCR adicionales; por ello CA-07/08 lingüístico permanece NO-PASSED y la tarea queda pendiente.

La comprobación de Ruff global encontró 17 hallazgos y 5 archivos sin formatear en `auth`, `contracts`, `users` y pruebas F01 de persistencia/contratos, fuera del ámbito exclusivo F02; se registran sin modificar esos archivos. Ver `F02-T03-ruff-global-final.txt` y `F02-T03-ruff-format-global-final.txt`.

## Addendum de cierre Architect — 2026-11-22

Tester independiente dictaminó CA-07 **NO-PASSED** por pérdida de tildes y `ñ` en dos tamaños de fuente; el soporte OCR inglés no se demostró. CA-08 **PASSED**: lazy load y `/api/v1/health` aislado. Suite focal Tester: 32 passed / 0 failed. Suite backend global independiente: 183 passed / 3 skipped / 0 failed. Auditoría independiente también emitió NO-PASSED por cobertura lingüística; el guard pre-render PDF quedó remediado y probado. La tarea permanece detenida en G-8 sin avanzar a T04; ver `F02-T03-architect.md`, `F02-T03-tester.md` y `../audits/F02/F02-T03-auditor.md`.


## Addendum de resultado — modelo Latin G-8 — 2026-11-22

La ampliación aprobada se ejecutó: modelo/diccionario oficiales descargados desde URLs fijas, hashes verificados, licencia/atribución documentadas, assets locales ignorados por Git, runtime offline y lazy. English reconocido; `atención` conserva ó; `niño` se extrae como `nino` aun tras 24 variantes de preprocesamiento. CA-07 permanece NO-PASSED y F02-T04 no inicia por dependencia secuencial. Ver `F02-T03-developer.md` y evidencias `F02-T03-latin-*`.

## Addendum final de Tester/Auditor — 2026-11-22

Tester revalidó el modelo y diccionario aprobados: hashes correctos, ejecución offline, lazy health y threadpool; suite focal 43 passed y suite global 192 passed, 3 skipped. CA-08 PASSED; CA-07 NO-PASSED porque el PNG y PDF escaneado pierden tildes/ñ.

Auditor cerró la recomendación LOW de tamaño de descarga (20 MiB modelo / 64 KiB diccionario; 2/2 regresiones) y confirmó `uv audit` + higiene en 0. A-01 sigue abierto: el OCR continúa perdiendo `ñ`. F02-T03 queda bloqueada en NO-PASSED y T04 no se inicia.

## Addendum de cierre PP-OCRv6 — 2026-11-22

Estado de tarea: **PASSED** tras la ampliación puntual autorizada por Lino y verificación independiente.

- CA-07: **PASSED**. PP-OCRv6_rec_small reconoció exactamente `Suiza Labs: atención, niño y factura` y `Invoice: payment due July 15` en fixtures sintéticos PNG y PDF escaneado; se verificaron páginas/chunks/offsets e indexación FTS5. Tester: 97 passed, 2 skipped en suite focal y 202 passed, 3 skipped en suite global F00+F01+F02, 0 fallos.
- CA-08: **PASSED**. Carga lazy y health antes de OCR verificadas. Inferencia real con sockets/DNS y `urlopen` bloqueados pasó. Medición de Tester: primera inferencia 2.685 s y working set +101,801,984 bytes (muestra única de Windows CPU).
- Modelo oficial y diccionario v6 fijados por SHA-256 en `model_assets.py`, almacenados localmente en `data/models/ocr/` ignorado por Git. No se actualizó RapidOCR ni se provisionaron detector/clasificador adicionales. Se documenta expresamente la incertidumbre de licencia individual del `dict_url`, que el aviso RapidOCR excluye de sus modelos licenciados.
- Auditor revalidó origen, hash, licencia/atribución, ejecución offline y A-01; concluyó **READY_WITH_CONCERNS** por la cobertura sintética limitada y sin aceptar riesgo.
- La observación LOW A-02 se considera remediada por `run_in_threadpool` en la ruta de ingesta.
- Ruff check/format de los dos tests modificados y `check-hygiene.py` quedaron en 0; las evidencias Tester fueron normalizadas a rutas relativas/`<PROJECT_ROOT>`.

El veredicto independiente está en `F02-T03-tester.md`; reauditoría append-only en `reports/audits/F02/F02-T03-auditor.md`. El resultado previo NO-PASSED con v3 se conserva como historial. Se habilita avanzar a F02-T04; esto no equivale al cierre de F02.
