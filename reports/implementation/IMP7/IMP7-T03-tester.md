# IMP7-T03 — Verificación independiente del Tester (`P-05-IMP7`: lote, progreso real, duplicados y regreso)

- **Rol:** `Tester` independiente (sesión hija separada; sin suplantación ni edición de producto).
- **Tarea:** `IMP7-T03` · **Bloque:** `P-05-IMP7` · **Riesgo:** `2`.
- **HEAD verificado:** `9fbccaa` — `fix(IMP7-T03): validate replace targets as real duplicates and prevent conflicting replacements`.
- **Fecha:** `2026-12-02` · **Idioma:** español (tú) · **Datos:** 100 % sintéticos · **P4 = 0**.
- **Dictamen:** **`CONFORME / PASSED`** (0 bloqueantes; residuales LOW/INFO diferidos sin `G-10`).

---

## 1. Rol, independencia y alcance

Verificación independiente contra los criterios aprobados del paquete
`docs/sdd/packages/P-05-IMP7-batch-ux-progress-duplicates.md`, no contra la interpretación del
implementador. Se leyó `AGENTS.md`, `STATE.md`, `.agents/roles/tester.md`, el paquete, los reportes
`IMP7-T01/T02/T03-developer.md`, `IMP7-T02-designer.md`, `IMP7-T03-task.md` y
`reports/audits/IMP7/IMP7-T03-auditor.md` (incluido su §Addendum Loop 2).

**Alcance ejecutado:**

1. Verificación en vivo propia con Playwright CLI real sobre Uvicorn + Vite y SQLite aislada
   (`tests/.tmp`), sin `page.route`, mocks ni overrides: `CA-01`..`CA-04`, integridad `A01`/`A11`,
   conflicto de objetivo `A02` y consola/red.
2. Regresión completa: Gate E2E Human-Like, backend canónico e invertido, frontend, estáticos,
   contratos, auditorías de dependencias, higiene y teardown.
3. Alcance de los commits del bloque y ausencia de cambios laterales.

**No se editó** producto (`backend/`, `frontend/`), `tests/` permanentes, contratos, `STATE.md`,
`docs/sdd`, `docs/images` ni evidencias de otros roles. Los scripts efímeros y la salida cruda viven
solo en `temporary/imp7-t03-tester/`; este reporte y sus extractos normalizados son los únicos
artefactos permanentes añadidos por el Tester.

**Método de la verificación en vivo (independiente del arnés del Developer):**

- Script propio `temporary/imp7-t03-tester/verify_imp7_t03.py` (52 aserciones) sobre la API y la UI
  reales; se reutilizan únicamente el arranque real (`tests/e2e/support/runtime.py`), las fixtures
  sintéticas y `ApiClient`, no las funciones de escenario del arnés.
- Progreso: `MutationObserver` de solo lectura sobre `[data-testid="import-progress"]` y su texto
  vivo; un único wrapper de solo lectura sobre `history.pushState` fotografía el DOM justo antes de
  delegar en la navegación SPA. Sin monkey-patch de `requestAnimationFrame`, sin `setInterval` y sin
  alterar el flujo.
- Secuencialidad: conteo de `POST /api/v1/documents/import-batch` reales y su concurrencia en vuelo
  mediante eventos `request`/`response` del navegador.
- 10 corridas completas del script; las 3 finales (con el método definitivo) dieron **52/52 PASSED**
  cada una. Las corridas previas sirvieron para corregir esperas de mi propio arnés (ver §7), no
  defectos de producto.

---

## 2. Criterios de aceptación (evidencia real)

### 2.1 `CA-01` — Modal Opción A

| Comprobación real | Resultado | Evidencia |
|---|---|---|
| Botones `Seleccionar archivos` y `Seleccionar carpeta` visibles por rol/nombre | PASSED | `IMP7-T03-tester-live.txt` (`CA01-buttons`) |
| `[data-testid=import-files-input]` con `multiple` y `accept=".pdf,.png,.jpg,.jpeg,.webp"` | PASSED | `CA01-files-input` |
| `[data-testid=import-folder-input]` con `multiple` + `webkitdirectory` | PASSED | `CA01-folder-input` |
| Nota «El navegador pedirá confirmación local para acceder a la carpeta» | PASSED | `CA01-note` |
| Selección múltiple real (PDF + PNG + TXT): `Archivos soportados: 2`, `Archivos ignorados: 1` | PASSED | `CA01-summary` |
| Límites visibles `200 archivos · 50 MB por archivo · 512 MB en total` | PASSED | `CA01-limits` |
| Sin error «La selección no corresponde a una carpeta válida» al elegir archivos | PASSED | `CA01-no-folder-error` |
| Checkbox de subcarpetas ausente con archivos y presente con carpeta | PASSED | `CA01-recursive-files`, `CA01-folder-selection` |
| Carpeta real de 2 niveles: 1 soportado / 1 ignorado sin recursivo; **2 / 0** al marcar subcarpetas | PASSED | `CA01-folder-recursive` |
| `Escribir una ruta manualmente` conservada y escribible | PASSED | `CA01-manual` |
| Cancelar no dispara `import-batch`/`import-folder` y no altera el total | PASSED | `CA01-cancel` (0 POST, total 0/0) |

