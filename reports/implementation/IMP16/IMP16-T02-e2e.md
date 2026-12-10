# IMP16-T02 — Gate E2E Human-Like: Login dividido, duplicados individuales, ruta con picker y fix de lote

- **Bloque:** `P-05-IMP16` · **Tarea:** `IMP16-T02` · **Riesgo:** 2
- **Base:** `HEAD 72cd552` (frontend `72cd552` + backend `3b74d98`) · **Fecha:** `2026-12-09`
- **Alcance modificado:** exclusivamente `tests/e2e/` — 0 cambios en `backend/`, `frontend/`, contratos, dependencias, `STATE.md` ni `docs/sdd/tasks.md`
- **G-11 estricto:** `temporary/` no fue leído, modificado ni eliminado; todo el material efímero vive en el workdir de `tests/.tmp` que gestiona el runtime
- **P4 = 0:** sin rutas del host, sin secretos y sin datos reales en arnés, reporte ni evidencias
- **Dictamen del Gate:** **CONFORME / PASSED — 93/93 nodos** · `0 pageerror` · `0 HTTP 5xx`

## 1. Ejecución

```text
DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP16/evidence
DOCLENZ_E2E_EVIDENCE_STEM=IMP16-T02-e2e
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
```

- Navegador real `msedge` headless sobre **Uvicorn** y **Vite** reales con SQLite aislada.
- `0` mocks de API, `0` `page.route` funcional, `0` `continue-on-failure` artificial, `0` clics forzados.
- Duración: **571.83 s**; `93` nodos: **92 escenarios + `test_e2e_screenshots`**.
- Resultado: `93 passed, 0 failed` en `571.83 s (0:09:31)`.

## 2. Escenario nuevo `S88` — `CA-01` Login en 2 columnas — **PASSED** (`6.45 s`)

- **1440×900 Claro:** `.login-split` con 2 columnas iguales (**492 px / 492 px**, gap 56 px), hero a la izquierda y tarjeta a la derecha.
- Hero real: `data-hero-state="image"`, `/login-hero.png` con `naturalWidth=1152`, `naturalHeight=864` y SVG de respaldo montado.
- Copy ES: titular «Tus comprobantes SUNAT…», resumen y **3 puntos**; copy EN: «Your SUNAT receipts…» y **3 puntos**.
- Tarjeta «Iniciar sesión» funcional: login real con admin → redirección al Inicio y topbar visible.
- **1440×900 Oscuro:** 2 columnas, tema `dark`, **0 overflow**, 0 imágenes rotas.
- **360×800 Claro y Oscuro:** 1 columna apilada (hero arriba, tarjeta abajo), **0 overflow**, 3 puntos visibles.
- **Fallback controlado:** se bloquea solo el asset `/login-hero.png`; React retira el `<img>`, conserva el SVG (`data-hero-state="fallback"`), el título y la tarjeta, y **0 imágenes rotas** (`naturalWidth=0`).
- Capturas: `IMP16-T02-e2e-login-{light,dark}-{1440,360}.png` y `IMP16-T02-e2e-login-fallback-1440.png`.

## 3. Escenario nuevo `S89` — `CA-02` Duplicado individual — **PASSED** (`10.81 s`)

Fixtures 100 % sintéticos generados en el workdir con números únicos `F016-00090001..3`.

- **`Conservar ambos` (admin):** un confirmado existente y una subida individual del mismo PDF abren el visor borrador con `[data-testid="viewer-duplicate"]`, badge «Posible duplicado», número y total del existente, y solo `Conservar ambos` / `Reemplazar anterior`.
- Sin decisión, `Guardar` está `disabled`, con `aria-describedby` y el aviso «Elige Conservar ambos o Reemplazar anterior…».
- Al elegir `Conservar ambos` (`aria-pressed="true"`) se habilita `Guardar`; el guardado confirma el nuevo y el existente sigue **200 / confirmed**.
- **`Reemplazar anterior` (admin):** se captura el flujo real: un `PATCH /api/v1/documents/{id}/receipt` con `keep_draft=true` y un `POST /api/v1/documents/confirm-batch` con `document_ids=[nuevo]` y `replace_pairs=[{document_id, replace_document_id}]`.
- Tras el reemplazo el anterior responde **404**, el nuevo queda **confirmed** y aparece `viewer-duplicate-replaced` («Comprobante guardado y anterior reemplazado.»).
- **RBAC `user`:** con un existente ajeno, `Reemplazar anterior` está deshabilitado y muestra «Sin permiso para reemplazar un comprobante de otro usuario.»; `Conservar ambos` sigue habilitado, `Guardar` bloqueado y la API `check-duplicates` devuelve `can_replace=false`.
- Teardown: todos los documentos eliminados y total restaurado.

## 4. Escenario nuevo `S90` — `CA-03` Ruta de almacenamiento — **PASSED** (`2.83 s`)

