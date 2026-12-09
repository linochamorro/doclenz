# Paquete P-05-IMP16 — Login en 2 columnas con hero visual, detección de duplicados en carga individual, selector «Cambiar» para Ruta de almacenamiento y fix de «Editar en lote»

- **Proyecto:** DocLenz
- **Fase:** P-05-IMP16 (4 mejoras finales de UX y bugfix previas a `P-05b`)
- **Base verificada:** `HEAD 2955c04` (`P-05-IMP15` cerrado y aprobado por CTO)
- **Autorización:** Lino (2026-12-09)
- **Política de metodología:** SDD + TDD estricto, uso de `.agents/skills/impeccable/`, cero regresiones sobre `P-05-IMP15`, Gate E2E Human-Like real en Playwright CLI, Auditor estático y `check-hygiene.py = 0 (P4 = 0)`.
- **Gates vigentes:** `G-5` cerrado (0 llamadas LLM reales), `G-7` cerrado (0 Docker), `G-11` cerrado (**PROHIBIDO tocar o borrar `temporary/`**), `G-12` cerrado (NO hacer `git push`).

---

## 1. Objetivo

Resolver 4 hallazgos concretos detectados en la validación manual:

1. **Login dividido en 2 columnas (`LoginView.tsx`):** eliminar el exceso de espacio en blanco con un diseño dividido profesional (izquierda: imagen hero `login-hero.png`/`webp` con fallback SVG limpio + copy de impacto sobre DocLenz; derecha: tarjeta de «Iniciar sesión»).
2. **Detección de duplicados en carga individual (`DocumentView.tsx`):** avisar en el visor de borrador cuando un comprobante subido individualmente (arrastrando o seleccionando 1 archivo) coincide por `tipo + serie + correlativo` con un comprobante ya confirmado en Biblioteca, ofreciendo `Conservar ambos`, `Reemplazar anterior` (según RBAC) o `Eliminar`.
3. **Cambio de «Ruta de almacenamiento» vía botón «Cambiar» (`SystemTab.tsx`):** deshabilitar la edición manual del texto de la ruta y permitir cambiarla únicamente pulsando **`Cambiar`** → selector nativo de carpeta (`pick-folder`) → diálogo de confirmación explícita.
4. **Corregir bug de «Editar en lote» (`SearchView.tsx`):** evitar que `clearSelection()` vacíe `document_ids` mientras el modal sigue abierto y nunca mostrar error y resultado exitoso a la vez.

---

## 2. Requisitos y criterios de aceptación (`CA-01` a `CA-04`)

### `CA-01` — Página de Login dividida en 2 columnas con hero visual y copy de impacto
- En `frontend/src/features/auth/LoginView.tsx` y `frontend/src/styles.css` (aplicando `.agents/skills/impeccable/`):
  - En escritorio (`>= 960px`), layout en **2 columnas equilibradas** centradas en el viewport (sin espacios muertos enormes):
    - **Columna izquierda (panel visual + propuesta de valor):**
      - Imagen hero cargada desde `/login-hero.png` (o `/login-hero.webp` si existe en `frontend/public/`), con fallback automático limpio a una ilustración vectorial sobria (SVG embebido en paleta Navy/Slate) si el archivo aún no existe o falla su carga, para que nunca aparezca imagen rota (`naturalWidth === 0`).
      - Titular breve de impacto y 3 puntos clave (ES/EN):
        - ES: *«Tus comprobantes SUNAT, claros y buscables en segundos.»* · *OCR local de boletas y facturas, revisión en lote, búsqueda híbrida y exportación a Excel — 100 % en tu equipo.*
        - EN: *«Your SUNAT receipts, structured and searchable in seconds.»* · *Local OCR for receipts and invoices, batch review, hybrid search, and Excel export — 100% on your machine.*
    - **Columna derecha:** tarjeta de **`Iniciar sesión`** (Usuario, Contraseña, botón `Entrar`) exactamente con su funcionalidad, validación y accesibilidad actuales.
  - En móvil (`360×800`), apilado limpio en 1 columna sin overflow horizontal, en Claro y Oscuro.

### `CA-02` — Detección de duplicados también en carga individual (`DocumentView.tsx`)
- Cuando un documento se sube individualmente (arrastrando o seleccionando 1 archivo, estado `review_status === "draft"` y **sin** `?from=import-review`):
  - Consultar `POST /api/v1/documents/check-duplicates` con `[document.id]` (y re-evaluar si se editan tipo/serie/correlativo o tras «Re-extraer datos»).
  - Si existe un comprobante confirmado en Biblioteca con el mismo `(receipt_type, series, correlative)`:
    - Mostrar el bloque de alerta **`Posible duplicado`** (mismo estilo coherente que en `/import-review`, indicando comprobante existente, emisor, fecha y total) con las **2 decisiones no redundantes**:
      1. **`Conservar ambos`** (`Keep both`) — permite guardar y confirmar el nuevo dejando intacto el anterior.
      2. **`Reemplazar anterior`** (`Replace existing`, respetando RBAC `can_replace`; deshabilitado con motivo si el existente es ajeno para un `user`) — al pulsar **`Guardar`**, confirma el nuevo y reemplaza de forma segura el comprobante anterior (vía `confirm-batch` con `replace_pairs` tras guardar el `PATCH` de edición, o flujo equivalente atómico).
    - El botón **`Eliminar`** ya existente en el visor descarta el borrador sin afectar el comprobante anterior.
    - Bloquear el botón **`Guardar`** mientras haya un duplicado detectado sin decisión elegida, mostrando un aviso claro.