Captura: `IMP7-T03-tester-ca01-modal.png` (resumen previo, estilos DocLenz, Claro).

### 2.2 `CA-02` — Progreso real archivo por archivo

| Comprobación real | Resultado | Evidencia |
|---|---|---|
| `<progress>` con `value=0..3`, `max=3`, `aria-valuenow`, `aria-valuemin=0`, `aria-valuemax=3` | PASSED | `CA02-progress-zero`, `CA02-progress-monotonic` |
| Secuencia real monótona `0,1,2,3` (0 % → 100 %) | PASSED | `CA02-progress-monotonic` |
| **DOM en el instante de `pushState` a `/import-review`**: `value=max=3`, `aria-valuenow=3`, texto `Lote procesado al 100 % (3 archivos).`, `pathname=/library` | PASSED | `CA02-progress-before-push` |
| Texto vivo `Procesando X de N (P %)` con nombre saneado (sin rutas) | PASSED | `CA02-progress-live-text` |
| Exactamente **3** `POST import-batch` reales, con **máx. 1 en vuelo** | PASSED | `CA02-single-flight` (`requests=3`, `max_inflight=1`) |
| Lote 1 (2 válidos + 1 ilegible): `3 = Importados 2 + Omitidos 0 + Fallidos 1` | PASSED | `CA02-summary`, `CA02-summary-ui` |
| Fallo en **posición intermedia** (`borrosa`, `factura`, `boleta`): 3 POST, 2 importados, 1 fallido, sin abortar | PASSED | `CA02-middle-failure` |
| Los 2 importados existen en BD como `draft` y se limpian con `DELETE` real | PASSED | `CA02-imported-drafts` |

### 2.3 `CA-03` — Duplicados (`tipo + serie + correlativo`) y resolución explícita

| Comprobación real | Resultado | Evidencia |
|---|---|---|
| Confirmado `F009-00088888` preparado por API; borrador del mismo comprobante muestra `Posible duplicado` | PASSED | `CA03-precondition`, `CA03-badge` |
| Detalle real: `F009-00088888 · Inversiones Ñandú S.A.C. · 2026-05-14 · 1180.00` | PASSED | `CA03-detail` |
| Tres acciones: `Cargar nuevamente`, `Reemplazar anterior`, `Eliminar del lote` | PASSED | `CA03-three-actions` |
| `Guardar lote` deshabilitado con «Queda 1 duplicado sin resolver» (singular exacto) | PASSED | `CA03-save-blocked` |
| Decidir `Reemplazar anterior` habilita el guardado | PASSED | `CA03-replace-enabled` |
| `confirm-batch` real envía `replace_pairs=[{document_id, replace_document_id}]` correctos | PASSED | `CA03-payload` |
| El confirmado anterior responde **404** y el nuevo queda `confirmed` | PASSED | `CA03-old-deleted`, `CA03-new-confirmed` |
| `Cargar nuevamente` conserva el anterior (200) y confirma el nuevo (200, `confirmed`) | PASSED | `CA03-keep-both` |
| Duplicado **intra-lote** (mismo archivo ×2): 2 badges y referencia mutua «También aparece en este lote» | PASSED | `CA03-intra-batch` |
| Motivo correcto para duplicado solo intra-lote («solo aplica a comprobantes ya existentes») | PASSED | `CA03-batch-only-reason` |
| `Cargar nuevamente` en ambas filas confirma las 2 | PASSED | `CA03-intra-confirmed` |
| `Eliminar del lote` borra **solo** el borrador (404), retira la fila y el confirmado sigue 200 | PASSED | `CA03-remove-draft-only` |
| Como `user`, `Reemplazar anterior` deshabilitado con motivo de permiso | PASSED | `CA03-rbac-ui` |
| API real `confirm-batch` con par ajeno → **403 `FORBIDDEN`**, confirmado 200/`confirmed` y borrador 200/`draft` | PASSED | `CA03-rbac-api` |

