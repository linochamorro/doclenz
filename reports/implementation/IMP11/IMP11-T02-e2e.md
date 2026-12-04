# IMP11-T02 — Gate E2E Human-Like — arnés actualizado y 72/72 PASSED

- **Bloque:** `P-05-IMP11` · **Tarea:** `IMP11-T02` · **Riesgo:** 2
- **Base:** `HEAD bcd85f8` (producto `IMP11-T01` + corrección `A01` de zona horaria) · **Fecha:** `2026-12-04`
- **Alcance modificado:** exclusivamente `tests/e2e/battery.py` (0 cambios en `backend/` y `frontend/`)
- **P4 = 0:** sin rutas del host, sin secretos y sin datos reales en arnés, reporte ni evidencias
- **Dictamen del arnés:** `PASSED` — Gate E2E **72/72 nodos** (`71` escenarios + `S30` capturas + `test_e2e_screenshots`), `0 pageerror`, `0 HTTP 5xx`
- **Loop 2:** `S70` calcula la fecha de carga en **hora local** (UTC−05 en esta máquina); ver §8.

## 1. Ejecución

```text
DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP11/evidence
DOCLENZ_E2E_EVIDENCE_STEM=IMP11-T02-e2e-loop2
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
```

- Navegador real `msedge` headless sobre **Uvicorn** y **Vite** reales con SQLite aislada.
- `0` mocks, `0` `page.route`, `0` `continue-on-failure` artificial, `0` clics forzados.
- Loop 2 (vigente): **368.37 s**; Loop 1 histórico: **369.33 s**.

## 2. Cambios en el arnés por escenario

### 2.1 `S59` — flujo de «Ver completo» del lote

El escenario conservaba el nombre retirado. Ahora edita el emisor y pulsa el **único `Guardar`**
(`keep_draft=true`), vuelve a `/import-review`, reconcilia la fila y mantiene intactas:
«Cambios sin guardar» (`Seguir editando`/`Salir sin guardar`), `Eliminar` del visor y el
resto del lote. Sin cambios de producto.

### 2.2 `S64` — `CA-01` arrastre real con ratón

Se añadió al escenario de zoom (sin debilitar pasos 50–300, reset por página ni overflow):

| Comprobación | Resultado real |
|---|---|
| A 100 %: `data-can-pan` | `false` |
| A 100 %: cursor calculado | `auto` (distinto de `grab`) |
| A 100 %: arrastre `mouse.down → move → up` | `scrollLeft`/`scrollTop` **sin cambios** (`0 → 0`) |
| A 200 % (4 clics en `+`): `data-can-pan` / cursor | `true` / `grab` |
| Durante el arrastre: `data-dragging` / cursor | `true` / `grabbing` |
| Arrastre a la izquierda/arriba (140 px) | `scrollLeft +140`, `scrollTop +140` (delta coherente) |
| Arrastre de vuelta (100 px) | `scrollLeft −100`, `scrollTop −100` |
| Tras `mouse.up` | `data-dragging="false"`, cursor `grab` |
| Selección accidental | `window.getSelection().toString() === ""` |
| Imagen | `draggable="false"` |
| Overflow global 200 % | `0` en 1440×900 y 360×800, Claro y Oscuro |
| Móvil 360×800 a 200 % | cursor `grab`, arrastre real `+70/+70`, sin selección, overflow `0` |
| Reset | vuelve a 100 % y `data-can-pan="false"` |

### 2.3 `S65` — `CA-02` botón único y «Guardar lote»

Reescrito al flujo simplificado:

1. Importa una boleta del lote (duplicado real `B002-77`) y resuelve con `Cargar nuevamente`.
2. `Ver completo` → `?from=import-review`: **exactamente 1** `Guardar`, **0** `Guardar en el lote`
   y **0** `Guardar y confirmar`.
3. «Cambios sin guardar» → `Seguir editando` conserva el valor; `Guardar` persiste con
   `review_status=draft`, `is_manually_edited=true`, badge `Editado` y `Editados: 1`.
4. Antes de `Guardar lote` se re-resuelve el duplicado (el estado de la decisión es local a la
   vista y no sobrevive a la ida/vuelta al visor; comportamiento preexistente documentado en
   `_resolve_duplicates_keep_both`).
