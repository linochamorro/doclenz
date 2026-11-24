/** Zona de subida con arrastrar/soltar, selector de archivo y validación cliente. */

import { useState, type ChangeEvent, type DragEvent } from "react";

import { quotaLevel, validateUpload } from "../../../shared/domain/quotas";
import { isAllowedExtension } from "../../../shared/domain/upload";
import { useI18n } from "../../../shared/i18n/I18nProvider";
import type { TranslationKey } from "../../../shared/i18n/dictionaries";

export interface DropZoneProps {
  usedMb: number;
  quotaMb: number;
  disabled?: boolean;
  onFile: (file: File) => void;
}

export function DropZone({ usedMb, quotaMb, disabled = false, onFile }: DropZoneProps) {
  const { t } = useI18n();
  const [errorKey, setErrorKey] = useState<TranslationKey | null>(null);
  const [dragging, setDragging] = useState(false);
  const blocked = quotaLevel(usedMb, quotaMb) === "blocked";

  function accept(file: File) {
    setErrorKey(null);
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
    const file = event.dataTransfer.files?.[0];
    if (file && !disabled && !blocked) {
      accept(file);
    }
  }

  return (
    <div
      className={`drop-zone${dragging ? " drop-zone-dragging" : ""}${blocked ? " drop-zone-disabled" : ""}`}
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
      <input
        type="file"
        accept="application/pdf,image/*"
        aria-label={t("library.upload.select")}
        disabled={disabled || blocked}
        onChange={handleChange}
      />
      {errorKey ? (
        <p className="form-error" role="alert">
          {t(errorKey)}
        </p>
      ) : null}
    </div>
  );
}
