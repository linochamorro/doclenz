# F02-T03 — dictamen Tester independiente

Estado: **NO-PASSED**

## Alcance de verificación

Se verificaron CA-07 y CA-08 del paquete `P-02-ingestion-ocr-profiles.md` contra el adaptador local, pruebas unitarias, integración de ingesta, OCR real y evidencia de carga perezosa. El Tester no modificó código productivo.

## Resultados

| Criterio | Dictamen | Evidencia |
|---|---|---|
| CA-07 — extracción, persistencia y FTS5 | **NO-PASSED** | El conjunto focal independiente terminó en 32 passed, 0 failed. PDF digital multipágina, PDF escaneado unitario, PNG, TXT, Markdown, offsets/chunks y consulta FTS5 están cubiertos. Sin embargo, el OCR real no conservó tildes ni `ñ` del fixture español. |
| CA-08 — carga perezosa, arranque y recursos | **PASSED** | Prueba aislada de `/api/v1/health`: 1 passed; el subprocess verifica que `rapidocr_onnxruntime` no se importa al importar la app y consultar health. La medición registrada informa CPU, 3.749 s, working set +61,956,096 bytes, heap máximo 153,819,012 bytes y una página procesada. |
| Regresión backend | **PASSED** | Suite global independiente: 183 passed, 3 skipped, 0 failed; salida en evidencia. |

## Hallazgo que bloquea CA-07

El fixture contiene `Suiza Labs: atención, niño y factura`. Con la fuente escalable portable de Pillow (`ImageFont.load_default`) y dos escalas —48 px en lienzo 1600×260 y 80 px en 2600×440— RapidOCR devolvió en ambos casos `Suiza Labs: atencin, nio y factura`. Una prueba anterior con letra pequeña también perdió caracteres. El sistema reconoce la frase distintiva, pero la evidencia no demuestra el soporte requerido para tildes y `ñ`; las aserciones actuales solo verifican `Suiza`.

Evidencias: `F02-T03-tester-ocr-multires.txt`, `F02-T03-tester-ocr-output.txt` y `F02-T03-tester-ocr-font-probe.txt`.

## Evidencia de ejecución

- `F02-T03-tester-focused.txt`: pruebas focales de OCR e ingesta, 32 passed.
- `F02-T03-tester-global.txt`: backend completo, 183 passed, 3 skipped.
- `F02-T03-health-isolated.txt`: import y health en proceso aislado, 1 passed; RapidOCR permanece sin importar.
- `F02-T03-ocr-metrics.txt`: observación de tiempo, CPU y memoria.
- `F02-T03-red-import.txt`, `F02-T03-red-initial.txt`, `F02-T03-focused-red-regression.txt` y `F02-T03-targeted-red-iteration1.txt`: iteraciones RED preservadas y normalizadas.

Los comandos focal y global se ejecutaron con `--basetemp` dentro de `tests/.tmp/`. El directorio temporal propio fue eliminado; los únicos directorios remanentes observados corresponden a F01-T02, F01-T03 y F01-T04. No quedan procesos Python/uv/pytest propios activos. Los reportes/evidencias revisados no contienen rutas del host (P4=0). En las corridas aparece una advertencia Starlette sobre el uso de `httpx` con `TestClient`; no afectó las pruebas.

## Recomendación de cierre

Mantener T03 en `NO-PASSED` hasta que el modelo/configuración autorizados demuestren OCR verificable de caracteres españoles acentuados y ñ, y la prueba correspondiente afirme esos caracteres explícitamente. Repetir el conjunto focal y la suite global después de la corrección.

---

## Addendum Tester — reverificación tras provisión G-8 (2026-11-22)

Estado final de CA-07: **NO-PASSED**. CA-08: **PASSED**.

### Artefactos y operación offline/lazy

Se inspeccionó el provisionador `backend/app/adapters/ocr/model_assets.py` y el directorio local ignorado `data/models/ocr/`. El modelo y su diccionario oficial están presentes. Los SHA-256 calculados en disco coinciden con los valores fijados en código:

- `latin_PP-OCRv3_rec_mobile.onnx`: `e9d7a33667e8aaa702862975186adf2012e3f390cc0f9422865957125f8071cf`.
- `latin_dict.txt`: `8e6d4e3629788c35c31f7e530287d6147b549bb7a265bd6708bb281134429e2c`.

El probe bloqueó deliberadamente `urlopen` y pudo verificar assets y ejecutar OCR local sin red. La carga RapidOCR continúa perezosa; el test aislado de import + `/api/v1/health` y el módulo de provisión/runtime pasan. La ruta de ingesta despacha lectura y OCR mediante `starlette.concurrency.run_in_threadpool`. El guard pre-render de PDF sobredimensionado pasó: la prueba exige rechazar antes de invocar `get_pixmap`.

### OCR real exacto

Se generaron PNG sintéticos en memoria con fuente escalable Pillow y PDF escaneado que contiene ese PNG. Resultados de la frase exacta `Suiza Labs: atención, niño y factura`:

- PNG español: `Suiza Labs: atencin, nio y factura`.
- PDF escaneado español: `Suiza Labs: atencin, nio y factura`.
- PNG inglés `Invoice: payment due July 15`: `Invoice: payment due July 15`.

