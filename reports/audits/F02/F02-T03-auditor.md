# F02-T03 — dictamen Auditor independiente

Estado del dictamen: NO-PASSED — requiere decisión/remediación por capacidad OCR ES/EN
Riesgo de tarea: 2

## Alcance revisado

Revisé `backend/app/adapters/ocr/local_ocr.py`, la conexión a persistencia en `backend/app/modules/ingestion/routes.py`, la validación de archivos y límites en `backend/app/modules/ingestion/validation.py`, pruebas OCR unitarias/de integración, evidencia de carga diferida y dependencias F02. No modifiqué código ni ejecuté operaciones Git.

## Comprobaciones

- `uv audit --locked`: 59 paquetes resueltos, 0 vulnerabilidades conocidas y 0 estados adversos. La advertencia emitida corresponde a que el subcomando audit de uv es experimental.
- Verifiqué los recursos instalados de `rapidocr-onnxruntime`: `config.yaml` selecciona `models/ch_PP-OCRv4_rec_infer.onnx`; el paquete instalado contiene únicamente modelos `ch_PP-OCRv4` para detección/reconocimiento y el clasificador común. No hay configuración de idioma EN/ES ni modelo de reconocimiento inglés incluido.
- Generé en memoria el fixture visual declarado por la tarea: `Suiza Labs: atención, niño y factura`. OCR real en CPU devolvió `Suiza Labs ate ncin, niBo y factura`. La frase de referencia sí se reconoce, pero el contenido español con tilde y `ñ` no se recupera correctamente.
- Inspeccioné la guarda de páginas PDF. Inicialmente el límite de píxeles se comprobaba después de `get_pixmap()`, lo que permitía una asignación excesiva antes del control. Durante esta auditoría el código añadió prevalidación de `page.rect` escalado y una prueba que sustituye `get_pixmap` por un fallo si se intenta renderizar la página sobredimensionada; este hallazgo de disponibilidad quedó remediado en el árbol revisado.
- La carga del modelo está diferida al primer `_recognize`; `/health` se prueba en un proceso aislado. La sincronización de inserciones `DocumentChunk` usa los triggers FTS5 ya declarados por F01.
- La extracción OCR sigue ejecutándose de forma síncrona dentro de la ruta `async` de carga. La medición disponible es 3,749 s para una página y +61.956.096 bytes de working set en esa muestra. Recomiendo ejecutar OCR en threadpool o fuera del event loop para que una carga local prolongada no pause `/health` y otras solicitudes; no lo considero hallazgo bloqueante de esta aceptación mientras el requisito se limite a inicio/carga diferida.

## Hallazgos

### A-01 — OCR español con tildes y `ñ` no verificado/insuficiente

- Severidad: MEDIUM; bloquea aceptar CA-07/CA-08 para la promesa explícita ES/EN hasta resolver el modelo o acotar formalmente la cobertura.
- Evidencia: la instalación selecciona el reconocimiento `ch_PP-OCRv4_rec_infer.onnx`; la reproducción sintética devolvió `ate ncin` por `atención` y `niBo` por `niño`. Las pruebas actuales verifican que la salida incluya `Suiza`, pero no exigen los tokens acentuados. Tampoco hay fixture de texto inglés para demostrar ES/EN.
- Impacto: la extracción puede corromper nombres y campos del idioma objetivo justo en documentos hispanos; el usuario tendría que corregir más contenido, reduciendo utilidad del OCR.
- Recomendación: incorporar un modelo local compatible con español e inglés autorizado para F02, o documentar explícitamente la limitación y pedir decisión del CTO/Lino. Añadir pruebas con expectativas de texto acentuado y una imagen inglesa; no declarar soporte ES/EN basándose solo en detección de la frase ASCII.

### A-02 — OCR bloquea el event loop durante la carga

- Severidad: LOW, recomendación de rendimiento.
- Evidencia: `upload_document` es `async` y llama de forma directa a `storage.read` y `LocalOcrAdapter.extract_text`, que ejecuta PyMuPDF/Pillow/ONNX sincrónicamente. La medición muestra 3,749 s para una página.
- Impacto: durante OCR de un documento grande, el mismo proceso no puede atender `/health` u otras solicitudes hasta que ceda el código síncrono.
- Recomendación: mover la extracción a un threadpool, o convertir explícitamente el procesamiento a tarea de fondo en una fase posterior, y medir una petición concurrente a `/health`.

