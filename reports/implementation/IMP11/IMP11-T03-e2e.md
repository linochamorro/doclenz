# IMP11-T03 — Gate E2E: «Importar carpeta» con origen único de carpeta

- **Bloque:** `P-05-IMP11` · **Tarea:** `IMP11-T03` · **Riesgo:** 2
- **Base:** `HEAD a2ed6c7` (producto `IMP11-T03` + `54f0834` cerrado) · **Fecha:** `2026-12-04`
- **S67 / D-01:** `HEAD 2666887` + corrección del arnés; dos Gates verdes consecutivos y evidencia RED/GREEN del cap `92` en §8.
- **Alcance modificado:** exclusivamente `tests/e2e/battery.py` (0 cambios en `backend/` y `frontend/`)
- **P4 = 0:** sin rutas del host, sin secretos y sin datos reales en arnés, reporte ni evidencias
- **Dictamen del arnés:** `PASSED` — Gate E2E **72/72 nodos** (`71` escenarios + `S30` capturas + `test_e2e_screenshots`), `0 pageerror`, `0 HTTP 5xx`

## 1. Ejecución

```text
DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP11/evidence
DOCLENZ_E2E_EVIDENCE_STEM=IMP11-T03-e2e
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
```

- Navegador real `msedge` headless sobre **Uvicorn** y **Vite** reales con SQLite aislada.
- `0` mocks, `0` `page.route`, `0` `continue-on-failure` artificial, `0` clics forzados.
- Duración: **411.35 s**; suma de escenarios: **380.94 s**.

## 2. `S56` — antes y después

| Aspecto | Antes (`IMP9`) | Después (`IMP11-T03`) |
|---|---|---|
| Título | «dos orígenes — archivos sueltos y carpeta» | «origen único de carpeta (sin Seleccionar archivos)» |
| Botones del modal | `Seleccionar archivos` + `Seleccionar carpeta` | **solo** `Seleccionar carpeta` |
| Inputs del modal | `import-files-input` + `import-folder-input` | **solo** `import-folder-input` (`webkitdirectory`) |
| Hints | `#import-files-hint` + `#import-folder-hint` | **solo** `#import-folder-hint` |
| Límites | archivos sin «5 niveles» / carpeta con «5 niveles» | siempre carpeta: 200 archivos · 50 MB · 512 MB · **5 niveles** |
| Resumen | «Archivos seleccionados» o «Carpeta seleccionada» | siempre «Carpeta seleccionada» / `Carpeta: {name}` |
| Envío real | por el origen «archivos» | por la **carpeta** real (`onImportBatch`, 2 POST `import-batch`) |
| Cancelación | solo del origen carpeta | segunda apertura completa cancelada sin peticiones |

### 2.1 Comprobaciones del origen único (reales, no de ausencia aislada)

- `Seleccionar archivos` (botón), `[data-testid="import-files-input"]` e `#import-files-hint`:
  **count 0**; el texto del diálogo no contiene «Seleccionar archivos», «Evita la confirmación
  del navegador» ni «comprobantes sueltos».
- Exactamente **1** botón `Seleccionar carpeta` y **1** `input[type=file]` dentro del diálogo,
  con `type=file`, `multiple=true`, `webkitdirectory`, **sin** `accept` y
  `aria-describedby="import-folder-hint"`.
- Exactamente **1** nota `.import-origin-note`: «El navegador pedirá confirmación local para
  acceder a la carpeta.».
- La DropZone de carga individual sigue existiendo **fuera** del modal
  (`.drop-zone input[type=file]` = 1); el helper `_select_import_files` se retiró del arnés.

### 2.2 Selección, límites y ruta manual

| Comprobación | Resultado real |
|---|---|
| Carpeta seleccionada | `Carpeta: imp8-s56-086fcd1f` |
| Conteos | `Archivos soportados: 2` · `Archivos ignorados: 1` |
| Resumen | `Carpeta seleccionada` (sin variante «Archivos seleccionados») |
| Checkbox subcarpetas | presente, `type=checkbox`, toggle real `off→on→off` conservando 2 soportados |
| Límites | `200 archivos` · `50 MB` · `512 MB` · `5 niveles` |
| Ruta manual | `<details>` desplegado, `#import-folder-path` vacío |
| Errores del diálogo | `0` (`role=alert`) |

### 2.3 Envío real del lote y limpieza

- 2 POST reales a `/api/v1/documents/import-batch` (ninguno a `import-folder`).
- `/import-review`: **3 encontrados / 2 importados / 1 omitido / 0 fallidos**.
- Lote persistido: `total_found=3`, `imported=2`, `skipped=[UNSUPPORTED_EXTENSION]`, `failed=[]`.
- Filas: `factura-valida.pdf` y `boleta-valida.png` («Cargado correctamente»);
  `nota.txt` («Omitido»).
