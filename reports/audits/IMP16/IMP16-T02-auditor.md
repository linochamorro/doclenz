# Auditoría estática y de seguridad — `IMP16-T02` (`P-05-IMP16`: login dividido, duplicados en carga individual, ruta de almacenamiento con «Cambiar» y fix de «Editar en lote»)

- **Tarea:** `IMP16-T02` · **Bloque:** `P-05-IMP16` · **Riesgo:** `2` (auditoría estática y de seguridad de un cambio de UI + flujo de reemplazo con RBAC).
- **Rol:** `Auditor` independiente en sesión hija separada. Solo lectura de producto, pruebas, contratos, evidencias y estado; únicamente se escribieron este reporte y tres evidencias en `reports/audits/IMP16/`.
- **Base auditada:** `HEAD 9d17982` (`test(IMP16-T02): cover login split, single dupes, storage picker and bulk fix`), producto `72cd552` (`feat(IMP16-T01)`), sobre `2955c04` (cierre `P-05-IMP15`). Sin remoto y sin `push`.
- **Rango de diff:** `2955c04..9d17982` — 8 archivos de producto + 1 binario estático, 13 de pruebas, el paquete SDD, el contrato de UI documentado y los reportes/evidencias de `IMP16`.
- **Fecha:** `2026-12-09` · **P4 = 0** · 100 % datos sintéticos · sin secretos · sin `G-10`.
- **Dictamen:** **`READY_WITH_CONCERNS`** — **0 `CRITICAL` / 0 `HIGH` / 1 `MEDIUM` / 3 `LOW` / 5 `INFO`**; **0 `RIESGO ACEPTADO`** (no existe `G-10`).
- **Evidencias (misma carpeta, `P4 = 0`):** `IMP16-T02-auditor-static.txt`, `IMP16-T02-auditor-scope.txt`, `IMP16-T02-auditor-ca02.txt`.
- **G-11:** `temporary/` no fue leído, modificado ni eliminado.

> La conformidad funcional (`PASSED`/`NO-PASSED`) es del Tester independiente y del Gate E2E; este informe no la emite y no ejecutó Gate, suites, servidores ni `pnpm build`.

---

## 1. Alcance, método y cobertura

**Leído (solo lectura):** `AGENTS.md`, `STATE.md`, `.agents/roles/auditor.md`, el paquete `P-05-IMP16`, `IMP16-T0{1,2}-task.md`, `IMP16-T01-designer.md`, `IMP16-T02-e2e.md`; frontend `features/auth/LoginView.tsx`, `features/viewer/DocumentView.tsx`, `features/viewer/ReceiptEditor.tsx`, `features/settings/components/SystemTab.tsx`, `features/search/SearchView.tsx`, `features/search/components/BulkEditDialog.tsx`, `shared/i18n/dictionaries.ts`, `shared/api/hooks.ts`, `shared/api/v1-planned-types.ts`, `shared/domain/rbac.ts`, `styles.css`; backend `modules/ingestion/routes.py`, `modules/ingestion/schemas.py`, `modules/settings/routes.py`, `modules/system/routes.py`, `adapters/storage/local_quota.py`; pruebas `tests/frontend/imp16-t01-*.test.tsx`, los 8 ajustes de mocks, `tests/e2e/battery.py` (S88..S91), `tests/unit/test_openapi_security_contract.py`; contratos `docs/architecture/openapi-v1.json` + `contracts-manifest.json`; evidencias `IMP16-T0{1,2}-*`.

**Checks ejecutados (sin Gate, suites, servidores ni `pnpm build`):**

| Check | Resultado real |
|---|---|
| `check-hygiene.py` | **0 findings** (`P4 = 0`) sobre el árbol completo |
| `ruff check backend` (config del proyecto) | `All checks passed!` |
| `mypy --strict backend/app` | **0 issues, 92 archivos** |
| `export-contracts.py --check` | Contratos sincronizados y hashes válidos (**0 drift**) |
| Contratos (cálculo propio sobre `openapi-v1.json`) | **42 operaciones / 42 `operationId` únicos, 0 duplicados, 0 sin id** |
| Alcance | 0 cambios en `backend/`, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, `temporary/`; 0 dependencias nuevas; 0 Docker; 0 LLM |
| Redacción/análisis del diff | 0 `dangerouslySetInnerHTML`/`innerHTML`/`eval`, 0 URL externa nueva, 0 ruta absoluta del host, 0 `console.*`/storage nuevo |

**Cobertura y límites:**

- **Git:** `HEAD 9d17982` + diff completo desde `2955c04`; sin remoto. Cobertura de archivos: `SUFFICIENT`; historial/refs no escaneados (no aplica a este bloque).
- **Ejecución funcional:** Tester en paralelo; aquí solo lectura de evidencias. Agregados recalculados desde `IMP16-T02-e2e-results.txt`: **92 PASSED / 0 FAILED** (`S88`..`S91` PASSED) + `test_e2e_screenshots` = **93/93**; consola declarada con **0 `pageerror`** y **0 respuestas ≥500**.
- **Navegador:** se inspeccionaron las capturas reales `IMP16-T02-e2e-login-{light,dark}-{1440,360}.png` y `...-fallback-1440.png`: 2 columnas equilibradas en 1440, apilado en 360, hero real en 1440/360 y SVG de respaldo sin `<img>` roto en la captura de fallback.
- **Cobertura estática:** `SUFFICIENT` (layout, fallback, i18n/a11y, RBAC de reemplazo, `storage_path`, snapshot de lote, contratos, higiene, alcance). **Cobertura de ejecución:** `LIMITED` (delegada al Tester y a la validación manual del picker nativo).

---

## 2. Veredicto por criterio

### `CA-01` — Login dividido en 2 columnas con hero y copy de impacto — **CONFORME**