### `CA-03` — «Ruta de almacenamiento» solo editable mediante botón «Cambiar» + selector de carpeta + confirmación
- En `frontend/src/features/settings/components/SystemTab.tsx`:
  - El campo de texto **`Ruta de almacenamiento`** debe quedar **deshabilitado para edición manual** (`readOnly` / `disabled`, con estilo visual claro de solo lectura).
  - Colocar al costado del campo un botón **`Cambiar`** (ES) / **`Change`** (EN).
  - Al pulsar **`Cambiar`**:
    - Invocar `POST /api/v1/system/pick-folder` (que abre el explorador nativo de carpetas de Windows al frente).
    - Si `supported === false` (entorno headless/CI sin display), mostrar un aviso claro de que el selector nativo requiere entorno gráfico local (sin romper la vista ni habilitar escritura libre por error).
    - Si el usuario elige una carpeta válida distinta a la actual, abrir un **diálogo de confirmación explícito** mostrando la ruta actual y la nueva ruta seleccionada (*«¿Estás seguro de cambiar la ruta de almacenamiento?»*), con botones **`Cancelar`** y **`Confirmar cambio`**.
    - Al confirmar, guardar el cambio mediante `PATCH /api/v1/settings/system`, actualizar la vista y mostrar confirmación clara (o error si falla la validación de espacio/permisos).

### `CA-04` — Fix del bug en «Editar en lote» (`SearchView.tsx` / `BulkEditDialog.tsx`)
- **Causa raíz diagnosticada:** `SearchView.tsx:242-259` ejecuta `clearSelection()` tras el primer guardado exitoso, vaciando `selectedIds` a `[]` mientras el modal permanece abierto con «Aplicar a seleccionados» aún habilitado; un segundo clic envía `document_ids: []` (422) y activa `bulkError = true` sin limpiar `bulkResult`, mostrando error y «2 comprobantes actualizados» a la vez.
- **Solución requerida:**
  - Congelar `bulkDocumentIds` al abrir el modal (`openBulkEdit`) para que el modal nunca envíe una lista vacía `[]`.
  - Mantener estados mutuamente excluyentes entre error y éxito (`setBulkResult(null)` ante error; `setBulkError(false)` ante éxito; nunca renderizar ambos a la vez).
  - Tras un guardado exitoso, mostrar confirmación clara con el resumen de actualizados y evitar re-envíos accidentales con `[]` (deshabilitando `Aplicar a seleccionados` hasta que se modifique algún campo o cerrando limpiamente con botón **`Cerrar`**), refrescando inmediatamente los resultados de `/search`.

---

## 3. Plan de tareas sugerido

1. **`IMP16-T01` (Frontend + ajustes mínimos si aplica — Login split hero, duplicados en visor individual, botón «Cambiar» ruta almacenamiento y fix «Editar en lote» + TDD):**
   - Implementar `CA-01..CA-04` aplicando `.agents/skills/impeccable/` bajo TDD (RED→GREEN) en `tests/frontend/` (y `tests/unit/` si se toca backend).
   - Añadir escenarios E2E reales cubriendo `CA-01..CA-04`.
2. **`IMP16-T02` (Auditoría estática + Gate E2E Human-Like + cierre documental):**
   - Revisión del `Auditor` (RBAC en reemplazo individual y `storage_path`, seguridad, a11y/i18n/Claro/Oscuro).
   - Verificación independiente del `Tester` con Playwright CLI real (Gate E2E Human-Like sin muletas cubriendo `CA-01..CA-04` + regresión completa; **prohibido tocar o borrar `temporary/`**), `pytest` canónico e invertido, `vitest`, `tsc`, `eslint`, `pnpm build`, `ruff`, `mypy --strict`, `uv audit`, `pnpm audit`, contratos 0 drift / guardia 4/4, `check-hygiene.py = 0 (P4 = 0)` y teardown de puertos 8000/5173.
   - Reportes en `reports/implementation/IMP16/`, `reports/audits/IMP16/` y cierre en `reports/verification/P05-IMP16-architect.md` + actualización de `STATE.md`.

---

## 4. Criterios de salida de `P-05-IMP16`

- `CA-01` a `CA-04` `PASSED` por Tester independiente con evidencia real.
- `Auditor`: sin `CRITICAL`/`HIGH`.
- Backend (canónico e invertido), frontend, Gate E2E Human-Like, lint/typecheck/build, `uv audit`, contratos (0 drift, guardia 4/4) y `check-hygiene.py = 0 (P4 = 0)` en verde.
- `temporary/` **no modificado** (`G-11` cerrado), `0` `git push` (`G-12` cerrado), árbol limpio (salvo `.pi/` local no versionado).
- Pausa para revisión del CTO y validación manual de Lino antes de abrir `P-05b`.
