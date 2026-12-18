# Paquete `P-05-IMP24` — Barra de progreso en Actualización del sistema + «Búsqueda exacta» (sensible a tildes) + release `v1.0.5`

**Proyecto:** DocLenz (`projects/portfolio/doclenz/`)  
**Fecha:** `2026-12-17` · **Base:** `HEAD d82ba97` (`P-05-IMP23b` aprobado por CTO)  
**Origen:** Validación real exitosa de Lino (`v1.0.3 → v1.0.4` en 1 solo paso en `<CLEAN_INSTALL_ROOT>`), solicitando 2 mejoras finales que se aplicarán directamente vía `doclenz-update-v1.0.5.zip` sin reinstalación limpia.  
**Harness ejecutor:** OpenCode Harness (`architect` orquestando `developer`, `designer`, `auditor` y `tester` independientes).

---

## 1. Objetivo y criterios de aceptación (`CA-01`..`CA-03`)

| CA | Requisito de Lino | Resultado verificable |
|---|---|---|
| `CA-01` | Barra de progreso aproximado al actualizar el sistema | En `Configuración → Sistema → Actualización del sistema`, al confirmar «Aplicar actualización» aparece una barra `<progress>` determinada con porcentaje aproximado (`15 % → 40 % → 45 %–90 % → 100 %`) y etiqueta viva por etapa (validando paquete y creando respaldo preventivo → aplicando actualización y reiniciando DocLenz → esperando reconexión del servidor → `100 %` completada), en ES/EN, Claro/Oscuro y 360 px. Tras completar con éxito, el botón «Aplicar actualización» queda oculto/deshabilitado hasta seleccionar un nuevo `.zip`. |
| `CA-02` | Opción «Búsqueda exacta» en `/search` | `POST /api/v1/search` acepta parámetro opcional de query `exact: bool = False` (retrocompatible). Con `exact=True`, busca la subcadena/frase literal **distinguiendo tildes/diacríticos** (p. ej. `"BOTICA PRÓCERES FARMA"` devuelve solo los comprobantes con `"PRÓCERES"` con tilde y **excluye** `"BOTICA PROCERES FARMA"` sin tilde; ignora mayúsculas/minúsculas usando `casefold()` Unicode), sin mezclar resultados semánticos ni stemming FTS5, respetando todos los filtros activos, `total`, paginación y `page_size <= 1000`. En `/search` se añade un checkbox accesible «Búsqueda exacta (distingue tildes)» persistido en `searchState.ts` (se conserva al volver con «← Atrás»). |
| `CA-03` | Bump `1.0.5` y actualización directa `v1.0.4 → v1.0.5` (sin reinstalar) | Versión sincronizada a `1.0.5` en `VERSION`, `backend/pyproject.toml`, `backend/uv.lock`, `frontend/package.json` y fallback del `Footer`. Se genera `dist-releases/doclenz-update-v1.0.5.zip` (y `doclenz-installer-v1.0.5.zip`, no versionados) y se verifica en copia aislada la actualización en 1 solo paso `v1.0.4 → v1.0.5` (sin reinstalación limpia). |

---

## 2. Especificación técnica

### `CA-01` — Barra de progreso aproximado en `SystemTab.tsx`
- Durante `applyUpdate` y el polling de reconexión (`restarting` → confirmación de nueva versión):
  - Mostrar bloque de progreso accesible (`role="status"`, `aria-live="polite"`) con `<progress value={percent} max={100} aria-valuenow={percent} aria-valuemin={0} aria-valuemax={100} />` y texto de etapa ES/EN:
    - Al iniciar envío (`POST api/v1/settings/update/apply`): `15 %` — «Validando paquete y creando respaldo preventivo…»
    - Al recibir `restarting`: `40 %` — «Aplicando actualización y reiniciando DocLenz…»
    - Durante el polling mientras el servidor reinicia: sube progresivamente hasta `90 %` (`45 % → 90 %` acotado por intento/tiempo) — «Esperando reconexión del servidor… (XX %)»
    - Al confirmar la nueva versión en `/health` (o al responder `status === "applied"`): `100 %` — «Actualización completada (100 %).» (pintado con `flushSync` antes de mostrar el banner final de éxito).
    - Si falla o se agota el tiempo: limpiar la barra y mostrar el error correspondiente.
  - Al finalizar con éxito, ocultar o deshabilitar «Aplicar actualización» para ese archivo ya aplicado hasta que el usuario elija otro `.zip`.
  - Coherente con `UploadProgressMeter` / `ImportFolderDialog`, Claro/Oscuro y 360 px sin overflow.