Captura: `IMP7-T03-tester-ca03-duplicates.png` (badge, detalle, 3 acciones y bloqueo del guardado).

### 2.4 `CA-04` — Regreso desde «Ver completo» a Revisión de lote

| Comprobación real | Resultado | Evidencia |
|---|---|---|
| `Ver completo` → `/documents/:id?from=import-review` y **2** botones `Volver a Revisión de lote` (cabecera y pie) | PASSED | `CA04-url-back` |
| Editar emisor y `Guardar`: vuelve a `/import-review`, la API mantiene `review_status="draft"` con el cambio persistido y la fila se reconcilia | PASSED | `CA04-save-keeps-draft` |
| `Eliminar` en el visor: vuelve al lote, la fila desaparece, API 404 y el resto del lote sigue 200 | PASSED | `CA04-delete-returns` |
| Volver editando: `alertdialog` «Cambios sin guardar» | PASSED | `CA04-unsaved-dialog` |
| `Seguir editando` conserva el valor; `Salir sin guardar` vuelve al lote **sin** persistir | PASSED | `CA04-keep-editing`, `CA04-discard` |
| Flujo normal sin `from`: sigue ofreciendo `Volver a Biblioteca` y navega a `/library` | PASSED | `CA04-normal-flow-target`, `CA04-normal-flow` |

Captura: `IMP7-T03-tester-ca04-batch-return.png` (visor con regreso al lote).

---

## 3. Integridad independiente (`A01` / `A11` / `A02`)

| Comprobación real (API real, no UI) | Resultado | Evidencia |
|---|---|---|
| `replace_pair` contra un confirmado **no duplicado** → `422 INVALID_REPLACE_PAIR`; ambos documentos intactos (`B` confirmed, `C` draft) | PASSED | `A01-invalid-pair`, `A01-no-effects` |
| `replace_document_id` incluido también en `document_ids` → `422 INVALID_REPLACE_PAIR` sin confirmar ni borrar | PASSED | `A11-target-in-document-ids` |
| Dos filas del lote contra el mismo confirmado: al elegir `Reemplazar anterior` en la primera, la segunda queda deshabilitada con «Otra fila ya reemplaza ese comprobante» | PASSED | `A02-reserved-target` |
| Esa combinación **no llega a enviarse**: 0 `confirm-batch` con dos pares al mismo objetivo | PASSED | `A02-no-conflicting-payload` |

Se confirma así en vivo el cierre de `IMP7-T03-A01`, `A02` y `A11` del §Addendum Loop 2 del Auditor,
sin depender del arnés: los efectos se comprueban por estado real en BD y por el payload real de red.

---

## 4. Consola, red y accesibilidad observada

- **0 `pageerror`** y **0 `console.error` de aplicación** en las 3 corridas finales.
- Los únicos eventos de consola son el aviso nativo del navegador «Failed to load resource» para
  HTTP reales: **5×401** (`auth/me` antes del login en cada contexto), **2×404** (borrador eliminado
  en CA-04: preview/GET posteriores al `DELETE` verificado). **0 HTTP 5xx**.
- `import-batch`: 14 POST reales en la corrida final (CA-02 3+3, CA-03 5, RBAC 1, A02 2); en cada
  lote, máximo 1 en vuelo.
- A11y/i18n observados en vivo: `<progress>` determinada con `aria-valuenow`/`aria-valuemin`/
  `aria-valuemax`, texto `aria-live="polite"`, `role="group"` con nombre accesible y `aria-pressed`
  en las decisiones, botón deshabilitado con motivo visible, diálogos `alertdialog` con título y
  descripción, ES completo y sin gradientes. El motivo `batchOnly` y el singular/plural ES
  verificados por efecto real.

---

## 5. Gate E2E Human-Like (regresión independiente)

Comando real (evidencia redirigida a `temporary/`, sin tocar evidencias ajenas):

```text
DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/temporary/imp7-t03-tester/gate-evidence \
  uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
```

| Métrica | Resultado real |
|---|---|
| Nodos | **61** (59 escenarios + `S30` + `test_e2e_screenshots`) |
| PASSED | **61** |
| FAILED / ERROR | **0** |
| Duración | 266,23 s |
| `S39` / `S42` | **PASSED** (sin regresión de lote/duplicados) |
| `S56` / `S57` / `S58` / `S59` | **PASSED** |
| `S30` (capturas) y `test_e2e_screenshots` | **PASSED** |
| `pageerror` | **0** |
| HTTP 5xx | **0** |
| 4xx esperados | 67: 59×401 de sondeo, 3×404 de reemplazo/borrado, 2×415 y 3×422 sintéticos |
| Teardown | 0 listeners en 8000/5173; workdir eliminado |

