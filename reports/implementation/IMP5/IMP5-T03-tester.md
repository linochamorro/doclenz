# IMP5-T03 — Tester (verificación independiente): lote, Biblioteca, Equipo, Settings, móvil, Perfiles y diferidos

- **Bloque:** `P-05-IMP5` · **Tarea:** `IMP5-T03` · **Riesgo:** `2`
- **Rol:** `Tester` (sesión hija independiente, OpenCode Harness)
- **HEAD verificado:** `e737e9851fb784251d2af0b15c6a1a825cb6b023` (`fix(IMP5-T03): paginacion accesible y contrato de respaldo`)
- **Base del bloque:** `ddbca6b` + `0f921cd` (Developer) + `f6d8328` (Designer) + `e737e98` (ajuste `B08`/respaldo)
- **Fecha:** `2026-12-01` · **Idioma:** español · **Datos:** 100 % sintéticos · **P4 = 0**
- **Dictamen vigente:** **CONFORME / PASSED** — ver §13 (re-verificación Loop 1 sobre `2a5ba02`). El `NO-PASSED` de §1 quedó **superseded** por la corrección `TST-IMP5-T03-01`.
- **Alcance de este reporte:** los criterios `CA-06` y `CA-07` del paquete `P-05-IMP5`. No se editó producto, `tests/`, contratos, `STATE.md` ni `docs/sdd/`.

---

## 1. Dictamen (7 campos)

> **Actualización Loop 1 (`2026-12-01`, HEAD `2a5ba02`):** el dictamen de esta sección quedó **superseded**. Ver §13 para el dictamen definitivo **CONFORME / PASSED**.

1. **Dictamen:** **NO-PASSED** para `IMP5-T03`. `CA-06` = **PASSED**; `CA-07` = **NO-PASSED** por un defecto real de `M05` a `320×640` (overflow horizontal de 33 px en la barra superior de las 6 vistas autenticadas). A `390×844` —criterio literal del paquete— el móvil pasa en 7/7 vistas.
2. **Cobertura:** `SUFFICIENT` — 36 comprobaciones en vivo con Uvicorn + Vite reales, SQLite aislada, seed sintético, navegador real y **0 mocks / 0 `page.route` / 0 `context.route`**; más 39 pruebas frontend nuevas/actualizadas, suite completa, `typecheck`, `lint`, `build`, contratos y guardia.
3. **Pruebas:** re-colecta aritmética `16 + 19 + 4 = 39` pruebas nuevas/actualizadas en 3 archivos (`imp5-t03-lote`, `imp5-t03-ui`, `imp5-t03-pagination-backup`). `CA-06` = `16 + 4 + 2 + 5 + 2 = 29` (≥ 12). `CA-07` = `4 + 3 + 1 + 2 = 10` (≥ 8). Suite completa **293/293 en 37 archivos**.
4. **Residuales declarados (no bloqueantes, sin `G-10`):** `tests/e2e/battery.py` conserva 3 aserciones del contador antiguo (`Fallidos: 3` sumando omitidos) que el cambio `B01` invalida; corresponde a `IMP5-T04` (gate E2E). `toPatchPayload` mantiene el fallback `"-"` inalcanzable desde el editor validado (§9.2).
5. **Calidad:** suite **0 failed** · `tsc` 0 · `eslint` 0 · `pnpm build` 0 (2243 módulos, `dist/favicon.svg` presente) · `export-contracts.py --check = 0` · guardia SHA-256 **4/4**.
6. **Seguridad/Higiene:** 0 cambios en `backend/`, `tests/e2e/`, `docs/images/`, `STATE.md`, `docs/sdd/tasks.md`, `IMP/`, `IMP2/`; 0 secretos/datos reales; `check-hygiene.py = 0` (P4 = 0) tras **cada** evidencia; 0 `git push` (sin remotos); teardown 0 listeners y 0 procesos.
7. **Detención:** se detiene aquí. `IMP5-T03` **no puede cerrarse como PASSED** hasta corregir `TST-IMP5-T03-01` (una regla CSS) y repetir la medición de `M05` a `320×640` con datos reales del seed. No borrar `temporary/` (`G-11`); no `git push` (`G-12`).

---

## 2. Criterios `CA-06` / `CA-07`