- `#settings-storage-path` es `readOnly=true`, `aria-readonly="true"`, clase `input-readonly`; el valor solo se cambia con el picker.
- Existe `[data-testid="settings-storage-change"]` con texto **`Cambiar`** y habilitado.
- Con `DOCLENZ_DISABLE_NATIVE_PICKER=1`, al pulsar se muestra `[data-testid="settings-storage-unsupported"]`: «El selector nativo de carpetas requiere un entorno gráfico local. En modo headless la ruta no puede cambiarse desde aquí.».
- No se abre diálogo, la ruta y la cuota no cambian, el campo sigue `readOnly` y **0 PATCH** a `/api/v1/settings/system`.
- Verificación API directa: `POST /api/v1/system/pick-folder` → `{"supported": false, "cancelled": false, "folder_path": null}`.
- **Límite documentado:** el flujo nativo con selección de carpeta y confirmación explícita requiere escritorio local y queda para validación manual de Lino.

## 5. Escenario nuevo `S91` — `CA-04` «Editar en lote» — **PASSED** (`5.31 s`)

- Búsqueda real con token sintético, selección de 2 comprobantes y apertura de `Editar en lote`.
- Se aplica `issuer_name`: **1 solo** `POST /api/v1/receipts/bulk-update` con `document_ids` no vacío y exactamente los 2 ids seleccionados.
- Se muestra «2 comprobantes actualizados.», sin `bulk-error` simultáneo.
- Tras el éxito, `Aplicar` queda **deshabilitado**; un clic forzado por DOM **no envía** un segundo POST ni una lista `[]`.
- Modificar un campo vuelve a habilitar `Aplicar`; `Cerrar` desmonta el diálogo y limpia resultado/error (reabrir no muestra residuos).
- La consulta conserva el token y los resultados se refrescan con el nuevo emisor; verificación API de ambos comprobantes.
- Teardown: documentos eliminados y total restaurado.

## 6. Estabilización del arnés

| Punto | Cambio |
|---|---|
| `S39` miniaturas | La descarga del blob de miniatura es asíncrona; se espera la primera `.import-review-thumb` visible antes de contar, sin relajar la aserción. |
| Helpers IMP16 | `_login_layout`, `_wait_login_hero`, `_upload_file_via_ui`, `_synthetic_single_factura_pdf` y `_assert_viewer_duplicate_alert` reutilizan el flujo real y no simulan respuestas. |
| Fallback Login | Único bloqueo de asset permitido por el criterio; no se intercepta ninguna API ni se altera el producto. |

## 7. Consola, red y teardown

- `page_errors`: **0** · `HTTP 5xx`: **0**.
- `network_events` (129): `401` × 121, `422` × 3, `404` × 3, `415` × 2 — todas esperadas por autenticación y rechazos.
- `console_events` (130): solo avisos del navegador por esas respuestas y por el asset bloqueado del fallback; ningún `console.error` propio.
- `port 8000: 0 listeners` · `port 5173: 0 listeners` · `workdir removed: yes`.
- `docs/images/` restaurado con `git checkout -- docs/images`; capturas ajenas de `IMP13` restauradas.
- `temporary/` **intacto** (G-11; no se tocó ni se ejecutó `Remove-Item`); `.pi/` local no versionado.
- `check-hygiene.py = 0 (P4 = 0)`; salida de pytest normalizada a `<PROJECT_ROOT>`.

## 8. Incidencias de estabilidad (append-only)

| ID | Fecha | Severidad | Contexto | Causa | Solución | Verificación | Límites |
|---|---|---|---|---|---|---|---|
| `IMP16-T02-I01` | 2026-12-09 | Baja | `S39` falló una vez con «falta al menos una miniatura» | El blob de la miniatura aún no había llegado cuando se contaba | Espera explícita a la primera miniatura visible; sin mover el umbral | Gate final 93/93 | Solo timing del arnés; no toca producto |
| `IMP16-T02-I02` | 2026-12-09 | Info | Una corrida intermedia registró `S58` 500 `DOCUMENT_PERSISTENCE_FAILED` y `S78`/`S84` 409 de respaldo | No reproducible en aislamiento ni en las corridas 2 y 4; probable contención transitoria de archivos/SQLite en Windows | Sin cambios de producto; se repitió el Gate exacto | `S58`, `S78`, `S84` pasan aislados y en el Gate final 93/93 | No se observó defecto funcional reproducible |

## 9. Evidencias (`reports/implementation/IMP16/evidence/`)

- `IMP16-T02-e2e-results.json` / `.txt` — 92 escenarios + `S30`, con detalle de `S88`..`S91`.
- `IMP16-T02-e2e-console.json` / `.txt` — consola, `pageerror`, red y teardown.
- `IMP16-T02-e2e-pytest.txt` — salida completa normalizada.
- `IMP16-T02-e2e-green.txt` — resumen GREEN.
- `IMP16-T02-e2e-login-light-1440.png`, `IMP16-T02-e2e-login-dark-1440.png`, `IMP16-T02-e2e-login-light-360.png`, `IMP16-T02-e2e-login-dark-360.png`, `IMP16-T02-e2e-login-fallback-1440.png`.
- `IMP5-T04-dev-bootstrap.json` / `.txt` — sonda real de `S29` (nombre histórico conservado).