Evidencia: `IMP7-T03-tester-gate.txt`. `docs/images` fue reescrito por `S30` (2 capturas) y
**restaurado a HEAD**: 30/30 hashes idénticos al baseline.

---

## 6. Suites, estáticos, contratos, auditorías

| Check | Comando real | Resultado |
|---|---|---|
| Backend canónico | `pytest --config-file backend/pyproject.toml tests/unit tests/integration tests/evals -q` | **693 passed / 3 skipped / 0 failed** (431,87 s) |
| Backend invertido | `pytest --config-file backend/pyproject.toml tests/evals tests/integration tests/unit -q` | **693 passed / 3 skipped / 0 failed** (446,90 s) |
| Frontend | `pnpm --dir frontend test -- --run` | **373 passed / 45 archivos / 0 failed** |
| `ruff` | `uv run ruff check .` (backend/) | 0 |
| `mypy --strict` | `uv run mypy --strict app` (backend/) | 0 issues, **87 archivos** |
| `typecheck` · `lint` · `build` | `pnpm --dir frontend typecheck/lint/build` | 0 · 0 · 0 |
| Contratos | `export-contracts.py --check` | 0 drift, hashes válidos |
| Guardia contratos | `pytest tests/unit/test_contract_guard.py -q` | **4/4** |
| `operationId` | conteo sobre `docs/architecture/openapi-v1.json` | **35 operaciones, 35 únicas, 0 duplicadas** |
| `uv audit` | backend | 0 vulnerabilidades / 74 paquetes |
| `pnpm audit` | `pnpm --dir frontend audit --prod` | No known vulnerabilities |

Evidencias: `IMP7-T03-tester-suites.txt`, `IMP7-T03-tester-static.txt`.

---

## 7. Higiene, teardown, alcance y transparencia del arnés

- `check-hygiene.py` → **0 findings (P4 = 0)** antes y después de escribir este reporte y las
  evidencias (`IMP7-T03-tester-hygiene-teardown.txt`).
- **0 listeners** en 8000/5173 y 0 procesos propios; 15 arranques/paradas completas del entorno real
  (10 de la verificación en vivo, 3 de diagnóstico focal, 1 de capturas y 1 del Gate), todos con
  teardown limpio.
- `temporary/` intacto: solo se añadió `temporary/imp7-t03-tester/`; no se borró nada (`G-11`).
- `reports/implementation/IMP/` e `IMP2/`: **105 archivos** con hashes idénticos al baseline.
- `docs/images/`: 2 capturas reescritas por el Gate y restauradas a HEAD (30/30 hashes).
- **0 `git push`** y sin remoto configurado (`G-12`).

**Alcance de commits (`f3598a6^..9fbccaa`, 85 archivos):** 4 backend en
`modules/{ingestion,receipts}`, 12 frontend en `features/{library,viewer}` + `shared/`, 17 pruebas
(`tests/{unit,integration,frontend,e2e}`), 2 contratos OpenAPI/manifest, 49 reportes de
`reports/implementation/IMP7`. **0** archivos en `STATE.md`, `docs/sdd` (incluido `tasks.md`) ni
`docs/images`.

**Dos archivos fuera de la lista literal del encargo** (registrados para el CTO; el paquete §3
`IMP7-T02` autoriza explícitamente «i18n ES/EN y estilos Claro/Oscuro responsivos»):
`frontend/src/styles.css` (estilos del diálogo/progreso/acciones de duplicados y responsive 640 px)
y `docs/architecture/04-api-and-component-contract.md` (8 líneas de contrato coherentes con
OpenAPI/tipos). Ambos están directamente ligados a este bloque y no tocan rutas prohibidas; no
afectan `CA-01`..`CA-04` ni el DoD. Evidencia: `IMP7-T03-tester-scope.txt`.

**Transparencia del arnés del Tester:** una versión previa de mi espera de `CA-04` evaluó la fila
eliminada antes de que `/import-review` hidratara el lote; el diagnóstico mostró `samples: []`
(la lista aún estaba vacía) y la fila apareció al pintar la hidratación. Se corrigió la espera
(exigir la fila restante visible y estabilidad ≥ 1 s) y las **3 corridas finales** dieron 52/52, con
Gate 61/61. No hubo defecto de producto ni se relajó ninguna aserción. Nota:
`IMP7-T03-tester-race-note.txt`.