| Criterio | Resultado | Evidencia |
|---|---|---|
| `CA-06` — Lote `as_draft` (`A03`), *Volver a cargar* real (`A04`), rollback/errores (`M08`), Omitidos separados (`B01`), progreso honesto (`B02`), revocación de miniaturas (`B06`), Biblioteca con filtro en servidor (`M07`), Equipo (`M04`/`B03`), Settings (`M03`/`B05`), Evals/i18n (`M12`/`M13`) (≥ 12 pruebas) | **PASSED** | 29 pruebas (16 + 4 + 2 + 5 + 2) y **26 checks en vivo** (`#1–#14`, `#19–#23`, `#24–#26`, `#27–#30`): `IMP5-T03-tester-live.txt`, `IMP5-T03-tester-suite.txt` |
| `CA-07` — Móvil `390×844` sin overflow (`M05`), limpieza Perfiles (`B07`/`B08`) y diferidos (`D03`/`D06`/`D08`/`U03`/`U05`) + suite `0 failed`, `tsc`/`eslint`/`build` en 0 (≥ 8 pruebas) | **NO-PASSED** | 10 pruebas (4 + 3 + 1 + 2) y **10 checks en vivo** (`#15`, `#16–#18`, `#31–#36`). A `390×844`: **7/7 vistas con 0 overflow**. A `320×640` (exigido en el encargo y en `docs/architecture/04 §7`): **+33 px** en Inicio, Visor, Biblioteca, Equipo, Configuración y Evals. Login 320 = 0. Ver `TST-IMP5-T03-01`, `IMP5-T03-tester-mobile.json` y capturas `IMP5-T03-tester-mobile-*-320.png` |

> Nota de interpretación: el texto del paquete (`CA-07`) cita solo `390×844`, que **sí** cumple. El encargo del Tester y el contrato de componentes actualizado en este mismo bloque (`docs/architecture/04-api-and-component-contract.md`, `M05`) declaran `390×844` **y** `320×640` con `scrollWidth == clientWidth`. Con esa definición la entrega no es conforme.

---

## 3. Método y entorno real

- **Arnés:** `tests/e2e/support/runtime.py` sin modificarlo: `uv run uvicorn app.main:app` (8000) + `pnpm dev --host 127.0.0.1 --port 5173`, SQLite aislada en `tests/.tmp/e2e-*`, storage y carpeta de importación aislados, `seed_database` sintético, `LLM_ENABLED=false`.
- **Navegador:** `msedge` headless (Playwright del venv de `backend/`), viewports `1440×900`, `390×844` y `320×640`.
- **Cero muletas:** sin `page.route`, sin `context.route`, sin respuestas simuladas, sin overrides de rate-limit. Los fallos de red se provocan de verdad deteniendo Uvicorn y reiniciándolo con el mismo entorno (§5.1 `M08`, §5.5 `M12`).
- **Datos:** carpeta de lote generada con fixtures sintéticos del arnés; facturas/boletas generadas con PyMuPDF en memoria; cuentas `admin`/`user` del seed.
- **Script efímero:** `temporary/imp5-t03-tester/live_check.py` (no se editó nada de producto ni `tests/`).

---

## 4. Conteo de pruebas (re-colecta, sin duplicar)

| Archivo | Pruebas | Criterios |
|---|---|---|
| `tests/frontend/imp5-t03-lote.test.tsx` | **16** | `A03`, `A04`, `M08`, `B01`, `B02`, `B06`, `M07`, `D08`, `U05`, tipos `chunks` |
| `tests/frontend/imp5-t03-ui.test.tsx` | **19** | Equipo 4 (`M04`/`B03`), Settings 2 (`M03`/`B05`), Evals/i18n 5 (`M12`/`M13`), Perfiles 4 (`B07`/`B08`), diferidos 3 (`D03`/`D06`/`U03`), CSS 1 (`M05`) |
| `tests/frontend/imp5-t03-pagination-backup.test.tsx` | **4** | `B08` paginación 2 + contrato de respaldo 2 (`M03`) |
| **Total T03** | **39** | `16 + 19 + 4` |

- `CA-06` = lote 16 + Equipo 4 + Settings 2 + Evals/i18n 5 + respaldo 2 = **29 ≥ 12**.
- `CA-07` = Perfiles 4 + diferidos 3 + CSS móvil 1 + paginación 2 = **10 ≥ 8**.
- Suite completa: **293/293 en 37 archivos** (incluye los 39 de T03 y los archivos existentes que fijan el contrato nuevo).
- Cálculo verificado por re-colecta (`vitest run` focalizado de los 3 archivos → `3 passed (3)`, `39 passed (39)`), sin reutilizar conteos de los reportes de Developer/Designer.

---

## 5. Resultados en vivo por bloque (36 checks, 35 PASSED / 1 NO-PASSED)

### 5.1 Lote (`A03`/`A04`/`M08`/`B01`/`B02`/`B06`)

