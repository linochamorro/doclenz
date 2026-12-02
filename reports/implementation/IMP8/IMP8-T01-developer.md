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