**Arnés E2E permanente:** el único cambio en `tests/e2e/battery.py` dentro de `4faa4b8..9fbccaa`
refuerza `S58` (singular exacto `1 duplicado sin resolver`); no se debilitó ninguna aserción ni se
añadieron `page.route`/`force`/`nth()` posicional.

---

## 8. Residuales (sin `G-10`, diferidos)

| ID | Residual | Estado |
|---|---|---|
| `IMP7-T03-A03` | `GET`/`PATCH` de `/documents/{id}` no verifican propiedad del borrador (preexistente, fuera del diff IMP7) | **Diferido a `P-05b`** (decisión de producto) |
| `IMP7-T03-A04` | `check-duplicates` fail-open en el primer montaje si la consulta falla | **Diferido a `P-05b`** |
| `IMP7-T03-A07` | Borrado físico del reemplazado *best-effort* silencioso | **Diferido a `P-05b`** |
| `IMP7-T03-A08` | Borrador huérfano si se pierde la respuesta de red | **Diferido a `P-05b`** |
| `IMP7-T03-A09` | Instrumentación del arnés permanente (`rAF`/`pushState`/`setInterval`) | **Diferido documentado** (medición, no ocultamiento) |
| `IMP7-T03-A10` | `trim()` SQL (solo espacios) vs `.strip()` Python | **Diferido a `P-05b`** |
| `L2-I01`/`L2-I02` | Ventana *check-then-act* teórica y rótulo antiguo en `IMP7-T02-developer.md` | **INFO diferido** |
| Alcance | 2 archivos justificados fuera de la lista literal (`styles.css`, doc 04) | **Observación para CTO** |

No se declara ningún `RIESGO ACEPTADO` ni existe `G-10`. `A01`, `A02`, `A05`, `A06` y `A11` quedan
resueltos y verificados por efecto real; `A03` es el único `MEDIUM` abierto, preexistente y ajeno al
diff de IMP7.

---

## 9. Dictamen (7 campos)

| Campo | Contenido |
|---|---|
| **Rol** | `Tester` independiente de DocLenz, sesión hija separada; sin edición de producto, tests, contratos, `STATE.md`, `docs/sdd` ni `docs/images`. |
| **Alcance** | `IMP7-T03` (`CA-01`..`CA-04`, integridad `A01`/`A11`/`A02`, consola/red) + regresión E2E, suites, estáticos, contratos, auditorías, higiene/teardown y alcance de commits sobre `HEAD 9fbccaa`. |
| **Evidencia** | 52/52 aserciones en vivo (3/3 corridas finales), Gate 61/61, `IMP7-T03-tester-{live,live-results.json,gate,suites,static,hygiene-teardown,race-note,scope}.txt|json` y 3 capturas `IMP7-T03-tester-ca0{1,3,4}-*.png`, con rutas normalizadas a `<PROJECT_ROOT>` y P4 = 0. |
| **Criterios** | `CA-01` **PASSED**, `CA-02` **PASSED**, `CA-03` **PASSED**, `CA-04` **PASSED**; `A01` y `A11` **PASSED** (422 atómico sin efectos); `A02` **PASSED** (UI impide el par duplicado). |
| **Regresión** | Gate **61/61** (S39/S42/S56..S59 PASSED, 0 pageerror, 0 5xx); backend **693+3** en ambos órdenes; frontend **373/45 archivos**; `ruff`/`mypy --strict (87)`/`tsc`/`eslint`/`build` en 0; contratos 0 drift, guardia **4/4**, **35** `operationId` únicos; `uv audit`/`pnpm audit` 0; higiene **0**; teardown **0**; 0 push. |
| **Residuales** | `A03` (MEDIUM preexistente), `A04`, `A07`, `A08`, `A09`, `A10` y `L2-I01/I02` diferidos sin `G-10`; 2 archivos de alcance justificados y notificados al CTO. Ninguno bloquea `CA-01`..`CA-04` ni el Gate. |
| **Firma** | `Tester` — DocLenz · `2026-12-02` · **`CONFORME / PASSED`**. |

---

*Reporte append-only del Tester. Sin cambios de producto, tests permanentes, contratos, `STATE.md`,
`docs/sdd` ni `docs/images`; 0 `git push` (`G-12`); `temporary/` no se borró (`G-11`).*
