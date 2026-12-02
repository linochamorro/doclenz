/**
 * IMP8-T01 · CA-01/CA-02 — flujo compartido de subida individual.
 *
 * Encapsula lo que antes vivía en `LibraryView.handleFile` para reutilizarlo
 * desde Inicio: validación local (extensión, tamaño y cuota), subida de un
 * borrador, progreso por fases y navegación al visor o a la revisión de
 * archivo ilegible.
 *
 * Fases (`CA-02`):
 * 1. `uploading`: el porcentaje real de `XMLHttpRequest.upload.onprogress`
 *    (0–100) se mapea a `0..35`.
 * 2. `processing`: mientras el servidor ejecuta el OCR, un temporizador
 *    (~220 ms, +3/+2 puntos) avanza `35..92` sin superar el tope.
 * 3. `completed`: al responder el servidor se fija `100` con `flushSync` y se
 *    espera **un** frame de pintura antes de navegar (patrón de `IMP7`).
 *
 * Nunca se expone `str(exc)`: los fallos se traducen con `uploadErrorKey`.
 */

import { useCallback, useEffect, useRef, useState } from "react";
import { flushSync } from "react-dom";
import { useNavigate } from "react-router-dom";

import { ApiError, storeUnreadableFile, type ProgressEvent } from "../../shared/api/client";
import { useQuota, useUploadDocument } from "../../shared/api/hooks";
import { validateUpload } from "../../shared/domain/quotas";
import { isAllowedExtension } from "../../shared/domain/upload";
import type { TranslationKey } from "../../shared/i18n/dictionaries";
import { nextPaintFrame } from "../../shared/ui/paint";
import { uploadErrorKey } from "../receipts/receiptModel";
import { safeDisplayName } from "./importFolder";

/** Estado visible del progreso individual (`CA-02`). */
export interface UploadProgress {
  percent: number;
  phase: "uploading" | "processing" | "completed";
  fileName: string;
}

/** Contrato público del hook para `LibraryView` e `HomeView`. */
export interface ReceiptUploadWorkflow {
  progress: UploadProgress | null;
  errorKey: TranslationKey | null;
  clearError: () => void;
  upload: (file: File) => Promise<void>;
}

/** Cuota de reserva cuando `GET /quota` aún no respondió (mismo valor que la UI). */
const DEFAULT_QUOTA_MB = 512;
/** Tope de la fase de subida: el 100 % real de XHR equivale a 35 %. */
const UPLOAD_PHASE_END = 35;
/** Inicio y tope de la fase de OCR (`processing`). */
const PROCESSING_START = 35;
const PROCESSING_END = 92;
/** Cadencia del avance suave durante el OCR. */
const PROCESSING_TICK_MS = 220;

