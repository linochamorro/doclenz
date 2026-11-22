# F02-T03 — dictamen Architect

Estado: NO-PASSED — detenida por decisión pendiente de G-8

## Decisión de aceptación

- CA-07: NO-PASSED. La extracción local, segmentación, offsets y sincronización FTS5 funcionan para TXT/MD, PDF digital, PNG y PDF escaneado; sin embargo, el OCR no preserva tildes ni `ñ` en español y el soporte inglés no fue demostrado. El modelo instalado es `ch_PP-OCRv4`; no se encontró un modelo Latin/EN en el entorno ni en las cachés locales autorizadas.
- CA-08: PASSED por Tester. RapidOCR se carga al primer uso de OCR; el proceso limpio importa la aplicación y responde `/api/v1/health` sin cargar el paquete RapidOCR. Medición observada: 3.749 s, aumento de working set de 61,956,096 bytes en una página sintética CPU.
- CA-10: controles del ámbito F02 limpios: Ruff, formato, `mypy --strict`, `uv audit` y `check-hygiene.py` = 0. Tester ejecutó suite focal 32/0 y suite global 183 passed, 3 skipped, 0 failed. No hubo procesos propios ni directorios temporales F02 remanentes.

## Auditoría y remediaciones

Auditor emitió NO-PASSED por A-01 (cobertura lingüística). El hallazgo A-03 de disponibilidad se remedió: los límites de píxeles se verifican antes de copiar una imagen o renderizar una página PDF, con regresiones focales. A-02 queda como recomendación LOW: OCR síncrono dentro de la ruta async puede bloquear el event loop durante el procesamiento.

## Gate y siguiente decisión

G-8 autoriza `rapidocr-onnxruntime`, PyMuPDF y Pillow, pero el artefacto autorizado no cumple la cobertura ES/EN con tildes/`ñ` declarada por P-02 y ADR-002. No descargué ni instalé modelos adicionales. F02-T03 y la secuencia de F02 quedan detenidas aquí; F02-T04 no se inicia hasta decisión del CTO.

Recomendación: ampliar explícitamente G-8 para un modelo OCR local Latin/ES/EN compatible, con licencia, procedencia, mecanismo de distribución y almacenamiento aprobados; después añadir fixtures que verifiquen las palabras españolas acentuadas y texto inglés. Alternativa: cambiar formalmente SDD/ADR para documentar la limitación de reconocimiento, lo que reduce la cobertura de OCR solicitada y no es recomendable.

## Alcance, P4 y estado operativo

Los cambios se mantuvieron dentro del ámbito F02. No se tocaron `frontend/`, `backend/app/main.py`, OpenAPI/manifest, `STATE.md`, `docs/sdd/tasks.md` ni `.git/`; no hubo Docker, APIs LLM, fastembed ni escritura Git. La revisión de P4 en reportes/evidencias encontró 0 rutas absolutas del host y la última ejecución de `check-hygiene.py` dio 0 findings. No se usó `%TEMP%`.

No se emite cierre de F02 ni informe de verificación de fase: queda pendiente la decisión descrita.

## Addendum de investigación posterior — 2026-11-22