### A-03 — Prevalidación del render PDF (remediado durante la auditoría)

- Severidad original: MEDIUM (disponibilidad); estado: REMEDIADO EN EL ÁRBOL REVISADO.
- Evidencia: el render ahora calcula `ceil(page.rect × _RENDER_SCALE)` y comprueba el límite de píxeles antes de llamar a `get_pixmap`; la prueba `test_oversized_scanned_pdf_is_rejected_before_render` verifica que no se invoca el renderizador.
- Seguimiento: mantener esa guarda junto al control de páginas/objetos de upload.

## Recomendaciones pendientes

- Resolver A-01 antes de declarar aceptación del soporte ES/EN; no registrar el riesgo como aceptado sin gate explícito.
- Considerar A-02 para preservar la disponibilidad del servicio en equipo local.

No observé vulnerabilidades de dependencia HIGH/CRITICAL en `uv audit`. Este dictamen no sustituye el veredicto independiente de Tester.

## Addendum de reauditoría — ampliación G-8 y Latin OCR (2026-11-22)

Estado: **NO-PASSED** por A-01 persistente (el OCR real pierde `ñ`). El flujo de provisión y runtime local sí supera las comprobaciones de origen, integridad, confinamiento y operación offline descritas abajo.

### Modelo, origen, hashes y licencia