| Check | Resultado | Evidencia observada |
|---|---|---|
| `B02` barra de progreso indeterminada | PASSED | `<progress>` **sin** `value` ni `aria-valuenow`, con `aria-valuetext="Procesando carpeta…"`, `aria-label="Progreso de importación"` y etapa textual |
| `A03` el lote nace borrador | PASSED | `GET /documents/{id}` de los 2 importados → `review_status = "draft"` |
| `B01` Omitidos ≠ Fallidos | PASSED | Resumen real: `Archivos encontrados: 5 · Importados: 2 · Con alertas: 0 · Omitidos: 1 · Fallidos: 2` (5 archivos: 2 facturas, 1 `.txt`, 1 carta no comprobante, 1 imagen ilegible) |
| `B06` miniaturas reales | PASSED | 2/2 `.import-review-thumb` con `naturalWidth > 0` (240×340), 0 placeholders pendientes |
| `A03` oculto antes de «Guardar lote» | PASSED | Biblioteca: `total = 0`, 0 filas, 0 nombres del lote en el DOM, «Todavía no hay documentos»; Inicio: sin tarjetas y estado vacío, 0 recientes |
| `B06` revocación de `ObjectURL` | PASSED | Instrumentación real `URL.createObjectURL/revokeObjectURL` en el navegador: `created = 2`, `revoked = 2` al desmontar la revisión |
| `A04` «Volver a cargar» real | PASSED | `POST /api/v1/documents` → **201**; fila reemplazada por `factura-reemplazo.pdf`; `DELETE /documents/{old}` → **204** con **timestamp posterior** a la respuesta 201; documento anterior → **404**; nuevo → `draft` |
| `M08` fallo de «Eliminar» | PASSED | Documento borrado por API detrás de la UI; `DELETE` → 404; aviso visible «No se pudo eliminar el documento. La fila se restauró.» y fila restaurada (1) |
| `M08` consistencia tras recarga | PASSED | Al recargar, la fila 404 desaparece y se conserva la fila válida |
| `M08` fallo de «Guardar lote» | PASSED | Uvicorn detenido de verdad (el proxy de Vite responde 500): aviso «No se pudo guardar el lote. Inténtalo de nuevo.», URL permanece en `/import-review`, servidor reiniciado y reutilizable |
| `A03` tras «Guardar lote» | PASSED | Biblioteca `total = 1` y 1 fila; Inicio «Comprobantes = 1» y ≥ 1 reciente |

### 5.2 Biblioteca (`M07`)

| Check | Resultado | Evidencia observada |
|---|---|---|
| Filtros en servidor | PASSED | `Facturas` → `GET /api/v1/documents?...&profile_id=factura`; `Boletas` → `profile_id=boleta`; `Todos` → sin `profile_id`; filas del filtro solo tipo «Factura» |
| Estado vacío correcto | PASSED | Con datos en otro filtro: «Sin resultados» presente y «Todavía no hay documentos» ausente |
| Página 2 y reset | PASSED | 12 comprobantes → paginación `1 / 2`; `Siguiente` pide `page=2`; al pulsar `Facturas` la petición es `page=1&profile_id=factura` |
| `B08` `aria-label` | PASSED | `<nav class="pagination" aria-label="Paginación de comprobantes">` |

### 5.3 Equipo (`M04`/`B03`)

| Check | Resultado | Evidencia observada |
|---|---|---|
| 2 activos + 2 inactivos | PASSED | Contador «2 de 4 activos» + «Inactivas: 2»; tabla activa con 2 filas; sección «Cuentas inactivas» con 2 filas y «Reactivar» |
| `B03` cabecera | PASSED | `thead`: Nombre visible · Correo · Rol · Activo · Acciones (una sola «Acciones», columna «Activo») |
| Alta con < 4 activos | PASSED | Botón «Añadir usuario» habilitado |
| Contraseña < 12 | PASSED | «La contraseña debe tener al menos 12 caracteres.»; **0** `POST /api/v1/users` y total de usuarios sin cambios |
| Límite real | PASSED | Tras reactivar 2 cuentas → «4 de 4 activos» y alta deshabilitada con `title="Se ha alcanzado el límite de 4 cuentas activas."` |

### 5.4 Settings (`M03`/`B05`)

| Check | Resultado | Evidencia observada |
|---|---|---|
| `M03` respaldo real | PASSED | «Respaldo `94cc5765…` creado. Integridad verificada: Sí.» + «SHA-256: `6ab87da668ec1e8a…`»; sin `undefined` |
| `B05` LLM ES/EN | PASSED | ES «Desactivado (modo local)»; EN «Disabled (local mode)»; respaldo en EN «Backup … created. Integrity verified: Yes.» |