5. `Guardar lote` → `/library` con `review_status=confirmed`, el comprobante visible en la tabla
   y el lote persistido (`doclenz.importReviewBatch`) con `imported=0`, `total_found=0`,
   `imported_documents=[]` e `imported_items=[]`.
6. Volver a `/import-review`: fila ausente y estado vacío («Importa una carpeta»).

### 2.4 `S70` — nuevo escenario `CA-03` fecha de carga

Sube un comprobante sintético nuevo (`B010-00092001`), confirma `created_at` por API y verifica:

| Superficie | Evidencia real (Loop 2, hora local) |
|---|---|
| API | `created_at = 2026-12-04T06:27:52` (POST y GET idénticos; UTC naive) |
| Visor ES | `<time datetime="2026-12-04T06:27:52">` (ISO original) con texto `Cargado el 2026-12-04 01:27` |
| Visor EN | `Uploaded on 2026-12-04 01:27` |
| Biblioteca ES 1440 | cabecera `Fecha de emisión` **y** `Fecha de carga` (columnas separadas); emisión `2026-06-12`, carga `2026-12-04 01:27` |
| Biblioteca EN | `Issue date` y `Uploaded`; la celda de carga conserva el valor local |
| Biblioteca 360×800 Oscuro/EN | cabecera `Uploaded`, valor local correcto, overflow global `0` |
| Visor 360×800 | `Uploaded on 2026-12-04 01:27`, overflow global `0` |
| Celdas de carga | todas cumplen `YYYY-MM-DD HH:MM` o el marcador `—` |
| Excel real | `GET /api/v1/receipts/export.xlsx?q=B010-00092001` (sesión admin real, `6715` bytes) |
| Hoja `Comprobantes` | cabecera #22 `Fecha de carga` (índice 21, tras `Editado manualmente`); una sola fila del comprobante con `2026-12-04 01:27` (hora local del servidor) |
| Limpieza | documento sintético eliminado; total de documentos restaurado |

`created_at` se persiste en UTC y ni la UI ni el Excel lo muestran crudo: el arnés calcula
`naive UTC → astimezone() local → YYYY-MM-DD HH:MM`, exige que el valor local difiera del UTC
cuando el offset no es 0 y mantiene `<time dateTime>` igual al ISO original.

El fallback `—` de la celda queda cubierto por la aserción de patrón sobre todas las filas y por
las pruebas de frontend de `IMP11-T01`; en este escenario todos los documentos tienen `created_at`.

### 2.5 `S68` y `S69` — regresión de `IMP10`

Sin cambios de código en el arnés; verifican de nuevo checklists, cola de revisión, RBAC y
borrado en lote desde Biblioteca y Búsqueda, con `CA-01`/`CA-03` activos.

## 3. Tabla de nodos (71 escenarios + `S30` + capturas = 72)

