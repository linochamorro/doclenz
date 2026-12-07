# Paquete P-05-IMP14 — Retiro de «Consulta» en Búsqueda, Evals explicativo con ID `AAAAMMDD-XX` y Respaldo/Recuperación sin configuraciones con advertencia de sobreescritura

- **Proyecto:** DocLenz
- **Fase:** P-05-IMP14 (últimos 3 ajustes funcionales previos a `P-05b`)
- **Base verificada:** `HEAD 9890183` (`P-05-IMP13` cerrado y aprobado por CTO)
- **Autorización:** Lino (2026-12-07)
- **Política de metodología:** SDD + TDD estricto, cero regresiones sobre `P-05-IMP13`, Gate E2E Human-Like real en Playwright CLI, Auditor estático y `check-hygiene.py = 0 (P4 = 0)`.
- **Gates vigentes:** `G-5` cerrado (0 llamadas LLM reales), `G-7` cerrado (0 Docker), `G-11` cerrado (**NO tocar ni borrar `temporary/`**), `G-12` cerrado (NO hacer `git push`).

---

## 1. Objetivo

Resolver 3 ajustes puntuales solicitados tras la validación manual de `P-05-IMP13`:

1. **Retirar el bloque «Consulta / Preguntar» de la página de Búsqueda (`/search`).**
2. **Hacer la sección «Evals» comprensible para usuarios no técnicos** y cambiar el formato del ID de cada corrida a **`AAAAMMDD-XX`** (fecha + entero incremental diario).
3. **Garantizar que el Respaldo incluya toda la información operativa de la BD + archivos (excluyendo configuraciones locales del servidor)** y que la **Recuperación** advierta explícitamente al usuario que sobrescribirá la BD actual pidiendo confirmación clara.

---

## 2. Requisitos y criterios de aceptación (`CA-01` a `CA-03`)

### `CA-01` — Retirar «Consulta / Preguntar» de Búsqueda (`/search`)
- En `frontend/src/features/search/SearchView.tsx`:
  - Retirar el componente/panel **`Consulta`** (`QueryPanel` con campo «Pregunta» y botón «Preguntar») de la página `/search`.
  - Mantener el endpoint `POST /api/v1/query` en backend por compatibilidad de contratos y soporte interno de `Evals` sin exponer el panel en la UI de `/search`.
  - Actualizar pruebas unitarias y E2E de `/search` que buscaban el panel de Consulta en la página, manteniendo intactas todas las pruebas de búsqueda, filtros, selección múltiple, edición en lote, exportación a Excel y «← Atrás».

### `CA-02` — Evals explicativo para cualquier usuario + ID de corrida `AAAAMMDD-XX`
- **Backend (`backend/app/modules/evals/`):**
  - Cambiar el generador de `EvalRun.id` para producir IDs con formato **`AAAAMMDD-XX`** (ejemplo: `20261207-01`, `20261207-02`, ..., `20261207-10`), donde `AAAAMMDD` es la fecha actual (año 4 dígitos, mes 2 dígitos, día 2 dígitos) y `XX` es un entero incrementable con relleno mínimo a 2 dígitos (`01`, `02`, ...) calculado de forma segura para las corridas de ese día (sin colisiones si se ejecutan varias corridas el mismo día).
  - Conservar compatibilidad de lectura con corridas históricas que tengan formato UUID si existieran en la BD.
- **Frontend (`frontend/src/features/evals/EvalsView.tsx` y `dictionaries.ts`):**
  - Reescribir los textos en lenguaje claro y accesible (ES y EN) para que un usuario sin perfil de ingeniería de datos entienda inmediatamente:
    - **Qué es Evals:** una prueba automática de calidad que evalúa qué tan bien DocLenz lee, extrae y busca comprobantes usando **comprobantes de ejemplo sintéticos** (aclarando que **no modifica ni usa tus comprobantes reales**).
    - **Explicación clara en cada tarjeta de métrica:**
      - **OCR (`CER` / `WER`):** porcentaje de error al leer letras y palabras de la imagen — *cuanto más bajo, mejor*.
      - **Extracción (`Precisión / Recall`):** porcentaje de datos (RUC, fecha, montos, ítems) capturados correctamente — *cuanto más alto, mejor*.
      - **Recuperación (`Recall@K` / `MRR`):** capacidad del buscador para encontrar y ubicar primero el comprobante correcto — *cuanto más alto, mejor*.
      - **Citas (`Exactitud de grounding`):** qué tan exacto es el enlace entre cada resultado y el texto real del comprobante — *cuanto más alto, mejor*.
  - En la tabla **Historial de corridas**, mostrar el ID `AAAAMMDD-XX` limpio (en una sola línea sin cortarse) y la fecha/hora de creación en formato legible (`YYYY-MM-DD HH:MM`) sin truncar.

