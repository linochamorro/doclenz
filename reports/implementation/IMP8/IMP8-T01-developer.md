# IMP8-T01 — Developer (workflows compartidos de subida e importación)

- **Bloque:** `P-05-IMP8` · **Tarea:** `IMP8-T01` · **Rol:** `developer` · **Fecha:** `2026-12-02`
- **Base Git:** `b2b566c` (sin push) · **Estado:** `DONE`
- **Alcance ejecutado:** solo capa lógica/hooks compartidos para `CA-01`/`CA-02` (la UI visual queda para `Designer`).
- **P4 = 0** · sin dependencias nuevas · sin tocar `backend/`, `tests/e2e/`, `docs/images/`, `STATE.md`, `docs/sdd/tasks.md` ni `temporary/`.

## 1. Entregables

| Archivo | Cambio |
|---|---|
| `frontend/src/features/library/uploadWorkflow.ts` | **Nuevo** `useReceiptUpload`: validación local, subida individual, progreso por fases y navegación a visor/ilegible. |
| `frontend/src/features/library/importWorkflow.ts` | **Nuevo** `useFolderImportWorkflow`: modal, importación manual y secuencial, `sessionStorage` y navegación a `/import-review`. |
| `frontend/src/shared/ui/paint.ts` | **Nuevo** `nextPaintFrame()`: frame único de pintura antes de navegar (`flushSync` + `requestAnimationFrame`, patrón `IMP7`). |
| `frontend/src/features/library/LibraryView.tsx` | Refactor: consume ambos hooks; elimina estado/handlers/refs/`flushSync`/constantes duplicadas. Sin cambios de markup. |
| `frontend/src/features/library/components/DropZone.tsx` | Solo tipo: `progress.phase` admite `"completed"` (lo exige el compilador al pasar el progreso del hook). Sin cambios visuales. |
| `tests/frontend/imp8-t01-workflow.test.tsx` | **Nuevo**: 8 pruebas RED→GREEN de ambos hooks. |
| `tests/frontend/imp4-t02-progreso-navegacion.test.tsx` | Ajuste de la prueba 10 a la semántica de fases (`CA-02`): 25 % real de XHR ⇒ 9 % de barra total. Cobertura conservada. |

## 2. API final de los hooks (para el Designer)

```ts
// frontend/src/features/library/uploadWorkflow.ts
export interface UploadProgress {
  percent: number;
  phase: "uploading" | "processing" | "completed";
  fileName: string; // nombre saneado (sin rutas), máx. 120 caracteres
}

export function useReceiptUpload(): {
  progress: UploadProgress | null;
  errorKey: TranslationKey | null; // claves i18n existentes
  clearError: () => void;
  upload: (file: File) => Promise<void>;
};
```

- **`upload(file)`** valida **antes** de llamar a la API: extensión (`upload.error.extension`), tamaño (`upload.error.tooLarge`) y cuota (`upload.error.quotaExceeded`). Si es válido, sube `profile_id: "auto"`, `title: file.name` y `review_status: "draft"` (esto último lo añade `useUploadDocument`).
- **Fases:** `uploading` mapea el `0..100` real de `XMLHttpRequest.upload.onprogress` a `0..35`; `processing` arranca en `35` y avanza `+3/+2` cada `220 ms` hasta un tope de `92` mientras responde el servidor; `completed` fija `100`, se commitea con `flushSync` y espera un frame antes de navegar.
- **Navegación:** `/documents/:id` en éxito; `/unreadable-review?file=…` cuando el backend responde `422 UNREADABLE_RECEIPT` (también se pinta `100/completed` antes de navegar). Al navegar, `progress` vuelve a `null`.
- **Errores:** se traducen con `uploadErrorKey` (`NOT_A_RECEIPT`, `415`, etc.). Nunca se expone `str(exc)`.
- **Cuota:** el hook usa `useQuota()` internamente (mismo `queryKey` que `LibraryView`, sin petición extra). Default `512 MB` si aún no hay datos, igual que la UI actual.

```ts
// frontend/src/features/library/importWorkflow.ts
export type { ImportFolderState }; // reexportado desde ImportFolderDialog (sin duplicar)
export const IMPORT_REVIEW_STORAGE_KEY = "doclenz.importReviewBatch";

export function useFolderImportWorkflow(): {
  importOpen: boolean;
  importState: ImportFolderState; // idle | loading (+progress) | success | error
  openImport: () => void;         // abre y reinicia a idle
  closeImport: () => void;        // cierra y reinicia a idle
  importManual: (payload: { folder_path: string; recursive: boolean }) => Promise<void>;
  importSelection: (payload: { files: File[]; recursive: boolean }) => Promise<void>;
};
```

