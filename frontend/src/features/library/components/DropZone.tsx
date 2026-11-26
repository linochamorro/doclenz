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
  const [multiFile, setMultiFile] = useState<{ count: number; name: string } | null>(null);
  const blocked = quotaLevel(usedMb, quotaMb) === "blocked";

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
    const files = event.dataTransfer.files ?? [];
    if (disabled || blocked) {
      return;
    }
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
      {multiFile ? (
        <p className="form-notice" role="alert">
          {t("library.upload.multiFileNotice", { count: multiFile.count, name: multiFile.name })}
        </p>
      ) : null}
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
