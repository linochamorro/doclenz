# P-05-IMP4 — Auditoría integral `IMP4-T07` — Consolidado del Architect

**Alcance:** producto real (frontend + backend + UX) y código, antes del bloque correctivo único y `P-05b`.
**Base:** HEAD `8f12288` · **Fecha:** `2026-11-28` · **P4 = 0** · 100 % datos sintéticos.
**Vías:** A) `Tester` con Playwright CLI real (58 escenarios, 0 muletas, `continue-on-failure`); B) `Auditor` estático de `frontend/src/**` y `backend/app/**`.
**Informes fuente:** `reports/implementation/IMP4/IMP4-T07-audit-tester.md` · `reports/audits/IMP4/IMP4-T07-auditor.md`.

**Dictamen:** **`NO CONFORME` para `P-05b` sin correcciones.** El producto es estable (0 HTTP 5xx, 0 `pageerror`, 0 imágenes rotas cuando existen, contraste correcto) pero hay **7 defectos `ALTA`** y varios `MEDIA` que rompen flujos visibles o desinforman al usuario.

---

## 1. Resumen de las dos vías

| Vía | Cobertura | Resultado |
|---|---|---|
| **A — Tester en vivo** | 58 escenarios · escritorio `1440×900` y móvil `390×844` · Claro/Oscuro · ES/EN | 42 OK · 10 FALLO · 6 observaciones; 16 hallazgos (4 `ALTA`, 7 `MEDIA`, 5 `BAJA`); 0 `pageerror`, 0 HTTP 5xx, 11 `console.error` (todos red 4xx esperada o favicon) |
| **B — Auditor estático** | `frontend/src/**` + `backend/app/**` | 0 `CRÍTICA` · 7 `ALTA` · 12 `MEDIA` · 4 `BAJA`; `READY_WITH_CONCERNS`, sin `G-10` |

**Inventario consolidado (deduplicado):** **0 `CRÍTICA` · 7 `ALTA` · 13 `MEDIA` · 8 `BAJA`** = 28 hallazgos nuevos, más **7 diferidos** conocidos. La columna **Verificación** distingue lo reproducido en vivo de lo detectado solo en código (requiere réplica antes de corregir).

---

## 2. Hallazgos base confirmados

| ID | Estado | Evidencia |
|---|---|---|
| `H-BASE-01` | **CONFIRMADO en vivo y en código** | Pestaña «Imagen» activa, `img = null`, placeholder «No se encontró el documento.», **0 peticiones `/preview` al montar**; tras clic, `naturalWidth 1190`. `DocumentView.tsx:111-137,302-310,333`. |
| `H-BASE-02` | **CONFIRMADO** | En «Imagen» se ven `Página 1` y `Fragmentos`; en multipágina hay **4 botones** de página (selector + lista). `DocumentView.tsx:339-383`. |
| `H-BASE-03` | **CONFIRMADO** | «Página 2» pide `…/preview` **sin `?page=`**: misma respuesta (`sha16 6810e84d…`) que la página 1; el backend con `?page=2` sí devuelve otra (`8dd645e5…`). `DocumentView.tsx:124`, `endpoints.ts:47`. |

---

## 3. Tabla única priorizada

### 3.1 `ALTA` (7)

