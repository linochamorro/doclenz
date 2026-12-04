# IMP10-T03 — Tester independiente · verificación final de `P-05-IMP10`

- **Bloque:** `P-05-IMP10` · **Tarea:** `IMP10-T03` (verificación independiente) · **Rol:** `tester` · **Fecha:** `2026-12-03`
- **HEAD verificado:** `0a51aad` (`test(IMP10-T03): cover selection at mobile and dark theme in e2e`), producto `a965cdf`, sin `git push`.
- **Commits del bloque:** `4cd96bc`, `802ad74`, `9cf5e26`, `bc40f76`, `5a035fa`, `91be2c2`, `4b40c52`, `a965cdf`, `0a51aad`.
- **Método:** Playwright real sobre Uvicorn + Vite reales con SQLite aislada del arnés, 0 mocks, 0 `page.route`, 0 `context.route`, 0 `force`, 0 `nth()` posicional; suites, estáticos, contratos y auditorías reejecutados de forma independiente.
- **P4 = 0** · 100 % datos sintéticos · Sin dependencias nuevas · Sin Docker · Sin APIs LLM · Sin `G-10` · **Sin editar producto, tests, contratos, `STATE.md` ni `docs/sdd`**.
- **Dictamen:** **`CONFORME / PASSED`**.

---

## 1. Entrada, independencia y límites

**Leído:** `AGENTS.md`, `STATE.md`, `.agents/roles/tester.md`, `docs/sdd/packages/P-05-IMP10-viewer-zoom-edited-badge-reextract.md`, `reports/implementation/IMP10/IMP10-T01-developer.md`, `IMP10-T02-developer.md`, `IMP10-T02-designer.md`, `reports/audits/IMP10/IMP10-T03-auditor.md`, el diff `d01c995..0a51aad` y las fuentes de `frontend/src/features/{viewer,library,search,receipts}` y `backend/app/domain/receipts.py` + `modules/{ingestion,search}`.

**Independencia:** no se reutilizaron los escenarios ni las aserciones de `S64`..`S69` para el veredicto en vivo. Se escribió un script propio (`temporary/imp10-t03-tester/live_verify.py`) que solo reutiliza la infraestructura de arranque y los fixtures del arnés (`start_environment`/`stop_environment`, cuentas sintéticas y provisionamiento), y añade comprobaciones no cubiertas por el Gate: **indeterminado real** del maestro de Biblioteca, **persistencia de la confirmación tras el refetch** medida tras la respuesta real, y **caso de dirección sin prefijo sobre el `RUC`** en el parser.

**Transparencia de arnés:** las dos primeras ejecuciones del script propio fallaron por defectos de mi arnés, corregidos sin tocar producto: (1) `CA-02` asumía un comprobante sembrado que la SQLite aislada no tiene — se crea el duplicado real por API; (2) `CA-04` enviaba `title=<archivo>` y enmascaraba el título extraído — se sube sin `title` para ejercitar el parser. La versión final pasó **6/6 en tres ejecuciones consecutivas** (69,62 s · 73,03 s · 88,72 s).

**Límite declarado:** para el reconocimiento puramente visual del login no se usó el flujo de `/login` en el script en vivo: cada contexto obtiene la cookie `HttpOnly` real con `POST /api/v1/auth/login` antes de la primera navegación, evitando el `401` esperado de `auth/me` sin sesión y permitiendo medir con honestidad «0 `console.error`» en las pantallas bajo prueba. El flujo de login real sigue cubierto por el Gate E2E completo (`S00`/`S04`, entre otros).

---

## 2. Verificación en vivo (Playwright real, 0 mocks)

**Resultado: 6/6 checks PASSED en tres corridas consecutivas** (`IMP10-T03-tester-live.json` y `.txt`; salida cruda en `IMP10-T03-tester-hygiene.txt`).

### `CA-01` — Zoom del visor