- **Dos columnas desde 960 px, una en móvil:** `.login-split` es `grid-template-columns: minmax(0, 1fr)` (`styles.css:653-661`) y `@media (min-width: 960px)` la vuelve `repeat(2, minmax(0, 1fr))` con `gap: 56px` y `min-height` acotado (`styles.css:757-775`); `.login-view` pasa a `max-width: 1120px` centrado (`:646-651`). En 360 no hay fila fija: el E2E mide 1 columna y `overflow == 0` en Claro y Oscuro (`battery.py:8747-8773`).
- **Hero con fallback real, sin imagen rota:** `LoginView.tsx:165-182` superpone `<img src="/login-hero.png">` sobre el SVG `LoginHeroIllustration` (`:32-113`, `data-testid="login-hero-fallback"`, `aria-hidden`); solo conmuta a `image` si `naturalWidth > 0` (`:175-178`) y `onError` desmonta el `<img>` (`:179`). El fallback se valida bloqueando **solo** el asset (`battery.py:8776-8806`) con `brokenImages == 0`. 0 recursos externos en el SVG (usa tokens `--color-*`).
- **Copy ES/EN:** `dictionaries.ts:95-102` (ES) y `:898-905` (EN); paridad garantizada por `en: Record<TranslationKey, string>`. El E2E verifica titular ES/EN y 3 puntos (`battery.py:8688-8702`).
- **Tarjeta intacta, a11y:** `h2` «Iniciar sesión», `label htmlFor` + `required`/`aria-required` en `#login-username`/`#login-password` (`LoginView.tsx:204-244`), error con `role="alert"` (`:235-239`), login real con redirección verificada en `S88`.
- **Contraste/Claro-Oscuro:** tokens vigentes medidos por el Designer (`IMP16-T01-designer.md:118`): accent/bg 5.67:1 Claro y 8.74:1 Oscuro; muted-fg/bg 7.24:1 y 9.09:1; todo ≥ 4.5:1. 0 gradientes en el bloque nuevo.
- **Observaciones:** `I01` (peso del asset) y `I02` (ilustración clara sobre tema Oscuro) — ver §5.

### `CA-02` — Duplicado en carga individual — **CONFORME CON RESERVA `MEDIUM` (`M01`)**

- **Ámbito correcto:** `DocumentView.tsx:852` habilita `duplicateCheck` solo con `!fromImportReview && isDraft`; el flujo del lote conserva `batchActions` y su semántica (`:849-874`), y la prueba 3 lo fija (`imp16-t01-single-duplicates.test.tsx:258-267`).
- **Consulta y re-consulta:** `ReceiptEditor.tsx:513-538` consulta `check-duplicates` con `[documentId]` al montar, al cambiar la tupla (200 ms de agrupación) y tras `Re-extraer datos` (`:574-577`), descartando respuestas obsoletas por secuencia (`:519-527`).
- **Alerta con dos decisiones no redundantes:** `ReceiptEditor.tsx:795-870` pinta `[data-testid="viewer-duplicate"]` con `role="group"`, `Conservar ambos` y `Reemplazar anterior` (`aria-pressed`), y deshabilita el segundo con motivo si `can_replace=false` (`:456-457, 848-866`). `Eliminar` sigue apuntando solo al borrador actual (`DocumentView.tsx:568-580`), sin tocar el anterior.
- **Bloqueo de `Guardar` sin decisión:** `duplicateBlocked` (`:455-458`) deshabilita el botón (`:1108`) con `aria-describedby` (`:1110`) y aviso `[data-testid="viewer-duplicate-save-blocked"]` (`:855-865`); `save()` aborta por defensa (`:747-751`).
- **Reemplazo seguro y RBAC:** `saveReplacing()` (`:668-708`) hace `PATCH` con `keep_draft=true` y, solo si tuvo éxito, `confirm-batch` con `replace_pairs=[{document_id, replace_document_id}]`; si falla el PATCH no confirma nada y si falla el `confirm-batch` el borrador editado permanece con aviso (`:696-702`). Backend: `_validated_replace_targets` (`routes.py:1245-1306`) exige borrador propio (o admin), existente **confirmado**, propiedad del existente (`403` si es ajeno) y **misma tupla normalizada**, todo antes de mutar; `confirm_batch` borra y confirma en un único `commit` (`:1359-1383`) y elimina los archivos después (`:1309-1327`). `S89` captura el `PATCH keep_draft=true` + `confirm-batch` reales, el 404 del anterior, el `can_replace=false` del `user` y el 403 implícito (`battery.py:8908-9073`).
- **Reserva `M01`:** la re-consulta viaja solo con el id y el backend recalcula la tupla desde la BD, por lo que una corrección manual de `tipo/serie/correlativo` **sin guardar** no puede detectar el duplicado. Detalle, cadena de código y escenario en §5 y en `IMP16-T02-auditor-ca02.txt`.

### `CA-03` — Ruta de almacenamiento solo con «Cambiar» + picker + confirmación — **CONFORME**

- **Lectura obligatoria:** `#settings-storage-path` es `readOnly` con `aria-readonly="true"`, `aria-describedby` y clase `input-readonly` (`SystemTab.tsx:394-421`; estilo `styles.css:1839-1856`). Sin `onChange`, el campo no puede alterarse aunque se fuerce un evento (prueba 2, `imp16-t01-storage-path.test.tsx:137-143`).
- **`Cambiar` solo por picker:** botón `settings-storage-change` con `aria-busy` (`SystemTab.tsx:403-416`) → `usePickFolder` → `POST /api/v1/system/pick-folder` (`:280-302`). `supported:false` muestra aviso de entorno gráfico y **no** abre diálogo ni habilita escritura (`:286-289, 421-429`); carpeta igual → aviso (`:293-296`); carpeta distinta → `role="dialog"` con ruta actual/nueva, `Cancelar` y `Confirmar cambio`, focus trap y Escape (`:490-546`; `useFocusTrap` `:217-221`).
- **Confirmación explícita + validación backend:** confirmar envía `PATCH settings/system` con `storage_path` y la cuota vigente (`:314-335`). El endpoint exige `require_admin` (`settings/routes.py:159`), `require_cookie_write_origin` (`:163`), valida cuota mínima y sobre-uso (`:181-187`), y valida la ruta destino con `LocalQuotaStorageAdapter` (`:189-195`): rechaza raíz de volumen, rutas protegidas, `..`, symlink/junction y **hace una escritura de prueba** para verificar permisos (`local_quota.py:86-138`), además de exigir que los objetos existan en la nueva raíz antes de migrar (`settings/routes.py:197-210`).
- **Sin bypass por API directa:** no hay endpoint nuevo ni ruta alternativa; el `PATCH` sigue siendo `admin` + CSRF y validado. La UI de `Sistema` solo se renderiza con `canManageSystem(user)` (`SettingsView.tsx:35,104-111`; `rbac.ts:47-49`).
- **Límite declarado:** el diálogo real de Windows con selección de carpeta y el `PATCH` posterior no son ejecutables en headless; quedan cubiertos por vitest (8 pruebas) + validación manual de Lino (`L03`).