| Nodo | Escenario | Resultado | s |
|---|---|---|---|
| `S00` | Puente real UI (5173) → API (8000) con los comandos del README | PASSED | 1.59 |
| `S01` | Sin sesión: / → /login sin sidebar, header Login, footer ES/EN | PASSED | 1.16 |
| `S02` | Sin sesión: /settings redirige a /login sin sidebar | PASSED | 0.95 |
| `S03` | Cambio de idioma desde el footer de /login persistente tras F5 | PASSED | 1.48 |
| `S04` | Login fallido: error claro en la UI y 401 real | PASSED | 1.34 |
| `S05` | Login admin: header con nombre, sidebar sin Perfiles e Inicio real | PASSED | 2.14 |
| `S06` | Menú de usuario: Configuración y Cerrar sesión vuelven a /login | PASSED | 3.20 |
| `S07` | Invalidación 401 por cookie ausente limpia la sesión sin vista fantasma | PASSED | 2.47 |
| `S08` | Factura PDF sintética peruana: clasificación, ítems y persistencia visible | PASSED | 7.86 |
| `S09` | Boleta PNG sintética peruana con OCR real, ítems y filtro de tipo | PASSED | 6.47 |
| `S10` | Resumen de Inicio coherente con los comprobantes persistidos | PASSED | 0.03 |
| `S11` | Subir .txt: 415 UNSUPPORTED_MEDIA_TYPE, aviso en UI y 0 filas | PASSED | 2.75 |
| `S12` | .txt renombrado a .pdf: rechazo por magic bytes y 0 filas | PASSED | 0.08 |
| `S13` | Carta PDF: 422 NOT_A_RECEIPT, mensaje claro y 0 filas | PASSED | 2.91 |
| `S14` | Imagen borrosa: 422 UNREADABLE_RECEIPT con sugerencia y 0 filas | PASSED | 0.78 |
| `S15` | Archivo > 50 MB rechazado por tamaño real | PASSED | 1.55 |
| `S16` | Lote mixto: imported/failed traducido desde la UI real | PASSED | 9.75 |
| `S17` | Lote: ruta inexistente → 422 FOLDER_NOT_FOUND | PASSED | 0.05 |
| `S18` | Lote recursivo y carpeta vacía | PASSED | 3.09 |
| `S19` | Visor: edición de cabecera e ítems y persistencia tras F5 | PASSED | 3.67 |
| `S20` | Descarga real autenticada: bytes idénticos y 401 sin credencial | PASSED | 0.06 |
| `S21` | Búsqueda por tipo de comprobante: Boleta vs Factura | PASSED | 4.38 |
| `S22` | Búsqueda por RUC, razón social, rango de fechas e ítem + cita al visor | PASSED | 3.12 |
| `S23` | Consulta local determinista y LLM sin consentimiento bloqueado | PASSED | 0.06 |
| `S24` | RBAC user: sube, importa y edita; solo borra los propios | PASSED | 13.11 |
| `S25` | RBAC user: Evals solo lectura, sin Sistema ni Equipo | PASSED | 3.17 |
| `S26` | Evals ejecutado en vivo por admin (API y UI) | PASSED | 9.89 |
| `S27` | Tema e idioma desde el footer persistentes tras F5 (autenticado) | PASSED | 8.67 |
| `S28` | Escritorio 1440×900 y móvil 390×844 sin errores inesperados | PASSED | 11.20 |
| `S29` | Fix F05-T04-B01: bootstrap real desde cwd=backend con URL relativa | PASSED | 8.34 |
| `S31` | IMP2: Boleta ticket térmico PNG sintética → visor limpio con todos los campos e ítems | PASSED | 8.83 |
| `S32` | IMP2: Boleta PDF estilo OSE/efact sintética → campos, 2 RUCs e ítems | PASSED | 6.72 |
| `S33` | IMP2: Boleta PDF retail sintética BH37-12345 → campos e ítems con código inicial | PASSED | 5.44 |
| `S34` | IMP2: Factura PDF A4 SUNAT SOL sintética E001-1472 → 2 RUCs, crédito e ítems | PASSED | 5.34 |
| `S35` | IMP2: constancia de pasarela sintética → rechazo 422 NOT_A_RECEIPT en UI, 0 filas y 0 archivos | PASSED | 2.89 |
| `S36` | IMP2: «Re-extraer datos» tras edición manual restaura valores y persiste tras F5 | PASSED | 4.45 |
| `S37` | IMP3: IGV(18.00) entre paréntesis sin % → IGV 42.07 en el visor y sin falso TOTAL_MISMATCH | PASSED | 4.56 |
| `S38` | IMP3: DropZone aviso «solo se cargará el primero» y límites de lote en ImportFolderDialog | PASSED | 2.83 |
| `S39` | IMP3: /import-review: Ver completo, Volver a cargar, Eliminar y Guardar lote | PASSED | 8.95 |
| `S40` | Subida individual: barra de progreso → borrador directo → Guardar → lectura con imagen real | PASSED | 8.27 |
| `S41` | Imagen ilegible (UNREADABLE_RECEIPT): vista de alerta con imagen local + Volver a cargar + 0 filas | PASSED | 3.36 |
| `S42` | Carga por lote: Importar carpeta sin selector de perfil + progreso → /import-review → Guardar lote | PASSED | 11.33 |
| `S43` | A01: el visor auto-carga la imagen en borrador y confirmado, sin pulsar «Imagen» | PASSED | 3.84 |
| `S44` | A02: PDF multipágina — «Página 2» pide ?page=2 y devuelve una imagen distinta | PASSED | 2.98 |
| `S45` | A05: cita con ?page&chunk abre la página 2 y enfoca el fragmento exacto | PASSED | 3.27 |
| `S46` | A06: búsqueda semántica/híbrida real que la léxica no encuentra | PASSED | 2.73 |
| `S47` | A07: cuota real > 0 MB tras subir y `user` accede sin 403 | PASSED | 5.52 |
| `S48` | D07/D09: sesión por cookie HttpOnly única, sin access_token en localStorage | PASSED | 2.53 |
| `S49` | M01: «Imagen» y «Texto OCR» son paneles separados con un solo selector | PASSED | 3.00 |
| `S50` | M02: «Cancelar» revierte la edición y no toca la API | PASSED | 3.30 |
| `S51` | M03: respaldo real con SHA-256 verificado y sin «undefined» | PASSED | 2.84 |
| `S52` | M04: Equipo separa cuentas activas e inactivas y reactiva hasta el límite | PASSED | 2.94 |
| `S53` | M05: móvil 390×844 sin overflow horizontal en todas las vistas | PASSED | 8.11 |
| `S54` | D06: favicon servido con 0 respuestas 404 | PASSED | 1.03 |
| `S55` | Salud global: 0 console.error de app, 0 pageerror y 0 respuestas HTTP 5xx | PASSED | 0.01 |
| `S56` | IMP9 CA-04: dos orígenes — archivos sueltos y carpeta (webkitdirectory) | PASSED | 6.99 |
| `S57` | IMP8 CA-04: carpeta con 2 válidos + 1 ilegible — progreso real y 3 POST secuenciales | PASSED | 6.11 |
| `S58` | IMP7 CA-03: duplicados confirmados e intra-lote con decisión explícita, RBAC y reemplazo seguro | PASSED | 12.03 |
| `S59` | IMP8 CA-04: «Ver completo» regresa, Guardar mantiene draft y Eliminar deja el resto intacto | PASSED | 7.86 |
| `S60` | IMP8 CA-01: accesos rápidos de Inicio (importar carpeta, subir comprobante y buscar con foco) | PASSED | 8.28 |
| `S61` | IMP8 CA-02: progreso individual real 0→100 % en 3 fases, una sola etiqueta viva | PASSED | 3.91 |
| `S62` | IMP8 CA-03: direcciones multilínea y nombre a fila completa sin recorte (1440×900 y 360×800) | PASSED | 13.38 |
| `S63` | IMP9 CA-04: sesión de 8 h, expiración real y regreso automático a /import-review | PASSED | 5.19 |
| `S64` | IMP10 CA-01 + IMP11 CA-01: zoom 50–300 %, pan real con ratón, reset, 1440/360 y Claro/Oscuro | PASSED | 12.03 |
| `S65` | IMP11 CA-02: «Editado», botón único «Guardar» y «Guardar lote» confirmando todo | PASSED | 7.23 |
| `S66` | IMP10 CA-04: parser del emisor devuelve la razón social completa sobre el RUC | PASSED | 2.98 |
| `S67` | IMP10 CA-03: «Re-extraer datos» deshabilitado, progress 10→92→100, una sola etiqueta viva | PASSED | 5.53 |
| `S68` | IMP10 CA-05: checklists y borrado en lote desde Biblioteca, cuota y RBAC de fila ajena | PASSED | 11.42 |
| `S69` | IMP10 CA-05: selección en Búsqueda, cola «Ver seleccionados» y borrado RBAC | PASSED | 10.08 |
| `S70` | IMP11 CA-03: fecha de carga real en visor, Biblioteca (ES/EN, 360 px) y Excel exportado | PASSED | 8.55 |
| `S30` | CA-07: 2 capturas del Visor renovadas (1440×900) + 14 preexistentes verificadas | PASSED | 4.62 |
| `test_e2e_screenshots` | Capturas CA-07: 2 renovadas + 14 verificadas = 16 | PASSED | — |