### `CA-02` — Búsqueda exacta (`exact=true`, sensible a tildes)
- **Backend (`backend/app/modules/search/`):**
  - Añadir parámetro de query `exact: Annotated[bool, Query()] = False` en `POST /api/v1/search` (y propagar en el servicio de búsqueda).
  - Cuando `exact=True` y `q.strip() != ""`:
    - No usar FTS5 ni canal semántico (que normalizan tildes/raíces o devuelven vecinos aproximados).
    - Consultar únicamente comprobantes `confirmed` con `JOIN Receipt` aplicando **todos** los filtros activos del DTO `SearchRequest` (`profile_id`, `date_eq`, `date_from`, `date_to`, `amount_min`, `amount_max` y `phrase`).
    - Comprobar coincidencia literal exacta sobre la frase normalizada con `needle = q.strip().casefold()` (en Python `str.casefold()` **preserva tildes y diacríticos**: `"PRÓCERES".casefold() == "próceres"` ≠ `"proceres"`, y es insensible a mayúsculas/minúsculas) contra los campos estructurados del comprobante (`issuer_name`, `issuer_ruc`, `issuer_address`, `customer_name`, `customer_doc_number`, `customer_address`, `series`, `correlative`, `title`, y descripciones de `receipt_items`).
    - Calcular `total` exacto, ordenar de forma determinista (por fecha de emisión descendente / `created_at` descendente / `id` descendente) y paginar (`offset`/`limit`, soportando `page_size <= 1000`).
    - Devolver el mismo DTO `SearchResponse` con snippet/citas coherentes para los resultados que coinciden literalmente.
  - Regenerar `docs/architecture/openapi-v1.json` y `frontend/src/shared/api/schema.ts` (`0` drift, guardia `4/4`).
- **Frontend (`frontend/src/features/search/`):**
  - Añadir checkbox accesible **«Búsqueda exacta (distingue tildes)»** / **«Exact match (accent-sensitive)»** en `SearchView.tsx` / `SearchFilters.tsx`.
  - Persistir `exact: boolean` en `searchState.ts` (`sessionStorage`) para que al entrar a un comprobante y volver con «← Atrás» se conserve el modo exacto y los resultados filtrados.
  - Enviar `exact=true` en `useSearch` cuando esté marcado (y en `SafeHighlight.tsx` respetar tildes al resaltar cuando `exact=true` para no resaltar `"PROCERES"` si se buscó `"PRÓCERES"`).

### `CA-03` — Bump `1.0.5` y generación de `doclenz-update-v1.0.5.zip`
- Sincronizar `1.0.5` en `VERSION`, `backend/pyproject.toml`, `backend/uv.lock` (`uv lock --check` = 0), `frontend/package.json` y fallback del `Footer`.
- Limpiar `dist-releases/` de artefactos viejos y generar `dist-releases/doclenz-update-v1.0.5.zip` y `dist-releases/doclenz-installer-v1.0.5.zip` (no versionados en Git), verificando `manifest.json`, SHA-256 y `0` archivos prohibidos.
- Verificar en copia aislada la actualización en 1 solo paso **`v1.0.4 → v1.0.5`** sin reinstalación limpia.

---

## 3. Plan de tareas (`IMP24-T01`..`IMP24-T03`)

1. **`IMP24-T01` (Developer — Backend `exact=true` + Contratos + Bump `1.0.5`):**
   - Implementar `exact: bool = False` en `POST /api/v1/search` y servicio de búsqueda con TDD (RED → GREEN): `"BOTICA PRÓCERES FARMA"` con `exact=True` devuelve solo la boleta con tilde y excluye `"BOTICA PROCERES FARMA"`; con `exact=False` mantiene el comportamiento actual; filtros de fechas/montos/tipo y paginación funcionan con `exact=True`.
   - Sincronizar versión `1.0.5` y regenerar OpenAPI/TS (`0` drift, guardia `4/4`).
2. **`IMP24-T02` (Designer + Developer — Frontend):**
   - Barra de progreso por etapas en `SystemTab.tsx` durante la actualización + deshabilitar/ocultar botón tras éxito.
   - Checkbox «Búsqueda exacta (distingue tildes)» en `SearchView.tsx`, persistencia en `searchState.ts` y resaltado exacto en `SafeHighlight.tsx`.
   - Pruebas unitarias frontend (Claro/Oscuro, ES/EN, 360 px).
3. **`IMP24-T03` (Auditor + Tester independientes + Gate E2E + Paquetes `v1.0.5` + Cierre):**
   - Auditoría independiente (`reports/audits/IMP24/IMP24-auditor.md`): 0 CRITICAL/HIGH/MEDIUM.
   - Tester independiente con Playwright CLI real (0 muletas): `CA-01`..`CA-03` en vivo (incluida búsqueda exacta con/sin tilde + edición en lote sobre resultados exactos + barra de progreso en actualización real `v1.0.4 → v1.0.5` en 1 paso) + Gate E2E Human-Like 100 % `PASSED`.
   - Generar `dist-releases/doclenz-update-v1.0.5.zip` y `dist-releases/doclenz-installer-v1.0.5.zip` (no versionados), `check-hygiene.py = 0 (P4 = 0)`, `0` listeners, `temporary/` y `tests/.tmp/` ausentes, `0` `git push`.
   - Cierre con guía directa para actualizar `v1.0.4 → v1.0.5` en `reports/verification/P05-IMP24-architect.md`, actualizar `STATE.md` y `docs/sdd/tasks.md`, y hacer commit local limpio.

---

## 4. Restricciones y gates obligatorios

- **NO tocar `<CLEAN_INSTALL_ROOT>` real de Lino.**
- **`temporary/` y `tests/.tmp/` ausentes al cierre.**
- **`G-12` CERRADO:** prohibido configurar remoto o ejecutar `git push`.
- **Sin Docker (`G-7`), sin APIs LLM reales (`G-5`), 100 % datos sintéticos.**
- **`check-hygiene.py = 0 (P4 = 0)`**, `0` listeners al cierre, `dist-releases/` no versionado.
