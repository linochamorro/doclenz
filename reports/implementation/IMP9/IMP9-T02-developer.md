# IMP9-T02 — Developer · loop correctivo 1 (A01, A02 y A03)

- **Bloque:** `P-05-IMP9` · **Tarea:** `IMP9-T02` (loop correctivo 1) · **Rol:** `developer` · **Fecha:** `2026-12-02`
- **Base Git:** `dec6694` (`test(IMP9-T01): cover restored file origin and session recovery in e2e`), sin `git push`.
- **Origen:** `reports/audits/IMP9/IMP9-T02-auditor.md` — 0 `CRITICAL` / 0 `HIGH` / 0 `MEDIUM`, 3 `LOW` (`A01`, `A02`, `A03`) y 6 `INFO`.
- **Alcance:** copy del modal (`A01`), endurecimiento de `safeInternalPath` (`A02`) y envío real de archivos sueltos en `S56` (`A03`). Sin tocar `backend/`, `docs/images/`, `STATE.md`, `docs/sdd/tasks.md`, `temporary/`, `IMP/`, `IMP2/` ni el reporte del Auditor.
- **P4 = 0** · 100 % datos sintéticos · Sin dependencias nuevas · Sin Docker · Sin APIs LLM · Sin `G-10`.

## 1. Causa raíz confirmada

| ID | Causa raíz | Reproducción RED |
|---|---|---|
| `A02` | `safeInternalPath` solo comprobaba `startsWith("/")` y `!startsWith("//")`; el parser WHATWG canonicaliza `\` a `/`, así que `/\evil.example` pasaba la guardia y React Router lanzaba `External navigation is not allowed` al intentar navegar. Tampoco se rechazaban caracteres de control. | `AssertionError: expected '/login' to be '/'` en `(/\evil.example/steal)` + excepción `External navigation is not allowed`; `expected '/import-review%00evil' to be '/'` en el caso de control. |
| `A01` | La descripción del modal se heredó de `IMP6`/`IMP8` («Importa documentos de una carpeta local del equipo») y no se revisó al restaurar el origen de archivos sueltos. | `Unable to find an element with the text: /comprobantes sueltos/`; el DOM real seguía mostrando `Importa documentos de una carpeta local del equipo.`. |
| `A03` | `S56` asignaba el input de archivos y validaba resumen/límites, pero no enviaba la selección: el recorrido UI → `import-batch` → `/import-review` del origen «archivos» no estaba en el Gate (sí a nivel de hook). | Brecha de cobertura, no defecto de producto: se documenta en `red` y se cierra con el envío real en GREEN. |

## 2. Cambios implementados

### 2.1 `A02` — guardia de retorno interno (`frontend/src/App.tsx`)

`hasControlChars` recorre la cadena y descarta códigos C0 (< `0x20`) y DEL (`0x7f`); `safeInternalPath` exige `string`, inicio `/`, y rechaza `//`, cualquier `\` y controles. Todo valor no seguro se normaliza a `/`. Se conserva el resto del flujo de `LoginRoute` (`replace`, `state.from`) y el retorno de `S63` a `/import-review`.

No se rechaza `/login` a propósito: la auditoría lo marcaba como opcional y hoy un `from: "/login"` solo produce un salto redundante que termina; añadir esa regla ahora no aporta seguridad y sí riesgo de regresión en el retorno. Queda como observación diferida.