El inglés exacto pasa; el español sigue perdiendo la `ó` de `atención` y la `ñ` de `niño`. CA-07 requiere exactitud para esos caracteres, por lo que permanece NO-PASSED pese a que los assets/hashes, extracción no vacía, persistencia, offsets y consulta FTS5 están operativos.

Evidencia reproducible: `F02-T03-tester-final-model-probe.txt`.

### Suites finales independientes

- Focal de modelo/provisión, adapter e integración de ingesta: **43 passed, 0 failed**; incluye salud aislada, FTS5/persistencia y guard pre-render. Ver `F02-T03-tester-final-focal.txt`.
- Backend global: **192 passed, 3 skipped, 0 failed**. Ver `F02-T03-tester-final-global.txt`.
- El warning observado es la advertencia Starlette existente sobre `httpx` con `TestClient`; no produjo fallos.

### P4 y teardown

Las evidencias finales no contienen rutas absolutas del host (P4=0). Se eliminaron únicamente los dos directorios `basetemp` creados por este Tester, tras comprobar que estaban bajo la raíz autorizada. Solo quedan los directorios históricos F01-T02, F01-T03 y F01-T04 en `tests/.tmp/`; no quedan procesos propios `python`, `uv` o `pytest` activos. No se modificó código de producto ni contratos.

## Addendum Tester independiente — PP-OCRv6_rec_small — 2026-11-22

Estado de la re-verificación: **PASSED para CA-07 y CA-08** en el snapshot inspeccionado. El dictamen sustituye el resultado funcional de CA-07 de los addenda v3 previos; el historial NO-PASSED se conserva.

### CA-07 — OCR, páginas, chunks y FTS5: PASSED

- Suite focal ejecutada por Tester: **97 passed, 2 skipped, 0 failed**, 1 advertencia deprecada preexistente de Starlette/httpx; 64.40 s. Salida normalizada: `evidence/F02-T03-v6-tester-focused.txt`.
- Suite backend completa (F00+F01+F02), incluida `test_contract_guard.py`: **202 passed, 3 skipped, 0 failed**, misma advertencia; 131.79 s. Salida: `evidence/F02-T03-v6-tester-global.txt`.
- OCR real ONNX: las pruebas parametrizadas pasan exactamente con `Suiza Labs: atención, niño y factura` y `Invoice: payment due July 15`, tanto en PNG como en PDF escaneado (4 casos). Las aserciones comparan las frases completas, incluidos acentos y `ñ`.
- Operación sin red: una inferencia real pasa con las rutas de conexión socket/DNS y `urlopen` bloqueadas. Los assets locales se verifican por hash; el runtime no descarga.
- La integración verifica páginas/chunks persistidos para PDF digital multipágina y que los fragmentos indexados en FTS5 pueden recuperarse con la frase `Suiza Labs`. El flujo sigue usando OCR perezoso y `run_in_threadpool`.
- SHA-256 medidos en disco: modelo `6f327246b50388f3c176ae304bd95767ea6dc0c9ae92153ef8cbe210b3c14884`; diccionario `b5f2bfe2bdd9448429e3e82b51c789775d9b42f2403d082b00662eb77e401c5d`. `git check-ignore` confirma ambos paths de `data/models/ocr/` ignorados.
- Revisé la procedencia en el registro oficial `default_models.yaml`: el modelo ONNX PP-OCRv6 small está registrado con el hash que coincide con el archivo. El aviso oficial RapidOCR declara Apache-2.0 para los modelos registrados y excluye expresamente los recursos `dict_url` de esa declaración; el informe Developer conserva la distinción y atribución/licencia upstream del diccionario. Referencias: https://github.com/RapidAI/RapidOCR/blob/main/python/rapidocr/default_models.yaml y https://rapidai.github.io/RapidOCRDocs/main/en/model_licenses/.

### CA-08 — Lazy load y recursos: PASSED

- Pasaron el test de importación sin cargar RapidOCR y la prueba aislada de `/api/v1/health` antes de OCR.
- Primera inferencia local observada: **2.685 s**; working set de **51,773,440 bytes** a **153,575,424 bytes** (incremento **101,801,984 bytes**). Muestra única Windows CPU, no benchmark. Evidencia de ejecución resumida: `evidence/F02-T03-v6-tester-summary.txt`.
- Sin GPU, Docker ni API externa. Un probe manual adicional tuvo caracteres no ASCII alterados por la consola PowerShell, así que no se usó como evidencia de exactitud; la exactitud se apoya en las aserciones Unicode ejecutadas por pytest y pasadas.

### Hygiene y teardown del Tester

- Los outputs de pytest se normalizaron a `<PROJECT_ROOT>` inmediatamente después de cada ejecución. `python tools/scripts/check-hygiene.py`: **0 findings, P4=0**.
- Se eliminaron exclusivamente los dos directorios basetemp creados por este Tester tras verificar que estaban bajo `tests/.tmp/` dentro de la raíz autorizada. No se editó código ni pruebas. No se ejecutó Git.

**Veredicto:** `CA-07 PASSED`, `CA-08 PASSED`; para T03 no encontré defectos que impidan el pase. Este reporte cubre T03 y no declara el cierre de F02, que aún depende de T04 y del gate de Auditor A-01 solicitado por CTO.