### `CA-04` — Fix de «Editar en lote» — **CONFORME**

- **Snapshot al abrir:** `SearchView.tsx:140-145` crea `bulkDocumentIds` y `openBulkEdit` lo congela con `[...selectedIds]` (`:241-248`). `handleBulkApply` usa **solo** ese snapshot (`:250-262`), con guarda de lista vacía (`:253-255`). El botón que abre el modal solo existe con selección ≥ 1 (`:354-376`), por lo que el snapshot nunca nace vacío.
- **Error y éxito excluyentes:** `setBulkError(false)` + `setBulkResult(null)` antes de enviar (`:256-257`), `setBulkResult` + `setBulkError(false)` al éxito (`:263-268`), `setBulkResult(null)` + `setBulkError(true)` al fallo (`:272-275`); el diálogo además renderiza `error && !result` / `result && !error` (`BulkEditDialog.tsx:240-254`).
- **Sin reenvío accidental:** `applied` se activa con el resultado (`BulkEditDialog.tsx:105-115`), deshabilita «Aplicar» (`:261`) y se rearma al tocar cualquier campo (`:124-135, 202-233`). `S91` fuerza un clic por DOM tras el éxito y confirma **1 solo** `POST` con ids no vacíos (`battery.py:9194-9202`).
- **Refresco y cierre:** la mutación invalida las vistas de comprobantes (`hooks.ts:756-769`) y el E2E verifica el refresco con los mismos filtros (`battery.py:9212-9221`); `Cerrar` limpia resultado, error y snapshot (`SearchView.tsx:279-284`) y reabrir no muestra residuos (`battery.py:9226-9233`).

---

## 3. Contratos, alcance y seguridad general — **CONFORME**

- **0 drift / 42 `operationId`:** `export-contracts.py --check` → «Contratos sincronizados y hashes válidos»; cálculo propio → 42 operaciones, 42 ids únicos, 0 duplicados, 0 sin id. No se añadió ni modificó ningún endpoint (0 cambios en `openapi-v1.json`, `schema.ts` ni el manifiesto).
- **Diff acotado:** 0 cambios en `backend/`, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, `temporary/`, dependencias, Docker o LLM. El contrato de UI se documentó en `docs/architecture/04-api-and-component-contract.md §18`.
- **RBAC:** el reemplazo exige borrador propio y existente propio (o `admin`) tanto en la UI (`can_replace`) como en el backend (`routes.py:1276-1286`); la ruta de almacenamiento exige `admin` + CSRF. No se relajó ningún permiso.
- **Inyección/XSS:** 0 `dangerouslySetInnerHTML`, 0 `innerHTML`, 0 `eval`, 0 `javascript:`; el hero no usa HTML crudo y el SVG es JSX con tokens.
- **Secretos y privacidad:** `check-hygiene = 0`; 0 credenciales, 0 tokens, 0 datos reales en producto, pruebas, reportes ni evidencias. `login-hero.png` es sintético (inspeccionado visualmente: 0 nombres, RUC, importes o marcas).
- **Dependencias:** 0 altas/bajas en `pyproject.toml`, `uv.lock`, `package.json` o `pnpm-lock.yaml`.
- **Pruebas existentes:** los 8 archivos ajustados solo añaden stubs de `useCheckDuplicates`/`useConfirmBatch`/`usePickFolder` a mocks que reemplazan el módulo completo; ninguna aserción previa se relajó, retiró o marcó como skip.
- **Contratos de rol/estado:** el task packet de `IMP16-T02` y `.pi/` están sin versionar (esperado en el cierre). La guardia de contrato (4/4) y las suites backend/frontend no se re-ejecutaron aquí: son del Tester/Architect.

---

## 4. Mapa de evidencia por hallazgo (tabla de severidades)

| ID | Sev. | CA | Condición (resumen) | Evidencia | Recomendación |
|---|---|---|---|---|---|
| `M01` | MEDIUM | CA-02 | La re-consulta al editar la tupla no usa los valores editados | CORROBORATED | REMEDIATE |
| `L01` | LOW | CA-02 | Un fallo de `check-duplicates` conserva la última foto sin avisar | CORROBORATED | REMEDIATE |
| `L02` | LOW | CA-02 | Con varios duplicados confirmados, solo se reemplaza el primero con `can_replace` | CORROBORATED | DEFER |
| `L03` | LOW | CA-03 | El picker nativo real + PATCH con carpeta elegida solo está cubierto por vitest | CORROBORATED | DEFER |
| `I01` | INFO | CA-01 | `login-hero.png` pesa 616 KB y se sirve también en 360 | CORROBORATED | DEFER |
| `I02` | INFO | CA-01 | La ilustración clara se percibe como figura luminosa en Oscuro | CORROBORATED | DEFER |
| `I03` | INFO | CA-02 | Metadatos de confirmados de otros usuarios visibles en el visor | CORROBORATED | DEFER |
| `I04` | INFO | CA-02 | `confirm-batch` confirma antes de borrar archivos (huérfanos posibles) | CORROBORATED | DEFER |
| `I05` | INFO | CA-04 | `as unknown as Vars` oculta el tipo del payload del `PATCH` | CORROBORATED | REMEDIATE |

---

## 5. Hallazgos con los 7 campos obligatorios

### `M01` — MEDIUM — La detección no re-evalúa la tupla SUNAT editada sin guardar (`CA-02`)