### `CA-03` — Respaldo completo operativo (sin configuraciones) + advertencia clara de sobreescritura en Recuperación
- **Backend (`backend/app/modules/settings/backup.py`):**
  - Verificar y garantizar que el `.zip` de respaldo contiene **toda la información operativa de la BD y todos los archivos originales** necesarios para que el sistema funcione íntegramente tras restaurar (`users`, `document_profiles`, `profile_fields`, `documents`, `document_pages`, `document_chunks`, `document_field_values`, `receipts`, `receipt_items`, `eval_runs`, índices FTS/vectores en el snapshot SQLite + archivos en `files/` + `manifest.json` con SHA-256).
  - **Excluir configuraciones locales (`system_settings`)** del respaldo/restauración:
    - No exportar configuraciones locales del servidor (`system_settings`) como datos a sobrescribir en el destino.
    - Al restaurar (`POST /api/v1/settings/restore`), **preservar intacta la configuración local vigente (`system_settings`)** del equipo actual (incluyendo su `storage_path`, cuota y ajustes locales — resolviendo también `R-M01`), sobrescribiendo únicamente las tablas operativas de la BD y los documentos en el `storage_path` vigente, y manteniendo el respaldo preventivo automático + anti zip-slip/zip-bomb + rollback seguro ante fallo.
- **Frontend (`frontend/src/features/settings/components/SystemTab.tsx`):**
  - En la sección **Respaldo**, aclarar brevemente que incluye toda la base de datos operativa y los comprobantes originales, **sin incluir las configuraciones locales del sistema**.
  - En la sección **Recuperación**, mostrar un **diálogo de advertencia bien destacado** (estilo de alerta/precaución claro en ES/EN) antes de ejecutar la restauración que informe explícitamente:
    - Que **la restauración sobrescribirá por completo la base de datos y los comprobantes actuales** con los de la copia de seguridad seleccionada (manteniendo tus configuraciones locales y guardando un respaldo preventivo automático).
    - Pregunta directa de confirmación (*«¿Estás seguro de que deseas sobrescribir la base de datos actual y restaurar esta copia de seguridad?»*) con botones claros **`Cancelar`** y **`Sí, sobrescribir y restaurar`**.

---

## 3. Plan de tareas sugerido

1. **`IMP14-T01` (Backend — ID `AAAAMMDD-XX` en `evals` + respaldo/restauración excluyendo `system_settings` + TDD):**
   - Implementación y pruebas TDD (RED→GREEN) en `tests/unit/` y `tests/integration/`:
     - Generación correlativa `AAAAMMDD-01`, `AAAAMMDD-02`, ... en `evals`.
     - Respaldo v2 contiene todas las tablas operativas + archivos originales y **no** sobrescribe `system_settings` al restaurar (incluso si el respaldo venía con otra ruta/cuota, se preserva la configuración local actual).
2. **`IMP14-T02` (Frontend — retirar `QueryPanel` de `/search`, Evals claro ES/EN con tabla legible y advertencia explícita en Recuperación + TDD):**
   - Cambios en `SearchView.tsx`, `EvalsView.tsx`, `SystemTab.tsx`, `dictionaries.ts` y `styles.css` bajo TDD (RED→GREEN) en `tests/frontend/`.
   - Actualizar/ampliar cobertura E2E real para `CA-01..CA-03`.
3. **`IMP14-T03` (Auditoría estática + Gate E2E Human-Like + cierre documental):**
   - Revisión del `Auditor` (integridad de backup/restore sin `system_settings`, seguridad, i18n/a11y).
   - Verificación independiente del `Tester` con Playwright CLI real (Gate E2E Human-Like sin muletas cubriendo `CA-01..CA-03` + regresión completa; **prohibido ejecutar `Remove-Item` sobre `temporary/`**), `pytest` canónico e invertido, `vitest`, `tsc`, `eslint`, `pnpm build`, `ruff`, `mypy --strict`, `uv audit`, `pnpm audit`, contratos 0 drift / guardia 4/4, `check-hygiene.py = 0 (P4 = 0)` y teardown de puertos 8000/5173.
   - Reportes en `reports/implementation/IMP14/`, `reports/audits/IMP14/` y cierre en `reports/verification/P05-IMP14-architect.md` + actualización de `STATE.md`.

---

## 4. Criterios de salida de `P-05-IMP14`

- `CA-01` a `CA-03` `PASSED` por Tester independiente con evidencia real.
- `Auditor`: sin `CRITICAL`/`HIGH`.
- Backend (canónico e invertido), frontend, Gate E2E Human-Like, lint/typecheck/build, `uv audit`, contratos (0 drift, guardia 4/4) y `check-hygiene.py = 0 (P4 = 0)` en verde.
- `temporary/` **no modificado** (`G-11` cerrado), `0` `git push` (`G-12` cerrado), árbol limpio (salvo `.pi/` local no versionado).
- Pausa para revisión del CTO y validación manual de Lino antes de abrir `P-05b`.