| ID | Pantalla / archivo | Fallo exacto | Causa raíz | Propuesta de fix | Verificación |
|---|---|---|---|---|---|
| **T07-A01** | `/documents/:id` · `DocumentView.tsx` | La imagen/PDF no carga al llegar; placeholder de error hasta clic en «Imagen» | No existe `useEffect` que llame a `loadPreview()` al llegar `detail`; solo `onClick` | `useEffect` con guardas (`detail`, `viewMode==="image"`, sin URL/error/carga) + `AbortController`; test sin clics | Live confirmado |
| **T07-A02** | Visor multipágina · `DocumentView.tsx`, `endpoints.ts` | Cambiar a «Página 2» sigue mostrando la página 1 | `loadPreview()` llama `documentPreview(id)` sin `?page=`; `useCallback` sin `selectedPage` | `documentPreview(id, page)` + `?page=${page}`; recargar por efecto al cambiar `selectedPage` | Live confirmado |
| **T07-A03** | `/library` → `/import-review` · `LibraryView.tsx`, `folder_import.py`, `schemas.py` | El lote queda `confirmed` y visible en Inicio/Biblioteca **antes** de «Guardar lote»; el botón no cambia nada | `LibraryView` no envía `as_draft`; `FolderImportRequest.as_draft` default `False`; `folder_import` crea `confirmed` | Enviar `as_draft: true` en la importación por lote y confirmar solo en `confirm-batch`; ajustar E2E/conteos | Live confirmado |
| **T07-A04** | `/import-review` fila correcta · `ImportReviewView.tsx` | «Volver a cargar» **borra** el documento y descarta el archivo elegido, sin aviso | Rama `ok/warnings` ignora `File` y ejecuta `deleteDocument` + filtra la fila | Subir el archivo y reemplazar la fila (misma lógica que `failed/skipped`) o confirmación explícita antes de borrar | Live confirmado |
| **T07-A05** | Cita → visor · `DocumentView.tsx`, `CitationLink.tsx`, `search/schemas.py` | La cita `[documento, página, fragmento]` abre Página 1 y no posiciona el fragmento; el `chunk` se deduce del último número de la cita (importe/RUC) | `DocumentView` no usa `useSearchParams`; `selectedPage` se inicializa en `pages[0]`; el DTO de búsqueda no expone `chunk_index` | Leer `?page`/`?chunk` al montar, seleccionar y resaltar; exponer `chunk_index` en el DTO y regenerar OpenAPI/TS + guardia | Live (página) + estático (chunk) |
| **T07-A06** | Búsqueda/Consulta · `search/service.py`, `query_service.py`, ingestión | La búsqueda «híbrida/semántica» no tiene canal semántico en producción: ningún flujo escribe `embedding_vector` (solo Evals/tests) | La ingesta no indexa embeddings; los candidatos sin vector se descartan | **Decisión de Lino:** (a) indexar embeddings en ingesta con `FastEmbed` y backfill, o (b) declarar la búsqueda como léxica y retirar la promesa híbrida | Estático (requiere réplica en vivo) |
| **T07-A07** | `/library` y `/settings` · `LibraryView.tsx`, `SystemTab.tsx`, `settings/routes.py` | Cuota falsa: `used_mb` no existe (backend expone `used_bytes`/`usage_ratio`), `usedMb=0` en Sistema, alerta 85 %/bloqueo 100 % nunca se activan; `user` recibe **4×403** de `GET settings/system` | `LibraryView` lee un campo inexistente y llama un endpoint solo-admin para todo rol | Usar `used_bytes`/`usage_ratio`; no pedir settings/system como `user` (o endpoint de cuota propio); recalcular umbrales | Live (403 y 0 MB) + estático |

### 3.2 `MEDIA` (13)

