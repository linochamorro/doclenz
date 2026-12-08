# IMP15-T02 — Designer: duplicados sin botones redundantes y fechas ISO sin calendario

- **Bloque:** `P-05-IMP15` · **Tarea:** `IMP15-T02` · **Riesgo:** 2
- **Base:** `77d88a7` · **Fecha:** `2026-12-07` · **Harness:** OpenCode
- **Rol:** Designer (sesión hija independiente) · **P4 = 0**
- **Engine Impeccable:** `impeccable 0.1.5 no disponible` (`engine-probe`); se aplicó
  el modo `polish` + `craft-floor` de forma manual, sin descargar binarios.
- **Dictamen:** entrega para verificación independiente. **No me autoapruebo.**

---

## 1. Alcance ejecutado

| CA | Entrega | Estado de implementación |
|---|---|---|
| `CA-01` | Alerta «Posible duplicado» sin acciones redundantes | Implementado + TDD |
| `CA-02` | Fechas ISO como texto, sin icono nativo y con validación estricta | Implementado + TDD |

Archivos de producto modificados (solo `frontend/`):

- `frontend/src/features/library/ImportReviewView.tsx`
- `frontend/src/features/viewer/ReceiptEditor.tsx`
- `frontend/src/shared/i18n/dictionaries.ts`
- `frontend/src/styles.css`

Pruebas:

- Nuevo: `tests/frontend/imp15-t02-designer.test.tsx` (10 pruebas).
- Actualizados sin debilitar: `tests/frontend/imp7-t02-ui.test.tsx`,
  `tests/frontend/imp7-t03-replace-guard.test.tsx`,
  `tests/frontend/imp12-t02-pase-a.test.tsx`.