1. **Ubicación:** `frontend/src/features/viewer/ReceiptEditor.tsx:513-538` (petición en `:524`), `backend/app/modules/ingestion/schemas.py:152-155`, `backend/app/modules/ingestion/routes.py:1186-1197` (`:1191-1193`), `tests/frontend/imp16-t01-single-duplicates.test.tsx:269-282`.
2. **Condición:** el efecto depende de la tupla editada (`:452-453, 538`) pero envía únicamente `{ document_ids: [documentId] }`; el backend recalcula la tupla desde la fila persistida, por lo que una corrección manual de `receipt_type`/`series`/`correlative` **no cambia la respuesta**. Al pulsar `Guardar` no hay decisión pendiente ni alerta y el `PATCH` confirma el documento (backend `routes.py:915`), dejando dos confirmados con la misma tupla.
3. **Evidencia:** `CORROBORATED` (lectura de código, sin navegador). Cadena completa y escenario en `IMP16-T02-auditor-ca02.txt`.
4. **Impacto:** integridad de datos del dominio. El mecanismo anti-duplicados se elude con una edición legítima de la tupla. Sin pérdida de archivos, sin exposición de datos y sin escalada de privilegios; el reemplazo atómico y su RBAC permanecen correctos.
5. **Recomendación:** `REMEDIATE` antes del cierre (o decisión explícita del CTO/Lino; **no** se marca como riesgo aceptado). Opciones: enviar la tupla candidata normalizada en `DuplicateCheckRequest` y compararla contra confirmados; o persistir el borrador con `keep_draft=true` y re-consultar la tupla guardada justo antes de confirmar; o bloquear el guardado mientras la tupla editada difiera de la persistida. Añadir prueba RED que edite la tupla y **exija la alerta real**, no un segundo envío con el mismo cuerpo.
6. **Límites:** no reproducido en navegador por contrato de esta auditoría (Tester en paralelo); la conclusión no depende del entorno, solo del contrato de entrada del endpoint y del orden PATCH→confirm.
7. **Trazabilidad:** paquete `P-05-IMP16 §2 CA-02` («re-evaluar si se editan tipo/serie/correlativo»); `IMP16-T01-designer.md:36-40` declara la re-consulta y no advierte el límite del payload.

### `L01` — LOW — Fallo silencioso de la consulta de duplicados

1. **Ubicación:** `ReceiptEditor.tsx:530-532` (`catch {}` con comentario «la consulta es informativa»).
2. **Condición:** un 401 expirado, un 500 o un corte de red dejan `duplicateMatches` con la última foto y sin señal al usuario; el guardado continúa sin alerta.
3. **Evidencia:** `CORROBORATED`.
4. **Impacto:** un duplicado puede pasar desapercibido en un fallo transitorio; no bloquea ni corrompe nada por sí mismo.
5. **Recomendación:** `REMEDIATE` (aviso no bloqueante `role="status"` con reintento) cuando la consulta falle.
6. **Límites:** el backend sigue validando el reemplazo; el riesgo es de detección, no de escritura.
7. **Trazabilidad:** `CA-02` presupone alerta fiable.

### `L02` — LOW — Varios confirmados con la misma tupla: solo se reemplaza el primero

1. **Ubicación:** `ReceiptEditor.tsx:456-457` (`replaceTargetId = primer match con can_replace`), `:752-754`; render `:800-870`.
2. **Condición:** con 2+ coincidencias confirmadas se listan todas, pero `confirm-batch` recibe un único par y los demás siguen confirmados.
3. **Evidencia:** `CORROBORATED`.
4. **Impacto:** el resultado esperado del usuario («ya no habrá duplicado») puede no cumplirse; no hay pérdida de datos.
5. **Recomendación:** `DEFER` a `P-05b` (reemplazo múltiple o aviso explícito «quedan N duplicados»).
6. **Límites:** caso poco frecuente con datos locales pequeños; requiere duplicados previos.
7. **Trazabilidad:** UI muestra la lista completa, la acción solo actúa sobre uno.

### `L03` — LOW — El picker nativo real y su `PATCH` no se ejercitan en E2E

1. **Ubicación:** `tests/e2e/battery.py:9080-9146` (`S90` headless, `supported:false`), `IMP16-T02-e2e.md:53` (límite declarado); cobertura sustituta en `imp16-t01-storage-path.test.tsx:179-236`.
2. **Condición:** el diálogo de confirmación y el `PATCH settings/system` con una carpeta real solo se prueban con mocks de vitest; el E2E verifica el camino headless y que no hay `PATCH`.
3. **Evidencia:** `CORROBORATED`.
4. **Impacto:** una regresión del envío real (payload/cuota/refresco) no sería detectada por el Gate; el backend valida la ruta de todos modos.
5. **Recomendación:** `DEFER` a la validación manual de Lino (declarada en el paquete) y, si se puede, un E2E con carpeta temporal del workdir.
6. **Límites:** el entorno headless no puede abrir el diálogo nativo de Windows.
7. **Trazabilidad:** `P-05-IMP16 §2 CA-03` + `IMP16-T02-task.md` alcance 1.

### `I01` — INFO — Peso del hero en móvil

`frontend/public/login-hero.png` (616 621 bytes, 1152×864) se sirve también en 360×800, donde el contenedor lo recorta a ~200 px de alto. El paquete admite `/login-hero.webp`. `DEFER` (app local).

### `I02` — INFO — Ilustración clara sobre tema Oscuro

El asset es luminoso y sobre el tema Oscuro se lee como una figura delimitada por el borde del contenedor (`IMP16-T01-designer.md:120`). No afecta contraste ni legibilidad (medido ≥ 4.5:1). `DEFER` a la validación estética de Lino.

### `I03` — INFO — Metadatos de confirmados ajenos en el visor

`check-duplicates` devuelve `receipt_number`, `issuer_name`, `issue_date` y `total_amount` de confirmados de cualquier usuario a cualquier sesión autenticada (`routes.py:1210-1227`). Es consistente con el modelo de «comprobantes compartidos» del producto y el endpoint es preexistente; `can_replace` sí respeta RBAC. `DEFER`.

### `I04` — INFO — Confirmación antes del borrado físico de archivos

