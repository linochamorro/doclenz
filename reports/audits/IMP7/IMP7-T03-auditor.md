# Auditoría estática y de seguridad — `IMP7-T03` (`P-05-IMP7`: lote, progreso, duplicados y regreso)

- **Tarea:** `IMP7-T03` · **Bloque:** `P-05-IMP7` · **Riesgo:** `2` (auditoría estática y de seguridad)
- **Rol:** `Auditor` independiente, sesión hija separada. Solo lectura del producto; únicamente se escribió este reporte.
- **Base auditada:** `HEAD 4faa4b8` (`fix(IMP7-T03): flush completed batch progress before navigating`), sin `git push`.
- **Rango de diff:** `719f644..4faa4b8` (`f3598a6` backend/contratos · `5807afa` capa API · `0f58fc6` UI · `8240d30` `keep_draft`/100 % · `720db1d` arnés E2E · `4faa4b8` regresión).
- **Fecha:** `2026-12-02` · **P4 = 0** · 100 % datos sintéticos · Sin secretos · Sin `G-10`.
- **Dictamen:** **`READY_WITH_CONCERNS`** — **0 `CRITICAL` / 0 `HIGH`**; 3 `MEDIUM` (1 de integridad del reemplazo, 1 funcional del lote, 1 preexistente de permisos) y 8 `LOW` + 4 `INFO`.
- **Inventario:** 0 `CRITICAL` · 0 `HIGH` · 3 `MEDIUM` · 8 `LOW` · 4 `INFO` · **0 `RIESGO ACEPTADO`**.

---

## 1. Alcance y método

**Leído (solo lectura):**

- Gobernanza: `AGENTS.md`, `STATE.md`, `.agents/roles/auditor.md` y el contrato de la tarea.
- Paquete: `docs/sdd/packages/P-05-IMP7-batch-ux-progress-duplicates.md`.
- Reportes: `reports/implementation/IMP7/IMP7-T01-developer.md`, `IMP7-T02-developer.md`, `IMP7-T02-designer.md`, `IMP7-T03-developer.md` y `IMP7-T03-task.md`.
- Backend: `backend/app/modules/ingestion/{routes,duplicates,schemas}.py`, `backend/app/modules/receipts/{schemas,service}.py`, `backend/app/adapters/db/{models,engine}.py`, `backend/app/core/dependencies.py`.
- Frontend: `frontend/src/features/library/{LibraryView,ImportReviewView,importFolder}.ts(x)`, `features/library/components/ImportFolderDialog.tsx`, `features/viewer/{DocumentView,ReceiptEditor}.tsx`, `shared/api/{client,endpoints,hooks,v1-planned-types,schema}.ts`, `shared/i18n/dictionaries.ts`, `styles.css`.
- Pruebas y arnés: `tests/unit/ingestion/test_receipt_duplicates.py`, `tests/integration/ingestion/{test_duplicate_detection_api,test_confirm_batch_replace,test_keep_draft_patch,test_csrf_cookie_writes}.py`, `tests/frontend/imp7-*.test.tsx`, `tests/e2e/battery.py` y evidencias `IMP7-T03-*`.

**Comandos de verificación ejecutados (solo lectura):**