> `backup_id` real es un UUID de 32 hex (no `bkp-…` como en el fixture de la prueba unitaria). Es contrato válido y no es un defecto; se deja constancia para no confundir fixture con contrato.

### 5.5 Evals / i18n (`M12`/`M13`)

| Check | Resultado | Evidencia observada |
|---|---|---|
| `M12` feedback al ejecutar | PASSED | «Corrida completada y registrada.» + 4 grupos de métricas con porcentajes reales |
| `M12` error ≠ «sin métricas» | PASSED | Con Uvicorn detenido y otra corrida seleccionada: «No se pudieron cargar las métricas.» (no «Esta corrida aún no tiene métricas.»); servidor reiniciado |
| `M13` ES sin códigos crudos | PASSED | Estado «Completada»; sin `completed` en la vista |
| `M13` EN | PASSED | «Completed» y etiquetas en inglés, sin «Completada» |

### 5.6 Perfiles, diferidos y errores (`B07`/`B08`/`D03`/`D06`/`D08`/`U03`/`U05`)

| Check | Resultado | Evidencia observada |
|---|---|---|
| `B07` sin Perfiles | PASSED | `/search` sin `select` «Perfil» ni enlace «Perfiles»; `/profiles` → `/library` |
| `D06` favicon | PASSED | `GET /favicon.svg` → **200**; **0** respuestas 404 con «favicon» |
| `D03` descripción obligatoria | PASSED | Ítem sin descripción → «Cada ítem necesita una descripción.»; **0** PATCH emitidos |
| `U03` pregunta vacía | PASSED | «Escribe una pregunta antes de enviar.»; **0** POST |
| `U05` archivo corrupto | PASSED | PDF falso → «Solo se aceptan archivos PDF e imágenes.»; archivo de 0 bytes → «El archivo está vacío o dañado y no se pudo leer.»; nunca el genérico |
| `D08` error de importación | PASSED | Carpeta inexistente → «No se encontró la carpeta indicada.» (específico, no el genérico de red) |
| `B08` login | PASSED | `/login` sin `.menu-button` y sin `.sidebar` |

---

## 6. Móvil (`M05`)

| Vista | `390×844` | `320×640` |
|---|---|---|
| Inicio | 0 | **+33** |
| Visor | 0 | **+33** |
| Biblioteca | 0 | **+33** |
| Equipo | 0 | **+33** |
| Configuración | 0 | **+33** |
| Evals | 0 | **+33** |
| Login | 0 | 0 |

- `scrollX = 0` en todas; `bodyOverflow = 0` salvo el caso 320.
- Las tablas conservan scroll interno correcto (`internalScroll`: Inicio 442/314, Visor 512/314 a 390).
- Capturas: `IMP5-T03-tester-mobile-{home,viewer,library,team,settings,evals,login}-{390,320}.png` (14).
- Reproductor independiente del defecto: `temporary/imp5-t03-tester/probe_mobile.py` → `390: 0`, `360: 0`, `320: 353 vs 320`.

---

## 7. Suites, estáticos y contratos

| Control | Comando | Resultado |
|---|---|---|
| Suite frontend | `cd frontend && pnpm test -- --run` | **37 archivos / 293 pruebas PASSED, 0 failed** |
| Focalizado T03 | `pnpm exec vitest run …imp5-t03-{lote,ui,pagination-backup}.test.tsx` | **3 archivos / 39 PASSED** |
| Typecheck | `cd frontend && pnpm run typecheck` | exit 0 |
| Lint | `cd frontend && pnpm run lint` | exit 0 |
| Build | `cd frontend && pnpm run build` | exit 0 (2243 módulos; `dist/favicon.svg` 487 B) |
| Contratos | `uv run --project backend python tools/scripts/export-contracts.py --check` | **0 drift** |
| Guardia SHA-256 | `pytest tests/unit/test_contract_guard.py -q` | **4/4 passed** |

---

## 8. Hallazgo `TST-IMP5-T03-01` (7 campos obligatorios)

**(1) Comportamiento / reproducción.** Con Uvicorn + Vite reales, seed sintético y navegador real: en viewport `320×640`, tras iniciar sesión y abrir Inicio, Visor, Biblioteca, Equipo, Configuración o Evals, `document.documentElement.scrollWidth = 353` frente a `clientWidth = 320` (**+33 px**). Determinista en 2 corridas completas y en el diagnóstico aislado (`390 → 0`, `360 → 0`, `320 → 33`). Login a 320 = 0.