| Comprobación | Resultado real |
|---|---|
| Controles y a11y ES | `role="group"`, `aria-label="Zoom de la imagen"`; `−`/`+`/`Restablecer`; indicador `aria-live="polite"` |
| Límites y pasos | 100 → `[125,150,175,200,225,250,275,300]`; `+` deshabilitado en 300; `[275…50]`; `−` deshabilitado en 50; `Restablecer` deshabilitado en 100 |
| Scroll interno | A 300 %: `overflowX:auto`, `clientWidth=550 < scrollWidth=1602`, `img.style.width="300%"` |
| Overflow global | 0 en 1440×900 y 0 en 360×800 |
| Reset por página | PDF multipágina: 150 % → «Página 2» → **100 %** |
| Reset por documento | Navegación SPA real (`popstate`) a otro comprobante: **100 %** |
| Claro/Oscuro + ES/EN | `Image zoom`, `Zoom out`, `Zoom in`, `Reset zoom to 100%`; 200 % con scroll interno y overflow 0; 360×800/Claro/ES y 360×800/Oscuro/EN verificados |

### `CA-02` — «Editado» y confirmación individual

| Comprobación | Resultado real |
|---|---|
| Duplicados intactos | La carpeta con la boleta B002-77 muestra badge de duplicado; «Cargar nuevamente» conserva la fila |
| «Cambios sin guardar» | Al volver al lote con un cambio aparece el diálogo; «Seguir editando» conserva el valor |
| `Guardar en el lote` | API real: `review_status="draft"`, `is_manually_edited=true`, emisor persistido; fila con badge **`Editado`** y contador **`Editados: 1`** |
| `Guardar y confirmar` | API real: `review_status="confirmed"`, emisor persistido; era el último pendiente → navega a **`/library`** |
| `sessionStorage` | El documento sale de `imported_documents`; `imported=0` y `total_found=0`; `/import-review` queda vacío («Importa una carpeta») |

### `CA-03` — Progreso vivo de «Re-extraer datos»

| Comprobación | Resultado real |
|---|---|
| Botón | Deshabilitado durante el proceso y rehabilitado al final |
| Barra y etiqueta | `<progress max=100 aria-valuenow=valor aria-valuemin=0 aria-valuemax=100>`; **una sola** barra y **una sola** etiqueta viva por muestra; texto sin duplicados |
| Progresión (imagen normal) | `[10, 17, 24, 31, 38, 45, 52, 59, 66, 100]` (varía con la latencia real del OCR; el tope es siempre 92) |
| Progresión (imagen sintética 3×, OCR más lento) | `[10, 17, 24, 31, 38, 45, 52, 59, 66, 73, 80, 87, 92, 100]` → **10 → 92 → 100** observado |
| Confirmación tras refetch | `Datos re-extraídos.` sigue visible después del `GET` de detalle (2×200) y 1,5 s después; no desaparece (loops 1–2) |
| Campos actualizados | El emisor editado localmente («Temporal sin guardar») se sustituye por el valor re-extraído persistido (`Comercial La Esquina S.A.C.`), igual al `GET` de la API |

### `CA-04` — Razón social del emisor

| Caso | Resultado real |
|---|---|
| Logo 2 líneas + eslogan + razón social + `RUC:` | `issuer_name = DISTRIBUIDORA DEL VALLE S.A.C.`; ni `COMERCIO DEL VALLE` ni el eslogan; `issuer_ruc=20123456786`; título extraído con la razón social; visible en el visor |
| Dirección sin prefijo sobre el `RUC` | `Los Olivos 321, Lima` **no** se captura; `issuer_name = Comercial del Sur` |
| Sin regresión en fixtures existentes | `factura-sunat.pdf` y `factura-a4-sunat-sol.pdf` → `Inversiones Ñandú S.A.C.`; `boleta-ose-efact.pdf` → `Servicios Andinos S.A.C.`; `boleta-retail-bh37.pdf` → `Comercial Moderna S.A.C.` |

