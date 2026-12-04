# Paquete P-05-IMP10 — Zoom en visor, estado «Editado» en lote, progreso en Re-extraer, fix emisor SUNAT y selección múltiple en Biblioteca/Búsqueda

- **Proyecto:** DocLenz
- **Fase:** P-05-IMP10 (mejoras de visor, parser emisor y selección múltiple previas a `P-05b`)
- **Base verificada:** `HEAD d01c995` (`P-05-IMP8` y `P-05-IMP9` cerrados y aprobados por CTO)
- **Autorización:** Lino (2026-12-03)
- **Política de metodología:** SDD + TDD estricto, cero regresiones sobre `P-05-IMP9`, Gate E2E Human-Like real en Playwright CLI, Auditor estático y `check-hygiene.py = 0 (P4 = 0)`.
- **Gates vigentes:** `G-5` cerrado (0 llamadas LLM reales), `G-7` cerrado (0 Docker), `G-11` cerrado (NO borrar `temporary/`), `G-12` cerrado (NO hacer `git push`).

---

## 1. Objetivo

Consolidar 5 mejoras detectadas en la validación manual antes de abrir `P-05b`:

1. **Controles de zoom (`+` / `-` / `100 %`) en la imagen del visor (`/documents/:id`).**
2. **Identificación de filas «Editado» y opción «Guardar y confirmar» desde «Ver completo» (`/import-review` ↔ `/documents/:id`).**
3. **Barra de progreso viva al pulsar «Re-extraer datos» (`/documents/:id`).**
4. **Corrección del extractor de razón social del emisor (`backend/app/domain/receipts.py`):** priorizar la razón social completa ubicada inmediatamente antes de la línea `RUC:` del emisor en lugar de truncar en la primera línea de un logotipo multilínea o capturar un eslogan.
5. **Selección múltiple (checklists) y acciones en conjunto en Biblioteca (`/library`) y Búsqueda (`/search`):** marcar varios comprobantes (o todos los visibles) para eliminarlos en lote con confirmación y RBAC, o verlos en conjunto desde Búsqueda.

---

## 2. Requisitos y criterios de aceptación (`CA-01` a `CA-05`)

### `CA-01` — Controles de zoom (`+` / `-` / `100 %`) en el visor de imagen (`DocumentView.tsx`)
- En la pestaña **`Imagen`** de `DocumentView.tsx`, añadir una barra de herramientas compacta sobre el visor con:
  - Botón **`-`** (Alejar / Zoom out, paso `-25 %`, mínimo `50 %`, deshabilitado al llegar al mínimo).
  - Indicador visible del nivel actual (`100 %`, `125 %`, ..., hasta `300 %`).
  - Botón **`+`** (Acercar / Zoom in, paso `+25 %`, máximo `300 %`, deshabilitado al llegar al máximo).
  - Botón **`100 %`** / **`Restablecer`** (`Reset`, deshabilitado cuando ya está en `100 %`).
- Al hacer zoom > `100 %`, la imagen escala dentro de su contenedor con scroll interno (`overflow: auto`), sin empujar ni romper la columna derecha de datos ni generar overflow horizontal global (1440×900 y 360×800).
- Al cambiar de documento o de página (PDF multipágina), el zoom vuelve a `100 %`.
- Accesible (`aria-label` ES/EN) y coherente en Claro/Oscuro.

### `CA-02` — Marca visible de «Editado» y confirmación individual en «Revisión de lote» ↔ «Ver completo»
- En **`ImportReviewView.tsx`** (`/import-review`):
  - Mostrar badge claro **`Editado`** (`Edited`) en cada fila cuyo comprobante tenga `is_manually_edited === true` o haya sido guardado tras editarlo desde `Ver completo`, junto a un contador **`Editados: N`** en «Resumen del lote».
- En **`DocumentView.tsx`** cuando el borrador se abrió desde `/import-review` (`?from=import-review`):
  - Ofrecer dos acciones claras en la barra inferior:
    1. **`Guardar en el lote`** (`Save to batch`): guarda los cambios con `keep_draft=true` y regresa a `/import-review`, donde la fila aparece marcada con **`Editado`** y datos actualizados.
    2. **`Guardar y confirmar`** (`Save & confirm`): guarda y confirma el comprobante en Biblioteca (`keep_draft=false`), lo retira de los pendientes del lote en `sessionStorage` y regresa a `/import-review` (o a `/library` si era el último).
  - Conservar `← Volver a Revisión de lote`, el diálogo «Cambios sin guardar» y la protección de duplicados en `/import-review`.

