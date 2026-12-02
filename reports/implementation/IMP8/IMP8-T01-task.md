# IMP8-T01 — Encargo de tarea (Frontend: accesos rápidos, progreso vivo, campos completos y modal de carpeta)

- **Bloque:** `P-05-IMP8` · **Tarea:** `IMP8-T01` · **Riesgo:** 2
- **Paquete:** `docs/sdd/packages/P-05-IMP8-ux-polish-shortcuts-editor.md`
- **Base Git:** `b2b566c` · **Fecha:** `2026-12-02`
- **Cobertura:** `CA-01`..`CA-04` (100 % frontend; sin cambios de contrato backend).
- **P4 = 0** · Sin `git push` (`G-12`) · Sin borrar `temporary/` (`G-11`) · Sin Docker · Sin LLM reales.

## 1. Paso 0 — acceso operativo real (Architect, OpenCode Harness)

| Verificación | Resultado |
|---|---|
| `AGENTS.md`, `STATE.md`, paquete `P-05-IMP8` y `.agents/roles/architect.md` leídos | CONFIRMADO |
| Cinco contratos de rol en `.agents/roles/` | PRESENTES Y LEGIBLES |
| Seis skills en `.agents/skills/` | PRESENTES |
| Subagentes independientes | `Developer`, `Designer`, `Auditor` y `Tester` en sesiones hijas separadas, sin suplantación |
| Base Git | `b2b566c`; solo `.pi/` y el paquete IMP8 sin versionar; 0 listeners 8000/5173 |
| Gates | `G-5`/`G-7`/`G-11`/`G-12` cerrados; solo commits locales |

Sin `NEEDS_CONTEXT`.

## 2. Decisiones técnicas (Architect)

### Reutilización obligatoria (evitar duplicar flujos)
- **`useReceiptUpload`** (nuevo hook compartido): encapsula la subida individual (`useUploadDocument`), validación de extensión/tamaño/cuota, navegación a `/documents/:id` o `/unreadable-review`, errores y **progreso por fases**.
  - `UploadProgress { percent: number; phase: "uploading" | "processing" | "completed"; fileName: string }`.
  - Subida real `0 → 35` mapeada desde `XMLHttpRequest.upload.onprogress`; procesamiento `35 → 92` con avance suave temporizado mientras responde el servidor; `100` completado con `flushSync` + un `requestAnimationFrame` antes de navegar (patrón de `IMP7`).
  - Limpieza de temporizadores al terminar/desmontar.
- **`useFolderImportWorkflow`** (nuevo hook compartido): estado del modal, `openImport/closeImport`, importación manual (`import-folder`) y secuencial (`useImportBatchSequential`), `sessionStorage` y navegación a `/import-review`. `LibraryView` y `HomeView` lo consumen; no se duplica lógica.

### `CA-01` — Inicio
- `Subir comprobante`: `<input type="file" accept=".pdf,.png,.jpg,.jpeg,.webp" />` oculto abierto síncronamente desde el clic; al elegir archivo usa `useReceiptUpload` y muestra progreso en Inicio; al terminar abre visor o `/unreadable-review`.
- `Importar carpeta`: abre el mismo `ImportFolderDialog` (workflow completo: selección de carpeta, progreso real, duplicados y `/import-review`) sin navegar a Biblioteca.
- `Buscar`: navega a `/search` y enfoca `#search-query` (foco real tras montar).

### `CA-02` — Progreso individual
- Una sola etiqueta viva (eliminar la duplicación actual entre `DropZone` y `LibraryView`), con porcentaje y nombre saneado.
- Fases ES/EN: `Subiendo … (0–35 %)`, `Procesando OCR y extrayendo datos… (35–92 %)`, `Completado (100 %)`; `role="status"`, `aria-live="polite"`, `<progress value max=100 aria-valuenow>`.
- Nunca parece congelado: avance suave temporizado durante el OCR y `100 %` visible antes de navegar.

### `CA-03` — Editor/visor
- `ReceiptEditor`: metadatos de layout por campo (`wide`, `multiline`).
  - Emisor: RUC compacto; razón social amplia (2 columnas en ≥1024, completa en menor); dirección completa con `<textarea rows={2}>` en edición y lectura multilínea (`white-space: normal; overflow-wrap: anywhere`).
  - Cliente: tipo y número en fila; nombre completo; dirección completa con `textarea`.
  - Ítems: `Descripción` con `textarea rows={2}` y ancho prioritario.
- 0 overflow horizontal en 1440×900 y 360×800, Claro/Oscuro, ES/EN.

### `CA-04` — Modal solo carpetas
- Retirar `Seleccionar archivos`, su `<input type="file" multiple>` y los textos/estado asociados.
- Conservar `Seleccionar carpeta` (`webkitdirectory multiple`), nota de permiso, checkbox de subcarpetas, resumen (carpeta, soportados/ignorados, límites 200/50 MB/512 MB), progreso real por archivo y ruta manual plegable.
- Actualizar pruebas unitarias y E2E sin reducir cobertura de progreso, duplicados ni regreso a `/import-review`.

## 3. TDD y verificación
- Vitest RED → GREEN en `tests/frontend/` para cada CA, incluyendo fases de progreso (fake timers/`MutationObserver`), foco de búsqueda, modal solo-carpeta y layout (clases/`textarea`/lectura multilínea).
- `pnpm --dir frontend test -- --run`, `typecheck`, `lint`, `build` → 0.
- `check-hygiene.py = 0`.
- Gate E2E actualizado: adaptar `S56`..`S59` a la retirada de «Seleccionar archivos» y cubrir CA-01/CA-02 en vivo; regresión completa 100 %.

## 4. Entregables
- Código en `frontend/src/features/{home,library,viewer}` + `shared` si aplica; pruebas y evidencias `IMP8-T01-*`.
- `reports/implementation/IMP8/IMP8-T01-developer.md` / `IMP8-T01-designer.md`.
- Commits locales ordenados, sin push.

- Architect: `architect` (OpenCode Harness) · `2026-12-02`