### `CA-05` — Biblioteca (`/library`)

| Comprobación | Resultado real |
|---|---|
| Maestro e indeterminado | Con 1 fila marcada, `library-select-all.indeterminate === true`; «Seleccionar todos» marca solo eliminables; desmarcar limpia y oculta la barra |
| Contador y limpieza | `1 seleccionados` / `2 seleccionados`; «Limpiar selección» oculta la barra |
| Confirmación y borrado | Diálogo `Comprobantes seleccionados: 2.`; `bulk-delete` real → `2 comprobantes eliminados.` |
| Refresco | Filas desaparecen sin recargar; `GET /api/v1/documents/{id}` → **404**; `GET /api/v1/settings/quota` vuelve a responder 200 y el uso baja |
| RBAC | `user` ve el checkbox ajeno `disabled` con `title`/`aria-label` «Sin permiso para eliminar comprobantes de otro usuario»; sin botón de borrado |
| Responsive/Oscuro/EN | 360×800/Oscuro/EN: checkboxes, barra (`2 selected`) y diálogo (`Selected receipts: 2.`) operables; **overflow 0** en barra y diálogo |

### `CA-05` — Búsqueda (`/search`)

| Comprobación | Resultado real |
|---|---|
| Selección | Checkbox por tarjeta + maestro; `2 seleccionados` con dos resultados reales del token |
| Cola «Ver seleccionados» | `1 de 2 → 2 de 2 → 1 de 2` con Anterior/Siguiente; cita presente; la consulta y los 2 resultados permanecen |
| Borrado | Confirmación con `Comprobantes seleccionados: 2.` → `2 comprobantes eliminados.`; tarjetas desaparecen; `GET /api/v1/documents/{id}` → **404** |
| Ajenos (`user`) | Aviso `1 seleccionados no se pueden eliminar por permisos.`; diálogo con **1**; el propio se borra (404) y el ajeno sobrevive (200) |
| Responsive/Oscuro/EN | 360×800/Oscuro/EN: cola `1 of 2 → 2 of 2`, cita y diálogo operables; **overflow 0** |

**Consola y red de la verificación en vivo:** 0 `console.error`, 0 `pageerror`, 0 HTTP 5xx y 0 HTTP 4xx en las tres corridas. Teardown: `port 8000: 0 listeners`, `port 5173: 0 listeners`, workdir eliminado.

---

## 3. Gate E2E Human-Like completo

```text
DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP10/evidence
DOCLENZ_E2E_EVIDENCE_STEM=IMP10-T03-tester-e2e
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
```

| Métrica | Resultado |
|---|---|
| Nodos pytest | **71 passed / 0 failed** (`367.22 s`) |
| Batería | `counts = {total: 70, passed: 70, failed: 0, screenshots: 16}` |
| `S64` (CA-01) | **PASSED** — 300/50, disabled, scroll interno, overflow 0 en 1440/360, Claro/Oscuro y ES/EN |
| `S65` (CA-02) | **PASSED** — `draft` + `is_manually_edited`, badge `Editado`, `Editados: 1`, confirmación y `/library` |
| `S66` (CA-04) | **PASSED** — `INVERSIONES SALUD TOTAL S.A.C.` y título extraído |
| `S67` (CA-03) | **PASSED** — `[10…87, 100]`, barra/etiqueta única, botón rehabilitado, `Datos re-extraídos.` |
| `S68`/`S69` (CA-05) | **PASSED** — selección, cola, borrado, 404, cuota, RBAC y 360×800/Oscuro/EN sin overflow |
| `pageerror` | **0** |
| HTTP 5xx | **0** |
| HTTP 4xx | 87, todos esperados (`401` de `auth/me` sin sesión y login fallido, `404` de comprobantes borrados, `415` de `.txt`, `422` de no-comprobante/pasarela) |
| Teardown | 0 listeners en 8000/5173; workdir eliminado; solo se reescribieron las 2 capturas del visor (restauradas con `git checkout -- docs/images`) |