## 10. Conclusión

`IMP16-T02` **CONFORME / PASSED**: el Login se divide en dos columnas equilibradas con hero real y fallback sin imagen rota, copy ES/EN y tarjeta funcional, con 360 px apilado y sin overflow en ambos temas. La carga individual detecta duplicados contra la Biblioteca, bloquea `Guardar` sin decisión y permite `Conservar ambos` o un reemplazo atómico con RBAC. La ruta de almacenamiento es de solo lectura y `Cambiar` degrada con aviso claro en headless sin habilitar escritura ni PATCH. «Editar en lote» usa el snapshot de ids, no reenvía `[]`, mantiene error y éxito excluyentes, refresca la búsqueda y cierra limpio. Gate **93/93**, `0 pageerror`, `0 HTTP 5xx`, higiene 0 y `temporary/` intacto.

---

## 11. Loop 1 — `M01` tupla editada y `L01` consulta caída

- **Base bajo prueba:** `HEAD c472abe` (`fix(IMP16-T01): detect duplicate with edited receipt tuple`), con los textos y estilos L01 ya presentes en el árbol de trabajo. No se modificó producto en este loop.
- **Alcance modificado:** solo `tests/e2e/battery.py` y este reporte/evidencias.
- **Dictamen:** **CONFORME / PASSED — 93/93 nodos** · `0 pageerror` · `0 HTTP 5xx`.

### 11.1 `S89` ampliado — `M01` tupla local editada — **PASSED** (`14.03 s`)

- Se crea un confirmado sintético con tupla `F016-00090005` y se sube individualmente un borrador `F017-00090004` distinto, sin duplicado inicial.
- En el visor, sin guardar, se editan `#receipt-series` (`F017 → F016`) y `#receipt-correlative` (`00090004 → 00090005`).
- Se espera la petición real `POST /api/v1/documents/check-duplicates` y se verifica que su `candidates` contiene `{document_id, receipt_type: "factura", series: "F016", correlative: "00090005"}` junto a `document_ids: [borrador]`.
- Aparece «Posible duplicado» con el comprobante existente `F016-00090005`; `Guardar` queda bloqueado y el borrador sigue en `review_status=draft` con **0 PATCH** antes de decidir.
- Al resolver con `Conservar ambos`, el PATCH persiste `series=F016` y `correlative=00090005`, el borrador pasa a `confirmed` y el existente sigue `confirmed`.
- Se mantienen intactos los casos previos de `Conservar ambos`, `Reemplazar anterior` con `confirm-batch`/`replace_pairs` y RBAC de `user`.

### 11.2 `L01` consulta caída — cobertura documentada

- No se añadió una simulación forzada de red. Se comprobó que el fallo real disponible (expirar la cookie) deriva en **401 → /login**, por lo que no permite observar el aviso `Reintentar` dentro del visor.
- No se usó `page.route` para inventar un 500/abort de `check-duplicates`; el caso queda documentado como `documented_not_viable_without_forced_network_mock` y la UI de `viewer-duplicate-check-error`, `viewer-duplicate-unknown` y `viewer.duplicates.saveBlockedUnknown` no se fuerza en E2E.
- El gate conserva `0 pageerror` y `0 HTTP 5xx`; no se maquilla el estado de error.

### 11.3 Gate Loop 1, consola y teardown

- Comando exacto: `DOCLENZ_E2E_EVIDENCE_STEM=IMP16-T02-e2e-loop1`; **93/93 PASSED** en **603.63 s** (`92 escenarios + test_e2e_screenshots`).
- Nodos nuevos/afectados: `S89 PASSED (14.03 s)`; `S88`, `S90`, `S91` y los 88 escenarios restantes también `PASSED`.
- `page_errors`: **0** · `HTTP 5xx`: **0** · red: `401 × 121`, `422 × 3`, `404 × 3`, `415 × 2`.
- `port 8000: 0 listeners` · `port 5173: 0 listeners` · `workdir removed: yes`.
- `docs/images/` e `IMP13` restaurados; `temporary/` intacto; `check-hygiene.py = 0 (P4 = 0)`.

### 11.4 Evidencias Loop 1 (`reports/implementation/IMP16/evidence/`)

- `IMP16-T02-e2e-loop1-results.json` / `.txt` — 92 escenarios + `S30`, con el detalle de `edited_tuple`.
- `IMP16-T02-e2e-loop1-console.json` / `.txt` — consola, `pageerror`, red y teardown.
- `IMP16-T02-e2e-loop1-pytest.txt` — salida completa normalizada.
- `IMP16-T02-e2e-loop1-green.txt` — resumen GREEN.
- `IMP16-T02-e2e-loop1-login-{light,dark}-{1440,360}.png` y `IMP16-T02-e2e-loop1-login-fallback-1440.png`.