- **`importManual`** replica el comportamiento previo de `LibraryView`: `POST import-folder` con `profile_id` del primer perfil y `as_draft: true`; el diálogo muestra barra indeterminada mientras responde.
- **`importSelection`** replica el lote secuencial `IMP7`: progreso real archivo por archivo, `flushSync` + frame para pintar el `100 %` antes de `/import-review`, resumen agregado en `sessionStorage`.
- Errores de petición traducidos con `importRequestErrorKey` (códigos `FOLDER_NOT_FOUND`, `TOO_MANY_FILES`, etc.).

## 3. TDD — RED → GREEN

- **RED:** `pnpm --dir frontend exec vitest run ../tests/frontend/imp8-t01-workflow.test.tsx` → suite falla porque los módulos `importWorkflow`/`uploadWorkflow` aún no existen (`Failed to resolve import`). Evidencia: `evidence/IMP8-T01-dev-workflow-red.txt`.
- **GREEN:** la misma prueba queda **8/8** en verde. Evidencia: `evidence/IMP8-T01-dev-workflow-green.txt`.
- Pruebas añadidas:
  1. Subida válida: mapeo `uploading` a `0..35` (50 % ⇒ 18 %, 100 % ⇒ 35 %), `processing` temporizado sin pasar de 92, `100/completed` **antes** de navegar y `/documents/:id` en el frame siguiente; temporizador limpio.
  2. `UNREADABLE_RECEIPT`: `100/completed`, `storeUnreadableFile(file)`, `/unreadable-review?file=…`, estado limpio y temporizador cancelado al desmontar.
  3. Validaciones locales sin API: extensión, tamaño y cuota.
  4. Errores del servidor a clave i18n y `clearError`.
  5. `useFolderImportWorkflow`: apertura/cierre y manual (`import-folder`) con `profile_id`/`as_draft`.
  6. Selección secuencial (`import-batch`): progreso real, `100 %` retenido antes de navegar, resumen y `sessionStorage`.
  7. Error de importación traducido (`FOLDER_NOT_FOUND`).

## 4. Verificación