`confirm_batch` confirma y borra en BD, hace `commit` y después elimina los archivos (`routes.py:1372-1383`); un fallo del adaptador deja el archivo huérfano (comentario `A02 (IMP10-T03)`). Preexistente y deliberado. `DEFER`.

### `I05` — INFO — Cast que oculta el tipo del `PATCH`

`ReceiptEditor.tsx:672-677` usa `as unknown as Vars` aunque `keep_draft` ya existe en el contrato (`openapi-v1.json:2310`). No hay defecto funcional; un cast directo a `ReceiptPatchRequest` mantendría el chequeo. `REMEDIATE` (higiene de tipos).

---

## 6. Datos sintéticos y privacidad

- Todos los fixtures nuevos son sintéticos: PDFs A4 `F016-00090001..3` (`battery.py:8834-8875`), token de búsqueda sintético (`IMP10`) y nombres inventados. 0 datos reales de comprobantes.
- `login-hero.png` es una ilustración vectorial sin PII. Capturas de evidencia sin ventanas del SO, sin rutas y sin credenciales.
- `check-hygiene = 0 (P4 = 0)`: 0 rutas absolutas del host, 0 secretos, 0 archivos prohibidos. Las evidencias usan `<PROJECT_ROOT>`.
- `temporary/` (G-11): no leído, no modificado, no eliminado por esta auditoría.

---

## 7. Conclusión

**`READY_WITH_CONCERNS` — `NOT_READY` para declarar `CA-02` plenamente conforme sin decisión sobre `M01`.**

- **0 `CRITICAL` y 0 `HIGH`:** no hay escalada de privilegios, bypass de RBAC, inyección, secreto expuesto, dependencia nueva ni regresión de contrato. El reemplazo individual queda protegido por `confirm-batch` (`propiedad + estado + tupla + atomicidad`) y la ruta de almacenamiento por `admin + CSRF + validación de ruta/permisos/espacio`.
- **`M01` (MEDIUM):** la re-evaluación de duplicados al editar la tupla no comprueba los valores tecleados, de modo que una corrección manual puede confirmar un duplicado sin alerta. Debe remediarse (o decidirlo explícitamente el CTO/Lino); este Auditor **no** lo marca como riesgo aceptado ni propone `G-10`.
- **`L01`–`L03` y `I01`–`I05`:** sin bloqueo; `L02`/`L03` y los `INFO` pueden diferirse a `P-05b` o a la validación manual.
- **Dictamen global:** `READY_WITH_CONCERNS`, con la recomendación de corregir `M01` antes del cierre de `P-05-IMP16` y de que el Tester confirme `CA-02` con una prueba de tupla editada (hoy ausente en `S89`).

> Este informe no emite el dictamen funcional `PASSED`/`NO-PASSED`, no cierra tareas y no acepta riesgos en nombre de Lino.

---

## 8. §Reauditoría focalizada `CA-02` sobre el fix `c472abe` (`M01` + `L01`)

- **Fecha:** `2026-12-09` · **Base:** `HEAD c472abe` (`fix(IMP16-T01): detect duplicates with edited receipt tuple`, `2026-12-09 21:50:43`) sobre `9d17982`; producto base `72cd552`. Sin remoto, sin `push`.
- **Rango:** `9d17982..c472abe` (43 archivos) + 2 archivos de producto modificados **sin versionar** en el árbol de trabajo.
- **Dictamen de la reauditoría:** **`READY_WITH_CONCERNS`** — **0 `CRITICAL` / 0 `HIGH` / 1 `MEDIUM` / 3 `LOW` / 5 `INFO`**; **`M01` cerrado** en código y contrato; **`L01` cerrado** con un residual declarado; **`R01` (nuevo, MEDIUM)** impide considerar el fix completo dentro de `HEAD`.
- **Evidencias:** `IMP16-T02-auditor-reaudit-static.txt`, `IMP16-T02-auditor-reaudit-m01l01.txt`, `IMP16-T02-auditor-reaudit-commitgap.txt`.

### 8.1 `M01` — **CERRADO (CORROBORATED)**

**Contrato (`backend/app/modules/ingestion/schemas.py:152-176`).** `DuplicateCandidate` es un DTO cerrado (`model_config = ConfigDict(extra="forbid")`, `:160`; el OpenAPI lo publica con `additionalProperties: false`) con `document_id` obligatorio y `receipt_type: Literal["boleta","factura"] | None`, `series: str | None`, `correlative: str | None`. `DuplicateCheckRequest` conserva `document_ids` obligatorio (1..200) y añade `candidates` con `default_factory=list, max_length=200` (`:175-176`); el `required` del OpenAPI sigue siendo solo `document_ids`, por lo que un cliente antiguo no cambia de comportamiento.

**Uso de la tupla efectiva (`backend/app/modules/ingestion/routes.py:1187-1240`).** Los candidatos se indexan solo para ids presentes en `document_ids` (`:1189-1195`, `setdefault` = gana el primero y los repetidos se ignoran). Para cada borrador accesible con candidato se calcula la clave con la **tupla del candidato** (`:1196-1203`) y se normaliza tipo `lower`, serie `upper`, correlativo `strip` con vacío → `None` (`:1204-1223`; contrato canónico en `duplicates.py:16-30`). Sin candidato se usa la tupla persistida como antes (`:1225-1236`). `batch_duplicate_ids` se calcula con `keys` (`:1237`), es decir, con la tupla efectiva, y `matches` se resuelve con esas mismas claves (`:1238-1240`); la respuesta devuelve los valores normalizados (`:1264-1274`).

**Candidatos ignorados.** Ids no solicitados: descartados en `:1194`. Confirmados, inexistentes o ajenos: no están en `accessible` (`:1173-1183`) y nunca se procesan ni se reflejan en la respuesta (no hay eco de ids no accesibles). Cubierto por `tests/integration/ingestion/test_duplicate_detection_api.py:331-489`: edición sin guardar detectada con normalización (`" f001 "` → `F001`), tupla distinta sin matches, `candidates` omitido o `[]` equivalente a la tupla persistida, candidatos de otro id/inexistente/ajeno ignorados y `422` para campo extra, `receipt_type` inválido o 201 candidatos.

