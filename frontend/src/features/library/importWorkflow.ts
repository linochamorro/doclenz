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
  useFolderPreview,
  useImportBatchSequential,
  useImportFolder,
  usePickFolder,
  useProfiles,
} from "../../shared/api/hooks";
import type { BatchProgress } from "../../shared/api/v1-planned-types";
import { nextPaintFrame } from "../../shared/ui/paint";
import type {
  ImportFolderState,
  NativeFolderPickResult,
  NativeFolderPreviewResult,
} from "./components/ImportFolderDialog";
import {
  importRequestErrorKey,
  safeDisplayName,
} from "./importFolder";

/** Clave de `sessionStorage` compartida con `/import-review` (`RF-02b`). */
export const IMPORT_REVIEW_STORAGE_KEY = "doclenz.importReviewBatch";

/**
 * `P05BP-T01` (`L04`): si el lote se detuvo antes (`processed < total` sin
 * archivo en curso), conserva el avance parcial para no anunciar un 100 %
 * falso con todos los candidatos; el cierre normal sí fija `processed = total`.
 */
function settledBatchProgress(last: BatchProgress): BatchProgress {
  if (last.total > 0 && last.processed < last.total && last.currentName === "") {
    return last;
  }
  return { ...last, processed: last.total, currentName: "" };
}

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
  /** `CA-02`: diálogo nativo del SO normalizado (sin rutas ni excepciones). */
  pickNativeFolder: () => Promise<NativeFolderPickResult>;
  /** `CA-02`: preview sin rutas de la carpeta elegida. */
  previewNativeFolder: (payload: {
    folder_path: string;
    recursive: boolean;
  }) => Promise<NativeFolderPreviewResult>;
}

export function useFolderImportWorkflow(): FolderImportWorkflow {
  const navigate = useNavigate();
  const profilesQuery = useProfiles();
  const importFolder = useImportFolder();
  const importBatch = useImportBatchSequential();
  const pickFolder = usePickFolder();
  const folderPreview = useFolderPreview();
  const [importOpen, setImportOpen] = useState(false);
  const [importState, setImportState] = useState<ImportFolderState>({ kind: "idle" });
  // Último progreso emitido por el hook secuencial: permite fijar el 100 %
  // antes de navegar a `/import-review` (`IMP7`).
  const lastBatchProgressRef = useRef<BatchProgress | null>(null);
  /** Lectura indirecta: evita que TS estreche el ref a `null` tras reiniciarlo. */
  const readLastBatchProgress = (): BatchProgress | null => lastBatchProgressRef.current;
  /**
   * `IMP19-T02` (`CA-02`): mismo mecanismo para la ruta manual con stream. El
   * último evento NDJSON conocido fija el 100 % visible antes de navegar.
   */
  const lastFolderProgressRef = useRef<BatchProgress | null>(null);
  const readLastFolderProgress = (): BatchProgress | null => lastFolderProgressRef.current;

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

  /**
   * `IMP19-T02` (`CA-02`): la ruta manual consume `import-folder/stream` a
   * través de `useImportFolder` (NDJSON) y avanza archivo por archivo
   * (`0 % → … → 100 %`). El `100 %` se commitea con `flushSync` y se pinta en
   * el siguiente frame antes de guardar el resumen y navegar, igual que la
   * selección nativa. El hook cae sin ruido al endpoint compatible cuando el
   * entorno no soporta streaming y conserva la invalidación de vistas.
   */
  const importManual = useCallback(
    async (payload: { folder_path: string; recursive: boolean }): Promise<void> => {
      lastFolderProgressRef.current = null;
      setImportState({ kind: "loading" });
      try {
        const summary = await importFolder.mutateAsync({
          ...payload,
          profile_id: selectedProfile,
          // IMP5-T03 (`A03`): el lote nace como borrador y no aparece en
          // Inicio/Biblioteca hasta confirmar con «Aceptar y guardar todo el lote».
          as_draft: true,
          onProgress: (progress) => {
            lastFolderProgressRef.current = progress;
            setImportState({ kind: "loading", progress });
          },
        } as Parameters<typeof importFolder.mutateAsync>[0]);
        const last = readLastFolderProgress();
        if (last && last.total > 0) {
          // `CA-02` (IMP7-T03 Loop 1 / IMP19-T02): `flushSync` commitea el
          // progreso final (100 % o avance parcial si se detuvo antes) y el
          // siguiente frame lo pinta antes de abandonar la ruta.
          flushSync(() => {
            setImportState({
              kind: "loading",
              progress: settledBatchProgress(last),
            });
          });
          await nextPaintFrame();
        }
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
          // final (o el avance parcial si se detuvo antes) de forma síncrona y
          // el siguiente frame lo pinta antes de abandonar la ruta.
          flushSync(() => {
            setImportState({
              kind: "loading",
              progress: settledBatchProgress(last),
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

  /**
   * `CA-02` (`IMP12-T02`): normaliza el resultado del selector nativo. La ruta
   * elegida solo se devuelve al diálogo, que la guarda en una ref y la envía al
   * import existente; nunca se pinta. Cualquier fallo cae al input del navegador.
   */
  const pickNativeFolder = useCallback(async (): Promise<NativeFolderPickResult> => {
    try {
      const response = await pickFolder.mutateAsync();
      if (!response.supported) {
        return { kind: "unsupported" };
      }
      if (response.cancelled || !response.folder_path) {
        return { kind: "cancelled" };
      }
      return { kind: "picked", folderPath: response.folder_path };
    } catch {
      return { kind: "error" };
    }
  }, [pickFolder]);

  /**
   * `CA-02` (`IMP12-T02`): preview sin rutas. Sanea los nombres por defensa en
   * profundidad y traduce los códigos estables del backend a claves i18n.
   */
  const previewNativeFolder = useCallback(
    async (payload: {
      folder_path: string;
      recursive: boolean;
    }): Promise<NativeFolderPreviewResult> => {
      try {
        const response = await folderPreview.mutateAsync(payload);
        return {
          kind: "ready",
          folderName: safeDisplayName(response.folder_name),
          supportedCount: response.supported_count,
          ignoredCount: response.ignored_count,
          issues: (response.issues ?? []).map((issue) => ({
            name: safeDisplayName(issue.name),
            reason: issue.reason,
          })),
        };
      } catch (error) {
        return { kind: "error", messageKey: importRequestErrorKey(error) };
      }
    },
    [folderPreview],
  );

  return {
    importOpen,
    importState,
    openImport,
    closeImport,
    importManual,
    importSelection,
    pickNativeFolder,
    previewNativeFolder,
  };
}