### `CA-03` — Barra de progreso viva al pulsar «Re-extraer datos» (`DocumentView.tsx`)
- Al pulsar **`Re-extraer datos`**, deshabilitar el botón mientras procesa y mostrar justo debajo:
  - `<progress value={progress} max={100} aria-valuenow={progress} aria-valuemin={0} aria-valuemax={100} />` con avance progresivo suave y animación activa (`10 % → 92 %` durante el OCR en servidor, `100 %` al completar).
  - Texto vivo con porcentaje (ES: `Re-extrayendo datos del comprobante… ({percent} %)` / EN: `Re-extracting receipt data… ({percent}%)`) en `role="status" aria-live="polite"`, sin duplicar mensajes.
- Al finalizar, actualizar los campos del formulario, mostrar confirmación breve o error claro y re-habilitar el botón.

### `CA-04` — Extracción precisa de razón social del emisor (`backend/app/domain/receipts.py`)
- **Causa raíz diagnosticada:** `_issuer_name()` recorre las líneas de arriba hacia abajo y devuelve la primera línea de ≥ 2 palabras. En comprobantes SUNAT con logotipo en 2 líneas y/o eslogan sobre la razón social oficial (p. ej. línea 1 del logo, línea 2 del logo, eslogan, razón social completa, `RUC: ...`), el parser captura la primera línea truncada del logo o el eslogan en lugar del nombre completo ubicado justo antes de `RUC:`.
- **Solución requerida:**
  - Mantener la prioridad máxima para etiqueta explícita (`_ISSUER_NAME_LABEL`).
  - Cuando no haya etiqueta explícita, localizar la línea del **RUC del emisor** en la cabecera y buscar **hacia atrás inmediatamente encima de esa línea** (entre las líneas previas al RUC que no sean etiquetas, direcciones, títulos de comprobante ni ruido numérico):
    - Priorizar la línea candidata con razón social societaria (`S.A.C.`, `S.A.`, `S.R.L.`, `E.I.R.L.`, etc.) o la línea candidata válida **más cercana encima del RUC** (que en comprobantes SUNAT contiene el nombre completo del emisor), evitando caer en líneas partidas del logotipo o eslóganes superiores.
    - Conservar el escaneo descendente actual únicamente como fallback si no existe ninguna línea candidata válida sobre el RUC.
  - Cubrir con pruebas unitarias TDD (100 % sintéticas, sin datos privados reales) que verifiquen: logo en 2 líneas + eslogan + nombre completo encima de `RUC:`, razón social con `S.A.C.`, y ausencia de regresión en todos los fixtures existentes.

### `CA-05` — Selección múltiple (checklists) y acciones en conjunto en Biblioteca (`/library`) y Búsqueda (`/search`)
- **Backend:**
  - Añadir endpoint `POST /api/v1/documents/bulk-delete` (cookie `HttpOnly` + verificación CSRF `Origin`, cuerpo `{ document_ids: list[str] }` con límite razonable p. ej. 1–200 IDs):
    - Evaluar RBAC estricto por cada documento (`admin` o propietario `uploaded_by == user.id`); nunca eliminar un documento ajeno si un `user` intenta incluirlo.
    - Eliminar los autorizados (BD en cascada + archivo físico, tolerando `FileNotFoundError`) y devolver resumen claro (`deleted_ids`, `forbidden_ids`, `not_found_ids`).
  - Enriquecer `SearchResult` con `can_delete: bool` (calculado en servidor según el mismo RBAC que `DocumentSummaryResponse`) para que `/search` sepa exactamente qué resultados puede eliminar el usuario actual.
  - Regenerar `contracts/openapi.v1.json` y `frontend/src/shared/api/schema.ts` (0 drift, `operationId` únicos, guardia 4/4).