| Check | Comando | Resultado real |
|---|---|---|
| Contratos | `uv run --project backend python tools/scripts/export-contracts.py --check` | `Contratos sincronizados y hashes válidos` (0 drift) |
| `operationId` | conteo recalculado sobre `docs/architecture/openapi-v1.json` | **35 operaciones, 0 duplicados** |
| Guardia | `uv run --project backend python -m pytest tests/unit/test_contract_guard.py -q` | **4 passed** |
| Ruff | `uv run ruff check .` (desde `backend/`) | `All checks passed` |
| Mypy | `uv run mypy --strict app` (desde `backend/`) | **0 issues, 87 archivos** |
| Typecheck | `pnpm --dir frontend typecheck` | **0** (`tsc --noEmit`) |
| `uv audit` | `uv audit` (desde `backend/`) | **0 vulnerabilidades / 74 paquetes** |
| `pnpm audit` | `pnpm --dir frontend audit --prod` | `No known vulnerabilities found` |
| Higiene | `uv run --project backend python tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** |

**Cobertura Git:** árbol de trabajo en `HEAD 4faa4b8`; se inspeccionó el diff real de los seis commits del bloque. No se recorrió historial remoto (no hay remoto) ni se ejecutó el Gate E2E, servidores, Docker, LLM reales ni `%TEMP%`. Estado del árbol al auditar: `STATE.md` modificado y tres documentos de fase sin commitear (ver `I01`), sin código pendiente.

**Método:** lectura íntegra de cada flujo nuevo, anclaje de hallazgos a `archivo:línea`, enumeración de la superficie de escritura/lectura (RBAC, CSRF, transacción, cascada, almacenamiento), inspección de las aserciones E2E y verificación determinista de contratos, estáticos, dependencias e higiene.

---

## 2. Veredicto

El núcleo del bloque es **sólido**:

- `replace_pairs` valida **todo** antes de mutar; un `user` que intenta reemplazar un confirmado ajeno recibe `403` sin que se confirme ni se borre nada, y los pares inválidos reciben `422` atómico. La compatibilidad sin `replace_pairs` es exacta y el borrado en cascada + archivo ausente tolerado están cubiertos por pruebas.
- La detección de duplicados normaliza la tupla `(tipo, serie, correlativo)`, solo marca tuplas completas y no expone OCR, rutas ni borradores ajenos (solo metadatos de confirmados, que son compartidos por diseño); `can_replace` respeta `admin`/propietario. El `IN` cruzado se revalida en Python, sin falsos positivos.
- `keep_draft` es opcional, retrocompatible y no degrada un confirmado; el flujo normal de Biblioteca sigue confirmando.
- `check-duplicates` y todos los flujos de escritura exigen `Origin`/cookie; no hay escrituras nuevas sin protección.
- Contratos 0 drift, `operationId` únicos, guardia 4/4, tipos TS y `keep_draft` coherentes; a11y/i18n completos salvo dos detalles de texto; sin gradientes; E2E con aserciones **no** debilitadas (S39/S42 conservan POST→DELETE y conteos) y Gate **61/61** según evidencia.

No hay `CRITICAL` ni `HIGH`. El veredicto formal es **`READY_WITH_CONCERNS`** por tres `MEDIUM` que conviene resolver en un Loop 1 acotado (A01/A02) o diferir con decisión explícita a `P-05b` (A03, preexistente y fuera del diff de IMP7).

---

## 3. Inventario de hallazgos

> Evidencia: `REPRODUCED` = reproducible en vivo; `CORROBORATED` = el código/prueba prueba el hecho sin ejecución; `INDICATIVE` = requiere confirmación en vivo. Cobertura: `SUFFICIENT` / `LIMITED`. Ningún hallazgo se declara aceptado.

| ID | Sev. | Problema | Evidencia | Cobertura | Recomendación |
|---|---|---|---|---|---|
| `IMP7-T03-A01` | `MEDIUM` | `replace_pairs` no revalida que el par sea un duplicado real: un par cruzado o un cambio entre `check-duplicates` y `confirm-batch` borra un confirmado no duplicado | `CORROBORATED` | `SUFFICIENT` | `REMEDIATE` |
| `IMP7-T03-A02` | `MEDIUM` | Dos borradores del mismo lote pueden elegir «Reemplazar anterior» contra el **mismo** confirmado; el backend responde `422` y la UI queda en error genérico | `CORROBORATED` | `SUFFICIENT` | `REMEDIATE` |
| `IMP7-T03-A03` | `MEDIUM` | `GET`/`PATCH` de `/documents/{id}` no verifican propiedad: un `user` puede leer/editar/confirmar el borrador de otro si conoce el UUID (preexistente; `keep_draft` no lo agrava) | `CORROBORATED` | `LIMITED` | `REMEDIATE` (`P-05b`) |
| `IMP7-T03-A04` | `LOW` | Si el primer `check-duplicates` falla, `duplicates` queda vacío y «Guardar lote» se habilita sin advertir duplicados (fail-open) | `CORROBORATED` | `SUFFICIENT` | `REMEDIATE` |
| `IMP7-T03-A05` | `LOW` | «Reemplazar anterior» deshabilitado muestra «Sin permiso para reemplazar un comprobante de otro usuario» también cuando el motivo real es un duplicado solo intra-lote | `CORROBORATED` | `SUFFICIENT` | `REMEDIATE` |
| `IMP7-T03-A06` | `LOW` | Pluralización ES incorrecta: «Quedan 1 duplicados sin resolver» | `CORROBORATED` | `SUFFICIENT` | `REMEDIATE` |
| `IMP7-T03-A07` | `LOW` | El borrado físico del reemplazado es best-effort y silencioso; el reporte lo rotula «ACEPTADO POR DISEÑO» sin `G-10` | `CORROBORATED` | `SUFFICIENT` | `REMEDIATE`/`DEFER` |
| `IMP7-T03-A08` | `LOW` | Un fallo de red después de procesar un archivo deja un borrador huérfano invisible para el lote; el reporte lo rotula «ACEPTABLE» sin `G-10` | `CORROBORATED` | `LIMITED` | `DEFER` |
| `IMP7-T03-A09` | `LOW` | El arnés E2E monkey-patcha `requestAnimationFrame` y `history.pushState` y deja un `setInterval(10 ms)`; no oculta fallos, pero altera el runtime medido | `CORROBORATED` | `SUFFICIENT` | `DEFER` (documentar) |
| `IMP7-T03-A10` | `LOW` | `trim()` SQL (solo espacios) vs `.strip()` Python (todos los espacios) puede producir falsos negativos con tabuladores/saltos editados; la consulta no usa índice | `CORROBORATED` | `SUFFICIENT` | `REMEDIATE` |
| `IMP7-T03-A11` | `LOW` | Un `replace_document_id` incluido también en `document_ids` se reporta en `ignored_ids` y acto seguido se borra | `CORROBORATED` | `SUFFICIENT` | `REMEDIATE` |
| `IMP7-T03-I01` | `INFO` | Documentación de fase y `STATE.md` sin commitear en `HEAD` (esperado al cierre) | `CORROBORATED` | `SUFFICIENT` | `DEFER` |
| `IMP7-T03-I02` | `INFO` | Oráculo menor `403` vs `422` para distinguir un confirmado ajeno de un id inexistente | `CORROBORATED` | `LIMITED` | `DEFER` |
| `IMP7-T03-I03` | `INFO` | N+1 acotado (`existing.document`) por coincidencia (≤200) | `CORROBORATED` | `SUFFICIENT` | `DEFER` |
| `IMP7-T03-I04` | `INFO` | `batch_id` agregado = el primero del lote secuencial; no lo consume `/import-review` | `CORROBORATED` | `SUFFICIENT` | `DEFER` |

---

## 4. Hallazgos detallados (7 campos)

### 4.1 `IMP7-T03-A01` — `replace_pairs` no revalida que el par sea un duplicado real · **MEDIUM**

| Campo | Detalle |
|---|---|
| **Problema** | El servidor acepta cualquier par `(borrador propio, confirmado propio o cualquiera si `admin`)` sin comprobar que las tuplas `(tipo, serie, correlativo)` coincidan ni que el confirmado siga siendo duplicado en el momento del borrado. |
| **Activo/escenario** | `POST /api/v1/documents/confirm-batch` con `replace_pairs`; cliente manipulado o TOCTOU entre `check-duplicates` y «Guardar lote». |
| **Evidencia** | `backend/app/modules/ingestion/routes.py:1167-1189` valida ids, estado `draft`/`confirmed`, propiedad y duplicidad de nuevos/viejos, pero **nunca compara** `new_document.receipt` con `existing.receipt`. `routes.py:1095-1098` y `:1111-1128` calculan el match por tupla en el endpoint de consulta, que es solo informativo. La UI elige el primer `can_replace` (`frontend/src/features/library/ImportReviewView.tsx:752-758`). |
| **Causa raíz** | El par se trata como una decisión de confianza del cliente; la tupla solo se usa para pintar la alerta, no como precondición del borrado. |
| **Impacto** | Integridad de datos: un `user` puede borrar **un confirmado propio que no es duplicado** y confirmar un borrador distinto; un `admin` puede hacerlo sobre cualquiera. No hay escalada de privilegios (el propietario ya puede `DELETE` su documento y `admin` cualquiera), pero sí destrucción silenciosa de un comprobante no relacionado y un TOCTOU real si otro usuario edita la tupla entre la consulta y el guardado. |
| **Probabilidad / confianza** | Baja en uso normal; alta con cliente manipulado. `CORROBORATED`. |
| **Recomendación `REMEDIATE`** | Revalidar en servidor que `normalize_receipt_key(new.receipt)` == `normalize_receipt_key(existing.receipt)` (o recibir la tupla esperada y compararla) antes de borrar; devolver `422 INVALID_REPLACE_PAIR` si no coincide. |
| **Prueba exigida** | Integración: par con tuplas distintas → `422` sin borrar/confirmar; par válido → borra solo el confirmado de la misma tupla; caso TOCTOU (cambiar la tupla del confirmado antes del POST) → `422`. |

### 4.2 `IMP7-T03-A02` — Dos decisiones «replace» contra el mismo confirmado · **MEDIUM**

| Campo | Detalle |
|---|---|
| **Problema** | Un lote con dos borradores de la misma tupla (o dos filas que comparten el mismo match confirmado) permite marcar «Reemplazar anterior» en ambas; al guardar se envían dos pares con el mismo `replace_document_id`. |
| **Activo/escenario** | `CA-03`, lote con 2 borradores duplicados y un confirmado existente; `user`/`admin` elige «Reemplazar anterior» en las dos filas. |
| **Evidencia** | `frontend/src/features/library/ImportReviewView.tsx:742-760` acumula un par por fila sin deduplicar el objetivo; `backend/app/modules/ingestion/routes.py:1172` rechaza el segundo par por `seen_old` → `422 INVALID_REPLACE_PAIR`. La vista solo muestra el error genérico `view.importReview.error.saveBatch` (`ImportReviewView.tsx:778-781`). |
| **Causa raíz** | La UI permite una combinación que el backend prohíbe por diseño; no hay validación cruzada entre filas ni mensaje específico. |
| **Impacto** | Callejón sin salida funcional: «Guardar lote» falla con un mensaje inespecífico hasta que el usuario cambia una decisión. Recuperable y sin pérdida de datos. |
| **Probabilidad / confianza** | Media (basta un lote con dos copias y un confirmado). `CORROBORATED`. |
| **Recomendación `REMEDIATE`** | Al construir `replacePairs`, impedir que dos filas apunten al mismo `replace_document_id` (marcar la segunda como pendiente con motivo «este comprobante ya se reemplaza desde otra fila») o permitir «Cargar nuevamente» automáticamente en la segunda. |
| **Prueba exigida** | UI: dos filas con el mismo match → la segunda no puede quedar en `replace` o el envío contiene un solo par; integración: el lote se guarda sin `422`. |

### 4.3 `IMP7-T03-A03` — Sin verificación de propiedad en `GET`/`PATCH` de comprobante · **MEDIUM (preexistente)**

| Campo | Detalle |
|---|---|
| **Problema** | Cualquier usuario autenticado puede leer un borrador ajeno por UUID y editarlo; un `PATCH` sin `keep_draft` lo confirma. |
| **Activo/escenario** | `GET /api/v1/documents/{id}` y `PATCH /api/v1/documents/{id}/receipt` con el UUID de un borrador de otro usuario. |
| **Evidencia** | `backend/app/modules/ingestion/routes.py:671-680` (`get_document`) no compara `uploaded_by`; `routes.py:798-817` (`patch_document_receipt`) aplica el parche y fija `review_status="confirmed"` sin comprobar propiedad. El comportamiento ya existía en `719f644`; `keep_draft` (`routes.py:814-817`) solo añade la opción de no confirmar y **no** modifica la autorización. |
| **Causa raíz** | El modelo trata los comprobantes confirmados como compartidos, pero no define/protege la privacidad de los borradores; `confirm-batch`, `check-duplicates` y `DELETE` sí exigen propiedad, lo que evidencia la inconsistencia. |
| **Impacto** | Confidencialidad e integridad de borradores ajenos si se filtra el UUID (v4, no enumerable por listados: `list_documents` y `check-duplicates` ocultan borradores ajenos). No es una regresión de IMP7. |
| **Probabilidad / confianza** | Baja (UUID no adivinable, equipo local de 4 personas). `CORROBORATED`; explotabilidad `LIMITED`. |
| **Recomendación `REMEDIATE` en `P-05b`** | Decidir el modelo: si los borradores son privados, exigir `admin` o `uploaded_by` en `GET`/`PATCH` (403) y añadir pruebas; si se comparten, documentarlo y ajustar `check-duplicates`/`confirm-batch` en consecuencia. |
| **Prueba exigida** | Integración: `user` sobre borrador de `admin` → `403` en `GET`/`PATCH`; propietario y `admin` → `200`. |

### 4.4 `IMP7-T03-A04` — `check-duplicates` fail-open en el primer montaje · **LOW**

- **Problema:** si la primera consulta falla (red/5xx/401), `duplicates` queda `{}`, `duplicatesChecking` vuelve a `false` y «Guardar lote» se habilita sin advertencia.
- **Evidencia:** `frontend/src/features/library/ImportReviewView.tsx:450-455` conserva la foto anterior (vacía en el primer montaje) y no expone error; `:1032-1038` solo deshabilita por `duplicatesChecking` o `unresolvedDuplicates`.
- **Causa raíz:** el fallo de la consulta se trata como «sin duplicados» en vez de «detección no disponible».
- **Impacto:** se pierde la garantía de `CA-03` de bloquear duplicados sin decisión; el backend permite «Cargar nuevamente» por diseño, así que no se corrompe nada, pero el usuario no ve la advertencia.
- **Confianza/cobertura:** `CORROBORATED`, `SUFFICIENT`.
- **Recomendación `REMEDIATE`:** estado explícito `duplicatesError` que mantenga «Guardar lote» deshabilitado con aviso y botón «Reintentar»; no habilitar el guardado hasta tener una foto válida.
- **Prueba exigida:** UI con `check-duplicates` rechazado → aviso visible y `Guardar lote` deshabilitado.

### 4.5 `IMP7-T03-A05` — Motivo accesible incorrecto para duplicado intra-lote · **LOW**

- **Problema:** `canReplace` es falso cuando no hay ningún match confirmado (duplicado solo intra-lote) y la UI muestra el motivo de permisos.
- **Evidencia:** `frontend/src/features/library/ImportReviewView.tsx:249` (`matches.some(can_replace)`), `:301-319` (botón deshabilitado + `replaceBlocked`); clave `frontend/src/shared/i18n/dictionaries.ts:430-431` («Sin permiso para reemplazar un comprobante de otro usuario»). El E2E `S58` solo cubre el caso de ajeno, no el intra-lote.
- **Causa raíz:** un único mensaje para dos causas distintas (sin permiso vs. sin confirmado que reemplazar).
- **Impacto:** mensaje engañoso para lectores de pantalla y usuarios; no afecta datos.
- **Confianza/cobertura:** `CORROBORATED`, `SUFFICIENT`.
- **Recomendación `REMEDIATE`:** dos claves: `replaceBlockedNoMatch` («Este duplicado está solo en el lote; elige Cargar nuevamente o Eliminar del lote») y `replaceBlockedNoPermission`.
- **Prueba exigida:** lote con dos borradores iguales y sin confirmado → motivo correcto y botón deshabilitado.

### 4.6 `IMP7-T03-A06` — Pluralización ES · **LOW**

- **Problema:** `Quedan {count} duplicados sin resolver` produce «Quedan 1 duplicados sin resolver».
- **Evidencia:** `frontend/src/shared/i18n/dictionaries.ts:432-433` (ES) y `:1063-1064` (EN correcto); el texto se pinta en `ImportReviewView.tsx:1023-1025`.
- **Impacto:** cosmético/i18n; el E2E lo acepta tal cual (`S58`).
- **Recomendación `REMEDIATE`:** variante singular/plural («Queda 1 duplicado sin resolver» / «Quedan N duplicados sin resolver»).

### 4.7 `IMP7-T03-A07` — Borrado físico best-effort silencioso · **LOW**

- **Problema:** si falla el borrado del archivo del confirmado reemplazado, la confirmación persiste y el archivo queda huérfano sin señal al usuario.
- **Evidencia:** `backend/app/modules/ingestion/routes.py:1193-1209` captura y silencia `FileNotFoundError`/`OSError`/`StoragePathError`; `reports/implementation/IMP7/IMP7-T01-developer.md:106` lo rotula «ABIERTO ACEPTADO POR DISEÑO (sin `G-10`)».
- **Impacto:** consumo de cuota hasta un barrido; no afecta integridad de BD ni RBAC.
- **Recomendación:** mantener el diseño (nunca revertir una confirmación), pero registrar el huérfano y barrerlo en `P-05b`; corregir el rótulo del reporte (no es un riesgo aceptado sin `G-10`).
- **Prueba exigida:** simular fallo de `storage.delete` → confirmación `200` y registro/contador de huérfano.

### 4.8 `IMP7-T03-A08` — Borrador huérfano por fallo de red · **LOW**

- **Problema:** cada archivo viaja en un `import-batch` independiente; si la respuesta se pierde después de persistir, el hook lo marca `failed` pero el borrador queda en BD fuera del lote.
- **Evidencia:** `frontend/src/shared/api/hooks.ts:520-545` (un POST por archivo, `transportFailures` sin reconciliación); `reports/implementation/IMP7/IMP7-T02-developer.md:116` lo rotula «ACEPTABLE (equipo pequeño)» sin `G-10`.
- **Impacto:** borradores invisibles que consumen cuota hasta limpieza; no hay datos expuestos ni confirmaciones falsas.
- **Recomendación `DEFER`:** barrido de borradores huérfanos por antigüedad o idempotencia por hash en `P-05b`; retirar el rótulo de aceptación.
- **Confianza/cobertura:** `CORROBORATED`, `LIMITED` (no reproducido en vivo).

### 4.9 `IMP7-T03-A09` — Instrumentación del arnés E2E · **LOW**

- **Problema:** `_install_progress_observer` reemplaza `window.requestAnimationFrame` y `window.history.pushState` y añade `setInterval(record, 10)` para capturar el 100 %.
- **Evidencia:** `tests/e2e/battery.py:431-490` (observer, `setInterval` en `:467`, wrapper de `rAF` en `:469`, wrapper de `pushState` en `:476`). No hay `page.route`, `force` ni mocks de red (`:4`, `support/api.py:3`); las aserciones de `S57` siguen siendo estrictas (`value === max`, `aria-valuenow`, `100 %`, 3 POST secuenciales).
- **Impacto:** el runtime medido no es 100 % prístino; el wrapper llama al original, pero podría alterar el orden de frames. No se ocultó el fallo: el Gate previo quedó en 60/61 y el fix se hizo en producto (`flushSync`, `4faa4b8`). El `setInterval` no se limpia hasta cerrar el contexto.
- **Recomendación `DEFER`:** documentar la instrumentación como parte de la evidencia y, si se reutiliza, limpiar el intervalo y restaurar los wrappers.

### 4.10 `IMP7-T03-A10` — `trim()` SQL vs `.strip()` Python · **LOW**

- **Problema:** la consulta normaliza con `trim()` (solo espacios) y luego revalida con `.strip()` (tabuladores, saltos, espacios Unicode). Una serie/correlativo guardado con `\t` o `\n` no se recupera como candidato y el duplicado no se detecta.
- **Evidencia:** `backend/app/modules/ingestion/routes.py:1041-1043` (`lower(trim(...))`, `upper(trim(...))`, `trim(...)`) frente a `backend/app/modules/ingestion/duplicates.py:25-29` (`.strip()`); el patrón se repite en `routes.py:1106-1110`.
- **Impacto:** falso negativo exótico en la detección; no hay falso positivo ni fuga de datos.
- **Recomendación `REMEDIATE`:** normalizar al escribir (`series`/`correlative` con `strip()`) o filtrar candidatos por `lower/upper` y validar en Python sin `trim` SQL; considerar índice funcional si crece el volumen.

### 4.11 `IMP7-T03-A11` — Id viejo también en `document_ids` · **LOW**

- **Problema:** si el cliente envía el `replace_document_id` también en `document_ids`, el bucle de confirmación lo añade a `ignored_ids` y después el documento se borra; el contrato devuelve un id «ignorado» que ya no existe.
- **Evidencia:** `backend/app/modules/ingestion/routes.py:1243-1256`.
- **Impacto:** ambigüedad de contrato/telemetría; no hay efecto de seguridad.
- **Recomendación `REMEDIATE`:** rechazar con `422` que un `replace_document_id` figure en `document_ids`, o excluirlo de `ignored_ids`.

### 4.12 `IMP7-T03-I01` a `I04` — Informativos

- **I01:** `STATE.md` modificado y `docs/sdd/packages/P-05-IMP7-*.md`, `IMP7-T02-task.md`, `IMP7-T03-task.md` sin trackear en `HEAD 4faa4b8`; esperado mientras la fase está abierta (el Architect commitea al cierre). No es código.
- **I02:** un `user` puede distinguir con `403` un `replace_document_id` confirmado ajeno de un `422` inexistente; requiere UUID válido y no revela contenido.
- **I03:** `existing.document` se carga de forma perezosa por match en `check_duplicates` (`routes.py:1123-1126`); coste N+1 acotado a ≤200.
- **I04:** `aggregateBatchSummary` conserva el `batch_id` del primer éxito; `/import-review` no lo consume (`hooks.ts:465-490`), declarado como informativo en el reporte del Developer.

---

## 5. Verificación de los 10 focos obligatorios

| # | Foco | Resultado | Evidencia y reserva |
|---|---|---|---|
| 1 | RBAC de `replace_pairs` | **CUMPLE CON RESERVA** | Validación atómica previa (`routes.py:1237-1239`), `403` sin efectos (`routes.py:1185-1186` + prueba `test_user_cannot_replace_another_users_receipt_and_nothing_changes`), `422` para pares inválidos (6 escenarios), compatibilidad sin pares y archivo ausente tolerado (pruebas). Reserva: `A01` (par no revalidado) y `A02` (dos filas al mismo objetivo). No hay bypass de propiedad: el nuevo debe ser `draft` propio y el viejo confirmado propio (o `admin`). |
| 2 | Detección de duplicados | **CUMPLE** | Normalización en `duplicates.py:16-30`; solo tupla completa (`:28-29`); intra-lote determinista (`:33-56` + unit tests); `check-duplicates` filtra `draft`+accesibles (`routes.py:1073-1085`), no expone OCR/rutas e ignora ajenos/confirmados/sin `Receipt`/inexistentes; `can_replace` correcto (`:1123-1126`); SQL con `IN` cruzado revalidado en Python (`:1029-1049`), sin falsos positivos. Reserva menor `A10`. |
| 3 | `keep_draft` | **CUMPLE** | Campo opcional con default `False` (`receipts/schemas.py:93-99`); `PATCH` no cambia `review_status` si es `True` (`routes.py:814-817`); no desconfirma un confirmado (prueba `test_keep_draft_true_does_not_unconfirm_confirmed_document`); flujo normal sin campo sigue confirmando. Reserva preexistente `A03` (propiedad de `PATCH`), no agravada. |
| 4 | CSRF/cookie | **CUMPLE** | `check-duplicates` (`routes.py:1071`) y `confirm-batch` (`:1228`) llaman `require_cookie_write_origin`; la matriz `test_csrf_cookie_writes.py:47-100` incluye ambos y exige `403 ORIGIN_NOT_ALLOWED` sin `Origin`/con origen inválido y acepta el origen local exacto. Las 9 rutas de escritura de ingesta tienen la guardia; 401 sin sesión y 403 de origen verificados. |
| 5 | Consistencia `draft`/`confirmed` | **CUMPLE** | Guardar desde el lote envía `keep_draft: true` (`ReceiptEditor.tsx:425-431` + `DocumentView.tsx:588-596`) y conserva `draft`; «Guardar lote» confirma vía `confirm-batch`; eliminar desde el visor navega al lote y la reconciliación 404 retira solo esa fila (`ImportReviewView.tsx:552-629`); las decisiones no se persisten entre navegaciones y se re-evalúan al montar (`:631-639`). No se resucitan filas eliminadas. |
| 6 | Contratos | **CUMPLE** | `--check` 0 drift; 35 `operationId` únicos; guardia 4/4; `keep_draft`, `DuplicateCheckRequest/Match/Item/Response` y `ReplacePair` presentes en `openapi-v1.json` y en `schema.ts`; tipos de aplicación coherentes (`v1-planned-types.ts`); `tsc --noEmit` 0. |
| 7 | A11y/i18n | **CUMPLE CON RESERVA** | `<progress value max aria-valuenow aria-valuemin aria-valuemax>` (`ImportFolderDialog.tsx:100-109`), texto `aria-live="polite"` (`:110-116`), `aria-pressed` en decisiones (`ImportReviewView.tsx:287,300`), botón deshabilitado con motivo visible (`:301-321`), foco atrapado (`useFocusTrap`, `:144-149`), ES/EN completos, sin gradientes y media query 640 px/acciones apiladas (`styles.css`, diff sin `gradient`). Reserva: `A05` y `A06`. |
| 8 | Arnés E2E | **CUMPLE CON RESERVA** | `S56..S59` reales; `S39` conserva POST→DELETE y el `404`/`draft` del reemplazo (`battery.py:1885-1960`); `S39/S42` cambian selectores ambiguos por rol/nombre exacto y añaden `_resolve_duplicates_keep_both` (decisión explícita, no ocultamiento); no hay `page.route`, `force`, `nth()` posicional ni mocks; Gate **61/61** en `IMP7-T03-loop1-e2e.txt:70`. Reserva: `A09` (instrumentación de `rAF`/`pushState`). |
| 9 | Higiene/P4 | **CUMPLE** | `check-hygiene.py` → `0 findings (P4=0)`; reportes y evidencias sin rutas absolutas del host, sin secretos y con fixtures sintéticos; sin `%TEMP%`. |
| 10 | Dependencias | **CUMPLE** | `git diff 719f644..HEAD -- backend/pyproject.toml backend/uv.lock frontend/package.json pnpm-lock.yaml` vacío; `uv audit` 0/74 y `pnpm audit --prod` sin vulnerabilidades. |

---

## 6. Contratos — detalle

- **0 drift:** `export-contracts.py --check` → `Contratos sincronizados y hashes válidos`.
- **`operationId`:** 35 operaciones, 0 duplicados; `check_duplicates_api_v1_documents_check_duplicates_post` único.
- **Guardia:** `tests/unit/test_contract_guard.py` → 4/4.
- **Esquemas nuevos:** `DuplicateCheckRequest` (1..200), `DuplicateMatch` (`can_replace` requerido, `total_amount` string/null), `DuplicateCheckItem` (`matches`/`batch_duplicate_ids` arrays), `ReplacePair` (dos ids 1..64) y `ConfirmBatchRequest.replace_pairs` (≤200, opcional). `ConfirmBatchResponse` conserva `{confirmed, document_ids, ignored_ids}`. `ReceiptPatchRequest` añade `keep_draft` con `default: false` y mantiene `additionalProperties: false`.
- **Compatibilidad:** el cuerpo sin `replace_pairs` sigue siendo válido y la respuesta no cambia; `useImportBatch` legacy intacto.

---

## 7. A11y, i18n y responsive

- Progreso: `<progress>` determinada con `value`, `max`, `aria-valuenow`, `aria-valuemin`, `aria-valuemax`; el estado indeterminado se reserva a la ruta manual y usa `aria-valuetext` sin `value` (`ImportFolderDialog.tsx:383-401`). Texto vivo con `aria-live="polite"` y nombre saneado (`safeDisplayName`).
- Decisiones: `role="group"` con nombre accesible, `aria-pressed` y marca ✓ visible; botón deshabilitado con `aria-describedby` a texto visible. Reserva `A05` (texto del motivo).
- Diálogo: `role="dialog"`, `aria-modal`, `aria-labelledby`/`aria-describedby`, foco inicial y trampa de foco (`useFocusTrap`), cierre con Escape.
- i18n: claves nuevas completas en ES/EN (orígenes, nota de permiso, límites, progreso vivo/final, errores de límites, duplicados y regreso al lote); `typecheck` 0. Reserva `A06` (plural ES).
- Visual: Dirección A sin gradientes (0 ocurrencias `linear-gradient`/`radial-gradient` en el diff), tokens semánticos y media query `max-width: 640px` con acciones apiladas; no se ejecutó navegador (no es el rol de esta auditoría), por lo que el 360/1440 se apoya en el CSS y en la evidencia del Designer/Tester.

---

## 8. Arnés E2E — evaluación

- **No se debilitaron aserciones:** `S39` pasó de `button:has-text(...)` genéricos a rol/nombre exacto dentro de `.import-review-actions` y conserva los conteos `6/3/2/1`, el POST→DELETE y la comprobación `404`/`draft` del reemplazado (`battery.py:1885-1960`). `S42` conserva `Importados: 2`, `Fallidos: 2`, `Omitidos: 1` y la verificación por id en Biblioteca.
- **Duplicados en escenarios previos:** `_resolve_duplicates_keep_both` exige que aparezca al menos una fila duplicada y que «Guardar lote» quede habilitado; si la detección se rompiera, `S39`/`S42` fallarían. Es una decisión explícita, no una relajación.
- **Sin muletas de red:** no hay `page.route`, `context.route`, mocks ni overrides; `S57` cuenta POST reales, máximo 1 en vuelo y estados 200.
- **Instrumentación:** `A09` (wrappers de `rAF`/`pushState` y `setInterval`). Es medición, no ocultamiento; el fallo real se documentó (60/61) y se corrigió en producto con `flushSync` (`4faa4b8`), con regresión `imp7-t03-progress.test.tsx`.
- **Evidencia:** `IMP7-T03-loop1-e2e.txt` → 61 nodos, **61 passed**, `S56..S59` y `S39/S42` PASSED, 0 `pageerror`/5xx propios según el reporte.

---

## 9. Higiene, privacidad y dependencias

- `check-hygiene.py` → `0 findings (P4=0, no secrets or prohibited indexed files)`.
- Sin rutas absolutas del host en código, reportes ni evidencias; sin datos reales de comprobantes (fixtures sintéticos); sin tokens/hashes impresos.
- Sin dependencias nuevas; `uv audit` 0 y `pnpm audit` 0.
- Sin `git push`; `G-12` intacto. `temporary/` no se tocó (`G-11`).

---

## 10. Dictamen

**`READY_WITH_CONCERNS`**

- **0 `CRITICAL` / 0 `HIGH`** — se declara explícitamente.
- Se cumplen los criterios de salida del paquete en materia de seguridad: RBAC atómico de reemplazo, sin fuga de datos ajenos, CSRF/cookie en todas las escrituras, cascada y archivo ausente tolerado, contratos 0 drift/guardia 4/4, higiene 0 y dependencias 0.
- **Condición recomendada antes de cerrar el bloque:** Loop 1 acotado para `A01` (revalidar tupla en `replace_pairs`) y `A02` (evitar dos reemplazos al mismo confirmado). `A03` es preexistente y requiere decisión de producto en `P-05b`; `A04`–`A11` pueden diferirse con registro explícito, sin `RIESGO ACEPTADO` (no existe `G-10`).

---

## 11. Residuales y próximos pasos

1. **`A01`/`A02`:** corregir y añadir pruebas de integración/UI; repetir contrato y estáticos.
2. **`A03`:** decidir en `P-05b` si los borradores son privados; si sí, `403` en `GET`/`PATCH` ajenos y pruebas.
3. **`A04`:** estado de error explícito de `check-duplicates` que mantenga «Guardar lote» bloqueado con reintento.
4. **`A05`/`A06`:** separar motivos y pluralizar en ES.
5. **`A07`/`A08`:** barrido de archivos/borradores huérfanos y corrección de los rótulos «ACEPTADO/ACEPTABLE» de los reportes de implementación (no son `RIESGO ACEPTADO` con `G-10`).
6. **`A09`/`A10`/`A11`/`I02`–`I04`:** documentar o diferir; no bloquean la validación de Lino.

Sin `RIESGO ACEPTADO` con ID `G-10`. Sin cambios de producto, tests, contratos, `STATE.md`, `docs/sdd` ni `docs/images`. Reporte escrito únicamente en `reports/audits/IMP7/IMP7-T03-auditor.md`.

---

# §Addendum Loop 2 — Re-verificación POST-auditoría (`2026-12-02`)

- **HEAD verificado:** `9fbccaa` — `fix(IMP7-T03): validate replace targets as real duplicates and prevent conflicting replacements`.
- **Base auditada original:** `4faa4b8`. **Rango del loop:** `4faa4b8..9fbccaa` (1 commit, 15 archivos, +903/−19).
- **Rol:** `Auditor` independiente (solo lectura). No se modificó producto, tests, contratos, `STATE.md`, `docs/sdd` ni `docs/images`; este addendum es el único cambio.
- **Ámbito del loop revisado:** `backend/app/modules/ingestion/routes.py`, `frontend/src/features/library/ImportReviewView.tsx`, `frontend/src/shared/i18n/dictionaries.ts`, `tests/integration/ingestion/test_confirm_batch_replace.py`, `tests/frontend/imp7-t03-replace-guard.test.tsx`, `tests/frontend/imp7-t02-ui.test.tsx`, `tests/e2e/battery.py` (solo `S58`), reportes/evidencias `IMP7-T03-loop2-*` y addendum de `IMP7-T01-developer.md` §7.
- **Estado del árbol:** `STATE.md` sigue con la modificación previa de apertura de fase (no incluida en `9fbccaa`); `docs/sdd/tasks.md` y `docs/images/` sin cambios en el rango (`git diff 4faa4b8..9fbccaa -- STATE.md docs/sdd/tasks.md docs/images` vacío).

## L2.1 Estado de los hallazgos

| ID | Severidad original | Estado verificado | Evidencia principal |
|---|---|---|---|
| `IMP7-T03-A01` | `MEDIUM` | **RESUELTO** | `routes.py:1188-1203` + 3 pruebas backend nuevas |
| `IMP7-T03-A02` | `MEDIUM` | **RESUELTO** | `ImportReviewView.tsx:485-513,776-788,834-870` + `imp7-t03-replace-guard.test.tsx` |
| `IMP7-T03-A05` | `LOW` | **RESUELTO** | `ImportReviewView.tsx:73,258-270,858-870` + claves ES/EN |
| `IMP7-T03-A06` | `LOW` | **RESUELTO** | `ImportReviewView.tsx:1088-1093` + `saveBlockedOne`/`saveBlockedOther` |
| `IMP7-T03-A11` | `LOW` | **RESUELTO** | `routes.py:1170` + prueba `test_replace_target_included_in_document_ids_returns_422` |

### L2.1.1 `A01` — tupla normalizada obligatoria y previa a la mutación

- **Implementación:** `_validated_replace_targets` rechaza con `422 INVALID_REPLACE_PAIR` si `new_receipt`/`existing_receipt` son `None` (`routes.py:1188-1191`) o si `normalize_receipt_key(...)` de cualquiera es `None` o difiere (`routes.py:1192-1203`). La comprobación se ejecuta **antes** de confirmar o borrar (`confirm_batch` llama al validador en `routes.py:1254-1257`, antes del bucle de confirmación y del `session.delete`).
- **RBAC intacto:** la comprobación de propiedad del confirmado sigue antes de la tupla (`routes.py:1187`), por lo que un `user` con un par bien formado contra un confirmado ajeno recibe `403 FORBIDDEN` y no llega a evaluarse la tupla. La prueba de `403` sin efectos colaterales sigue pasando.
- **Pruebas nuevas:** par con tuplas distintas → `422` sin cambios en ambos documentos ni en el archivo físico; TOCTOU previo al POST (se cambia `series` del confirmado en BD) → `422`; archivo físico del anterior intacto. Las 10 pruebas de `test_confirm_batch_replace.py` pasan de forma independiente (incluidas las 3 nuevas).
- **Bypasses revisados:** par cruzado → cerrado; nuevo/existente sin `Receipt` → cerrado (`422`); ids repetidos y auto-reemplazo → ya cubiertos por `seen_new`/`seen_old` y `document_id == replace_document_id`; tuplas con espacios/mayúsculas → normalizadas en ambos lados y comparadas con la misma función pura. `check-duplicates` conserva su normalización SQL (ver `A10`, residual de detección, no de autorización).
- **Residual teórico (INFO):** entre el `SELECT` de validación y el `DELETE`/`commit` no hay una restricción de BD que congele la tupla; un `UPDATE` concurrente en PostgreSQL READ COMMITTED podría cambiar la tupla en esa ventana. En SQLite local el escritor es único y la operación exige propiedad/`admin`; no es un bypass práctico ni cruza RBAC. No se declara aceptado; queda como observación `L2-I01`.

### L2.1.2 `A02` — reserva de `replace_document_id` por fila

- **Implementación:** `replaceTarget()` (`ImportReviewView.tsx:80-82`) deriva el primer match con `can_replace`. `setDuplicateDecision` reserva el objetivo y limpia la decisión `replace` de cualquier otra fila que apunte al mismo confirmado (`:485-513`). En render, `reservedReplaceTargets` (`:834-842`) marca `taken` a la segunda fila y deshabilita el botón con motivo propio (`:858-870`). `handleSaveBatch` deduplica objetivos con `reservedTargets` (`:776-788`), por lo que **nunca** se envían dos pares con el mismo `replace_document_id`.
- **Error accionable:** un `ApiError` con `code === "INVALID_REPLACE_PAIR"` muestra `view.importReview.error.invalidReplacePair` (`:809-818`) en lugar del mensaje genérico. Cubierto por la prueba de `imp7-t03-replace-guard.test.tsx:343-365`.
- **Prueba independiente:** `imp7-t03-replace-guard.test.tsx` 6/6 y `imp7-t02-ui.test.tsx` + guard 20/20 en la corrida conjunta. La prueba principal verifica que la segunda fila queda deshabilitada con `«Otra fila ya reemplaza ese comprobante»`, que alternar libera la reserva y que el payload final contiene **un solo** par (`:227-274`).
- **Observación menor (INFO):** si por un estado corrupto dos filas conservaran `replace` al mismo objetivo, `handleSaveBatch` descartaría silenciosamente el segundo par (la fila se confirmaría como «Cargar nuevamente»). No es alcanzable por la UI y el backend ahora devuelve `422`; queda como defensa redundante, no como defecto.

### L2.1.3 `A05`/`A06` — motivos y pluralización

- `ReplaceBlockReason = "permission" | "taken" | "batchOnly"` (`ImportReviewView.tsx:73`); la prioridad es: sin `can_replace` y con matches → `permission`; sin matches (solo intra-lote) → `batchOnly`; objetivo reservado por otra fila → `taken` (`:858-870`). Claves ES/EN completas y distintas (`dictionaries.ts`, claves `replaceBlocked*`), verificadas por el test de paridad (`:369-384`).
- Singular/plural: `unresolvedDuplicates === 1` usa `saveBlockedOne` («Queda 1 duplicado sin resolver»); el resto usa `saveBlockedOther` (`ImportReviewView.tsx:1088-1093`). El E2E `S58` ahora exige el singular exacto con `re.search(r"\b1 duplicado sin resolver\b")` (`battery.py:3188-3191`), lo que **refuerza** la aserción anterior.

### L2.1.4 `A11` — target dentro de `document_ids`

- `routes.py:1170` añade `or pair.replace_document_id in requested_ids` a la validación atómica, por lo que el par se rechaza con `422` antes de cualquier mutación. La prueba `test_replace_target_included_in_document_ids_returns_422` confirma que el confirmado sigue `confirmed` y el borrador sigue `draft`.
- **Nota de orden:** este `422` se evalúa antes del `403`; para un par bien formado (target fuera de `document_ids`) el `403` de RBAC se conserva. No hay cambio de autorización, solo de código de error para una petición malformada.

## L2.2 Hallazgos nuevos

**No hay hallazgos nuevos `CRITICAL`, `HIGH` ni `MEDIUM`.** Se registran dos observaciones `INFO`, sin impacto de seguridad ni bloqueo:

| ID | Sev. | Observación | Evidencia | Recomendación |
|---|---|---|---|---|
| `L2-I01` | `INFO` | La validación de tupla es *check-then-act*: una escritura concurrente entre el `SELECT` y el `DELETE` podría, en teoría, cambiar la tupla del confirmado. No cruza RBAC y en SQLite local no es práctica. | `routes.py:1188-1203` y `1254-1257` | `DEFER` (si se migra a PostgreSQL con concurrencia real, añadir bloqueo/revalidación en la misma transacción) |
| `L2-I02` | `INFO` | El reporte `IMP7-T02-developer.md` §5 (`DEV-IMP7-T02-04`) todavía usa «ACEPTABLE (equipo pequeño)» para el borrador huérfano; el consolidado `IMP7-T03-developer.md` §10 ya lo rotula «Diferido a `P-05b` (sin `G-10`)», pero el texto antiguo permanece. | `reports/implementation/IMP7/IMP7-T02-developer.md:116` frente a `IMP7-T03-developer.md` §10 | `DEFER` (alinear el rótulo en `P-05b`; no es `RIESGO ACEPTADO`) |

**A04 no formaba parte del encargo del loop y sigue abierto** (`check-duplicates` fail-open en el primer montaje); el reporte Developer lo difiere correctamente a `P-05b` sin declararlo aceptado. **A03** (propiedad en `GET`/`PATCH`) sigue siendo el único `MEDIUM` abierto, preexistente y ajeno al diff de IMP7; también queda diferido a `P-05b` con decisión de producto.

## L2.3 Focos re-verificados

| Foco | Resultado tras `9fbccaa` | Evidencia |
|---|---|---|
| RBAC de `replace_pairs` | **CUMPLE** | `403` intacto (`routes.py:1187`), `422` atómico para par cruzado/sin `Receipt`/tupla incompleta/target en `document_ids`; 10/10 pruebas de reemplazo independientes |
| Detección de duplicados | **CUMPLE** | Sin cambios en `check_duplicates`; normalización y filtros intactos; 7/7 pruebas de detección independientes |
| `keep_draft` | **CUMPLE** | Sin cambios en el PATCH; 3/3 pruebas de `keep_draft` independientes |
| CSRF/cookie | **CUMPLE** | Sin cambios en la guardia; 4/4 pruebas CSRF independientes |
| `draft`/`confirmed` | **CUMPLE** | Sin cambios en el flujo de guardado/confirmación/reconciliación; E2E `S59` PASSED |
| Contratos | **CUMPLE** | `--check` 0 drift, 35 `operationId` únicos, guardia 4/4; el loop no cambió OpenAPI |
| A11y/i18n | **CUMPLE** | Motivos diferenciados, singular/plural, ES/EN completos; `tsc --noEmit` 0; 20/20 pruebas UI |
| Arnés E2E | **CUMPLE** | Un solo ajuste en `S58` que **refuerza** la aserción (singular exacto); sin `page.route`/`force`/`nth()`; Gate **61/61** en `IMP7-T03-loop2-e2e.txt:75` |
| Higiene/P4 | **CUMPLE** | `check-hygiene.py` → `0 findings (P4=0)` |
| Dependencias | **CUMPLE** | Sin cambios en lockfiles; `uv audit`/`pnpm audit` sin vulnerabilidades en el loop anterior y sin dependencias nuevas en `9fbccaa` |
| `STATE.md`/`tasks.md`/`docs/images` | **CUMPLE** | `git diff 4faa4b8..9fbccaa -- STATE.md docs/sdd/tasks.md docs/images` vacío; `docs/images` sin cambios en el árbol |

**Verificación independiente ejecutada además de la evidencia del Developer:** `export-contracts.py --check` 0 · `operationId` 35/0 · guardia 4/4 · `ruff` 0 · `mypy --strict app` 0 (87) · `pnpm typecheck` 0 · `test_confirm_batch_replace.py` 10/10 · `test_csrf_cookie_writes.py` + `test_keep_draft_patch.py` + `test_duplicate_detection_api.py` 14/14 · `imp7-t02-ui` + `imp7-t03-replace-guard` 20/20 · `check-hygiene` 0.

## L2.4 Dictamen final

**`READY_WITH_CONCERNS`** — **0 `CRITICAL` / 0 `HIGH`** (se declara explícitamente).

- `A01`, `A02`, `A05`, `A06` y `A11` quedan **resueltos y verificados** en producto, pruebas y E2E.
- No hay hallazgos nuevos de producto; las dos observaciones `INFO` no afectan RBAC, CSRF, integridad ni contratos.
- Persisten como concerns **preexistentes/diferidos sin `G-10`**: `A03` (`MEDIUM`, propiedad de borradores), `A04` (`LOW`, fail-open de detección), `A07`/`A08` (`LOW`, huérfanos) y `A09`/`A10` (`LOW`, instrumentación y normalización SQL). Todos están correctamente rotulados como diferidos a `P-05b`, no como riesgos aceptados.
- El bloque `P-05-IMP7` cumple el criterio de salida de Auditor (sin `CRITICAL`/`HIGH`); la validación de Lino y la decisión sobre `A03` quedan para `P-05b`.

Sin `RIESGO ACEPTADO` con ID `G-10`. Sin cambios de producto, tests, contratos, `STATE.md`, `docs/sdd` ni `docs/images` por esta re-verificación.
