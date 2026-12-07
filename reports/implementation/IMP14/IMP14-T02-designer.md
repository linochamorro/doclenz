# IMP14-T02 — Designer · Pase A (sin Consulta, Evals claro, advertencia de Recuperación)

- **Bloque:** `P-05-IMP14` · **Tarea:** `IMP14-T02` · **Pase:** A (UI)
- **Rol:** Designer (sesión hija independiente, OpenCode)
- **Base:** `HEAD 9890183` · **Fecha:** `2026-12-07` · **P4 = 0**
- **Paquete:** `docs/sdd/packages/P-05-IMP14-evals-query-backup-restore.md`
- **Encargo:** `reports/implementation/IMP14/IMP14-T02-task.md`
- **Alcance respetado:** solo `frontend/` y `tests/frontend/`. No se tocó `backend/`, contratos, `tests/e2e/`, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/` ni `temporary/`. **Sin commit y sin push.**
- **Dictamen:** entrega para verificación independiente de Tester/Auditor. **No me autoapruebo.**

## 1. Impeccable — modo y engine

| Campo | Valor |
|---|---|
| **Modo** | `polish` (refinamiento autorizado sin rediseño) + `audit` (autoauditoría visual/a11y/responsive) |
| **Fuente de dirección** | Dirección A · Mesa de trabajo Navy ya aprobada. Cero gradientes. |
| **Engine** | **no disponible** (`engine-probe` → `impeccable: engine 0.1.5 no disponible`, exit 127). Se declara y se continúa con el procedimiento manual de `references/polish.md`, `audit.md` y `craft-floor.md`. |
| **Carpetas prohibidas** | No se creó `.impeccable/`, hooks ni live mode. |

**Hallazgos únicos corregidos durante polish/audit**

1. **Historial de Evals ilegible a 1440:** la tabla compartía fila con las métricas y la columna «Fecha y hora» quedaba fuera del ancho visible cuando había un UUID histórico. **Fix:** historial a ancho completo y métricas debajo (sin cambiar la dirección visual). Verificado en la captura final.
2. **Historial recortado a 360:** el UUID histórico imponía el ancho de la columna ID y ocultaba estado/fecha. **Fix:** reflujo a tarjetas apiladas con etiquetas (`data-label`) a `< 768 px`; ID y fecha visibles completos, UUID con scroll interno sin truncar.
3. **Diálogo de advertencia demasiado estrecho:** el texto de sobreescritura y las consecuencias se partían en exceso. **Fix:** `dialog-wide` (520 px) manteniendo `width: 100%` en móvil.

**Falsos positivos:** ninguno registrado. **Excepción aprobada:** ninguna.
**Límites:** solo Chromium (Playwright real) y jsdom; no Safari/Firefox ni lector de pantalla real.

## 2. `CA-01` — Búsqueda sin «Consulta / Preguntar»

- `frontend/src/features/search/SearchView.tsx`: se retiró el import y el render de `QueryPanel`. La vista conserva intactos: campo/filtros, envío, paginación, selección múltiple, cola de revisión, borrado en lote, edición en lote, export único y «← Atrás».
- El componente `frontend/src/features/query/QueryPanel.tsx` **se conserva** porque sigue cubierto por pruebas aisladas (`t03-query`, `imp5-t03-ui`) y el contrato `POST /api/v1/query` permanece en backend/Evals. No se tocaron contratos ni backend.
- Se actualizó el docblock de `SearchView` para dejar explícita la decisión.

## 3. `CA-02` — Evals explicativo (ES/EN)

### Explicación general
- Nueva tarjeta «¿Qué es Evals?» / «What is Evals?»:
  - prueba automática de calidad que comprueba lectura, extracción y búsqueda;
  - usa **comprobantes de ejemplo sintéticos**;
  - aviso destacado: **«No modifica ni usa tus comprobantes reales»** (icono `ShieldCheck`, borde y color semántico de éxito).
- «Qué revisa Evals» / «What Evals checks» reemplaza el lenguaje de «dataset» por cuatro resultados comprensibles: clasificación, rechazo, datos/ítems y búsqueda/citas.

### Dirección en cada grupo
| Grupo | Descripción clara | Dirección visible |
|---|---|---|
| OCR | cuántos caracteres y palabras se leen mal | **Más bajo, mejor** |
| Extracción | % de datos (RUC, fecha, montos, ítems) correctos | **Más alto, mejor** |
| Recuperación | encontrar y ubicar primero el comprobante correcto | **Más alto, mejor** |
| Citas | exactitud del enlace resultado ↔ texto real | **Más alto, mejor** |

Etiquetas de métricas más legibles sin ocultar los términos exigidos: `CER (caracteres mal leídos)`, `WER (palabras mal leídas)`, `Recall@K (encuentra el comprobante)`, `MRR (lo ubica primero)`, `Exactitud de las citas`.

### Historial
- ID `AAAAMMDD-XX` en una sola línea (`white-space: nowrap`), sin truncado.
- UUID históricos completos y legibles (scroll horizontal del contenedor en móvil, sin elipsis).
- Fecha formateada con `formatUploadedAt` → `YYYY-MM-DD HH:MM` en hora local, con `<time dateTime>` y `nowrap`.
- Cabecera «Fecha y hora» / «Date and time».

## 4. `CA-03` — Respaldo y advertencia de Recuperación

### Respaldo
- Texto nuevo: incluye **toda la base de datos operativa** (usuarios, comprobantes, ítems, páginas y búsqueda) y **todos los comprobantes originales**.
- Línea secundaria explícita: **no incluye las configuraciones locales** (ruta de almacenamiento y cuota).

### Recuperación
- Diálogo destacado con icono de precaución, borde ámbar, título «Esta acción reemplaza tus datos actuales» y texto explícito:
  - sobrescribirá **por completo la base de datos y los comprobantes actuales** con los de la copia elegida;
  - se conservarán las **configuraciones locales** (ruta y cuota);
  - se creará un **respaldo preventivo** automático.
- Pregunta directa: «¿Estás seguro de que deseas sobrescribir la base de datos actual y restaurar esta copia de seguridad?»
- Botones exactos: **`Cancelar`** y **`Sí, sobrescribir y restaurar`** (EN: `Cancel` y `Yes, overwrite and restore`).
- Se mantienen `role="dialog"`, `aria-modal`, `aria-labelledby`, `aria-describedby`, focus trap y Escape. El foco inicial queda en **Cancelar** (acción segura).
- Estados conservados: respaldo pendiente/éxito/error, restauración pendiente/éxito/error 401/403/404/409/422 y RBAC (solo `admin` ve Recuperación).

## 5. Archivos modificados (solo Pase A)

| Archivo | Cambio |
|---|---|
| `frontend/src/features/search/SearchView.tsx` | retira import/render de `QueryPanel`; docblock |
| `frontend/src/features/evals/EvalsView.tsx` | intro, descripciones/direcciones, historial formateado y reflujo móvil |
| `frontend/src/features/settings/components/SystemTab.tsx` | alcance del respaldo y diálogo de advertencia destacado |
| `frontend/src/shared/i18n/dictionaries.ts` | claves ES/EN nuevas y textos actualizados |
| `frontend/src/styles.css` | estilos de intro, grupos, ahora del historial, tarjetas móviles y warning |
| `tests/frontend/imp14-t02-designer.test.tsx` | 13 pruebas nuevas `CA-01..CA-03` |
| `tests/frontend/imp13-t02-paseb.test.tsx` | expectativas del diálogo actualizadas sin debilitar |
| `tests/frontend/imp-t03-receipts-ui.test.tsx` | textos de Evals y prefijos i18n actualizados sin debilitar |

## 6. TDD — RED → GREEN

### RED
`reports/implementation/IMP14/evidence/IMP14-T02-red.txt`
- `IMP14-T02-designer.test.tsx`: **13/13 fallos** antes de implementar (ausencia de Consulta, textos/direcciones, ID/fecha, alcance del respaldo, diálogo, botones exactos, CSS `nowrap`).

### GREEN
- Archivo nuevo: **13/13 passed**.
- Suite frontend completa: **590/590 passed en 74 archivos** (`IMP14-T02-frontend-tests.txt`).
- Pruebas existentes actualizadas, no debilitadas: se añadieron aserciones de sobreescritura/configuraciones locales al caso de restauración de `IMP13` y se mantuvo la paridad ES/EN de claves nuevas.

## 7. Verificación estática y visual

| Comprobación | Resultado | Evidencia |
|---|---|---|
| `pnpm typecheck` | exit **0** | `IMP14-T02-typecheck.txt` |
| `pnpm lint` | exit **0** | `IMP14-T02-lint.txt` |
| `pnpm test` | **590/590** | `IMP14-T02-frontend-tests.txt` |
| `pnpm build` | exit **0** (aviso preexistente de chunk > 500 kB) | `IMP14-T02-build.txt` |
| `check-hygiene.py` | **0 findings (P4=0)** | `IMP14-T02-hygiene.txt` |
| Teardown | **0** listeners en 4173/8000/5173 | `IMP14-T02-teardown.txt` |

### Capturas (Claro/Oscuro · 1440/360)
Servidas con `vite preview` y **todas** las respuestas `/api/v1/*` simuladas con fixtures sintéticos (sin backend, sin BD, sin comprobantes reales):

- `IMP14-T02-evals-light-1440.png` · `IMP14-T02-evals-dark-1440.png`
- `IMP14-T02-evals-light-360.png` · `IMP14-T02-evals-dark-360.png`
- `IMP14-T02-restore-dialog-light-1440.png` · `IMP14-T02-restore-dialog-dark-1440.png`
- `IMP14-T02-restore-dialog-light-360.png` · `IMP14-T02-restore-dialog-dark-360.png`

Script reproducible: `IMP14-T02-capture.py`. Resumen: `IMP14-T02-capture-summary.json` con **0 `console.error`** y **0 `pageerror`** en los cuatro recorridos.

### Accesibilidad y contraste
- Warning no depende del color: icono + título + texto + lista.
- Contraste calculado: `#B45309` sobre `#F8FAFC` = **4.80:1**; `#047857` sobre `#F8FAFC` = **5.24:1**; en Oscuro `#FBBF24` = **10.23:1** y `#34D399` = **8.89:1**.
- Focus trap, foco visible y Escape conservados y cubiertos por prueba.
- Reflujo móvil sin overflow horizontal de página; el UUID usa scroll interno del contenedor, sin truncar.

## 8. Traspaso obligatorio a `IMP14-T03` (E2E, fuera de mi alcance)

`tests/e2e/` está prohibido para Designer. El Gate E2E debe actualizar antes de correr:

1. `tests/e2e/battery.py` (escenario de recuperación, ~línea 7287): `get_by_role("button", name="Restaurar ahora", exact=True)` → **`"Sí, sobrescribir y restaurar"`**. El `wait_for_selector(".dialog-backdrop")` sigue siendo válido.
2. Añadir aserción real de `/search` sin «Consulta / Preguntar» (`query_by_role` de botón/textbox inexistente) para `CA-01`.
3. El escenario `S26` sigue válido: `.evals-metric` conserva 6 métricas.

No se detectaron otras referencias E2E a los textos cambiados.

## 9. Concurrencia y límites

- En el árbol de trabajo conviven cambios del Pase B de backend (`IMP14-T01`: `backend/app/modules/evals/*`, `backend/app/modules/settings/backup.py`, pruebas de `tests/evals` y `tests/integration`). **No fueron editados por Designer** y quedan fuera de este reporte.
- Durante el cierre, `check-hygiene.py` detectó dos rutas absolutas en `reports/implementation/IMP14/evidence/IMP14-T01-backend-canonical-raw.txt` (log concurrente de T01). Se sustituyeron por `<PROJECT_ROOT>` **sin alterar el contenido técnico** para mantener `P4 = 0`; se declara aquí por transparencia.
- Sin datos reales, sin rutas del host en código/reportes/evidencias y sin dependencias nuevas.
- **No** se ejecutó `Remove-Item` ni ningún comando sobre `temporary/`.
- **Sin commit ni push.** La aprobación corresponde a Tester/Auditor/CTO; esta entrega no se autoaprueba.