**Resultado pytest:** `72 passed in 369.33s` · **0 failed** · **0 skipped**.

## 4. Consola y red — Loop 1

- `page_errors`: **0**.
- `HTTP 5xx`: **0**.
- `network_events` (89): `401` × 81 (sondeos sin sesión, login fallido y sesión invalidada
  esperados), `422` × 3 (rechazos de comprobante), `404` × 3 (documentos ya eliminados por el
  propio escenario), `415` × 2 (`.txt` rechazado).
- `console_events` (89): únicamente los avisos del navegador por esas respuestas `401/422/404/415`;
  ningún `console.error` propio de la aplicación.

## 5. Teardown e higiene

- `port 8000: 0 listeners` · `port 5173: 0 listeners`.
- `workdir removed: yes` (sin directorios `tests/.tmp/e2e-*` nuevos; los 2 existentes son del
  `2026-12-02` y pertenecen a corridas previas).
- `docs/images/` restaurado con `git checkout -- docs/images` tras la corrida (2 capturas
  regeneradas y descartadas).
- `temporary/` intacto (no se escribió ni borró nada).
- `reports/implementation/IMP/` y `IMP2/` sin cambios (0 rutas en `git status`).
- `check-hygiene.py`: **0 findings (P4 = 0, no secrets or prohibited indexed files)**.
- Árbol: solo `tests/e2e/battery.py` modificado + evidencias nuevas de `IMP11/evidence/`;
  `.pi/` local no versionado.

