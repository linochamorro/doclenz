# IMP4-T07 — Auditoría integral de solo lectura (producto real + código)

- **Bloque:** `P-05-IMP4` (pre-`P-05b`) · **Tarea:** `IMP4-T07` · **Riesgo:** 3 (auditoría integral)
- **Roles:** `Tester` (vía A: Playwright CLI real) + `Auditor` (vía B: código y consistencia), coordinados por `Architect`.
- **Base:** HEAD `8f12288` · **Fecha:** `2026-11-28` · **P4 = 0** · 100 % datos sintéticos.
- **Carácter:** **solo lectura**. No se modifica `backend/`, `frontend/` ni `tests/`; no se corrige nada en esta tarea.

---

## 1. Paso 0 — Verificación obligatoria (OpenCode Harness)

Se confirma y declara explícitamente:

- **Contratos de rol:** `.agents/roles/{architect,auditor,tester,developer,designer}.md` existen y son legibles; `Auditor` y `Tester` mantienen independencia total.
- **Subagentes independientes:** el harness invoca sesiones hijas reales (`Auditor` y `Tester`) sin suplantarlas; el Architect no ejecuta la auditoría ni emite sus dictámenes. La ruta exacta del proyecto se pasa solo en el prompt en memoria (`P4 = 0` en archivos).
- **Skills:** `.agents/skills/{browser-qa,impeccable,root-cause-diagnosis,security-audit,performance-review,ui-ux-pro-max}` presentes y expuestas; se usan `browser-qa` (Playwright CLI), `impeccable` (calidad visual) y `root-cause-diagnosis` (causa raíz).
- **Resultado:** sin `NEEDS_CONTEXT`.

---

## 2. Hallazgos base a confirmar (patrón de búsqueda)

- **`H-BASE-01` — `DocumentView.tsx`:** al abrir un documento, la pestaña «Imagen» está activa pero `loadPreview()` no se invoca en `useEffect`; se muestra «No se encontró el documento.» hasta un clic manual en «Imagen».
- **`H-BASE-02` — `DocumentView.tsx`:** en la pestaña «Imagen» siguen apareciendo `Página 1` y `Fragmentos` (texto OCR), en lugar de reservarse a «Texto OCR».
- **`H-BASE-03` — multipágina:** `loadPreview()` llama a `endpoints.documentPreview(id)` sin `?page=${selectedPage}`; al cambiar de página visualmente siempre se pide la página 1.
- **Patrón crítico:** detectar otros tests/vistas que oculten bugs por un clic extra, carga no automática, placeholders erróneos, controles duplicados/inertes, pérdida de estado tras F5 o desincronización UI ↔ BD.

---

## 3. Vía A — Auditoría en vivo (`Tester`, Playwright CLI, 0 muletas)

- Uvicorn + Vite reales, BD SQLite aislada en `tests/.tmp/` o `temporary/audit-qa/`, `LLM_ENABLED=false`, seed `admin`/`user`, datos sintéticos.
- Escritorio `1440×900` y móvil `390×844`; Claro/Oscuro; ES/EN.
- Recorrer **como humano normal, sin clics artificiales**, registrando el estado **tal como se pinta al llegar**:
  1. `/login` sin sesión, errores y redirección; ES/EN en footer.
  2. `/` vacío (0/0 con Biblioteca) y con boletas/facturas (conteos, moneda, recientes, clics).
  3. `/library`: cuota, `DropZone`, progreso, filtros, paginación, borrado y actualización en Inicio/Biblioteca.
  4. Subida → borrador → guardar → confirmado en `/documents/:id`: primera carga de imagen/PDF (`naturalWidth > 0`), multipágina, pestañas `Imagen | Texto OCR`, acciones y estilos, ocultamiento hasta guardar, modo lectura, descarga, edición/Cancelar/Guardar/F5/Re-extraer y eliminación.
  5. `/unreadable-review`: imagen local en primera carga, alerta, «Volver a cargar», 0 filas.
  6. Lote: modal sin Perfil, topes, progreso, orden, miniaturas reales, «Ver completo», «Volver a cargar», «Eliminar» + F5, «Guardar lote».
  7. `/search`: filtros tipo/fecha/rango/texto/frase, resultados, cita al visor en página/fragmento, consulta local y bloqueo LLM.
  8. `/evals`, `/settings` (Personal/Sistema) y `/team`: ejecución, validaciones, backups, límite de 4, RBAC admin/user.
  9. Consola/red/estado visual: `console.error`, `pageerror`, `4xx`/`5xx` inesperados, imágenes `naturalWidth === 0`, mezcla ES/EN, overflow móvil, contraste en Oscuro.
- Entregable: `reports/implementation/IMP4/IMP4-T07-audit-tester.md` + evidencias `IMP4-T07-tester-*` (P4 = 0).

---

## 4. Vía B — Auditoría estática (`Auditor`)

Revisar `frontend/src/**` y `backend/app/**`:

- `useEffect` faltantes o con fugas de `ObjectURL`, carreras al cambiar de documento/página y `selectedPage` en `loadPreview()`.
- Coherencia de endpoints (`list_documents`, `receipts/summary`, `search`, `query`) respecto a `review_status` y `JOIN receipts`.
- `operation_id` duplicados en OpenAPI, restos legacy de Perfiles, código muerto visible, validaciones frontend vs backend desalineadas y errores silenciosos sin feedback.
- Estado de los diferidos `D03`, `D06`, `D07`/`D09`, `D08`, `U03`, `U05` y `OBS-IMP4-02`, indicando cuáles resolver en el bloque correctivo único.
- Entregable: `reports/audits/IMP4/IMP4-T07-auditor.md` con hallazgos priorizados (ID, severidad, archivo:línea, causa, propuesta de fix).

---

## 5. Consolidado y cierre

- `Architect` entrega `reports/verification/P05-IMP4-full-audit-architect.md` con una tabla única priorizada (`CRÍTICA/ALTA/MEDIA/BAJA`): ID, pantalla/archivo, fallo exacto, causa raíz y propuesta de fix; más el estado de los diferidos y una recomendación de alcance para el bloque correctivo único antes de `P-05b`.
- Teardown: 0 listeners en 8000/5173, 0 procesos propios, `temporary/` intacto, `IMP`/`IMP2` restaurados, 0 `git push`.
- `check-hygiene.py = 0 findings (P4 = 0)` tras cada escritura.

---

## 6. Límites

Prohibido: modificar `backend/`, `frontend/` o `tests/`; mocks/`page.route`/`context.route`; datos privados reales; `%TEMP%`; sobreescribir `IMP/`/`IMP2/`; borrar `temporary/` (G-11); `git push` (G-12); dependencias nuevas (G-8); Docker (G-7); APIs LLM reales (G-5). Solo se investiga, se prueba en vivo y se documenta.