**(2) Causa.** La barra superior autenticada no cabe a 320 px: `.topbar` (`scrollWidth 353` / `clientWidth 320`) y dentro `.topbar-actions` (anchura 180, borde derecho 353) por `.user-menu > button.user-menu-trigger` (136 px) que muestra el nombre real del seed «Administrator» junto al botón de menú, marca, tema y selector de idioma. La evidencia del Designer (`IMP5-T03-designer-overflow.json`, 320 → 0) se midió con API simulada y un `display_name` distinto (`Ana Admin`), por lo que no representa el header con datos reales del seed.

**(3) Impacto.** `M05` incumple su definición vigente (`docs/architecture/04-api-and-component-contract.md` §7: `390×844` **y** `320×640` sin overflow) y el encargo de verificación. `CA-07` no puede darse por PASSED. Impacto funcional limitado: el contenido se ve y opera; el header se recorta 33 px por la derecha (el botón de usuario queda parcialmente fuera). No hay impacto en `CA-06`.

**(4) Corrección.** No aplicada por el Tester (prohibido editar producto). Propuesta mínima para el Designer: truncar/ocultar el nombre del usuario bajo un breakpoint (p. ej. `.user-menu-trigger span { max-width: …; overflow: hidden; text-overflow: ellipsis }` con `min-width: 0`, o `@media (max-width: 359px) { .user-menu-trigger .user-name { display: none } }` y `aria-label` con el nombre completo) y añadir `min-width: 0` a `.topbar-actions`. Verificar con `display_name = "Administrator"` (seed real) y con nombre largo.

**(5) Verificación.** Tras el cambio debe repetirse `temporary/imp5-t03-tester/live_check.py` (o equivalente real) hasta `scrollWidth <= clientWidth` en las 7 vistas a `390×844` **y** `320×640`, sin regresión a 360/390 ni en login. Evidencia actual: `IMP5-T03-tester-mobile.json` (`failures: home-320 … evals-320 = 33`), capturas `IMP5-T03-tester-mobile-*-320.png`.

**(6) Superficie.** `frontend/src/styles.css` (reglas `.topbar-actions`/`.user-menu-trigger`) y, si aplica, `frontend/src/features/shell/Topbar.tsx`. Sin cambios de backend, contratos ni datos.

**(7) Incertidumbre pendiente.** El umbral exacto depende de la longitud del nombre visible y del ancho del selector de idioma; conviene fijar un mínimo soportado declarado (p. ej. 320 px) y cubrirlo con una prueba de regresión CSS/medición real, no solo con la prueba unitaria de reglas CSS existente.

---

## 9. Observaciones no bloqueantes (sin `G-10`)

1. **`tests/e2e/battery.py` desalineado con `B01` (para `IMP5-T04`).** Tres aserciones esperan el contador antiguo que sumaba omitidos y fallidos: `battery.py:793` (`S16`), `battery.py:1498` (`S30`) y `battery.py:1735` (`S42`) esperan `Fallidos: 3`; el producto ahora muestra `Fallidos: 2` + `Omitidos: 1` (verificado en vivo). No afecta `CA-06`/`CA-07` (el gate E2E es `CA-08`, tarea `T04`), pero el `IMP5-T04` debe actualizar esas líneas junto con la retirada del clic artificial en «Imagen» (`battery.py:1755`). No se editó `tests/` (rol Tester).
2. **Fallback `"-"` residual en `toPatchPayload`.** `frontend/src/features/receipts/receiptModel.ts:186` conserva `description: item.description.trim() || "-"`. El editor valida antes (`ReceiptEditor.save()` bloquea descripciones vacías), así que es inalcanzable desde la UI nueva; solo podría aflorar con datos legacy cuya descripción vacía ya se normaliza a `"-"` en lectura. `D03` se verificó por efecto (0 PATCH, aviso visible). Observación de limpieza para `P-05b`.
3. **`backup_id` real = UUID.** El contrato real devuelve `backup_id` de 32 hex (`94cc5765…`), no `bkp-…`. Las pruebas usan el fixture `bkp-2f7c9a`; conviene que la evidencia de validación de Lino no espere el prefijo `bkp-`.
4. **`401` anónimo esperado.** La primera carga de `/login` produce un `401` de `auth/me` (AuthProvider resuelve sesión al montar). Todos los `>= 400` de la corrida están clasificados y son inducidos por el guion: `401 auth/me`, 2×`404` del documento borrado en `M08`, `500` de `confirm-batch` al detener Uvicorn, `422` de carpeta inexistente (`D08`) y `415`/`422` de subida corrupta (`.txt`/vacío, `U05`). **0 HTTP inesperados, 0 `pageerror` y 0 HTTP 5xx no provocados.**
5. **`M07` no conserva tabla previa al cambiar filtro.** Cada cambio muestra el estado de carga; es consistente con el resto de vistas y no afecta el criterio.
6. **Evidencia de overflow del Designer no reproducible.** `IMP5-T03-designer-overflow.json` declara 0 a 320 con API simulada; con seed real hay +33 px. Recomendación transversal: las mediciones de `M05` deben hacerse contra servidores reales (como en este reporte) para no dar por bueno un layout con datos de longitud distinta.