Sin instalar ni descargar artefactos, revisé la documentación oficial de RapidOCR para acotar el desbloqueo. La lista oficial registra el modelo de reconocimiento `latin_PP-OCRv3_rec_mobile` bajo PP-OCRv4 con backend ONNX Runtime; la configuración de esta versión instalada permite una configuración YAML local con rutas de modelo. La documentación oficial publica además hashes y atribución/licencia de modelos. Referencias: [lista oficial de modelos](https://rapidai.github.io/RapidOCRDocs/main/en/model_list/) y [licencias/atribución](https://rapidai.github.io/RapidOCRDocs/main/en/model_licenses/).

Posible ampliación mínima de G-8: autorizar solo ese artefacto de modelo, con hash verificado, licencia registrada y distribución local offline; mantener `rapidocr-onnxruntime` existente y sin APIs externas. Aún debe probarse compatibilidad real de ese archivo con el wrapper instalado y el fixture español/inglés antes de reabrir aceptación. No se descargó ni cambió ningún archivo de producto en esta investigación.

## Addendum Architect final de F02-T03 — revalidación tras G-8 — 2026-11-22

Estado: **NO-PASSED**; no iniciar F02-T04.

### Provisión y verificaciones cerradas

- Se provisionaron únicamente `latin_PP-OCRv3_rec_mobile.onnx` y el `latin_dict.txt` oficial correspondiente. SHA-256 verificados: modelo `e9d7a33667e8aaa702862975186adf2012e3f390cc0f9422865957125f8071cf`; diccionario `8e6d4e3629788c35c31f7e530287d6147b549bb7a265bd6708bb281134429e2c`. Ambos están bajo `data/models/ocr/`, ignorados por `/data/`, y tienen origen/licencia/atribución documentados en `model_assets.py` y el reporte Developer. El diccionario y los 185 símbolos del ONNX coinciden en orden.
- El runtime verifica y abre únicamente los assets locales; no descarga durante la ingesta. CA-08 pasó: import y `/api/v1/health` limpios antes de OCR; ejecución con `run_in_threadpool` remedia A-02.
- Se cerró la recomendación LOW de Auditor sobre descargas ilimitadas: caps de 20 MiB para ONNX y 64 KiB para diccionario; RED 2 fallos, GREEN 2/2 y suite provisionador 10/10. Se admite una lectura de buffer de hasta 1 MiB antes de rechazar un chunk sobredimensionado, sin escribirlo a disco.
- Tester independiente final: focal 43 passed / 0 failed y global 192 passed, 3 skipped / 0 failed. Developer obtuvo 87 passed, 2 skipped en el conjunto de pruebas F02 focal. Ruff/Formato F02, `mypy --strict`, `uv audit` y `check-hygiene.py` en 0. P4=0; los assets de modelo no se indexan en Git. El duplicado `backend/backend/` fue eliminado. No quedan procesos propios ni temporales F02.

### Aceptación y bloqueo

CA-07 permanece **NO-PASSED** y el Auditor conserva A-01 abierto. Con el fixture requerido, el modelo/diccionario autorizados aún pierden diacríticos: Tester observó `atencin, nio` en PNG y PDF escaneado; Auditor observó `atencitn, nitlo`. El inglés exacto sí se reconoce y la `ó` pudo recuperarse en otras variantes, pero no hay evidencia consistente que preserve la `ñ`. Se probaron 24 variantes de escala, recorte y preprocesamiento sin recuperar `niño`; no se añadió corrección textual.

F02-T04 no se inicia porque depende de T03 PASSED. No se generó `reports/verification/F02-architect.md`: F02 aún no cumple su DoD.

### Decisión siguiente recomendada

El artefacto puntual aprobado no cumple la aceptación de `ñ`. Recomiendo ampliar G-8 para evaluar un modelo local multilingüe más reciente que declare explícitamente español, junto con su runtime ONNX CPU compatible, bajo provisión offline, hashes/licencia y fixture obligatorio. Alternativamente, CTO/Lino tendrían que cambiar formalmente el criterio de OCR; no se registra la pérdida actual como riesgo aceptado.

## Addendum de alternativa para siguiente G-8 — 2026-11-22

Tras el NO-PASSED con el artefacto v3 autorizado, la alternativa oficial mejor alineada que identifiqué es el reconocimiento `PP-OCRv6_rec_small.onnx` de RapidOCR: su lista de modelos declara soporte multilingüe que incluye `es` y backend ONNX Runtime; el registro oficial v3.10.0 publica SHA-256 `6f327246b50388f3c176ae304bd95767ea6dc0c9ae92153ef8cbe210b3c14884`. RapidOCR documenta el runtime/configuración actuales en la familia `rapidocr>=3.10`. Referencias: [lista oficial de modelos](https://rapidai.github.io/RapidOCRDocs/main/en/model_list/), [registro oficial/hash](https://github.com/RapidAI/RapidOCR/blob/main/python/rapidocr/default_models.yaml) y [uso oficial de RapidOCR](https://rapidai.github.io/RapidOCRDocs/main/en/install_usage/rapidocr/usage/).

Para evaluarlo se necesitaría otra aprobación G-8 que incluya el nuevo paquete/runtime RapidOCR compatible, ONNX Runtime CPU y este modelo local multilingüe; luego repetir provisión offline, licencia/hash, memoria/tiempo y fixtures de ñ, tildes e inglés. No descargué ni instalé este candidato y no cambié el G-8 registrado.

## Addendum de cierre Architect tras evaluación PP-OCRv6 — 2026-11-22

Estado de F02-T03: **PASSED**. Se conserva el historial de NO-PASSED anterior, y se supersede su conclusión funcional con evidencia independiente v6.

### Aceptación

- **CA-07 PASSED por Tester:** fixtures OCR reales cubren PNG y PDF escaneado en español (`Suiza Labs: atención, niño y factura`) e inglés (`Invoice: payment due July 15`) con coincidencia exacta; pruebas de integración verifican persistencia de páginas/chunks, offsets y FTS5. Suites: focal **97 passed / 2 skipped / 0 failed**, global **202 passed / 3 skipped / 0 failed**.
- **CA-08 PASSED por Tester:** carga perezosa y health previo a OCR comprobados; inferencia real sin red; tiempo/working set documentados como muestra única.
- **Auditor:** reauditoría resuelve A-01 como READY_WITH_CONCERNS, limitado a la cobertura sintética, sin aceptar el riesgo. Hashes de modelo/diccionario coinciden, assets ignorados y runtime v6 rec utiliza el wrapper existente, sin instalar runtime ni modelos adicionales. La licencia del diccionario se documentó con la reserva indicada por Auditor.
- **A-02:** OCR se despacha mediante `run_in_threadpool`; reauditor confirma remediación.
- Ruff check + formato de pruebas modificadas: 0; `check-hygiene.py`: 0 findings, P4=0.

### Continuidad

Se autoriza el avance secuencial a F02-T04. Esta aprobación no cierra F02 ni crea `reports/verification/F02-architect.md`; quedan pendientes la tarea T04 y la verificación final de fase.
