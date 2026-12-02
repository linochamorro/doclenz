/** Zona de subida con arrastrar/soltar, botón de selección de archivo y barra de progreso real. */

import { useRef, useState, type ChangeEvent, type DragEvent } from "react";

import { quotaLevel, validateUpload } from "../../../shared/domain/quotas";
import { isAllowedExtension } from "../../../shared/domain/upload";
import { useI18n } from "../../../shared/i18n/I18nProvider";
import type { TranslationKey } from "../../../shared/i18n/dictionaries";

export interface DropZoneProps {
  usedMb: number;
  quotaMb: number;
  disabled?: boolean;
  /** Progreso de la subida en curso; cuando se omite no se muestra la barra. */
  progress?: { percent: number; phase: "uploading" | "processing" | "completed" } | null;
  onFile: (file: File) => void;
}

export function DropZone({
  usedMb,
  quotaMb,
  disabled = false,
  progress,
  onFile,
}: DropZoneProps) {
  const { t } = useI18n();
  const inputRef = useRef<HTMLInputElement>(null);
  const [errorKey, setErrorKey] = useState<TranslationKey | null>(null);
  const [dragging, setDragging] = useState(false);
  const [multiFile, setMultiFile] = useState<{ count: number; name: string } | null>(null);
  const blocked = quotaLevel(usedMb, quotaMb) === "blocked";
  const uploading = progress !== null;

  function accept(file: File) {
    setErrorKey(null);
    setMultiFile(null);
    if (!isAllowedExtension(file.name)) {
      setErrorKey("upload.error.extension");
      return;
    }
    const result = validateUpload(file, usedMb, quotaMb);
    if (!result.ok) {
      setErrorKey(
        result.reason === "file_too_large" ? "upload.error.tooLarge" : "upload.error.quotaExceeded",
      );
      return;
    }
    onFile(file);
  }

  function handleChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (file) {
      accept(file);
    }
    event.target.value = "";
  }

  function handleDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setDragging(false);
    if (disabled || blocked) {
      return;
    }
    const files = event.dataTransfer.files ?? [];
    if (files.length > 1) {
      const first = files[0];
      if (first) {
        accept(first);
      }
      // `accept()` reinicia el aviso multi-archivo; se vuelve a establecer
      // tras aceptar el primero para que la advertencia siga visible.
      setMultiFile({ count: files.length, name: first.name });
      return;
    }
    const file = files[0];
    if (file) {
      accept(file);
    }
  }

  return (
    <div
      className={`drop-zone${dragging ? " drop-zone-dragging" : ""}${blocked ? " drop-zone-disabled" : ""}${uploading ? " drop-zone-uploading" : ""}`}
      onDragOver={(event) => {
        event.preventDefault();
        if (!disabled && !blocked) {
          setDragging(true);
        }
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={handleDrop}
    >
      <strong>{t("library.upload.title")}</strong>
      <p className="drop-zone-hint">{t("library.upload.hint")}</p>
      {multiFile ? (
        <p className="form-notice" role="alert">
          {t("library.upload.multiFileNotice", { count: multiFile.count, name: multiFile.name })}
        </p>
      ) : null}
      <div className="drop-zone-controls">
        <button
          type="button"
          className="button-primary"
          disabled={disabled || blocked || uploading}
          aria-controls="dropzone-file-input"
          onClick={() => {
            inputRef.current?.click();
          }}
        >
          {t("library.upload.select")}
        </button>
        <input
          ref={inputRef}
          id="dropzone-file-input"
          type="file"
          accept="application/pdf,image/*"
          aria-label={t("library.upload.select")}
          hidden
          tabIndex={-1}
          disabled={disabled || blocked || uploading}
          onChange={handleChange}
        />
      </div>
      {progress ? (
        <div className="drop-zone-progress" role="region" aria-label={t("library.upload.progress")}>
          <progress
            role="progressbar"
            aria-valuenow={progress.percent}
            aria-valuemin={0}
            aria-valuemax={100}
            value={progress.percent}
            max={100}
          />
          <span className="drop-zone-progress-text">
            {progress.phase === "uploading"
              ? t("library.upload.uploading", { percent: String(progress.percent) })
              : t("library.upload.processing")}
          </span>
        </div>
      ) : null}
      {errorKey ? (
        <p className="form-error" role="alert">
          {t(errorKey)}
        </p>
      ) : null}
    </div>
  );
}
