/**
 * Página de revisión de archivo ilegible (`/unreadable-review`, 1 segmento, P4).
 *
 * Recibe el `File` en memoria (clave de un solo uso en `?file=`) tras una
 * subida rechazada como `UNREADABLE_RECEIPT`. El archivo NO se guardó en BD.
 * Muestra la imagen local del documento original, una alerta clara en cabecera
 * y dos acciones: «Volver a cargar» (reintenta la misma subida como borrador)
 * y «Volver a Biblioteca».
 */

import { useEffect, useRef, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";

import { ApiError, ProgressEvent, storeUnreadableFile, takeUnreadableFile } from "../../shared/api/client";
import { useUploadDocument } from "../../shared/api/hooks";
import { uploadErrorKey } from "../receipts/receiptModel";
import { useI18n } from "../../shared/i18n/I18nProvider";
import type { TranslationKey } from "../../shared/i18n/dictionaries";
import { BackButton } from "../../shared/ui/BackButton";

export function UnreadableReviewView() {
  const { t } = useI18n();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const fileKey = searchParams.get("file");

  const [file, setFile] = useState<File | null>(null);
  const [objectUrl, setObjectUrl] = useState<string | null>(null);
  const [errorKey, setErrorKey] = useState<TranslationKey | null>(null);
  const [progress, setProgress] = useState<{
    percent: number;
    phase: "uploading" | "processing";
  } | null>(null);
  const upload = useUploadDocument();
  // La clave de `?file=` es de un solo uso: se cachea el `File` recuperado
  // para que una segunda ejecución del efecto (StrictMode en desarrollo)
  // pueda recrear un `ObjectURL` válido en lugar de marcar «archivo ausente».
  const recoveredRef = useRef<{ key: string; file: File } | null>(null);
  // Solo se revoca el último URL al desmontar: revocarlo en el cleanup de cada
  // ejecución invalidaba el `blob:` antes de que el `<img>` terminara de cargar.
  const latestUrlRef = useRef<string | null>(null);

  useEffect(() => {
    if (!fileKey) {
      setErrorKey("view.unreadableReview.missingFile");
      return;
    }
    let recovered = recoveredRef.current;
    if (!recovered || recovered.key !== fileKey) {
      const taken = takeUnreadableFile(fileKey);
      if (!taken) {
        setErrorKey("view.unreadableReview.missingFile");
        return;
      }
      recovered = { key: fileKey, file: taken };
      recoveredRef.current = recovered;
    }
    setFile(recovered.file);
    const url = URL.createObjectURL(recovered.file);
    latestUrlRef.current = url;
    setObjectUrl(url);
  }, [fileKey]);

  useEffect(
    () => () => {
      if (latestUrlRef.current) {
        URL.revokeObjectURL(latestUrlRef.current);
        latestUrlRef.current = null;
      }
    },
    [],
  );

  function handleReload() {
    if (!file) {
      return;
    }
    setErrorKey(null);
    setProgress({ percent: 0, phase: "uploading" });
    void upload
      .mutateAsync({
        file,
        profile_id: "auto",
        title: file.name,
        onProgress: (event: ProgressEvent) =>
          setProgress({ percent: event.percent, phase: event.phase }),
      } as unknown as Parameters<typeof upload.mutateAsync>[0])
      .then((detail) => {
        setProgress(null);
        // 201: navegar al visor de revisión del documento (borrador).
        void navigate(`/documents/${encodeURIComponent(detail.id)}`);
      })
      .catch((error: unknown) => {
        setProgress(null);
        if (error instanceof ApiError && error.status === 422 && error.code === "UNREADABLE_RECEIPT") {
          // Sigue siendo ilegible: conserva el `File` en memoria y se queda en
          // la misma vista de revisión.
          const key = storeUnreadableFile(file);
          void navigate(`/unreadable-review?file=${encodeURIComponent(key)}`);
          return;
        }
        setErrorKey(uploadErrorKey(error));
      });
  }

  function goToLibrary() {
    void navigate("/library");
  }

  return (
    <section className="view unreadable-review">
      <header className="view-header">
        <BackButton fallback="/library" testId="unreadable-review-back" />
        <div>
          <h1>{t("view.unreadableReview.title")}</h1>
          <p className="view-subtitle">{t("view.unreadableReview.subtitle")}</p>
        </div>
      </header>

      <div className="panel unreadable-panel">
        <div className="unreadable-alert" role="alert" aria-live="polite">
          {t("view.unreadableReview.alert")}
        </div>

        {file ? (
          <div className="unreadable-preview">
            <p className="cell-secondary">
              {t("view.unreadableReview.file")}:{" "}
              <span className="cell-monospace">{file.name}</span>
            </p>
            {objectUrl ? (
              <img
                src={objectUrl}
                alt=""
                className="unreadable-image"
                aria-label={t("view.unreadableReview.previewLabel", { name: file.name })}
              />
            ) : null}
          </div>
        ) : null}

        <div className="form-actions">
          <button
            type="button"
            className="button-primary"
            disabled={progress !== null}
            aria-busy={progress !== null}
            onClick={handleReload}
          >
            {progress ? (
              <>
                {t("library.uploading")} {progress.percent}%
              </>
            ) : (
              t("view.unreadableReview.button.reload")
            )}
          </button>
          <button type="button" className="button-secondary" onClick={goToLibrary}>
            {t("view.unreadableReview.button.backToLibrary")}
          </button>
        </div>

        {errorKey ? (
          <p className="form-error" role="alert">
            {t(errorKey)}
          </p>
        ) : null}
      </div>
    </section>
  );
}