Evidencias: `IMP10-T03-tester-e2e-pytest.txt`, `IMP10-T03-tester-gate.txt`, `IMP10-T03-tester-e2e-{results.json,results.txt,console.json,console.txt,green.txt}`.

---

## 4. Suites de regresión

| Suite | Comando | Resultado |
|---|---|---|
| Backend canónico | `tests/unit tests/integration tests/evals` | **718 passed, 3 skipped, 0 failed** (`418.30 s`) |
| Backend invertido | `tests/evals tests/integration tests/unit` | **718 passed, 3 skipped, 0 failed** (`463.01 s`) |
| Frontend | `pnpm --dir frontend test -- --run` | **57 archivos / 469 tests passed / 0 failed** (`64.31 s`) |
| `typecheck` | `tsc --noEmit` | **0 errores** |
| `lint` | `eslint src` | **0 errores** |
| `build` | `tsc --noEmit && vite build` | **OK** (2252 módulos; solo el aviso preexistente de chunk > 500 kB) |

Aritmética backend: base `694` + `20` de IMP10-T01 + `4` del loop A01/A02 = `718`. Aritmética frontend: base `421` + `10` API + `14` visor + `17` selección + `4` loop 1 + `3` loop 2 = `469`. Evidencia: `IMP10-T03-tester-suites.txt`.

---

## 5. Estáticos, contratos y auditorías

| Comprobación | Resultado |
|---|---|
| `uv run ruff check .` (backend) | **All checks passed** |
| `uv run mypy --strict app` (backend) | **0 issues en 87 archivos** |
| `export-contracts.py --check` | **0 drift** («Contratos sincronizados y hashes válidos») |
| `tests/unit/test_contract_guard.py` | **4 passed** |
| `operationId` del OpenAPI | **36 operaciones / 36 únicas**; incluye `bulk_delete_documents_api_v1_documents_bulk_delete_post` |
| `uv audit` | **0 vulnerabilidades / 0 estados adversos** en 74 paquetes |
| `pnpm audit` | **0 vulnerabilidades** |

Evidencia: `IMP10-T03-tester-static.txt`.

---

## 6. Higiene, teardown y alcance

| Comprobación | Resultado |
|---|---|
| `check-hygiene.py` | **0 findings (P4 = 0)** tras cada escritura de evidencia |
| Teardown de la verificación en vivo | 0 listeners en 8000/5173; workdir del arnés eliminado |
| Teardown del Gate | 0 listeners en 8000/5173; workdir eliminado; capturas restauradas |
| Listeners al cierre | **0** en 8000 y 5173 |
| `docs/images/` | Restaurado; **sin cambios en Git** |
| `temporary/`, `IMP/`, `IMP2/` | Intactos (solo se añadió `temporary/imp10-t03-tester/`; sin entradas en Git para `IMP/`/`IMP2/`) |
| Push | **0** (`git remote -v` vacío; sin remoto configurado) |
| Alcance `d01c995..0a51aad` | Solo `backend/app/{domain/receipts.py, modules/ingestion, modules/search}`, `frontend/src/{features,shared,styles.css}`, `tests/{unit,integration,frontend,e2e}`, `docs/architecture/*` (contratos) y `reports/implementation/IMP10/*` |
| Prohibidos | **0** cambios en `docs/images`, `STATE.md` y `docs/sdd/tasks.md` dentro del rango |
| Árbol de trabajo | `STATE.md` modificado y `.pi/`, paquete `P-05-IMP10`, `IMP10-T0{1,2}-task.md` y `reports/audits/IMP10/` sin versionar: material de gobernanza previo, fuera de los commits auditados (ver `A08`) |

Evidencias: `IMP10-T03-tester-hygiene.txt`, `IMP10-T03-tester-scope.txt`.

---