- **Frontend — Biblioteca (`/library`):**
  - Añadir columna de checkbox por fila + checkbox maestro **`Seleccionar todos`** en la cabecera de la tabla (marca/desmarca los comprobantes seleccionables de la vista actual).
  - Cuando un usuario `user` no tiene permiso para eliminar un comprobante ajeno (`can_delete === false`), su checkbox queda deshabilitado con `title`/`aria-label` claro.
  - Al haber ≥ 1 documento seleccionado, mostrar barra de acciones en conjunto con:
    - Contador (`{count} seleccionados` / `{count} selected`).
    - Botón **`Eliminar seleccionados`** que abre diálogo de confirmación con el conteo exacto antes de ejecutar `bulk-delete`, refresca la tabla/cuota y limpia la selección.
    - Botón **`Limpiar selección`**.
- **Frontend — Búsqueda (`/search`):**
  - Añadir checkbox en cada tarjeta de resultado + checkbox maestro **`Seleccionar todos`** sobre la lista de resultados.
  - Al haber ≥ 1 resultado seleccionado, mostrar barra de acciones en conjunto con:
    - Contador (`{count} seleccionados`).
    - **`Ver seleccionados`** (`View selected`): permite abrir/revisar los comprobantes seleccionados en conjunto (p. ej. panel/cola rápida de revisión con anterior/siguiente o abrir el primero manteniendo navegación entre los seleccionados sin perder la búsqueda).
    - **`Eliminar seleccionados`** (`Delete selected`): habilitado solo para los seleccionados con `can_delete === true` (indicando si alguno ajeno no se puede eliminar), con confirmación previa, ejecutando `bulk-delete` y refrescando los resultados.
    - **`Limpiar selección`**.
- Todo con soporte ES/EN, Claro/Oscuro, teclado/a11y y 0 overflow en 1440×900 y 360×800.

---

## 3. Plan de tareas sugerido

1. **`IMP10-T01` (Backend — fix `_issuer_name` + `bulk-delete` + `SearchResult.can_delete` + contratos):**
   - `CA-04` y parte backend de `CA-05` bajo TDD (RED→GREEN) en `tests/unit/` y `tests/integration/` (incluyendo prueba RBAC de `user` intentando `bulk-delete` con IDs propios y ajenos mezclados).
   - Regenerar OpenAPI + tipos TS (0 drift, `operationId` únicos, guardia 4/4).
2. **`IMP10-T02` (Frontend — Zoom visor, badge «Editado» + confirmar en lote, progreso Re-extraer y checklists en Biblioteca/Búsqueda):**
   - `CA-01`, `CA-02`, `CA-03` y UI de `CA-05` bajo TDD (RED→GREEN) en `tests/frontend/`.
   - Añadir cobertura E2E real para `CA-01..CA-05`.
3. **`IMP10-T03` (Auditoría estática + Gate E2E Human-Like + cierre documental):**
   - Auditoría independiente (`Auditor`) enfocada en RBAC/CSRF de `bulk-delete`, integridad del parser de emisor, contratos y a11y/i18n.
   - Verificación independiente (`Tester`) con Playwright CLI real (Gate E2E Human-Like sin muletas cubriendo `CA-01..CA-05` + regresión completa), `pytest` canónico e invertido, `vitest`, `tsc`, `eslint`, `pnpm build`, `ruff`, `mypy --strict`, `uv audit`, `pnpm audit`, `check-hygiene.py = 0 (P4 = 0)` y teardown de puertos 8000/5173.
   - Reportes en `reports/implementation/IMP10/`, `reports/audits/IMP10/` y cierre en `reports/verification/P05-IMP10-architect.md` + actualización de `STATE.md`.

---

## 4. Criterios de salida de `P-05-IMP10`

- `CA-01` a `CA-05` `PASSED` por Tester independiente con evidencia real.
- `Auditor`: sin `CRITICAL`/`HIGH`.
- Backend (canónico e invertido), frontend, Gate E2E Human-Like, lint/typecheck/build, `uv audit`/`pnpm audit`, contratos (0 drift, guardia 4/4) y `check-hygiene.py = 0 (P4 = 0)` en verde.
- `temporary/` intacto (`G-11`), `0` `git push` (`G-12`), árbol limpio (salvo `.pi/` local no versionado).
- Pausa para revisión del CTO y validación manual de Lino antes de abrir `P-05b`.