- Limpieza: los 2 borradores importados se eliminan y el total vuelve al valor inicial.

### 2.4 Cancelación y no regresión

- Segunda apertura: se selecciona la misma carpeta y se pulsa `Cancelar`; el diálogo se cierra,
  **0** peticiones nuevas y el total de documentos no cambia.
- `S64`, `S65`, `S68`, `S69` y `S70` siguen verdes (pan, botón único/`Guardar lote`, selección
  múltiple y fecha de carga en hora local).

## 3. Tabla de nodos (72/72)

`72 passed in 411.35s` · `0 failed` · `0 skipped`.

| Nodo | Escenario | Resultado | s |
|---|---|---|---|
| `S56` | IMP11-T03: «Importar carpeta» con origen único de carpeta | PASSED | 7.42 |
| `S64` | IMP10/IMP11 CA-01: zoom y pan real con ratón | PASSED | 12.13 |
| `S65` | IMP11 CA-02: botón único `Guardar` + `Guardar lote` | PASSED | 7.75 |
| `S68` | IMP10 CA-05: checklists y borrado en Biblioteca | PASSED | 11.36 |
| `S69` | IMP10 CA-05: selección y cola en Búsqueda | PASSED | 11.23 |
| `S70` | IMP11 CA-03: fecha de carga en hora local | PASSED | 8.69 |
| `S30` | CA-07: 2 capturas renovadas + 14 verificadas | PASSED | 4.75 |
| `test_e2e_screenshots` | Capturas CA-07 (2 + 14 = 16) | PASSED | — |

El detalle completo de los 71 escenarios está en `IMP11-T03-e2e-results.json`.

## 4. Consola y red

- `page_errors`: **0** · `HTTP 5xx`: **0**.
- `network_events` (90): `401` × 82 (sondeos sin sesión, login fallido y sesión invalidada),
  `422` × 3 (rechazos esperados), `404` × 3 (documentos ya eliminados por el propio escenario)
  y `415` × 2 (`.txt` rechazado).
- `console_events` (90): solo los avisos del navegador por esas respuestas; ningún
  `console.error` propio de la aplicación.

## 5. Teardown e higiene

- `port 8000: 0 listeners` · `port 5173: 0 listeners`.
- `workdir removed: yes` (sin directorios `tests/.tmp/e2e-*` nuevos).
- `docs/images/` restaurado con `git checkout -- docs/images` tras la corrida.
- `temporary/` e `IMP/`/`IMP2/` intactos (0 rutas propias en `git status`).
- `check-hygiene.py`: **0 findings (P4 = 0, no secrets or prohibited indexed files)**.
- Árbol: solo `tests/e2e/battery.py` modificado + evidencias nuevas de `IMP11/evidence/`;
  `.pi/` local no versionado.

## 6. Evidencias (`reports/implementation/IMP11/evidence/`)

- `IMP11-T03-e2e-results.json` / `.txt` — 71 escenarios + `S30`, con el detalle de `S56`.
- `IMP11-T03-e2e-console.json` / `.txt` — consola, `pageerror`, red y teardown.
- `IMP11-T03-e2e-pytest.txt` — salida completa de pytest normalizada a `<PROJECT_ROOT>`.
- `IMP11-T03-e2e-green.txt` — resumen GREEN de la batería.

## 7. Observaciones

- El envío de la carpeta usa los nombres reales de los archivos copiados en la carpeta
  (`factura-valida.pdf`, `boleta-valida.png`, `nota.txt`), coherente con `webkitdirectory`.
- La carga individual/DropZone no se tocó: el modal ya no compite con ella y el arnés lo
  verifica con el input propio fuera del diálogo.
- Sin defectos de producto detectados en este bloque.

## 8. S67 — `D-01`: cap de progreso `92` en «Re-extraer datos»

### 8.1 Causa raíz (defecto del arnés, no del producto)

`tests/e2e/battery.py` (`S67`) exigía `(value - 10) % 7 == 0` para **todos** los valores
intermedios, pero el propio escenario declaraba el tope `92` (`reached_cap = 92 in values`).
La escalera real es `10, 17, …, 87` y, si el OCR tarda, el producto aplica el cap `92` antes del
`100` final; `(92 - 10) % 7 = 5`, por lo que la aserción fallaba aunque la secuencia era correcta.
Era **preexistente** (`IMP10-T02`, commit `4b40c52`) y dependía del tiempo del OCR
(2 de 3 corridas del Tester; la corrida comprometida de `IMP11-T03` no alcanzó el cap).

### 8.2 Fix aplicado (solo arnés)