---

## 10. Alcance, teardown e higiene

- **`git diff --stat HEAD -- backend tests/e2e docs/images STATE.md docs/sdd/tasks.md`**: vacío. **`git status --porcelain`** sobre esas rutas: vacío.
- **`reports/implementation/IMP/` y `IMP2/`**: sin tocar.
- **Commits del bloque** (`HEAD~3..HEAD`): solo `frontend/`, `tests/frontend/`, `docs/architecture/04-api-and-component-contract.md` y `reports/implementation/IMP5/`. Sin `backend/`, sin `tests/e2e/`, sin `docs/images/`, sin `STATE.md`, sin `docs/sdd/tasks.md`.
- **Teardown:** `8000: 0 listeners; 5173: 0 listeners`; 0 procesos `uvicorn`/`vite` (python/uv/node); workdir del arnés eliminado (`tests/.tmp`).
- **`temporary/` intacto:** `temporary/imp5-t03-tester/` presente con scripts y salidas crudas; 5/5 directorios previos conservados.
- **`%TEMP%`:** 0 archivos del Tester.
- **Higiene:** `check-hygiene.py = 0` (P4 = 0) tras **cada** una de las 9 evidencias escritas; 0 rutas absolutas en `IMP5-T03-tester-*.txt|json`.
- **Git:** 0 remotos configurados; **0 `git push`**. Sin secretos ni datos reales.

---

## 11. Evidencias (`reports/implementation/IMP5/evidence/`)

| Archivo | Contenido |
|---|---|
| `IMP5-T03-tester-live.txt` | 36 checks en vivo (tabla PASSED/NO-PASSED + evidencia por check), red/consola y teardown |
| `IMP5-T03-tester-live.json` | Volcado estructurado normalizado de la corrida (checks, red, consola, teardown) |
| `IMP5-T03-tester-mobile.json` | Medición de las 7 vistas × 2 viewports con `offenders`, `topbar` y tablas internas |
| `IMP5-T03-tester-suite.txt` | Suite 293/293 (37 archivos) + re-colecta focalizada 39/39 |
| `IMP5-T03-tester-static.txt` | `typecheck`, `lint`, `build` (exit 0, `dist/favicon.svg`) |
| `IMP5-T03-tester-contracts.txt` | `export-contracts.py --check = 0` y guardia 4/4 |
| `IMP5-T03-tester-teardown.txt` | 0 listeners, 0 procesos, `temporary/` intacto, `%TEMP%` limpio |
| `IMP5-T03-tester-scope.txt` | Alcance Git, rutas prohibidas sin cambios, 0 remotos/push |
| `IMP5-T03-tester-hygiene.txt` | `check-hygiene = 0` (P4 = 0) |
| `IMP5-T03-tester-B01-B02-lote.png` | `/import-review` con contadores separados, miniaturas y progreso |
| `IMP5-T03-tester-M04-equipo.png` | Equipo: 2 activos + 2 inactivos y cabecera única |
| `IMP5-T03-tester-M03-respaldo.png` | Respaldo real con `backup_id`, integridad y SHA-256 |
| `IMP5-T03-tester-M12-evals.png` | Evals con métricas y estado traducido |
| `IMP5-T03-tester-mobile-{home,viewer,library,team,settings,evals,login}-390.png` | 7 capturas móvil 390×844 (0 overflow) |
| `IMP5-T03-tester-mobile-{home,viewer,library,team,settings,evals,login}-320.png` | 7 capturas móvil 320×640 (topbar recortado en las 6 autenticadas) |

---

## 12. Límites y detención

- No se editó código de producto, `tests/`, contratos, `STATE.md` ni `docs/sdd/`.
- Sin commit, sin `git push`, sin borrar `temporary/`, sin `%TEMP%`, sin dependencias nuevas, sin Docker, sin LLM reales, sin datos reales.
- **Detención:** `IMP5-T03` queda **NO-PASSED** por `TST-IMP5-T03-01`. Se devuelve al Architect/Designer para la corrección mínima de la barra superior a 320 px y la repetición de `M05` con datos reales; `CA-06` puede considerarse cerrado.

---

## 13. Re-verificación Loop 1 — dictamen definitivo (append-only)