- Confirmé el modelo local `latin_PP-OCRv3_rec_mobile.onnx`, 8,978,191 bytes, con SHA-256 `e9d7a33667e8aaa702862975186adf2012e3f390cc0f9422865957125f8071cf`. El hash y la ruta `onnx/PP-OCRv4/rec/latin_PP-OCRv3_rec_mobile.onnx` coinciden con el registro oficial RapidOCR v3.10.0: [RapidOCR default_models.yaml](https://github.com/RapidAI/RapidOCR/blob/main/python/rapidocr/default_models.yaml).
- Confirmé el diccionario local `latin_dict.txt`, 468 bytes, SHA-256 `8e6d4e3629788c35c31f7e530287d6147b549bb7a265bd6708bb281134429e2c`. El registro no da SHA para `dict_url`, pero la URL fijada en `model_assets.py` coincide con la URL oficial de `latin_PP-OCRv3_rec_mobile`; el orden de 185 caracteres coincide con la metadata de vocabulario del ONNX.
- El aviso de licencias oficial clasifica los modelos registrados bajo Apache-2.0, atribuye los pesos a los titulares upstream de PaddleOCR/Baidu y exige conservar avisos de atribución: [RapidOCR Model License and Attribution](https://rapidai.github.io/RapidOCRDocs/main/en/model_licenses/). El aviso aclara que los diccionarios son recursos distintos a los pesos y tienen sus propios términos; el expediente atribuye este diccionario a PaddleOCR y enlaza su [licencia upstream](https://github.com/PaddlePaddle/PaddleOCR/blob/main/LICENSE). Recomiendo conservar esta distinción al distribuir los assets.

### Provisionador, confinamiento y ejecución offline

- El provisionador fija URL/versiones permitidas, escribe los parciales `.part` bajo `data/models/ocr/`, verifica hash antes de publicación atómica y limpia el parcial ante error. Las rutas se resuelven bajo la raíz del proyecto y se rechaza escape por symlink/ruta; la suite incluye fallo cerrado por asset ausente, hash inválido y runtime que debe fallar si intenta llamar a `urlopen`.
- Verifiqué localmente ambos hashes y que los assets sean ignorados por `.gitignore`. `ensure_latin_model`/`ensure_latin_dictionary` solo leen/verifican archivos locales; no hacen requests. El adaptador llama al provisionador solo en la primera inferencia y pasa rutas locales explícitas a RapidOCR. Así, el runtime permanece offline; la conexión queda en el comando explícito de provisión aprobado por G-8.
- Nota de endurecimiento no bloqueante: `_copy_verified_download` lee hasta EOF antes de comparar el hash y no fija un máximo de bytes recibidos. El hash impide publicar un artefacto distinto, pero un servidor/CDN erróneo podría consumir disco antes del rechazo. Recomiendo limitar tamaños por artefacto (modelo ~9 MB, diccionario ~0.5 KB) durante la copia.
- La escritura local fue confinada en `data/models/ocr/`; `git check-ignore` confirmó ambos artefactos ignorados. No encontré ruta del host en el reporte/evidencia revisados.

### Runtime y A-02

- Import y `/api/v1/health` siguen sin importar `rapidocr_onnxruntime` en el subprocess de verificación; OCR inicializa modelo/diccionario al primer uso.
- `upload_document` ejecuta `storage.read` y `LocalOcrAdapter.extract_text` mediante `starlette.concurrency.run_in_threadpool`; A-02 queda **remediado en el árbol revisado**.
- `uv audit --project backend --locked`: 60 resueltos, 59 auditados, cero vulnerabilidades conocidas/estados adversos (uv emite su advertencia de comando experimental).
- Suite posterior a la ampliación G-8: global 192 passed, 3 skipped, 0 failed; suite F02 focal 87 passed, 2 skipped, 0 failed; provisionador 8 passed. Evidencias de Developer/Tester están en `reports/implementation/F02/evidence/`.
- `check-hygiene.py`: 0 hallazgos, P4=0 después de este addendum.

### Reproducción requerida A-01

Con el modelo/diccionario autorizados y el fixture sintético exacto `Suiza Labs: atención, niño y factura` en PNG (1200×240, Pillow), ejecuté OCR real en CPU. Salida: `Suiza Labs atencitn, nitlo y factura`. El probe de mayor resolución documentado por Developer recupera `atención`, pero produce `nino` en lugar de `niño`; el diccionario contiene `ñ`, así que es una limitación de reconocimiento del modelo/preproceso y no ausencia del carácter en el vocabulario. La prueba de Tester también muestra la `ñ` perdida. Inglés (`Invoice: payment due July 15`) se reconoce en el fixture sencillo.

Por la instrucción de reauditoría, **A-01 permanece abierto y el dictamen continúa NO-PASSED**. El modelo ofrece reconocimiento Latin/English declarado por el registro, pero el criterio concreto de español con `ñ` no se satisface de forma verificable. No se acepta como riesgo ni se cierra con la suite verde.

## Addendum de auditoría — límites de bytes del provisionador (2026-11-22)

Estado del hallazgo de descarga no acotada: **CERRADO** para escritura a disco; A-01 se mantiene **NO-PASSED**.

### TDD y límite efectivo

- Revisé la iteración RED en `F02-T03-latin-size-limit-red.txt`: los casos parametrizados de modelo y diccionario fallaban porque el flujo llegaba a la comparación SHA y no rechazaba por longitud máxima. El nombre del error esperado fue `download exceeds maximum size`.
- Revisé GREEN en `F02-T03-latin-size-limit-green.txt`: los mismos dos casos pasan; se valida que el asset no se publique y que el `.part` se limpie. La suite del provisionador queda en 10 passed (`F02-T03-latin-size-limit-suite.txt`).
- El writer ahora limita los bytes persistidos a 20 MiB para el modelo y 64 KiB para el diccionario; verifica el tamaño del siguiente bloque antes de escribirlo. El flujo aborta y limpia el parcial al superar el límite. El buffer de cada llamada `read` queda acotado a 1 MiB, por lo que una sola lectura puede exceder el remanente hasta ese tamaño antes del rechazo, pero no se sigue transfiriendo/escribiendo el cuerpo ni se publica un archivo mayor al máximo. El riesgo anterior de consumo ilimitado de disco ya no se reproduce.

### Verificaciones posteriores

- SHA-256 local confirmado: modelo `e9d7a33667e8aaa702862975186adf2012e3f390cc0f9422865957125f8071cf` (8,978,191 bytes); diccionario `8e6d4e3629788c35c31f7e530287d6147b549bb7a265bd6708bb281134429e2c` (468 bytes). `ensure_latin_model` y `ensure_latin_dictionary` pasan sin acceso de red; la prueba del provisionador reemplaza `urlopen` por fallo para el runtime offline. Origen/hash/licencia/atribución se verificaron en el addendum anterior y siguen iguales.
- `uv audit --project backend --locked`: 60 resueltos, 59 auditados, cero vulnerabilidades conocidas o estados adversos.
- Reejecuté el fixture en memoria con el modelo y diccionario actuales: `Suiza Labs atencitn, nitlo y factura`; A-01 continúa abierto por pérdida de `ñ` (y fallos adicionales de OCR en esta muestra). La suite del código no anula este resultado funcional.
- `check-hygiene.py`: 0 hallazgos, P4=0 después de este append. No quedaron procesos `python`, `uv` ni `pytest` de esta reauditoría.

Por tanto cierro el hallazgo LOW de descarga sin límite de escritura. Mantengo el dictamen global **NO-PASSED** hasta resolver A-01; no se declara riesgo aceptado.

## Addendum de reauditoría — PP-OCRv6 y cierre técnico de A-01 — 2026-11-22

**Estado:** A-01 REMEDIADO en el árbol auditado. Conclusión: READY_WITH_CONCERNS limitada a la cobertura de fixtures sintéticos; no sustituye el dictamen del Tester.

### Hallazgo A-01 — OCR español con tildes y `ñ`

- **Severidad:** MEDIUM (hallazgo original).
- **Evidencia:** REPRODUCED — el Tester independiente informó OCR exacto de `Suiza Labs: atención, niño y factura` en PNG y PDF escaneado, y `Invoice: payment due July 15` en ambos formatos. Sus evidencias focales y globales registran 97 passed/2 skipped y 202 passed/3 skipped respectivamente, sin fallos. La inferencia offline bloqueó conexiones socket/DNS y `urlopen`.
- **Cobertura:** SUFFICIENT para el criterio de fixture sintético CA-07; LIMITED para variaciones de calidad, tipografías, resoluciones y documentos reales, que no se ejercitaron aquí.
- **Recomendación:** REMEDIATE — el requisito lingüístico del hallazgo se considera satisfecho por la evidencia reproducible de este modelo/configuración. Mantener los fixtures de español e inglés en la suite; ampliar diversidad documental en una fase posterior.
- **Estado:** CERRADO para la causa original (PP-OCRv3 no preservaba `ñ`). No se acepta riesgo.

### Verificación de procedencia, hash y confinamiento

- El registro oficial RapidOCR v3.10.0 da URL y SHA-256 `6f327246b50388f3c176ae304bd95767ea6dc0c9ae92153ef8cbe210b3c14884` para `PP-OCRv6_rec_small.onnx`; el cálculo local coincide. El modelo está bajo `data/models/ocr/` y `git check-ignore` lo confirma ignorado. Registro: https://github.com/RapidAI/RapidOCR/blob/main/python/rapidocr/default_models.yaml .
- RapidOCR clasifica sus modelos registrados como Apache-2.0 y atribuye los pesos a PaddleOCR/Baidu: https://rapidai.github.io/RapidOCRDocs/main/en/model_licenses/ .
- El diccionario correspondiente se descarga desde el `dict_url` oficial del registro y su SHA-256 local fijado (`b5f2bfe2bdd9448429e3e82b51c789775d9b42f2403d082b00662eb77e401c5d`) coincide con el archivo. El aviso de RapidOCR excluye expresamente `dict_url` de su declaración de licencia; el reporte/código atribuyen el recurso a PaddleOCR y remiten a su licencia upstream. No atribuyo aquí una licencia standalone adicional más allá de esa evidencia: https://github.com/PaddlePaddle/PaddleOCR/blob/main/LICENSE .
- Se usan el `rapidocr-onnxruntime` y detector/clasificador ya instalados; no se instaló otro runtime ni se aprovisionaron otros modelos. El path de reconocimiento y vocabulario se pasa explícitamente. La prueba de red bloqueada y la configuración lazy observada corroboran el uso local offline una vez aprovisionados los recursos.
- `uv audit --project backend --locked`: 60 resueltos, 59 auditados, 0 vulnerabilidades conocidas y 0 estados adversos; solo quedó la advertencia de que `uv audit` es experimental.
- `check-hygiene.py`: 0 hallazgos (P4=0), tras normalizar evidencia final del Tester. Los dos artefactos v6 continúan ignorados por Git.

### Observaciones

No detecté uso de GPU, Docker, API externa ni descarga durante inferencia. La recomendación LOW A-02 sigue remediada: la ruta de ingesta ejecuta lectura/OCR mediante `run_in_threadpool`. La evidencia de exactitud es sintética; por sí sola no garantiza igual calidad en documentos capturados en condiciones variables. No revisé ni reemplacé el veredicto funcional independiente del Tester.