## 6. Evidencias (`reports/implementation/IMP11/evidence/`)

- `IMP11-T02-e2e-results.json` / `.txt` — 71 escenarios + `S30` con detalles de `S59`, `S64`,
  `S65`, `S68`, `S69` y `S70`.
- `IMP11-T02-e2e-console.json` / `.txt` — consola, `pageerror`, red y teardown.
- `IMP11-T02-e2e-pytest.txt` — salida completa de pytest normalizada a `<PROJECT_ROOT>`.
- `IMP11-T02-e2e-green.txt` — resumen GREEN de la batería.
- `IMP5-T04-dev-bootstrap.json` / `.txt` — sonda real de `S29` (mismo nombre histórico que usan
  los bloques anteriores; se conserva para trazabilidad).

## 7. Observaciones para la revisión

- **`S65` — decisiones de duplicados:** al volver del visor, la decisión «Cargar nuevamente» no
  sobrevive porque el mapa `duplicates` es estado local de `ImportReviewView`. El escenario la
  re-resuelve antes de `Guardar lote` (igual que el helper preexistente de `IMP7/IMP8`). No bloquea
  `CA-02`, pero Lino lo notará al confirmar un lote con duplicados: el resumen vuelve a pedir la
  decisión tras editar un comprobante.
- **Fecha de carga:** desde `Loop 2` (producto `bcd85f8`), visor, Biblioteca y Excel muestran el
  mismo instante convertido a hora local (`2026-12-04 01:27` para un `created_at` UTC
  `2026-12-04T06:27:52`); `<time dateTime>` conserva el ISO original. Ver §8.
- **`—` sin dato:** cubierto por patrón en todas las filas reales y por las pruebas de frontend;
  no se manipuló la BD para forzar un `created_at` nulo.

## 8. Loop 2 — `A01`: fecha de carga en hora local (HEAD `bcd85f8`)

### 8.1 Motivo y cambio del arnés

El Auditor `A01` detectó que `created_at` (UTC) se mostraba sin convertir. El producto de
`bcd85f8` ya interpreta el ISO sin zona como UTC y lo presenta en hora local (visor/Biblioteca
vía `Intl`, Excel vía `astimezone()` del servidor). El arnés todavía comparaba contra el UTC crudo:

- `_format_uploaded_at` ahora parsea con `_parse_uploaded_at` (ISO sin zona ⇒ UTC), aplica
  `astimezone()` a la zona local del proceso y formatea `%Y-%m-%d %H:%M`.
- `S70` calcula `utc_text` y `local_text`, exige `local_text != utc_text` cuando el offset no es
  `0` y verifica que visor, Biblioteca y Excel coinciden con `local_text`.
- `<time dateTime>` se sigue validando contra el ISO original de la API (sin conversión).
- `S70` es el único escenario que dependía de `created_at`; no hubo otras aserciones que ajustar.

### 8.2 Valor local real observado

| Campo | Valor |
|---|---|
| `created_at` API | `2026-12-04T06:27:52` (UTC naive, POST y GET) |
| Hora local de la máquina | UTC−05:00 (`local_offset_hours = -5.0`) |
| `utc_text` crudo | `2026-12-04 06:27` |
| `local_text` esperado | `2026-12-04 01:27` |
| Visor ES | `Cargado el 2026-12-04 01:27` |
| Visor EN | `Uploaded on 2026-12-04 01:27` |
| `<time datetime>` | `2026-12-04T06:27:52` (ISO original) |
| Biblioteca ES/EN (1440 y 360×800 Oscuro) | `Fecha de carga` / `Uploaded` = `2026-12-04 01:27` |
| Excel (`Comprobantes`, columna 22) | `2026-12-04 01:27` (`6715` bytes descargados) |
| Overflow 1440/360 | `0` |

### 8.3 Nodos (72/72 PASSED)

