# Paquete `P-05-IMP23` — Remediación integral de la instalación limpia (`H-01`..`H-09`): modelos OCR + FastEmbed, errores `503`, lanzador silencioso y cierre `v1.0.3`

**Proyecto:** DocLenz (`projects/portfolio/doclenz/`)  
**Fecha:** `2026-12-17` · **Base:** `HEAD d8892c9` (`IMP23-AUDIT` completada)  
**Origen:** Auditoría integral de la instalación limpia (`reports/audits/IMP23/IMP23-clean-install-audit.md`) — cierra el 100 % de los hallazgos `CRÍTICA`, `ALTA` y `MEDIA` (`H-01`..`H-07`) más los 2 hallazgos `BAJA` del instalador (`H-08`..`H-09`).  
**Harness ejecutor:** OpenCode Harness (`architect` orquestando `developer`, `designer`, `auditor` y `tester` independientes).

---

## 1. Matriz de remediación (`H-01`..`H-09` → `CA-01`..`CA-05`)

| CA | Hallazgos cerrados | Resultado verificable |
|---|---|---|
| `CA-01` | `H-01`, `H-05` | **Provisión automática y confinada de modelos OCR + FastEmbed:** `install-doclenz.ps1` y `apply-update.ps1` aprovisionan automáticamente `PP-OCRv6_rec_small.onnx` + `ppocrv6_dict.txt` (`python -m app.adapters.ocr.model_assets`) en `<destino>` (`data/models/ocr/`) y el modelo de embeddings `FastEmbed` en `<destino>` (`data/models/embeddings/`) (`FASTEMBED_CACHE_PATH` configurado en `.env` y usado por `fastembed_adapter.py`). En runtime normal tras instalar: 0 descargas sorpresa de 252 MB, 0 bloqueos de 43 s, y `query_service.py` captura fallos semánticos degradando limpiamente a léxico sin `500`. |
| `CA-02` | `H-02`, `H-03` | **Manejo explícito de `ModelProvisionError` → `503 OCR_MODEL_UNAVAILABLE`:** en `ingestion/routes.py`, `folder_import.py` y `evals/harness.py` (y rutas de Evals), `ModelProvisionError` nunca se disfraza de `422 UNREADABLE_RECEIPT` («Archivo ilegible») ni de `500 Internal Server Error`; devuelve `503 {"code": "OCR_MODEL_UNAVAILABLE"}` y la UI muestra un mensaje claro ES/EN. |
| `CA-03` | `H-04`, `H-07` | **Lanzador 100 % silencioso (0 ventanas de terminal) + «Detener DocLenz»:** nuevo `tools/dist/Iniciar-DocLenz.vbs` + `Iniciar-DocLenz.bat` con `-WindowStyle Hidden` y logs en `<destino>` (`data/logs/doclenz.log`) (rotación/límite ~5 MB); nuevo `tools/dist/Detener-DocLenz.bat` confinado a `<destino>` (`backend/.venv/`); accesos directos «DocLenz» (Escritorio y Menú Inicio) apuntando a `wscript.exe` + `.vbs` y «Detener DocLenz» en Menú Inicio; `apply-update.ps1` migra accesos directos existentes y relanza silenciosamente (`--no-browser`). Whitelists sincronizadas en `build-release.py`, `updater.py`, `install-doclenz.ps1` y `apply-update.ps1`. |
| `CA-04` | `H-06`, `H-08`, `H-09` | **Sincronía de versión `1.0.3`, endurecimiento de instalador y `README-INSTALACION.txt`:** `VERSION`, `backend/pyproject.toml`, `backend/uv.lock`, `frontend/package.json` y fallback de build del `Footer` sincronizados a `1.0.3`; validador de payload en `install-doclenz.ps1` alineado con la whitelist exacta/prefijos de `updater.py`; `README-INSTALACION.txt` actualizado (modelos locales, logs, lanzador silencioso, «Detener DocLenz»). |
| `CA-05` | Verificación en limpio + paquetes `v1.0.3` | Prueba automatizada en copia limpia aislada verificando: arranque/parada silenciosos, provisión OCR + FastEmbed, carga de imagen `.jpg`/`.png` de boleta (`201 Created`, sin «Archivo ilegible»), búsqueda híbrida sin descarga en runtime, `POST /api/v1/evals/runs` (`200`/`201`, sin `500`), y actualización `managed=True` `1.0.2 → 1.0.3`. Paquetes reales generados en `dist-releases/` (no versionado): `doclenz-update-v1.0.3.zip` y `doclenz-installer-v1.0.3.zip`. |

**Diferidos `BAJA` no bloqueantes (sin `G-10`):** `H-10` (pinning patch de Python 3.12), `H-11` (`key={receiptSyncKey}` en visor) y `H-12` (campos extra en `FolderImportSuccessItem`).