Sin cambios en `backend/` (los cambios presentes en el árbol son de `IMP15-T01`),
contratos, `tests/e2e/`, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/` ni
`temporary/`. Sin commit ni push.

---

## 2. `CA-01` — duplicados sin acciones redundantes

### Implementación

- La alerta `Posible duplicado` conserva únicamente:
  - **`Conservar ambos`** / `Keep both` (`aria-pressed`, decisión exclusiva).
  - **`Reemplazar anterior`** / `Replace existing`, deshabilitado con motivo
    (`aria-describedby`) cuando `can_replace` es `false`, el duplicado es
    solo intra-lote o el objetivo ya lo reservó otra fila.
- Se retiraron de la alerta **`Cargar nuevamente`** y **`Eliminar del lote`**,
  junto con la clave i18n `view.importReview.duplicates.remove` (ES/EN).
- La fila conserva **`Volver a cargar`** (reemplaza el archivo del borrador) y
  **`Eliminar`** (descarta el borrador y re-evalúa los duplicados restantes).
- La clave `keep` pasó de «Cargar nuevamente» a **«Conservar ambos»**; el texto
  de `replaceBlockedTaken` se actualizó para no referenciar el botón retirado.
- Se mantiene el bloqueo de **`Aceptar y guardar todo el lote`** (arriba y
  abajo) mientras exista un duplicado sin decisión; se desbloquea al elegir
  `Conservar ambos`/`Reemplazar anterior` o al eliminar la fila.

### Pruebas (nuevas + actualizadas)

- La alerta contiene exactamente 2 botones y no existen los textos retirados.
- La fila conserva `Volver a cargar factura.pdf` y `Eliminar factura.pdf`.
- `Reemplazar anterior` deshabilitado con motivo de permisos; `Conservar ambos`
  habilitado.
- Bloqueo del lote con 1 duplicado sin resolver y desbloqueo tras decidir.
- Desbloqueo alternativo al eliminar la fila; nueva consulta de duplicados con
  los `document_id` restantes.

---

## 3. `CA-02` — fechas ISO sin icono de calendario

### Implementación

- `Fecha de emisión` y `Vencimiento` se renderizan como
  `<input type="text" inputMode="numeric" placeholder="AAAA-MM-DD">` con la
  clase `receipt-date-input`; se eliminó el `type="date"` y, con ello, el icono
  nativo que tapaba el año.
- Validación cliente estricta de fecha real `YYYY-MM-DD`:
  - rechaza `2026-02-30`, `2026-13-01`, `2026-2-3`, `20260522`, `2026/05/22`;
  - acepta `2026-05-22` y años bisiestos reales;
  - vacío se admite y viaja como `null` (compatible con el PATCH; el
    vencimiento es opcional);
  - con error no se emite PATCH.
- Error claro con `aria-invalid="true"` y `aria-describedby` apuntando al
  mensaje (`receipt-issue_date-error` / `receipt-due_date-error`); el error se
  retira al corregir el campo.
- i18n ES/EN: `receiptField.datePlaceholder` (`AAAA-MM-DD` / `YYYY-MM-DD`) y
  `viewer.receipt.dateInvalid` (mensaje ES/EN).
- `styles.css`: `.receipt-date-input` con `width: 100%`, `min-width: 12ch`,
  `font-variant-numeric: tabular-nums` y `letter-spacing` mínimo. En la captura
  de 1440 px `2026-05-22` y `2026-06-30` se ven completos, sin superposición.
- `PATCH` conserva el contrato existente: envía `issue_date`/`due_date` como
  ISO `YYYY-MM-DD` o `null` (sin cambios de backend ni de contratos).

### Pruebas (nuevas)

- `type="text"`, `inputmode="numeric"`, placeholder correcto en ES/EN y
  `input[type=date]` ausente; valor completo `2026-05-22` visible.
- `2026-02-30` → error + `aria-invalid`/`aria-describedby` + 0 PATCH.
- `2026-13-01` y formatos parciales → 0 PATCH; al corregir, PATCH con ISO.
- Vencimiento vacío → `due_date: null`; vencimiento inválido → 0 PATCH.
- Paridad ES/EN de claves y regla CSS de ancho/tabular nums.

---

## 4. TDD RED → GREEN

- **RED:** `pnpm exec vitest run ../tests/frontend/imp15-t02-designer.test.tsx`
  → **10 pruebas, 8 fallidas / 2 pasadas**. Fallos reales: alerta con 3 botones,
  ausencia de «Conservar ambos», inputs `type="date"`, PATCH con fechas
  inválidas y claves i18n inexistentes.
- **GREEN focalizado:** 4 archivos → **42/42**.
- **Suite completa:** `pnpm test` → **75 archivos / 600 pruebas PASSED**.
- Evidencia: `reports/implementation/IMP15/evidence/IMP15-T02-tdd.txt`.

---

## 5. Estáticos y calidad

| Comando | Resultado |
|---|---|
| `pnpm typecheck` | 0 |
| `pnpm lint` | 0 |
| `pnpm test` | 600/600 |
| `pnpm build` | 0 (aviso preexistente de chunk > 500 kB) |
| `check-hygiene.py` | **0 findings (P4 = 0)** |

**Incidencia de higiene incidental (fuera del producto de esta tarea):** el
primer `check-hygiene.py` reportó `tests/unit/ingestion/test_imp15_sunat_formats.py:
host path` por un falso positivo del literal de la prueba que terminaba la
etiqueta en dos puntos seguida de salto de línea (la secuencia letra `n` + dos
puntos + barra invertida parece una ruta Windows). Se corrigió únicamente la concatenación del
literal en esa prueba de `IMP15-T01` (sin cambiar su semántica); la prueba
sigue pasando (`83 passed`). No se tocó código de `backend/` ni su lógica.

---

## 6. QA visual (Impeccable manual · polish + craft-floor)

- **Método:** Chromium headless con Playwright sobre `vite preview` del build de
  producción, API interceptada con datos **100 % sintéticos**. Sin backend real,
  sin `temporary/`, sin rutas del host en evidencias.
- **Viewports/temas:** 1440×1000 y 360×1000; Claro y Oscuro (8 capturas).
- **0 overflow horizontal** de documento en las 8 combinaciones
  (`scrollWidth == clientWidth`: 1440/1440 y 360/360). La tabla de ítems y el
  sidebar fuera de lienzo en móvil quedan dentro de sus contenedores con scroll
  propio; no generan desborde de página.
- **Validación en navegador:** `2026-02-30` marca `aria-invalid` y muestra el
  error; corregir a `2026-05-22` y vaciar vencimiento permite guardar.
- **Duplicados en navegador:** exactamente 2 acciones en la alerta, textos
  retirados ausentes, acciones de fila presentes y lote bloqueado; al pulsar
  «Conservar ambos» se desbloquea.
- Evidencias: `reports/implementation/IMP15/evidence/IMP15-T02-{fechas,duplicados}-{1440,360}-{light,dark}.png`
  y `IMP15-T02-visual-qa.txt`.

---

## 7. Límites y handoff (sin autoaprobación)

1. **`tests/e2e/battery.py` no se modificó** (prohibido en esta tarea): sus
   expresiones `_DUPLICATE_KEEP` / `_DUPLICATE_REMOVE` todavía referencian
   «Cargar nuevamente»/«Eliminar del lote». **T03/Tester deben actualizarlas**
   a «Conservar ambos» y retirar la acción eliminada antes del Gate E2E.
2. **Fecha de emisión vacía:** se mantiene compatible con el contrato y viaja
   como `null`; no se añadió obligatoriedad nueva para no romper borradores
   heredados con `MISSING_ISSUE_DATE`. Si Lino prefiere exigirla, es un cambio
   de producto separado.
3. Los cambios en `backend/app/adapters/ocr/local_ocr.py` y
   `backend/app/domain/receipts.py` presentes en el árbol pertenecen a
   `IMP15-T01`; esta sesión no los editó.
4. `docs/architecture/04-api-and-component-contract.md` (§`CA-03` de
   duplicados) todavía describe las tres acciones antiguas. No se editó por la
   prohibición de contratos en esta tarea; **Architect/T03 deben sincronizarlo**
   al cierre (`Conservar ambos` + `Reemplazar anterior`, sin `Eliminar del lote`).
4. Verificación independiente pendiente de Tester/Auditor. Sin commit/push;
   `temporary/` intacto.

---

## 8. Firma

- Designer: `designer` (OpenCode Harness) · `2026-12-07`
- Datos sintéticos · sin Docker · sin LLM reales · `temporary/` intacto · sin `git push`