## 7. Contraste con el Auditor (`IMP10-T03-auditor.md`)

| Hallazgo | Estado tras esta verificación |
|---|---|
| `A01` MEDIUM — dirección sin prefijo como emisor | **REMEDIADO** en `a965cdf`: el fixture con `Los Olivos 321, Lima` sobre el `RUC` devuelve `Comercial del Sur` en vivo; sin regresión en 4 fixtures |
| `A02` MEDIUM — huérfanos y cuota tras fallo físico | **REMEDIADO** en `a965cdf`: `_delete_replaced_files` continúa por archivo ante errores inesperados; cubierto por la prueba inyectada y por la suite canónica/invertida |
| `A03` MEDIUM — cobertura 360/tema de selección | **REMEDIADO** en `0a51aad`: `S68`/`S69` miden 360×800/Oscuro/EN con overflow 0; confirmado también en vivo |
| `A04` LOW — `can_delete` fail-open | Diferido a `P-05b`; el backend sigue siendo la autoridad (`forbidden_ids`/403) |
| `A05` LOW — navegación basada solo en `imported_documents` | Diferido a `P-05b`; flujo normal verificado |
| `A06` LOW — maestro sin eliminables / `indeterminate` sin prueba | `indeterminate` **verificado en vivo**; el caso «sin eliminables» queda como mejora LOW para `P-05b` |
| `A07` LOW — pluralización ES/EN | Observado en vivo (`1 seleccionados`, `1 comprobantes eliminados.`); copy diferido a `P-05b` |
| `A08` INFO — evidencia `IMP5-T04` dentro de IMP10, paquete/tasks sin versionar y `STATE.md` desfasado | Confirmado y **diferido al cierre documental**; no afecta al producto |
| `A09` INFO — formato y clave i18n sin uso | Diferido a `P-05b`; `tsc`/`eslint` en 0 |

**No hay `CRITICAL` ni `HIGH`.** No se emite `RIESGO ACEPTADO` ni se consume `G-10`; los diferidos son LOW/INFO con destino `P-05b` o cierre documental.

---

## 8. Incidencias y observaciones

1. **Arnés propio (no producto):** `CA-02` requería un duplicado real inexistente en la SQLite aislada y `CA-04` enviaba `title` explícito; ambos se corrigieron en el script sin tocar producto ni tests. La versión final pasó 3/3 ejecuciones.
2. **`S67` del Gate** no alcanza 92 % porque el OCR de la imagen pequeña responde en ~2 s; la evidencia en vivo con una imagen sintética 3× demuestra el recorrido completo `10 → 87 → 92 → 100` sin mocks. La aserción del Gate no se relajó.
3. **`A07`** (pluralización) es visible en el flujo de `user`, pero es un defecto de copy LOW ya inventariado para `P-05b`; no bloquea `CA-05` (conteo y efecto de borrado son correctos).
4. **`A08`** vuelve a dejar `IMP5-T04-dev-bootstrap.{json,txt}` dentro de `IMP10/evidence` por el escenario `S29`; se documenta como observación de proceso, no como defecto funcional.

---

## 9. Declaración final

- `CA-01` **PASSED** · `CA-02` **PASSED** · `CA-03` **PASSED** · `CA-04` **PASSED** · `CA-05` **PASSED**.
- Gate E2E Human-Like **71/71** · backend **718+718** (+3 skipped en ambos órdenes) · frontend **469/469**.
- Estáticos, contratos (0 drift, guardia 4/4, 36 `operationId`), auditorías de dependencias e higiene en **0**; teardown **0 listeners**; **0 push**.
- **Dictamen del Tester: `CONFORME / PASSED`.** `P-05-IMP10` queda listo para la revisión del CTO y la validación manual de Lino, con los residuales LOW/INFO de `P-05b` y el cierre documental (`A08`) pendientes.

*Fin del reporte — `IMP10-T03-tester.md` (append-only).*