**Envío desde el visor (`frontend/src/features/viewer/ReceiptEditor.tsx`).** `duplicateCandidateRef` se construye con el estado **local** del formulario (`:455-465`) y cada consulta envía `{ document_ids:[id], candidates:[local] }` (`:551-555`) en carga, al editar la tupla (dependencia `duplicateKey`, `:471`/`:576`) y tras «Re-extraer datos» (token en `:614`). El mismo estado local es el que viaja en `toPatchPayload`, por lo que la tupla comprobada coincide con la que se persistirá. `v1-planned-types.ts` amplía `DuplicateCheckRequest` con `candidates?` sin editar el `Frozen` generado. Pruebas: 1 y 4 endurecidas para exigir `candidates` con la tupla editada, y prueba 11 (editar a una tupla confirmada → alerta real y `Guardar` bloqueado) — `tests/frontend/imp16-t01-single-duplicates.test.tsx:257-359`. **La prueba ya no se satisface con «un segundo envío idéntico»**, que era la causa de la falsa confianza señalada en `M01` original.

**Regresión funcional del cambio:** el flujo del lote no envía `candidates` (solo el visor individual), el reemplazo atómico y su RBAC no se tocaron y `check_duplicates` mantiene el comportamiento previo sin candidato. Sin cambios en `LoginView`, `SystemTab`, `SearchView` ni `BulkEditDialog`.

### 8.2 `L01` — **CERRADO** con residual `R02`

- **Error visible y recuperable:** estado `duplicateCheckError` (`ReceiptEditor.tsx:443-449`); en fallo `setDuplicateCheckError(true)` con guarda de secuencia (`:564-569`) y aviso `role="alert"` con botón **`Reintentar`** que incrementa el token (`:911-926`); el éxito limpia matches y error (`:562-563`) y desactivar la comprobación también (`:540-544`). Claves ES/EN `viewer.duplicates.{checkError,retry,saveBlockedUnknown}` (`dictionaries.ts:191-194`, `:999-1002`).
- **Bloqueo mientras es desconocido:** `duplicateUnknown = duplicateCheck && duplicateCheckError`, `saveBlocked = duplicateBlocked || duplicateUnknown` (`:477-479`); `Guardar` deshabilitado (`:1178`) con `aria-describedby` (`:1181-1191`) y `save()` aborta por defensa (`:786-789`). Prueba 12: aviso visible, `Guardar` deshabilitado, clic sin `PATCH`, `Reintentar` → 2.ª consulta, aviso desaparece y `Guardar` se habilita (`imp16-t01-single-duplicates.test.tsx:360-391`).
- **`R02` (LOW):** durante la consulta **en vuelo** el estado también es desconocido y `Guardar` sigue habilitado, porque `saveBlocked` solo mira el error y no `checkDuplicates.isPending` (`:477-479`). Ventana = `DUPLICATE_CHECK_DELAY_MS = 200 ms` (`:169`, `:572`) + latencia, al montar y tras cada edición de la tupla. El Designer lo declara (`IMP16-T01-designer.md §Addendum Loop 1 §4`). Condición preexistente al loop (el debounce ya existía en `9d17982`), alcanzable solo con un clic en menos de ~200 ms + RTT; en local el margen es pequeño. `REMEDIATE` barato: incluir `checkDuplicates.isPending` en `saveBlocked` (y en `aria-busy`).

### 8.3 Contratos, guardia y pruebas

- **0 drift:** `export-contracts.py --check` → «Contratos sincronizados y hashes válidos»; manifiesto con hashes vigentes.
- **42 `operationId`:** cálculo propio → 42 operaciones, 42 ids únicos, 0 duplicados, 0 sin id; el `operationId` de `check-duplicates` no cambia (`test_imp16_contracts.py:60-65`).
- **Guardia 4/4:** `tests/unit/test_contract_guard.py` mantiene sus 4 pruebas (manifiesto vigente + rechazo de bytes mutados de OpenAPI y TS + cálculo SHA-256), ejecutadas por el bloque según `IMP16-T01-loop1-contracts-hygiene.txt` (4 passed).
- **Diff OpenAPI aditivo:** solo añade `DuplicateCandidate` y `candidates` (opcional, `maxItems: 200`); no elimina ni hace obligatorio nada. Sin ruptura para clientes existentes.
- **Pruebas nuevas:** 5 de integración + 4 de contrato (`test_imp16_contracts.py`) + 2 de frontend (11 y 12) y 2 endurecidas (1 y 4). Datos sintéticos (`Duplicados Sinteticos S.A.C.`).

### 8.4 `R01` — **MEDIUM** — El commit `c472abe` no contiene el fix `L01` completo

1. **Ubicación:** `frontend/src/shared/i18n/dictionaries.ts` y `frontend/src/styles.css` (sin versionar); `frontend/src/features/viewer/ReceiptEditor.tsx:917,923,934` (en el commit); `dictionaries.ts:814` (`TranslationKey = keyof typeof es`).
2. **Condición:** `git diff --name-only 9d17982..c472abe` incluye `ReceiptEditor.tsx`, `schema.ts` y `v1-planned-types.ts`, pero **no** `dictionaries.ts` ni `styles.css`. El blob de `ReceiptEditor.tsx` del commit llama a `t("viewer.duplicates.checkError" | "retry" | "saveBlockedUnknown")` y el blob de `dictionaries.ts` del commit no contiene esas claves (0 coincidencias); la prueba 12 del commit afirma sus textos ES (líneas 370 y 376). El `git status` actual muestra ambos archivos como `M` (33 líneas: 12 i18n + 21 CSS).
3. **Evidencia:** `CORROBORATED` (objetos de Git y árbol de trabajo). Detalle en `IMP16-T02-auditor-reaudit-commitgap.txt`.
4. **Impacto:** `HEAD c472abe` aislado no compila (`tsc --noEmit` fallaría por `TranslationKey`) y la prueba 12 fallaría en un checkout limpio; el aviso `L01` quedaría sin estilos ni textos. El producto en el árbol de trabajo **sí** es consistente (typecheck/build EXIT=0 a las 21:39, commit a las 21:50), por lo que el Gate en curso no lo detecta. No hay impacto en ejecución inmediata; sí en trazabilidad, reproducibilidad y criterio de «árbol limpio» del cierre.
5. **Recomendación:** `REMEDIATE` (commit local de esos dos archivos y `git status` limpio salvo `.pi/` antes de cerrar `P-05-IMP16`). Sin push (`G-12`).
6. **Límites:** no se ejecutó `tsc`/`vitest` (prohibido en esta auditoría); la conclusión se sostiene en el tipo del traductor y en la ausencia verificable de claves en el blob comprometido.
7. **Trazabilidad:** `IMP16-T01-designer.md §Addendum Loop 1 §1` declara ambos archivos como entregados.