| Comando | Resultado |
|---|---|
| `pnpm --dir frontend test -- --run` | **381 passed / 0 failed** (46 archivos; línea base 373 + 8 nuevas) |
| `pnpm --dir frontend typecheck` | 0 errores |
| `pnpm --dir frontend lint` | 0 errores |
| `pnpm --dir frontend build` | 0 errores (`2246` módulos, build correcto) |
| `python tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** |

Evidencias: `IMP8-T01-dev-workflow-{red,green,suite,static,hygiene}.txt` en `reports/implementation/IMP8/evidence/` (rutas normalizadas a `<PROJECT_ROOT>`).

## 5. Decisiones y notas

- **Mapeo 0..35:** cambia el número visible respecto al valor crudo de XHR (p. ej. 25 % ⇒ 9 %). Es el comportamiento exigido por `CA-02`; se ajustó la prueba legacy 10 de `imp4-t02` sin reducir cobertura.
- **`UNREADABLE_RECEIPT`:** se decidió completar al `100 %` antes de navegar (igual que el visor) para que la barra nunca “desaparezca” en un rechazo terminal.
- **`useQuota` interno:** evita duplicar parámetros en `HomeView`; React Query deduplica por `queryKey`.
- **Tipo de `DropZone`:** `progress.phase` se amplió a `"completed"` por exigencia del compilador; el markup y las clases no cambian.
- **`ImportFolderState`:** se reexporta desde `importWorkflow.ts` en lugar de moverlo, para no editar el componente visual antes del paso del Designer.
- **`HomeView` intacto:** el Diseñador puede consumir `useReceiptUpload().upload` desde el mismo gesto de clic y `useFolderImportWorkflow().openImport` para el modal.

## 6. Notas para el Designer (`IMP8-T01` visual)

1. En `DropZone`, renderizar `progress.fileName` y diferenciar las 3 fases; el porcentaje ya viene calculado (`aria-valuenow` listo).
2. La línea de estado duplicada de `LibraryView` se puede retirar cuando `DropZone` concentre “Subiendo / Procesando / Completado”; el hook entrega una única fuente de verdad.
3. Para Inicio, el input oculto debe abrirse síncronamente en el `onClick` y llamar a `upload(file)` al recibir el archivo; no hace falta navegar a Biblioteca.
4. El modal de carpeta se abre con `folderImport.openImport` y se alimenta con `importState`/`importManual`/`importSelection`; el flujo de `100 %` y `/import-review` ya está resuelto.
5. `errorKey` de subida sigue usando las claves actuales (`upload.error.*` y `receipt.error.*`); no se añadieron textos nuevos.

## 7. Problemas

Ninguno bloqueante. Única desviación documentada: ampliación de tipo en `DropZone` y ajuste de una aserción legacy por el mapeo de fases exigido en `CA-02`.

## 8. E2E — adaptación del arnés y cobertura `CA-01`..`CA-04`

- **Alcance:** solo `tests/e2e/` + evidencias/reporte. Sin cambios en `backend/`, `frontend/src/`, `docs/images/`, `STATE.md`, `docs/sdd/tasks.md`, `temporary/` ni `%TEMP%`.
- **Estado:** `DONE` — Gate completo **64/64 PASSED** sobre `HEAD 7990908`.

### 8.1 Adaptaciones a la UI de `IMP8-T01`

| Escenario / helper | Cambio | Cobertura conservada |
|---|---|---|
| `_select_import_files` (eliminado) | `_unique_import_folder(label, files)` crea `imports_dir/imp8-<label>-<uuid8>` con copias de los fixtures; `_select_import_folder(folder)` asigna la **carpeta** a `[data-testid=import-folder-input]`; `_remove_import_folder` la borra al cerrar el escenario; `_folder_selection` lee el resumen de carpeta | Playwright propaga `webkitRelativePath` al asignar un directorio (verificado con un probe local antes de escribir el arnés) |
| `S56` | Reescrito a `CA-04`: solo carpeta (`webkitdirectory multiple`), sin `import-files-input` ni botón «Seleccionar archivos»; nota de confirmación local, checkbox recursivo con etiqueta, resumen «Carpeta: … / soportados 2 / ignorados 1», límites `200 / 50 MB / 512 MB / 5 niveles`, ruta manual y cancelación sin peticiones | Antes cubría dos orígenes; ahora el origen único real, sin reducir progreso/duplicados (S57..S59) |
| `S57` | Carpeta con `factura-sunat.pdf` + `boleta-sunat.png` + `imagen-borrosa.png` (2 válidos + 1 ilegible) | Progreso real `0→3` (100 %), 3 POST secuenciales, fallo intermedio tolerado, `/import-review` con motivos |
| `S58` | Carpeta `factura-reemplazo.pdf` para el confirmado, copias `factura-reemplazo-a.pdf`/`-b.pdf` para el intra-lote y carpeta RBAC con el nombre canónico | `replace_pairs` atómico, tres decisiones, bloqueo de «Guardar lote», `403` real y borrado del draft ajeno |
| `S59` | Carpeta con `factura-a4-sunat-sol.pdf` + `boleta-sunat.png` | Regreso a `/import-review`, `keep_draft`, reconciliación de la fila, «Eliminar» del visor y diálogo de cambios sin guardar |
| `run_battery` / `results` | `DOCLENZ_E2E_EVIDENCE_STEM` configurable (default `IMP5-T04-e2e`); el `green` y el encabezado del `.txt` usan el stem real | Permite escribir `IMP8-T01-dev-e2e-*` sin reescribir evidencias de bloques anteriores |

### 8.2 Escenarios nuevos

| ID | Criterio | Verificación real (sin muletas) |
|---|---|---|
| `S60` | `CA-01` | `Importar carpeta` abre el modal en Inicio **sin navegar**, importa una carpeta real (`a4_pdf`), pinta progreso hasta `100 %` y llega a `/import-review` con la fila; borrador limpiado por API. `Subir comprobante` abre el file chooser nativo, sube `boleta_png`, muestra `[data-testid=home-upload-progress]` y navega a `/documents/:id` con `review_status=draft`; limpieza por API. `Buscar` navega a `/search?focus=query` y `document.activeElement.id === "search-query"`. Bloque de accesos verificado en ES/EN. |
| `S61` | `CA-02` | Desde Biblioteca, `MutationObserver` + muestreo cada 20 ms + envoltura de `requestAnimationFrame` y de `history.pushState` (patrón `IMP7`) captura `<progress>`, la fase y **todos** los textos de estado del panel. Se exige `0→100` monótono, `aria-valuenow == value`, fases `uploading`/`processing`/`completed`, `completed` en `100` **antes** de la navegación (foto en `pushState`), exactamente **una** etiqueta viva y una sola ocurrencia del texto por muestra, nombre saneado sin rutas y **un solo** `POST /api/v1/documents` (201). |
| `S62` | `CA-03` | Documento confirmado por API: en edición `textarea#receipt-issuer_address`/`#receipt-customer_address` con `rows=2`, `#receipt-customer_name` en `.field-full` y `#item-description-0` como `textarea rows=2`; textos > 150 caracteres (direcciones con salto de línea, nombre y descripción) persistidos y releídos tras F5 como `span.readonly-value-multiline` íntegros (`pre-wrap`, `overflow-wrap`, `scrollWidth <= clientWidth`, ≥ 2 líneas); `.field-full` ocupa la fila en edición y lectura (`ratio ≥ 0.95`, gaps 0); **0 overflow** en 1440×900 y 360×800, Claro/Oscuro, ES/EN; documento eliminado al final. |