---

## 2. Especificación técnica detallada

### `CA-01` — Provisión automática de modelos OCR (`PP-OCRv6`) y Embeddings (`FastEmbed`) + degradación segura en `/query`
- **Embeddings confinados (`backend/app/adapters/embeddings/fastembed_adapter.py` + provisión CLI):**
  - Asegurar que `fastembed_adapter.py` respete `FASTEMBED_CACHE_PATH` (o `data/models/embeddings` bajo `<app_root>` por defecto cuando no esté fijado) para que el caché viva dentro de `<destino>` (`data/models/embeddings`) y nunca ensucie perfiles globales.
  - Exponer un entrypoint idempotente `python -m app.adapters.embeddings.model_assets` (o comando equivalente) que descargue/verifique el modelo FastEmbed en `data/models/embeddings` bajo `<app_root>` durante la instalación/actualización (respetando `HF_HUB_OFFLINE` en tests).
  - En `backend/app/modules/search/query_service.py`: capturar cualquier fallo del adaptador de embeddings degradando limpiamente a búsqueda léxica (0 `500`, 0 bloqueo) igual que `search/service.py`.
- **Instalador y actualizador (`tools/dist/install-doclenz.ps1` y `tools/dist/apply-update.ps1`):**
  - En `install-doclenz.ps1`:
    - Añadir `FASTEMBED_CACHE_PATH` apuntando a `<forwardRoot>` (`data/models/embeddings`) al `.env` generado.
    - Tras `alembic upgrade head` (antes del bootstrap de admin), ejecutar:
      1. `& $venvPython -m app.adapters.ocr.model_assets` (obligatorio, aborta si falla).
      2. `& $venvPython -m app.adapters.embeddings.model_assets` (precalienta el caché de FastEmbed en `data/models/embeddings`; si falla por red temporal, avisar claramente sin romper el OCR).
  - En `apply-update.ps1`:
    - Tras `alembic upgrade head`, comprobar si faltan `data/models/ocr/PP-OCRv6_rec_small.onnx` o `ppocrv6_dict.txt` y ejecutar `& $venvPython -m app.adapters.ocr.model_assets` (así la instalación actual `v1.0.2` se cura automáticamente al actualizar a `v1.0.3`!).
    - Comprobar si falta el caché en `data/models/embeddings` (añadiendo `FASTEMBED_CACHE_PATH` a `.env` solo si no existe) y ejecutar `& $venvPython -m app.adapters.embeddings.model_assets` sin bloquear/revertir si no hubiera red.

### `CA-02` — `ModelProvisionError` → `503 OCR_MODEL_UNAVAILABLE` (Ingesta + Evals + Frontend)
- **Backend:**
  - `backend/app/modules/ingestion/routes.py` (carga individual y re-extracción) y `backend/app/modules/ingestion/folder_import.py`: capturar `ModelProvisionError` **antes** del `except Exception` genérico y lanzar `HTTPException(status_code=503, detail={"code": "OCR_MODEL_UNAVAILABLE"})` (o reason explícita en lote sin etiquetar el archivo como corrupto/no comprobante).
  - `backend/app/modules/evals/harness.py` y `routes.py`: capturar `ModelProvisionError` devolviendo `HTTPException(status_code=503, detail={"code": "OCR_MODEL_UNAVAILABLE"})` en vez de `500 Internal Server Error`.
  - Nunca exponer rutas internas ni `str(exc)` en la respuesta JSON.
- **Frontend:**
  - Añadir traducción ES/EN para `OCR_MODEL_UNAVAILABLE` en `dictionaries.ts` y mapearlo en carga individual, importación de carpeta, visor (re-extracción) y `EvalsView.tsx` con mensaje accionable («El motor OCR local no está disponible. Reinstala o actualiza DocLenz para aprovisionar los modelos.»).

### `CA-03` — Lanzador silencioso (`Iniciar-DocLenz.vbs`) + `Detener-DocLenz.bat` + logs
- **Nuevo `tools/dist/Iniciar-DocLenz.vbs`:** lanza `Iniciar-DocLenz.bat` con ventana oculta (`0`, sin consola negra), reenviando argumentos (`--no-browser`).
- **`tools/dist/Iniciar-DocLenz.bat`:** arranca `uvicorn` con `-WindowStyle Hidden` y redirige stdout/stderr a `data/logs/doclenz.log` bajo `<AppRoot>` (creando `data/logs` y truncando/rotando si supera 5 MB). Mantiene `--no-browser` y `DOCLENZ_PORT` (8000).
- **Nuevo `tools/dist/Detener-DocLenz.bat`:** detiene únicamente procesos `python.exe` cuyo ejecutable resida dentro de `backend/.venv/` bajo `<AppRoot>` (nunca procesos ajenos).
- **Accesos directos (`install-doclenz.ps1` y `apply-update.ps1`):**
  - Escritorio y Menú Inicio: «DocLenz» apunta a `wscript.exe` con `wscript.exe` con `<destino>` + `tools/dist/Iniciar-DocLenz.vbs`.
  - Menú Inicio (`DocLenz`): «Detener DocLenz» apunta a `<destino>` + `tools/dist/Detener-DocLenz.bat`.
  - `apply-update.ps1` actualiza accesos directos existentes (migrando `v1.0.2 → v1.0.3` al lanzador silencioso) y relanza sin mostrar consola (`--no-browser`).