- Cada intermedio debe ser `92` **o** cumplir `(value - 10) % 7 == 0`.
- Se conserva: inicio `10`, fin `100`, `max=100`, monotonía, `aria-valuenow == value`,
  `aria-min=0`, `aria-max=100`, una sola barra, una sola etiqueta viva, una sola ocurrencia
  del texto, `barCount/statusCount == 1` y confirmación final «Datos re-extraídos.».
- Si se alcanza el cap, se exige además que `92` sea el último intermedio antes del `100`.
- No se tocó producto, dependencias, `STATE.md` ni `docs/sdd/tasks.md`.

### 8.3 RED reproducido en vivo (HEAD `2666887`, antes del fix)

Probe focalizado con imagen sintética grande (`tester-reextract-large.png`, reutilizada del
Tester) y el mismo observer pasivo de `S67`; 4 re-extracciones reales:

| Run | Valores | Cap 92 | Aserción histórica | Valores que la rompen |
|---|---|---|---|---|
| 1 | `[10,17,24,31,38,45,52,59,66,73,80,87,92,100]` | sí | **False** | `[92]` |
| 2 | `[10,17,24,31,38,45,52,59,66,73,80,87,92,100]` | sí | **False** | `[92]` |
| 3 | `[10,17,24,31,38,45,52,59,66,73,80,87,100]` | no | True | `[]` |
| 4 | `[10,17,24,31,38,45,52,59,66,73,80,87,100]` | no | True | `[]` |

En las 4: monotonía, `aria`, una barra y una etiqueta correctas; `0 pageerror`, `0 HTTP 5xx`;
teardown `0 listeners` y workdir eliminado. Evidencias `-s67fix-red.*` y
`-s67fix-green-predicate.txt` (la aserción cap-aware devuelve `True` en las 4 secuencias).

### 8.4 GREEN en vivo (con el fix)

Probe equivalente con hasta 6 re-extracciones; la sexta alcanzó el cap:
`[10,17,24,31,38,45,52,59,66,73,80,87,92,100]` → `new_assertion=True`,
`cap_last_intermediate=True`, monotonía/aria/una barra/una etiqueta correctas.
Evidencias `-s67fix-green-live.json` / `.txt`.

### 8.5 Dos Gates completos consecutivos (72/72 cada uno)

Comando exacto:

```text
DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP11/evidence
DOCLENZ_E2E_EVIDENCE_STEM=IMP11-T03-e2e-s67fix
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
```

| Corrida | Nodos | S67 | pageerror | HTTP 5xx | Duración | Evidencia |
|---|---|---|---|---|---|---|
| 1 | **72/72 PASSED** | PASSED (`[10,17,24,31,38,45,52,59,66,73,100]`, sin cap) | 0 | 0 | `390.29 s` | `-s67fix-run1-*` |
| 2 | **72/72 PASSED** | PASSED (`[10,17,24,31,38,45,52,59,66,73,80,87,100]`, sin cap) | 0 | 0 | `376.11 s` | `-s67fix-*` y `-s67fix-run2-*` |

`S56`, `S64`, `S65`, `S68`, `S69`, `S70` y `S30` verdes en ambas corridas. Ninguna de las dos
alcanzó el cap en `S67` (por eso `D-01` era intermitente); la ruta `92` queda cubierta por el
probe focalizado RED/GREEN y por la comprobación lógica de las secuencias reales.
Red por corrida: `401/404/415/422` esperados, `0` 5xx; consola solo los avisos de esas respuestas.

### 8.6 Teardown e higiene

- Cada corrida: `port 8000: 0 listeners`, `port 5173: 0 listeners`, `workdir removed: yes`.
- `docs/images/` restaurado con `git checkout -- docs/images` tras cada Gate.
- `temporary/` e `IMP/`/`IMP2/` intactos (0 rutas propias); `.pi/` local no versionado.
- `check-hygiene.py = 0 (P4 = 0)` con evidencias normalizadas a `<PROJECT_ROOT>` (sin rutas de host).
- `pnpm audit` LOW (`minimatch`, `D-02`) se documenta; no se patchea ni se tocan dependencias.

### 8.7 Evidencias del fix `D-01`

- `IMP11-T03-e2e-s67fix-red.json` / `.txt` — RED en vivo del cap `92`.
- `IMP11-T03-e2e-s67fix-green-predicate.txt` — GREEN lógico sobre las secuencias reales.
- `IMP11-T03-e2e-s67fix-green-live.json` / `.txt` — GREEN en vivo con cap `92`.
- `IMP11-T03-e2e-s67fix-run1-{results,console,pytest,green}.*` — Gate 1.
- `IMP11-T03-e2e-s67fix-{results,console,pytest,green}.*` y `-run2-*` — Gate 2.