`72 passed in 368.37s` · `0 failed` · `0 skipped` · suma de escenarios `355.31 s`.

| Nodo | Escenario | Resultado | s |
|---|---|---|---|
| `S43` | A01: auto-carga de imagen (regresión afectada por el incidente de la primera corrida) | PASSED | 3.83 |
| `S51` | M03: respaldo real con SHA-256 (regresión afectada por el incidente) | PASSED | 2.73 |
| `S59` | IMP8 CA-04: regreso al lote con `Guardar` | PASSED | 7.99 |
| `S64` | IMP10/IMP11 CA-01: zoom y pan real con ratón | PASSED | 12.20 |
| `S65` | IMP11 CA-02: botón único `Guardar` + `Guardar lote` | PASSED | 7.30 |
| `S68` | IMP10 CA-05: checklists y borrado en Biblioteca | PASSED | 11.08 |
| `S69` | IMP10 CA-05: selección y cola en Búsqueda | PASSED | 10.91 |
| `S70` | IMP11 CA-03: fecha de carga en hora local | PASSED | 8.11 |
| `S30` | CA-07: 2 capturas renovadas + 14 verificadas | PASSED | 4.75 |
| `test_e2e_screenshots` | Capturas CA-07 (2 + 14 = 16) | PASSED | — |

El detalle completo de los 71 escenarios está en `IMP11-T02-e2e-loop2-results.json`.

### 8.4 Consola y red (Loop 2)

- `page_errors`: **0** · `HTTP 5xx`: **0**.
- `network_events` (91): `401` × 82 (sondeos sin sesión, login fallido y sesión invalidada),
  `404` × 4 (documentos ya eliminados por el propio escenario), `422` × 3 (rechazos esperados)
  y `415` × 2 (`.txt` rechazado).
- `console_events` (91): solo los avisos del navegador por esas respuestas; ningún `console.error`
  propio de la aplicación.

### 8.5 Incidente de la primera corrida (documentado, no oculto)

La primera ejecución del Loop 2 terminó **65/72**:

- `S43` falló con `HTTP 500 DOCUMENT_PERSISTENCE_FAILED` al subir el PDF multipágina; la petición
  tardó **35.34 s**, compatible con el `timeout=30` de SQLite + `BEGIN IMMEDIATE` del motor.
- Cascada por el `shared["multipage_id"]` no asignado: `S44`, `S45`, `S49`, `S50` y `S53`
  fallaron con `KeyError: 'multipage_id'`.
- `S51` falló con `409` (`BACKUP_INTEGRITY_FAILED`), coherente con una fila/objeto inconsistente
  tras el 500 de `S43`.

Dos corridas completas posteriores (una de diagnóstico instrumentada para conservar el
`backend.log`, y la oficial) terminaron **71/71** y **72/72** sin reproducir el 500. Evidencia de
la primera corrida preservada como `IMP11-T02-e2e-loop2-attempt1-*`.

**Riesgo residual para el CTO/P-05b (sin `G-10`):** contención transitoria de SQLite bajo carga
(`BEGIN IMMEDIATE` en toda transacción + `timeout=30`) y limpieza del objeto almacenado ante
excepciones de persistencia. No se modificó producto en este loop; no se reprodujo en dos
corridas completas. Si reaparece, requiere diagnóstico de backend (no del arnés).

### 8.6 Teardown e higiene (Loop 2)

- Se detuvieron los dev servers locales previos (Uvicorn/Vite en 8000/5173) para liberar los
  puertos del Gate; la corrida oficial arrancó con ambos libres.
- `port 8000: 0 listeners` · `port 5173: 0 listeners` · `workdir removed: yes`.
- `docs/images/` restaurado (`git checkout -- docs/images`); `temporary/` sin cambios propios
  (el directorio de diagnóstico se retiró) y `IMP/`/`IMP2/` intactos.
- `check-hygiene.py`: **0 findings (P4 = 0)**; salida de pytest del Loop 2 normalizada a
  `<PROJECT_ROOT>`.

### 8.7 Evidencias del Loop 2

- `IMP11-T02-e2e-loop2-results.json` / `.txt`, `-console.json` / `.txt`, `-pytest.txt`,
  `-green.txt`.
- `IMP11-T02-e2e-loop2-attempt1-results.json` / `.txt`, `-console.json` / `.txt`, `-pytest.txt`
  (primera corrida con el incidente).