Trade-off documentado: un `from` con `\` dentro de la query (p. ej. un término de búsqueda) cae en `/`; es el precio de rechazar la barra invertida en toda la cadena, coherente con la recomendación del Auditor y sin rutas del producto que la usen.

### 2.2 `A01` — descripción de dos orígenes (`frontend/src/shared/i18n/dictionaries.ts`)

| Clave | Antes | Ahora |
|---|---|---|
| ES `library.importFolder.description` | `Importa documentos de una carpeta local del equipo.` | `Importa comprobantes sueltos o una carpeta local del equipo.` |
| EN `library.importFolder.description` | `Import documents from a local folder on this machine.` | `Import individual documents or a local folder from this machine.` |

**El título se mantiene** (`library.importFolder.title` = «Importar carpeta» / «Import folder») para no romper los selectores del Gate (`_IMPORT_FOLDER_NAME`, `heading` de `imp8-t01-home-ui`, `getByRole("dialog", { name: "Importar carpeta" })`). El renombrado a un texto neutro queda **diferido a `P-05b`**, tal como pedía el encargo.

### 2.3 `A03` — `S56` envía archivos sueltos de verdad (`tests/e2e/battery.py`)

`S56` conserva las validaciones de controles, atributos y pistas, el resumen de archivos (2 soportados + 1 ignorado), la ausencia de checkbox/error de carpeta y los límites sin «5 niveles». A continuación:

1. **Envía** `[factura_pdf, boleta_png, text_txt]` con «Importar» y espera `/import-review`.
2. Verifica el resumen real: `Archivos encontrados: 3`, `Importados: 2`, `Omitidos: 1`, `Fallidos: 0`.
3. Verifica el resumen de `sessionStorage`: `total_found=3`, `imported=2`, `skipped=[UNSUPPORTED_EXTENSION]`, `failed=[]`.
4. Comprueba filas: `factura-sunat.pdf` y `boleta-sunat.png` «Cargado correctamente», `nota.txt` «Omitido».
5. Exige **exactamente 2 POST** a `import-batch` (el `.txt` se omite en cliente, sin petición).
6. Limpia los 2 borradores por API y restaura el total.
7. Vuelve a Biblioteca, valida el origen carpeta (nombre, conteos, checkbox, 5 niveles, ruta manual vacía) y confirma que **cancelar no añade peticiones** ni altera el total.

No se añadieron `page.route`, mocks, `force` ni `nth()`; el detalle exportado incluye `file_origin.requests=2`, `summary` y `cleaned=2`.

### 2.4 Pruebas frontend

- `tests/frontend/imp9-t01-session-return.test.tsx`: el `it.each` externo suma `/\evil.example/steal` y `\\evil.example/steal`; nuevos casos de caracteres de control, retorno válido con query (`/import-review?x=1` → `/import-review?x=1`) y raíz `/` válida.
- `tests/frontend/imp8-t01-home-ui.test.tsx`: el caso 3 exige que la descripción mencione «comprobantes sueltos» y «carpeta local», y mantiene el encabezado «Importar carpeta».

## 3. TDD — RED → GREEN

| Fase | Comando | Resultado |
|---|---|---|
| RED | `pnpm --dir frontend test -- --run ../tests/frontend/imp9-t01-session-return.test.tsx ../tests/frontend/imp8-t01-home-ui.test.tsx` | **3 failed / 15 passed** (2 archivos fallidos) |
| GREEN | igual al RED | **18 passed / 0 failed** (2 archivos) |

Evidencias: `IMP9-T02-loop1-red.txt` e `IMP9-T02-loop1-green.txt`.

## 4. Verificación

### 4.1 Frontend

| Comando | Resultado |
|---|---|
| `pnpm --dir frontend test -- --run` | **52 archivos / 421 tests passed / 0 failed** |
| `pnpm --dir frontend typecheck` | **0 errores** |
| `pnpm --dir frontend lint` | **0 errores** |
| `pnpm --dir frontend build` | **OK** (solo el aviso preexistente de chunk > 500 kB) |

Evidencias: `IMP9-T02-loop1-suite.txt` e `IMP9-T02-loop1-static.txt`.

### 4.2 Gate E2E completo

```text
DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP9/evidence
DOCLENZ_E2E_EVIDENCE_STEM=IMP9-T02-loop1-e2e
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
```

| Nodos | Resultado | Duración |
|---|---|---|
| **65** (`S00`–`S29`, `S31`–`S63`, `S30`, capturas) | **65 passed / 0 failed** | `304.13 s` |

- Batería: `counts = {total: 64, passed: 64, failed: 0, screenshots: 16}`.
- `S56 PASSED` en `6.63 s` con `file_origin = {requests: 2, summary: {found: 3, imported: 2, skipped: 1, failed: 0}, rows: [factura-sunat.pdf, boleta-sunat.png, nota.txt], recursive_checkbox: False, cleaned: 2}`.
- `S63 PASSED`: el retorno a `/import-review` no se rompió con la guardia endurecida.
- Consola: **0 `pageerror`**, 75 eventos 4xx esperados (401/404/415/422), **0 HTTP 5xx**.
- Teardown: `port 8000: 0 listeners`, `port 5173: 0 listeners`, `workdir removed: yes`.

Evidencias: `IMP9-T02-loop1-e2e.txt`, `IMP9-T02-loop1-e2e-results.json`/`.txt`, `IMP9-T02-loop1-e2e-console.json`/`.txt` e `IMP9-T02-loop1-e2e-green.txt` (las rutas del host se normalizaron a `<PROJECT_ROOT>`).

### 4.3 Higiene y alcance

| Comprobación | Resultado |
|---|---|
| `python tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** |
| `docs/images/` | restaurado (`git checkout -- docs/images`); sin cambios en Git |
| `temporary/`, `IMP/`, `IMP2/` | intactos (sin cambios en Git) |
| `backend/`, `STATE.md`, `docs/sdd/tasks.md`, reporte del Auditor | sin cambios |
| Dependencias | ninguna nueva (sin lockfiles/manifiestos) |