- **HEAD verificado:** `2a5ba02d9df066f9e80ade63f244c1fa7efc7c5f` (`fix(IMP5-T03): topbar sin overflow a 320 y 360 px con nombre largo`)
- **Base del loop:** `e737e98` · **Fecha:** `2026-12-01` · **Alcance:** `TST-IMP5-T03-01` (`M05`) y no regresión.
- **Entorno:** Uvicorn + Vite reales (`runtime.py`, SQLite aislada, seed real `Administrator`), `msedge` headless, **0 mocks / 0 `page.route`**. Documento confirmado creado por API real para el Visor.
- **Resultado:** **12/12 comprobaciones PASSED · 0 overflow en 21 mediciones (7 vistas × 3 viewports)**. El defecto `TST-IMP5-T03-01` queda **RESUELTO**.

### 13.1 Corrección verificada

`2a5ba02` aplica `min-width: 0` en `.topbar-actions`/`.user-menu`/`.user-menu-trigger`, `max-width: 100%`, `flex: 0 0 auto` en marca/iconos y `.topbar-user-name { min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap }`, más `@media (max-width: 380px) { .user-menu-trigger .topbar-user-name { display: none } }`; en `Topbar.tsx` añade `aria-label`/`title` con el nombre completo y la clase `topbar-user-name`. A 320/360 el botón queda icono-only (40 px) y conserva el nombre accesible.

### 13.2 Medición independiente (`scrollWidth` / `clientWidth` / overflow)

| Vista | 320×640 | 360×640 | 390×844 |
|---|---|---|---|
| Inicio | 320/320 · **0** | 360/360 · **0** | 390/390 · **0** |
| Visor | 320/320 · **0** | 360/360 · **0** | 390/390 · **0** |
| Biblioteca | 320/320 · **0** | 360/360 · **0** | 390/390 · **0** |
| Equipo | 320/320 · **0** | 360/360 · **0** | 390/390 · **0** |
| Configuración | 320/320 · **0** | 360/360 · **0** | 390/390 · **0** |
| Evals | 320/320 · **0** | 360/360 · **0** | 390/390 · **0** |
| Login | 320/320 · **0** | 360/360 · **0** | 390/390 · **0** |

- `bodyOverflow = 0` y `scrollX = 0` en las 21 mediciones; la barra superior mide exactamente el viewport en los 3 anchos.
- Nombre de usuario: `display: none` a 320/360 (icono-only) con `aria-label="Administrator"` y `title="Administrator"`; visible («Administrator») a 390.

### 13.3 Menú de usuario y login

| Viewport | trigger | ítems del menú | Navegación real | overflow con menú abierto |
|---|---|---|---|---|
| 320 | 40 px, `aria-label=Administrator` | Configuración · Cerrar sesión | clic en Configuración → `/settings` | **0** |
| 360 | 40 px, `aria-label=Administrator` | Configuración · Cerrar sesión | clic en Configuración → `/settings` | **0** |
| 390 | 136 px, nombre visible | Configuración · Cerrar sesión | clic en Configuración → `/settings` | **0** |

- **Login** en 320/360/390: 0 overflow, **0 hamburguesa** (`.menu-button`) y **0 sidebar**.
- Red: 6 `401` de `auth/me` anónimo antes del login (esperados); **0 HTTP inesperados**, **0 `pageerror`**; `console.error` solo por esos 401.

### 13.4 No regresión

| Control | Resultado |
|---|---|
| `cd frontend && pnpm test -- --run` | **37 archivos / 294 pruebas PASSED, 0 failed** (293 → 294 por la prueba 18 del topbar) |
| `pnpm run typecheck` | exit 0 |
| `pnpm run lint` | exit 0 |
| `pnpm run build` | exit 0 (`dist/favicon.svg` presente) |
| `export-contracts.py --check` | exit 0 (0 drift) |
| `check-hygiene.py` | **0 findings (P4 = 0)** tras cada evidencia |

- La prueba nueva (18) verifica reglas CSS, `aria-label` y `aria-haspopup`; no debilita aserciones existentes (solo amplía `mocks.auth.user` con `display_name`/`username`).

### 13.5 Alcance del commit `2a5ba02`

- **Producto:** `frontend/src/styles.css` y `frontend/src/features/shell/Topbar.tsx`.
- **Pruebas:** `tests/frontend/imp5-t03-ui.test.tsx`.
- **Reporte/evidencias:** `reports/implementation/IMP5/IMP5-T03-designer.md` + `IMP5-T03-designer-loop1-*`.
- **Extra no bloqueante:** `docs/architecture/04-api-and-component-contract.md` (1 línea que actualiza el contrato de `M05` a 390/360/320 y describe el truncado del topbar). Documentación coherente con el fix; **no** es ruta prohibida.
- **Rutas prohibidas:** **0** archivos en `backend/`, `tests/e2e/`, `docs/images/`, `STATE.md`, `docs/sdd/tasks.md`. 0 remotos y **0 `git push`**.