| ID | Pantalla / archivo | Fallo exacto | Causa raíz | Propuesta de fix | Verificación |
|---|---|---|---|---|---|
| `T07-M01` | Pestaña «Imagen» · `DocumentView.tsx` | `Página 1` y `Fragmentos` visibles fuera de «Texto OCR»; navegación de páginas duplicada | Paneles no excluyentes; `page-list`/`chunk-list` incondicionales | Renderizar contenido por `viewMode`; un solo selector de páginas | Live |
| `T07-M02` | Editar → Cancelar · `DocumentView.tsx`, `ReceiptEditor.tsx` | El modo lectura muestra valores no guardados; al reabrir edición siguen ahí | `ReceiptEditor` conserva `receipt` local y no se remonta ni resetea al cancelar | Resetear estado desde `source` al entrar/salir de edición (`key` o efecto) | Live |
| `T07-M03` | `/settings` Sistema · `SystemTab.tsx`, `v1-planned-types.ts` | «Respaldo undefined iniciado (undefined)» | Contrato desalineado: frontend usa `job_id`/`status`; backend devuelve `backup_id`/`integrity_verified`/… | Alinear DTO/TS y mensaje con `backup_id`/`sha256` | Live |
| `T07-M04` | `/team` · `users/routes.py`, `TeamView.tsx` | Cuentas «eliminadas» siguen en tabla y contador «4 de 4 activos» con 2 activas; alta bloqueada; contraseña <12 da error genérico | Borrado lógico + `GET /users` devuelve inactivos + `members.length` como activos; validación desalineada | Contar/filtrar activos, mostrar inactivos aparte o permitir reactivar; mensaje de contraseña específico | Live + estático |
| `T07-M05` | Móvil `390×844` · CSS Inicio/Visor | Overflow horizontal: Inicio **+112 px**, visor **+147 px** | Grids/tablas con `min-width` intrínseco (hipótesis) | `min-width:0`, contenedores con scroll interno y auditoría de grid; captura de regresión | Live |
| `T07-M06` | Navegación entre documentos · `DocumentView.tsx` | Estado del visor (preview, pestaña, errores) persiste al cambiar de documento; fuga de `ObjectURL` en vuelo | Componente reutilizado sin `key` por `documentId`; `loadPreview` sin `AbortController` | `key={documentId}` o reset por efecto; abortar peticiones y revocar URLs | Estático |
| `T07-M07` | `/library` filtros/paginación · `LibraryView.tsx` | Filtro Boleta/Factura solo sobre la página actual; «Todavía no hay documentos» al quedar vacía una página | Filtrado en cliente sobre la página, no en query | Enviar filtro al backend (o paginar tras filtrar) y mensaje de página vacía correcto | Estático |
| `T07-M08` | `/import-review` · `ImportReviewView.tsx` | Borrado optimista sin rollback; `mutateAsync` y «Guardar lote» con `catch {}` silencioso | Falta manejo de error y restauración de fila | `try/catch` con feedback, rollback de fila y estado de guardado | Estático |
| `T07-M09` | `POST /api/v1/documents/confirm-batch` · `ingestion/routes.py` | Confirma cualquier id sin `Receipt`/estado `draft` e ignora inexistentes | No valida pertenencia/estado ni reporta ausentes | Validar ids, estado y `Receipt`; responder resumen de confirmados/ignorados | Estático (seguridad/consistencia) |
| `T07-M10` | OpenAPI · `contracts/routes.py`, `ingestion/routes.py` | `delete_document` duplicado (mismo `operation_id`/ruta); handler de `contracts` inalcanzable y no borra archivo | Parche de precedencia en `app_factory.py` | Un solo handler canónico; retirar el duplicado y regenerar OpenAPI/TS | Estático (warning preexistente) |
| `T07-M11` | Búsqueda/Consulta · `search/service.py`, `query_service.py` | `search`/`query` no exigen `Receipt` (sí `list_documents`); el chunk resumen `1_000_000` es citable | Falta `JOIN receipts` y exclusión del chunk resumen | Unificar criterio `confirmed + Receipt`; excluir resumen de citas | Estático |
| `T07-M12` | Evals · `EvalsView.tsx` | Error de métricas se presenta como «sin métricas»; sin feedback al ejecutar | `catch`/estado de mutación no diferenciado | Estado de error explícito y feedback de ejecución | Estático |
| `T07-M13` | i18n API · `citations.py`, DTOs | Respuestas/etiquetas de cita en español aunque la UI esté en inglés; `receipt_type`/`status` crudos | Texto generado en dominio sin i18n de presentación | Devolver códigos y traducir en UI (o i18n de servidor) | Estático |

### 3.3 `BAJA` (8)

| ID | Pantalla / archivo | Fallo | Fix propuesto | Verificación |
|---|---|---|---|---|
| `T07-B01` | Resumen lote · `ImportReviewView.tsx` | Omitidos contados como «Fallidos»; no hay línea «Omitidos» | Sumar por separado y usar `summary.skipped` | Live |
| `T07-B02` | Progreso lote · `ImportFolderDialog.tsx` | Barra fija en 0 (`aria-valuenow=0`) | Progreso real o indeterminado honesto | Live |
| `T07-B03` | `/team` · `TeamView.tsx` | Cabecera «Acciones» duplicada; columna activo sin título | Corregir `thead` | Live |
| `T07-B04` | Visor OCR · `DocumentView.tsx` | Cambiar página en «Texto OCR» dispara `/preview` innecesario; navegación duplicada | Cargar preview solo en modo imagen; un selector | Live |
| `T07-B05` | `/settings` LLM · `SystemTab.tsx` | Muestra el valor interno `disabled` en ES | Traducir el proveedor/estado | Live |
| `T07-B06` | Miniaturas lote · `ImportReviewView.tsx` | `ObjectURL` de miniaturas sin revocar | Revocar al desmontar/actualizar | Estático |
| `T07-B07` | Perfiles · `ProfilesView.tsx`, `SearchFilters.tsx` | Código muerto de Perfiles y selector «Perfil» duplicado | Retirar restos legacy | Estático |
| `T07-B08` | Varios · login/paginación/descarga | Hamburguesa inerte en `/login`, `aria-label` de paginación erróneo, JPEG servido como `image/png`, `Content-Disposition` sin sanear comillas | Corregir semántica, MIME y cabecera | Estático |