Evidencia: `IMP9-T02-loop1-hygiene.txt`.

## 5. Archivos tocados

| Archivo | Cambio |
|---|---|
| `frontend/src/App.tsx` | `safeInternalPath`: rechaza `\`, controles y `//`, normaliza a `/` |
| `frontend/src/shared/i18n/dictionaries.ts` | Descripción ES/EN con los dos orígenes (título intacto) |
| `tests/frontend/imp9-t01-session-return.test.tsx` | 5 casos nuevos de guardia y retorno válido |
| `tests/frontend/imp8-t01-home-ui.test.tsx` | Aserción de la descripción de dos orígenes |
| `tests/e2e/battery.py` | `S56` envía archivos sueltos, valida `/import-review` y limpia borradores |
| `reports/implementation/IMP9/IMP9-T02-developer.md` | Este reporte |
| `reports/implementation/IMP9/evidence/IMP9-T02-loop1-*` | RED, GREEN, suite, estáticos, E2E e higiene |

## 6. Diferidos y observaciones

1. **`A01` (título):** el renombrado de «Importar carpeta» a un texto neutro queda **diferido a `P-05b`**; la descripción ya describe ambos orígenes y el Gate conserva sus selectores.
2. **`A02` (`/login`):** no se añade regla específica para `/login` (recomendación opcional del Auditor); queda como observación. El resto de la guardia está cerrado.
3. **`A03`:** cerrado; el Gate ya demuestra el recorrido completo del origen archivos con 2 POST reales, filas y limpieza.
4. **`INFO` del Auditor (`I01`–`I06`):** sin cambios de alcance. Siguen vigentes el `hash` no conservado (`I01`), la ausencia de refresco deslizante (`I02`), el margen de 400 ms de la comprobación negativa (`I03`), el nombre accesible duplicado del grupo (`I04`), `.pi/` sin versionar/`STATE.md` en curso (`I05`) y el TTL sin *idle timeout* (`I06`).
5. **Artefacto de consola:** `IMP9-T02-loop1-e2e-green.txt` lo escribe la batería con un acento que la consola degrada al mostrarlo; el archivo es UTF-8 válido y el contenido no cambia.

- Developer (OpenCode Harness, sesión hija) · `2026-12-02`
