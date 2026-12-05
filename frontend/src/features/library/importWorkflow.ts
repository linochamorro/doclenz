/**
 * IMP8-T01 · CA-01/CA-04 — flujo compartido del modal «Importar carpeta».
 *
 * Extrae de `LibraryView` el estado del diálogo y los dos caminos de
 * importación para que Inicio pueda abrir exactamente el mismo flujo:
 * - manual (`import-folder`) con barra indeterminada;
 * - selección nativa (`import-batch` secuencial) con progreso real archivo por
 *   archivo, resumen agregado y `100 %` pintado antes de navegar.
 *
 * El resumen se conserva en `sessionStorage` (`doclenz.importReviewBatch`)
 * para que `/import-review` lo lea aunque el usuario recargue o edite un
 * documento y vuelva.
 */

import { useCallback, useRef, useState } from "react";
import { flushSync } from "react-dom";
import { useNavigate } from "react-router-dom";

import {
  useImportBatchSequential,
  useImportFolder,
  useProfiles,
} from "../../shared/api/hooks";
import type {
  BatchProgress,
  ImportFolderRequest,
} from "../../shared/api/v1-planned-types";
import { nextPaintFrame } from "../../shared/ui/paint";
import type { ImportFolderState } from "./components/ImportFolderDialog";
import { importRequestErrorKey } from "./importFolder";

/** Clave de `sessionStorage` compartida con `/import-review` (`RF-02b`). */
export const IMPORT_REVIEW_STORAGE_KEY = "doclenz.importReviewBatch";

/**
 * Estado del modal: se reexporta desde el componente para no duplicar el tipo
 * (el diálogo sigue siendo su dueño visual hasta que el Designer lo ajuste).
 */
export type { ImportFolderState };

/** Contrato público del hook para `LibraryView` e `HomeView`. */
export interface FolderImportWorkflow {
  importOpen: boolean;
  importState: ImportFolderState;
  openImport: () => void;
  closeImport: () => void;
  /** Ruta manual (`import-folder`): barra indeterminada mientras responde. */
  importManual: (payload: { folder_path: string; recursive: boolean }) => Promise<void>;
  /** Selección nativa (`import-batch`): progreso real archivo por archivo. */
  importSelection: (payload: { files: File[]; recursive: boolean }) => Promise<void>;
}

export function useFolderImportWorkflow(): FolderImportWorkflow {
  const navigate = useNavigate();
  const profilesQuery = useProfiles();
  const importFolder = useImportFolder();
  const importBatch = useImportBatchSequential();
  const [importOpen, setImportOpen] = useState(false);
  const [importState, setImportState] = useState<ImportFolderState>({ kind: "idle" });
  // Último progreso emitido por el hook secuencial: permite fijar el 100 %
  // antes de navegar a `/import-review` (`IMP7`).
  const lastBatchProgressRef = useRef<BatchProgress | null>(null);
  /** Lectura indirecta: evita que TS estreche el ref a `null` tras reiniciarlo. */
  const readLastBatchProgress = (): BatchProgress | null => lastBatchProgressRef.current;

  // El perfil ya no se elige al subir: el catálogo fijo (boleta/factura) solo
  // aporta el valor por defecto del diálogo de importación por lote (RF-02b).
  const profiles = profilesQuery.data?.items ?? [];
  const selectedProfile = profiles[0]?.id ?? "";

  const openImport = useCallback(() => {
    setImportState({ kind: "idle" });
    setImportOpen(true);
  }, []);

  const closeImport = useCallback(() => {
    setImportOpen(false);
    setImportState({ kind: "idle" });
  }, []);

  const importManual = useCallback(
    async (payload: { folder_path: string; recursive: boolean }): Promise<void> => {
      setImportState({ kind: "loading" });
      try {
        const summary = await importFolder.mutateAsync({
          ...payload,
          profile_id: selectedProfile,
          // IMP5-T03 (`A03`): el lote nace como borrador y no aparece en
          // Inicio/Biblioteca hasta confirmar con «Aceptar y guardar todo el lote».
          as_draft: true,
        } as ImportFolderRequest);
        sessionStorage.setItem(IMPORT_REVIEW_STORAGE_KEY, JSON.stringify(summary));
        setImportState({ kind: "success", summary });
        void navigate("/import-review");
      } catch (error) {
        // IMP5-T03 (`D08`): cada código del backend tiene su mensaje ES/EN.
        setImportState({ kind: "error", messageKey: importRequestErrorKey(error) });
      }
    },
    [importFolder, navigate, selectedProfile],
  );

  /**
   * `CA-02` (IMP7): importa la selección **de uno en uno** con
   * `useImportBatchSequential`, que aplica `selectBatchFiles` antes de cada
   * `multipart/form-data` y emite progreso real archivo por archivo.
   */
  const importSelection = useCallback(
    async (payload: { files: File[]; recursive: boolean }): Promise<void> => {
      lastBatchProgressRef.current = null;
      setImportState({ kind: "loading" });
      try {
        const summary = await importBatch.mutateAsync({
          files: payload.files,
          recursive: payload.recursive,
          onProgress: (progress) => {
            lastBatchProgressRef.current = progress;
            setImportState({ kind: "loading", progress });
          },
        });
        const last = readLastBatchProgress();
        if (last) {
          // `CA-02` (IMP7-T03 Loop 1): el hook emite el tick `processed: total`
          // y `mutateAsync` resuelve en la misma microtarea, así que React
          // agrupa ese estado con `success` + `navigate` y el modal se
          // desmonta sin pintar nunca el 100 %. `flushSync` commitea el estado
          // final de forma síncrona y el siguiente frame lo pinta antes de
          // abandonar la ruta.
          flushSync(() => {
            setImportState({
              kind: "loading",
              progress: { ...last, processed: last.total, currentName: "" },
            });
          });
          await nextPaintFrame();
        }
        sessionStorage.setItem(IMPORT_REVIEW_STORAGE_KEY, JSON.stringify(summary));
        setImportState({ kind: "success", summary });
        void navigate("/import-review");
      } catch (error) {
        setImportState({ kind: "error", messageKey: importRequestErrorKey(error) });
      }
    },
    [importBatch, navigate],
  );

  return {
    importOpen,
    importState,
    openImport,
    closeImport,
    importManual,
    importSelection,
  };
}