---

## 4. Diferidos previos (estado verificado)

| ID | Estado | Dónde | Recomendación |
|---|---|---|---|
| `D03` ítems vacíos «-» | Abierto | `receiptModel.ts` | Bloque correctivo |
| `D06` favicon 404 | Abierto (1 `console.error`) | sin `public/favicon` | Bloque correctivo (rápido) |
| `D07`/`D09` cookie vs bearer | Abierto | `client.ts` + cookie HttpOnly | **Decisión de Lino**: fuente única (recomendado Bearer) |
| `D08` aviso genérico de importación | Abierto | `LibraryView.tsx`, mapa de razones | Bloque correctivo |
| `U03` consulta vacía se envía | Abierto | `SearchView.tsx`, `QueryPanel` | Bloque correctivo |
| `U05` mensajes de corruptos | Abierto | `uploadErrorKey` (3 códigos) | Bloque correctivo |
| `OBS-IMP4-02` evidencias E2E a `IMP2/evidence` | Abierto | `run_battery.py:52` | Bloque correctivo de tooling |

---

## 5. Recomendación de alcance para el bloque correctivo único

**No abrir `P-05b` todavía.** Propuesta de secuencia (riesgo 2–3, TDD, sin tocar contratos salvo lo indicado):

1. **Bloque 1 — Corrección funcional crítica (ALTA + MEDIA live):** `A01`, `A02`, `A03`, `A04`, `A07`, `M01`, `M02`, `M03`, `M04`, `M05`. Incluye regresiones de visor (S19/S36/S40 del Gate E2E), lote (`as_draft`) y cuota.
2. **Bloque 2 — Contratos y consistencia:** `A05` (exponer `chunk_index`, leer `?page/?chunk`, regenerar OpenAPI/TS + guardia 4/4), `M09`, `M10`, `M11`. Requiere `export-contracts.py` y actualizar `schema.ts`.
3. **Bloque 3 — Arquitectura de búsqueda (`A06`):** decisión de Lino entre indexar embeddings en ingesta (con backfill y medición de latencia) o declarar la búsqueda como léxica y corregir la promesa del producto/documentación.
4. **Bloque 4 — Pulido y diferidos:** `M06`–`M13`, `B01`–`B08` y `D03/D06/D08/U03/U05/OBS-IMP4-02`; `D07/D09` según decisión de sesión.

**Riesgos de regresión a vigilar:** `DocumentView` afecta S19/S36/S40; `as_draft` cambia conteos del Gate E2E; añadir `chunk_index`/retirar el `operation_id` duplicado obliga a regenerar contratos; abrir settings al `user` cambia autorización; indexar embeddings añade CPU/latencia.

---

## 6. Evidencia, higiene y teardown

- Tester: `reports/implementation/IMP4/IMP4-T07-audit-tester.md` + `IMP4-T07-tester-{results.json,results.txt,console.txt,network.txt,images.txt,hbase.json}` + 15 PNG.
- Auditor: `reports/audits/IMP4/IMP4-T07-auditor.md`.
- Entorno real: Uvicorn 8000 + Vite 5173, SQLite aislada, `LLM_ENABLED=false`, Chromium/Edge, 0 mocks.
- `check-hygiene.py = 0 findings (P4 = 0)`; 0 listeners en 8000/5173; 0 procesos propios; `temporary/` intacto; `IMP`/`IMP2`/`docs/images` sin tocar; 0 `git push`.
- Sin cambios en `backend/`, `frontend/` ni `tests/` (auditoría de solo lectura).

---

## 7. Firma

- Architect: `architect` (OpenCode Harness, `agentScope: "project"`)
- Fecha: `2026-11-28`
- Datos: 100 % sintéticos · Sin Docker · Sin LLM reales · Sin dependencias nuevas · Sin `%TEMP%` · `temporary/` intacto