### 13.6 Teardown e higiene

- `8000: 0 listeners`, `5173: 0 listeners`, **0 procesos** uvicorn/vite (python/uv/node); workdir `tests/.tmp` eliminado.
- `temporary/imp5-t03-tester/` intacto (33 archivos) y 5/5 directorios previos conservados; **0 archivos en `%TEMP%`**.
- `check-hygiene.py = 0` (P4 = 0) tras cada una de las 7 evidencias del loop; 0 rutas absolutas en `IMP5-T03-tester-loop1-*.txt|json`.

### 13.7 Observaciones que se mantienen (no bloqueantes, sin `G-10`)

1. **`tests/e2e/battery.py:793/1498/1735`** siguen esperando `Fallidos: 3` (ahora `Fallidos: 2` + `Omitidos: 1`): corresponde a `IMP5-T04` (gate E2E), junto con el clic artificial en «Imagen» (`battery.py:1755`).
2. **`toPatchPayload`** conserva el fallback `"-"` inalcanzable desde el editor validado (`receiptModel.ts:186`); limpieza para `P-05b`.
3. **`backup_id`** real es un UUID de 32 hex (no `bkp-…`): la validación de Lino no debe esperar ese prefijo.

### 13.8 Dictamen definitivo (7 campos)

1. **Dictamen:** **CONFORME / PASSED** para `IMP5-T03`. `CA-06` = **PASSED** y `CA-07` = **PASSED** (con `M05` a 320/360/390 en 0 overflow).
2. **Cobertura:** `SUFFICIENT` — 12/12 comprobaciones focalizadas en vivo con navegador y servidores reales, 21 mediciones de overflow, menú de usuario operativo y login sin hamburguesa; más suite/typecheck/lint/build/contratos.
3. **Pruebas:** **294/294** en 37 archivos; **40 pruebas del bloque T03** (16 lote + 20 UI, incluida la prueba 18 del Loop 1 + 4 paginación/respaldo). `CA-06` = `16 + 4 + 2 + 5 + 2 = 29 ≥ 12`; `CA-07` = `4 + 3 + 1 + 2 + 1 = 11 ≥ 8`.
4. **Residuales declarados:** batería E2E de `IMP5-T04` desalineada con `B01` (§13.7); fallback `"-"` inalcanzable; `backup_id` UUID. Ninguno afecta `CA-06`/`CA-07`.
5. **Calidad:** `tsc` 0 · `eslint` 0 · `pnpm build` 0 · `export-contracts --check` 0 · guardia 4/4 vigente · `pnpm test` 0 failed.
6. **Seguridad/Higiene:** 0 cambios en `backend/`, `tests/e2e/`, `docs/images/`, `STATE.md`, `docs/sdd/tasks.md`, `IMP/`, `IMP2/`; 0 datos reales; `check-hygiene = 0` (P4 = 0); teardown 0 listeners/0 procesos; 0 push.
7. **Detención:** `IMP5-T03` puede cerrarse como **CONFORME / PASSED**. Siguiente tarea autorizada del bloque: `IMP5-T04`. No borrar `temporary/` (`G-11`); no `git push` (`G-12`).

### 13.9 Evidencias del Loop 1

| Archivo | Contenido |
|---|---|
| `IMP5-T03-tester-loop1-m05.txt` | Tabla 320/360/390 × 7 vistas, menú, login, red/consola y checklist 12/12 |
| `IMP5-T03-tester-loop1-m05.json` | Volcado estructurado normalizado de mediciones y checks |
| `IMP5-T03-tester-loop1-suite.txt` | Suite 294/294 (37 archivos) |
| `IMP5-T03-tester-loop1-static.txt` | `typecheck`, `lint`, `build`, `export-contracts --check` |
| `IMP5-T03-tester-loop1-scope.txt` | Archivos del commit `2a5ba02`, rutas prohibidas (vacías), 0 push |
| `IMP5-T03-tester-loop1-teardown.txt` | 0 listeners, 0 procesos, `temporary/` intacto, `%TEMP%` limpio |
| `IMP5-T03-tester-loop1-hygiene.txt` | `check-hygiene = 0` (P4 = 0) |
| `IMP5-T03-tester-loop1-{home,viewer,library,team,settings,evals,login}-{320,360,390}.png` | 21 capturas de las 7 vistas en los 3 viewports |
| `IMP5-T03-tester-loop1-menu-{320,360,390}.png` | Menú de usuario abierto (Configuración + Cerrar sesión) |