- **Whitelists sincronizadas:** añadir `tools/dist/Iniciar-DocLenz.vbs` y `tools/dist/Detener-DocLenz.bat` a `build-release.py`, `updater.py`, `install-doclenz.ps1` y `apply-update.ps1`.

### `CA-04` — Sincronía `1.0.3`, whitelist en `install-doclenz.ps1` (`H-08`) y `README-INSTALACION.txt` (`H-09`)
- Sincronizar versión **`1.0.3`** en `VERSION`, `backend/pyproject.toml`, `backend/uv.lock` (`uv lock --check` = 0), `frontend/package.json` y fallback del `Footer` (inyectado desde `package.json` en `vite.config.ts` o constante sincronizada, sin `1.0.0` hardcodeado).
- Endurecer `Assert-SafePayloadRelativePath` en `tools/dist/install-doclenz.ps1` para aplicar la misma whitelist exacta/prefijos que `updater.py` y `apply-update.ps1` (`H-08`).
- Actualizar `README-INSTALACION.txt` en `build-release.py` describiendo: aprovisionamiento automático de modelos OCR y búsqueda local, inicio silencioso sin consola, logs en `data/logs/doclenz.log` y «Detener DocLenz» (`H-09`).

---

## 3. Plan de tareas (`IMP23-T01`..`IMP23-T03`)

1. **`IMP23-T01` (Developer — Backend + Instalador/Actualizador + Empaquetador + Bump `1.0.3`):**
   - `CA-01`, `CA-02`, `CA-03`, `CA-04` en backend, `tools/dist/` y `build-release.py`; regenerar OpenAPI/TS (`0` drift, guardia `4/4`) si hay cambios de contrato.
   - TDD (RED → GREEN): `503 OCR_MODEL_UNAVAILABLE` en ingesta y Evals sin modelos; degradación semántica en `/query`; provisión `model_assets` OCR + FastEmbed; arranque/parada silenciosos; prueba `managed=True` Windows actualizada `1.0.2 → 1.0.3`.
2. **`IMP23-T02` (Designer + Developer — Frontend):**
   - Mensajes ES/EN para `OCR_MODEL_UNAVAILABLE` en carga individual, lote, visor y Evals; fallback de versión del `Footer` sincronizado a `1.0.3`. Pruebas unitarias frontend.
3. **`IMP23-T03` (Auditor + Tester independientes + Gate E2E + Paquetes `v1.0.3` + Cierre):**
   - Auditoría independiente (`reports/audits/IMP23/IMP23-auditor.md`): 0 CRITICAL/HIGH/MEDIUM (seguridad de `.vbs`/`.bat`/`.ps1`, whitelist de `install-doclenz.ps1`, confinamiento de `Detener-DocLenz.bat`, provisión SHA-256 OCR + FastEmbed, `503` sin fuga de rutas).
   - Tester independiente con Playwright CLI real (0 muletas) sobre copia limpia aislada + Gate E2E Human-Like 100 % `PASSED` (`0` `pageerror`, `0` HTTP 5xx).
   - Generar en `dist-releases/` (no versionado): `doclenz-update-v1.0.3.zip` y `doclenz-installer-v1.0.3.zip`, reportando tamaños y SHA-256 en `reports/verification/P05-IMP23-architect.md` con guía directa para que Lino actualice su instalación limpia (`v1.0.2 → v1.0.3`).

---

## 4. Restricciones y gates obligatorios

- **No tocar la instalación real del usuario en disco `C:`** (solo lectura si se requiriera; todas las pruebas sobre copias temporales aisladas que se eliminan al terminar).
- **`temporary/` y `tests/.tmp/` ausentes al cierre.**
- **`G-12` CERRADO:** prohibido configurar remoto o ejecutar `git push`.
- **Sin Docker (`G-7`), sin APIs LLM reales (`G-5`), 100 % datos sintéticos.**
- **`check-hygiene.py = 0 (P4 = 0)`**, `0` listeners al cierre, `dist-releases/` no versionado.