**Conteo reconciliado:** `62` escenarios en `SCENARIOS` + `S30` + `test_e2e_screenshots` = **64 nodos**; el grabador interno reporta `63` escenarios (62 + S30) y `16` capturas.

### 8.3 Corridas

| Corrida | Comando | Resultado |
|---|---|---|
| Focalizada | `S56..S62` + `S30` con `run_battery.main()` (servidores reales) | **8/8 PASSED** · `IMP8-T01-dev-e2e-focal.txt` |
| Gate completo | `DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP8/evidence DOCLENZ_E2E_EVIDENCE_STEM=IMP8-T01-dev-e2e uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short` | **64 passed / 0 failed** en `4:49` · `IMP8-T01-dev-e2e-gate.txt` |

Fallos intermedios y causa (ambos del arnés, ninguno de producto):

| Intento | Fallo | Causa raíz | Corrección |
|---|---|---|---|
| Gate #1 | `S61`: no apareció ninguna muestra `processing` en 36–92 | Con el backend ya caliente, el OCR de un PDF digital responde **antes del primer tick** de 220 ms: la fase `processing` queda en su valor inicial `35` y salta a `100`. Exigir un valor intermedio era una aserción de *timing*, no de comportamiento | Rama explícita «fast path»: `processing` siempre dentro de `35–92`; si no hay muestra `≥ 36` se exige `processing == 35` y `completed == 100` inmediato. Queda documentado como residual §8.6 |
| Focal #1 | `S62`: `white-space` de `#receipt-customer_name` no era `pre-wrap` | El nombre es `field-full` pero **no** multilínea (`CA-03` solo exige multilínea para direcciones y descripción) | El arnés separa las aserciones: direcciones con `readonly-value-multiline`/`pre-wrap`; nombre con texto íntegro, `scrollWidth <= clientWidth` y ancho de fila |

### 8.4 Consola, red, teardown e higiene

- **`pageerror`:** 0. **`console.error` propios:** 0 (los 74 eventos son `Failed to load resource` de 4xx esperadas: 401/404/415/422). **HTTP 5xx:** 0.
- **Teardown:** `port 8000: 0 listeners`, `port 5173: 0 listeners`, workdir aislado eliminado; carpetas `imp8-*` de cada escenario borradas.
- **`docs/images/`:** restaurado a `HEAD` tras la corrida (las 2 capturas del visor se regeneran como en gates previos).
- **`temporary/`, `IMP/` e `IMP2/`:** intactos. **`check-hygiene.py`:** 0 findings (P4 = 0). Sin dependencias nuevas, sin Docker, sin LLM reales, sin `git push`.

### 8.5 Evidencias (`reports/implementation/IMP8/evidence/`)

| Archivo | Contenido |
|---|---|
| `IMP8-T01-dev-e2e-gate.txt` | Salida normalizada del Gate completo (64 nodos) |
| `IMP8-T01-dev-e2e-focal.txt` | Corrida focalizada `S56..S62` + `S30` |
| `IMP8-T01-dev-e2e-results.json` / `.txt` | Resultado por escenario del Gate, con detalles de `S60`/`S61`/`S62` |
| `IMP8-T01-dev-e2e-console.txt` / `-console.json` | Consola, `pageerror` y red inesperada normalizados |
| `IMP8-T01-dev-e2e-green.txt` | Resumen GREEN del grabador |
| `IMP5-T04-dev-bootstrap.json` / `.txt` | Evidencia de `S29` (bootstrap real), sin cambios |

### 8.6 Residuales

- **`S61` fast path (interpretación de `CA-02`):** el avance suave `35→92` está implementado con ticks de 220 ms y cubierto por pruebas unitarias con *fake timers*. En el Gate, con el OCR ya caliente, el PDF digital termina antes del primer tick y la fase observable es `35 → 100`. Si el CTO exige garantizar siempre una muestra `36–92`, hace falta una duración mínima de la fase `processing` en producto (cambio de `frontend/src/`, fuera del alcance de esta tarea). La evidencia del Gate y el detalle `fast_processing_without_tick` permiten verificarlo sin ambigüedad.
- `importFolder.ts` conserva la rama `"files"` de `summarizeBatchSelection` sin camino de UI (heredado del Designer); no se tocó.

- Developer (OpenCode Harness, E2E) · `2026-12-02`