### 8.5 `R03` — **LOW** — `M01`/`L01` sin escenario E2E en `c472abe`

En el commit `c472abe` `tests/e2e/battery.py` no cambia: `S89` cubre el duplicado por OCR y el reemplazo, pero **no** la edición de la tupla ni el fallo de `check-duplicates`, por lo que el Gate de ese commit no puede probar `M01`/`L01` (la confianza venía de integración + vitest + la reproducción previa del Tester en `IMP16-T02-tester-live.json → CA-02-REVAL`).

**Estado en el momento de esta reauditoría (árbol de trabajo, sin versionar):** el Tester está ejecutando un Gate con `tests/e2e/battery.py` modificado (`M`, +106 líneas) que **extiende `S89`** para editar `#receipt-series`/`#receipt-correlative` en el visor real, capturar `candidates` en `check-duplicates`, exigir la alerta y comprobar que **no** hay `PATCH` antes de la decisión. Si esa corrida termina `PASSED` y se versiona, `R03` queda cerrado; hasta entonces sigue abierto (`DEFER`/verificación en curso) y no se computa como probado por este Auditor, que no ejecuta Gate.

### 8.6 `R04` — **LOW** — Higiene transitoria en la evidencia del Gate en curso

`check-hygiene.py` devuelve **0** sobre el producto y el árbol versionado, pero al cierre de esta auditoría reporta **1 finding** en `reports/implementation/IMP16/evidence/IMP16-T02-e2e-loop1-pytest.txt` (sin versionar, en escritura): la cabecera cruda de `pytest` incluye rutas absolutas del host (`rootdir`, `cachedir`, intérprete). Es el artefacto vivo de la reejecución del Gate y debe normalizarse a `<PROJECT_ROOT>` antes de versionarse; si se commitea tal cual, el criterio `check-hygiene = 0 (P4 = 0)` del cierre fallaría. `REMEDIATE` (normalizar y re-verificar higiene antes del commit de cierre); no afecta al producto.

### 8.7 `INFO`

- **`I06`** — `DuplicateCheckRequest` no declara `extra="forbid"` en el nivel superior (solo el ítem `DuplicateCandidate`); los campos desconocidos se ignoran, que es la dirección segura para retrocompatibilidad. Si el contrato quisiera cierre total, sería un cambio explícito del paquete.
- **`I07`** — `DuplicateCandidate.document_id` no tiene `max_length` (los ids de `ReplacePair` sí, 64); payloads grandes quedan acotados solo por el número de candidatos (200). App local autenticada; preexistente para `document_ids`.
- **`I08`** — En `routes.py:1225-1227` el `continue` por `row.receipt is None` dejaría `tuple_values[row.id]` sin asignar y `:1245` lanzaría `KeyError` (500). Es inalcanzable por el `JOIN Receipt` de `:1173-1180`; se anota por robustez.
- **`I09`** — `Reintentar` no muestra estado de "comprobando" ni se deshabilita durante la petición (varios clics → varias consultas; la secuencia descarta las obsoletas). Cosmético.
- **`I10`** — `candidates` permite sondear tuplas contra confirmados sin un `PATCH` previo; devuelve los mismos metadatos que ya exponía `check-duplicates` con la tupla persistida y encaja con el modelo de comprobantes compartidos. Sin cambio de privilegios, solo menos fricción para enumerar (`I03` del informe original).

### 8.8 Conclusión de la reauditoría

- **`M01`: CERRADO.** El contrato transporta la tupla local, el backend la normaliza y la usa para `matches` y `batch_duplicate_ids`, los candidatos ajenos/no solicitados/confirmados se ignoran y el visor envía la tupla local en carga, edición y reextracción. La prueba que antes daba falsa confianza ahora exige la tupla editada.
- **`L01`: CERRADO** (aviso `role="alert"`, `Reintentar`, limpieza al éxito, `Guardar` bloqueado y `save()` abortando). Residual `R02` (LOW) por la ventana en vuelo.
- **0 `CRITICAL` / 0 `HIGH`.** `R01` (MEDIUM) es de entrega, no de producto: mientras esos dos archivos sigan sin versionar, `HEAD` no representa lo auditado. `R04` (LOW) es higiene transitoria de la evidencia del Gate en curso.
- **Dictamen final:** **`READY_WITH_CONCERNS`** — el fix de producto es correcto y trazable (`M01`/`L01` cerrados), pero no puede declararse `READY` mientras `R01` mantenga `HEAD` sin el 100 % del fix. Al commitear esas 33 líneas, normalizar la evidencia del Gate (`R04`) y con el Gate verde (incluida la extensión de `S89` que cubre `M01` en vivo), este Auditor no ve impedimento para `READY` (0 C/H); `R02`/`R03` e `INFO` pueden ir a `P-05b` o a la validación manual de Lino.

### 8.9 Confirmación de cierre de `R01`/`R03`/`R04` (`HEAD c85a414`, producto `049a763`)

- **Fecha:** `2026-12-09` · **Base:** `HEAD c85a414` (`test(IMP16-T02): verify duplicate recheck with edited tuple`) · producto `049a763` (`fix(IMP16-T01): include duplicate check i18n and styles`) · `c472abe` · `9d17982` · `72cd552`. Sin remoto, sin `push`. Árbol de trabajo limpio salvo `.pi/` y `reports/audits/IMP16/` (este Auditor).
- **Método:** lectura de Git y checks estáticos (`check-hygiene`, `ruff`, `mypy --strict`, `export-contracts --check`, conteo propio de `operationId`); **sin** Gate, suites, servidores ni build.
- **Dictamen actualizado:** **`READY`** — **0 `CRITICAL` / 0 `HIGH` / 0 `MEDIUM` / 1 `LOW` (`R02`) / 6 `INFO`**; `R01`, `R03` y `R04` **CERRADOS**.