export function useReceiptUpload(): ReceiptUploadWorkflow {
  const navigate = useNavigate();
  const uploadDocument = useUploadDocument();
  const quotaQuery = useQuota();
  const [progress, setProgress] = useState<UploadProgress | null>(null);
  const [errorKey, setErrorKey] = useState<TranslationKey | null>(null);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const processingRef = useRef(false);
  const busyRef = useRef(false);
  // `A02`: los callbacks del XHR sobreviven al desmontaje del consumidor. Este
  // ref impide programar el ticker o actualizar estado tras el cleanup.
  const mountedRef = useRef(true);

  const stopTicker = useCallback(() => {
    if (timerRef.current !== null) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
  }, []);

  // Limpieza obligatoria al desmontar (navegación, cierre de la vista, etc.).
  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
      stopTicker();
    };
  }, [stopTicker]);

  const startTicker = useCallback(() => {
    // `A02`: nunca arrancar ni mantener un intervalo si la vista ya no existe.
    if (!mountedRef.current) {
      return;
    }
    stopTicker();
    // Avance suave y determinista: +3, +2, +3, +2… hasta 92.
    let increment = 3;
    timerRef.current = setInterval(() => {
      if (!mountedRef.current) {
        stopTicker();
        return;
      }
      const step = increment;
      increment = increment === 3 ? 2 : 3;
      setProgress((current) => {
        if (!current || current.phase !== "processing") {
          return current;
        }
        return { ...current, percent: Math.min(PROCESSING_END, current.percent + step) };
      });
    }, PROCESSING_TICK_MS);
  }, [stopTicker]);

  const clearError = useCallback(() => {
    setErrorKey(null);
  }, []);

  const upload = useCallback(
    async (file: File): Promise<void> => {
      setErrorKey(null);

      // `CA-02`: validación local idéntica a `DropZone`; sin petición si falla.
      if (!isAllowedExtension(file.name)) {
        setErrorKey("upload.error.extension");
        return;
      }
      const quota = quotaQuery.data;
      const quotaMb = quota && quota.quota_mb > 0 ? quota.quota_mb : DEFAULT_QUOTA_MB;
      const usedMb = quota ? quota.used_mb : 0;
      const validation = validateUpload(file, usedMb, quotaMb);
      if (!validation.ok) {
        setErrorKey(
          validation.reason === "file_too_large"
            ? "upload.error.tooLarge"
            : "upload.error.quotaExceeded",
        );
        return;
      }

      if (busyRef.current) {
        return;
      }
      busyRef.current = true;
      processingRef.current = false;
      // Solo el nombre saneado: nunca componentes de ruta del sistema.
      const fileName = safeDisplayName(file.name) || file.name;
      setProgress({ percent: 0, phase: "uploading", fileName });

      try {
        const detail = await uploadDocument.mutateAsync({
          file,
          // Campo legacy que el backend ignora: la clasificación es automática.
          profile_id: "auto",
          title: file.name,
          onProgress: (event: ProgressEvent) => {
            // `A02`: el XHR puede seguir emitiendo después del desmontaje.
            if (!mountedRef.current) {
              return;
            }
            if (event.phase === "uploading") {
              if (processingRef.current) {
                return;
              }
              const mapped = Math.min(
                UPLOAD_PHASE_END,
                Math.round((event.percent / 100) * UPLOAD_PHASE_END),
              );
              setProgress((current) => {
                if (!current || current.phase !== "uploading") {
                  return current;
                }
                return {
                  ...current,
                  percent: Math.max(current.percent, mapped),
                  fileName,
                };
              });
              return;
            }
            // Primer evento `processing`: el archivo ya se envió y el servidor
            // ejecuta el OCR. El avance pasa a ser suave y temporizado.
            if (processingRef.current) {
              return;
            }
            processingRef.current = true;
            startTicker();
            setProgress({
              percent: Math.max(PROCESSING_START, UPLOAD_PHASE_END),
              phase: "processing",
              fileName,
            });
          },
        });

        stopTicker();
        // El 100 % se commitea de forma síncrona y el siguiente frame lo pinta
        // antes de abandonar la ruta hacia el visor. Si la vista ya se
        // desmontó (`A02`) no se actualiza estado.
        if (mountedRef.current) {
          flushSync(() => {
            setProgress({ percent: 100, phase: "completed", fileName });
          });
          await nextPaintFrame();
        }
        void navigate(`/documents/${encodeURIComponent(detail.id)}`);
        if (mountedRef.current) {
          setProgress(null);
        }
      } catch (error) {
        stopTicker();
        if (
          error instanceof ApiError &&
          error.status === 422 &&
          error.code === "UNREADABLE_RECEIPT"
        ) {
          // Decisión `IMP8-T01`: el rechazo legible es terminal, así que también
          // se pinta al 100 % antes de abrir `/unreadable-review` con el `File`
          // en memoria (no se guarda en BD).
          if (mountedRef.current) {
            flushSync(() => {
              setProgress({ percent: 100, phase: "completed", fileName });
            });
            await nextPaintFrame();
          }
          const key = storeUnreadableFile(file);
          void navigate(`/unreadable-review?file=${encodeURIComponent(key)}`);
          if (mountedRef.current) {
            setProgress(null);
          }
          return;
        }
        if (mountedRef.current) {
          setProgress(null);
          // Clave i18n estable: `NOT_A_RECEIPT`, `415`, etc. Nunca `str(exc)`.
          setErrorKey(uploadErrorKey(error));
        }
      } finally {
        busyRef.current = false;
      }
    },
    [navigate, quotaQuery.data, startTicker, stopTicker, uploadDocument],
  );

  return { progress, errorKey, clearError, upload };
}
