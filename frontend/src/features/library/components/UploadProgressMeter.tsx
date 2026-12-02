/**
 * IMP8-T01 · CA-02 — medidor compartido del progreso individual.
 *
 * Una sola implementación para Biblioteca (`DropZone`) e Inicio: barra
 * accesible (`role="progressbar"` + `aria-valuenow`), una única etiqueta viva
 * (`role="status"`, `aria-live="polite"`) y nombre de archivo saneado.
 * Las tres fases usan texto distinto para que el estado nunca parezca
 * congelado; `processing` añade un pulso plano (sin gradientes) por CSS.
 */

import { useI18n } from "../../../shared/i18n/I18nProvider";
import { safeDisplayName } from "../importFolder";

/** Valor mínimo que necesita el medidor (compatible con `UploadProgress`). */
export interface UploadProgressMeterValue {
  percent: number;
  phase: "uploading" | "processing" | "completed";
  fileName?: string;
}

export interface UploadProgressMeterProps {
  progress: UploadProgressMeterValue;
  /** Permite distinguir el medidor de Inicio del de Biblioteca en pruebas. */
  testId?: string;
}

export function UploadProgressMeter({
  progress,
  testId = "upload-progress",
}: UploadProgressMeterProps) {
  const { t } = useI18n();
  const { percent, phase } = progress;
  const name = progress.fileName ? safeDisplayName(progress.fileName) : "";

  let text: string;
  if (phase === "uploading") {
    text = name
      ? t("library.upload.uploading", { name, percent })
      : t("library.upload.uploadingNoName", { percent });
  } else if (phase === "processing") {
    text = name
      ? t("library.upload.processing", { name, percent })
      : t("library.upload.processingNoName", { percent });
  } else {
    text = name
      ? t("library.upload.completed", { name })
      : t("library.upload.completedNoName");
  }

  return (
    <div
      className={`drop-zone-progress upload-progress upload-progress-${phase}`}
      data-testid={testId}
    >
      <progress
        role="progressbar"
        aria-label={t("library.upload.progress")}
        aria-valuenow={percent}
        aria-valuemin={0}
        aria-valuemax={100}
        value={percent}
        max={100}
      />
      <span
        className="drop-zone-progress-text upload-progress-text"
        role="status"
        aria-live="polite"
      >
        {text}
      </span>
    </div>
  );
}