**`R01` — CERRADO.** `049a763` incluye exactamente los dos archivos que faltaban: `frontend/src/shared/i18n/dictionaries.ts` (+12) y `frontend/src/styles.css` (+21), 33 inserciones en total (coincide con el delta que documentó `IMP16-T02-auditor-reaudit-commitgap.txt`). En el blob comprometido: `viewer.duplicates.checkError` (`dictionaries.ts:191`, `:999`), `viewer.duplicates.retry` (`:193` «Reintentar», `:1001` «Retry») y `viewer.duplicates.saveBlockedUnknown` (`:194`, `:1002`) — **una definición por locale (ES/EN), sin duplicados**, lo que satisface `TranslationKey = keyof typeof es` y `en: Record<TranslationKey, string>`. El estilo `.viewer-duplicate-check-error` y su selector hijo están en `styles.css:3521,3537` con los tokens `--color-destructive`/`--color-surface-foreground` ya existentes. `ReceiptEditor.tsx:917,923,934` (sin cambios desde `c472abe`) resuelve sus tres claves → **`HEAD` aislado es consistente**: el `tsc --noEmit` del bloque ya pasaba con este contenido en disco y ahora está versionado. `git status` sin cambios de producto.

**`R03` — CERRADO (para `M01`).** `c85a414` incluye `tests/e2e/battery.py` con la ampliación de `S89` (`:8980-9056`): sube un borrador `F017-00090004`, edita en el visor real `#receipt-series` (`F017→F016`) y `#receipt-correlative` (`00090004→00090005`) sin guardar, captura la petición `check-duplicates` y exige `candidates` con `{document_id, receipt_type:"factura", series:"F016", correlative:"00090005"}` y `document_ids:[borrador]` (`:9014-9031`), verifica alerta y bloqueo con **0 `PATCH`** antes de decidir (`:9039`, `edited_patches == []`), y tras «Conservar ambos» exige un único `PATCH` con la tupla editada (`:9053-9055`) y el persistido `F016/00090005`. Evidencia: `IMP16-T02-e2e-loop1-results.txt` → **92/92 PASSED**, `[S89] PASSED` con el título «…con tupla editada…»; `results.json → edited_tuple = {candidate_sent: True, alert_shown: True, save_blocked_before_decision: True, nothing_confirmed_before_decision: True, resolved_keep_both: True, persisted_series: "F016", persisted_correlative: "00090005", existing_still_confirmed: True}`. `IMP16-T02-e2e-loop1-green.txt` (92/0), `page_errors: []`, **0 respuestas ≥500** (`HTTP 5xx`: 0; 4xx: 401×121, 422×3, 404×3, 415×2), teardown `port 8000: 0 listeners`, `port 5173: 0 listeners`, `workdir removed: yes`. La corrida se hizo sobre `c472abe` + textos/estilos que ahora son `049a763`, por lo que **el estado de producto validado por el Gate coincide con `HEAD`**.

**`R04` — CERRADO.** La evidencia `IMP16-T02-e2e-loop1-pytest.txt` versionada está normalizada (`rootdir: <PROJECT_ROOT>`, intérprete `<PROJECT_ROOT>\backend\.venv\...`, `cachedir: .pytest_cache`); `check-hygiene.py` vuelve a **0 findings (P4 = 0)** sobre el árbol completo. No queda ninguna ruta absoluta del host en producto, pruebas, reportes ni evidencias.

**Checks de cierre (ejecutados ahora, solo lectura):** `check-hygiene` **0**; `ruff check .` **All checks passed**; `mypy --strict app` **0 issues / 92 archivos**; `export-contracts --check` **0 drift** (hashes vigentes); **42 operaciones / 42 `operationId` únicos, 0 duplicados**; guardia de contrato **4/4** (`tests/unit/test_contract_guard.py`, 4 pruebas, evidencia del bloque); diff `9d17982..HEAD` (58 archivos) **sin** `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, `temporary/`, `pyproject.toml`, `uv.lock`, `package.json`, `pnpm-lock.yaml` ni Docker.

**Residuales que se mantienen (no bloquean):**

- **`R02` (LOW)** — `Guardar` sigue habilitado durante el debounce + vuelo de `check-duplicates` (`ReceiptEditor.tsx:477-479` no considera `isPending`). Ventana ≈200 ms + RTT; preexistente y declarada. `RECOMENDACIÓN: DEFER` a `P-05b` (incluir `isPending` en `saveBlocked`).
- **`I06`–`I10`** — sin cambios (cierre superior sin `extra="forbid"`, `document_id` sin `max_length`, `continue` inalcanzable por `receipt is None`, `Reintentar` sin estado "comprobando", sondeo de tuplas con los mismos metadatos compartidos). `DEFER` a `P-05b`.
- **`I11` (INFO, nuevo)** — el camino de **error** de `L01` no se fuerza en E2E: `IMP16-T02-e2e.md §11.2` declara que sin `page.route` no hay fallo natural observable (expirar la cookie deriva en `401 → /login`) y prefiere no maquillar el escenario; la UI del aviso queda cubierta por la prueba 12 de vitest. Decisión honesta y coherente con «sin muletas»; `DEFER` a `P-05b` si se quiere un escenario E2E con un `route` acotado.

**Conclusión de la reauditoría (actualizada):** `M01` y `L01` **cerrados**, `R01`/`R03`/`R04` **cerrados**, **0 `CRITICAL` / 0 `HIGH` / 0 `MEDIUM`**. **Dictamen final: `READY`.** `R02` e `INFO` se recomiendan `DEFER` a `P-05b` (sin `G-10`, no se declara ningún riesgo aceptado). El dictamen funcional `PASSED`/`NO-PASSED` sigue siendo del Tester/Gate, y la validación manual de Lino (picker nativo real y estética del hero) permanece pendiente según el paquete.
