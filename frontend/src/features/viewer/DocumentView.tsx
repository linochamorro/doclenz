/**
 * IMP4-T02 + IMP5-T02 — Visor de comprobantes.
 *
 * `A01`: la vista previa se auto-carga al llegar el detalle (sin clic) con
 * `AbortController` y revocación de `ObjectURL`; el placeholder de error solo
 * aparece cuando la petición falla. `A02`/`B04`: `?page=` va en la ruta de
 * `/preview` y solo se pide en la pestaña Imagen. `M01`: Imagen (archivo) y
 * Texto OCR (fragmentos) son paneles excluyentes con un único selector de
 * página. `A05`: `?page`/`?chunk` abren la página citada y enfocan el
 * fragmento. `M06`: cambiar de documento reinicia todo el estado del visor.
 * `IMP11-T01`: drag-to-pan con zoom > 100 %, botón único `Guardar` en el lote
 * y fecha de carga (`created_at`) en la cabecera.
 * Dirección A · Mesa de trabajo Navy · cero gradientes.
 */

import { useEffect, useMemo, useRef, useState, type PointerEvent as ReactPointerEvent } from "react";
import {
  useLocation,
  useNavigate,
  useSearchParams,
  type NavigateFunction,
} from "react-router-dom";

import { useFocusTrap } from "../../shared/a11y/useFocusTrap";
import { ApiError, requestBlob, saveBlobAs, sanitizeFilename } from "../../shared/api/client";
import { endpoints } from "../../shared/api/endpoints";
import {
  useDeleteDocument,
  useDocument,
  useUpdateDocumentFields,
  keys,
} from "../../shared/api/hooks";
import { useQueryClient } from "@tanstack/react-query";
import type { DocumentDetail } from "../../shared/api/v1-planned-types";
import { canDeleteDocument } from "../../shared/domain/rbac";
import { useI18n } from "../../shared/i18n/I18nProvider";
import type { TranslationKey } from "../../shared/i18n/dictionaries";
import { BackButton, goBackOrFallback } from "../../shared/ui/BackButton";
import { formatUploadedAt } from "../../shared/ui/timestamp";
import { useAuth } from "../auth/AuthProvider";
import { markBatchItemEdited } from "../library/importReviewBatch";
import { normalizeReceipt } from "../receipts/receiptModel";
import { loadSearchRestore } from "../search/searchState";
import { ReceiptEditor } from "./ReceiptEditor";

interface HistoryEntry {
  field?: string;
  changed_by: string;
  changed_at: string;
}

/**
 * Chunks reales de OCR que el backend incluye en `DocumentDetailResponse`.
 * `v1-planned-types.DocumentDetail` todavía no los reexporta, por lo que el
 * visor los acepta de forma opcional y cae al texto de la página si faltan.
 */
interface DetailChunk {
  page_number: number;
  chunk_index: number;
  content: string;
  char_start: number;
  char_end: number;
}type DetailWithHistory = DocumentDetail & {
  history?: HistoryEntry[];
  chunks?: DetailChunk[];
};

/**
 * `IMP10-T02` (`CA-01`): zoom de la pestaña Imagen en pasos de 25 %, de 50 a
 * 300 %, con 100 % como encaje normal.
 */
const ZOOM_MIN = 50;
const ZOOM_MAX = 300;
const ZOOM_STEP = 25;
const ZOOM_DEFAULT = 100;

/** Convierte un parámetro de URL en entero positivo (1-based); inválido → null. */
function parsePositiveInt(value: string | null): number | null {
  if (value === null || !/^\d+$/.test(value)) {
    return null;
  }
  const parsed = Number(value);
  return parsed > 0 ? parsed : null;
}

/** Igual que {@link parsePositiveInt} pero admite `0` (chunk_index del backend). */
function parseNonNegativeInt(value: string | null): number | null {
  if (value === null || !/^\d+$/.test(value)) {
    return null;
  }
  return Number(value);
}

/**
 * Compone la ruta de vista previa con `?page=`. Tolera la firma `(id)` previa
 * mientras el contrato `documentPreview(id, page)` se actualiza y nunca
 * duplica el parámetro si la ruta ya lo incluye.
 */
function previewPath(id: string, page: number): string {
  const build = endpoints.documentPreview as (documentId: string, pageNumber?: number) => string;
  const path = build(id, page);
  if (/[?&]page=/.test(path)) {
    return path;
  }
  return `${path}${path.includes("?") ? "&" : "?"}page=${page}`;
}

export interface DocumentViewProps {
  /** El contenedor de ruta inyecta el id; también permite uso embebido en pruebas. */
  documentId?: string;
}

export function DocumentView({ documentId }: DocumentViewProps) {
  const { t } = useI18n();
  const { user } = useAuth();
  const id = documentId ?? "";
  // useNavigate requiere Router; en pruebas sin MemoryRouter se usa un no-op.
  let navigate: NavigateFunction = () => {};
  try {
    navigate = useNavigate();
  } catch {
    // Sin Router: navegación no disponible.
  }
  let locationKey = "default";
  try {
    locationKey = useLocation().key;
  } catch {
    // Sin Router: se asume entrada directa (fallback contextual).
  }

  const documentQuery = useDocument(id);
  const updateFields = useUpdateDocumentFields(id);
  const deleteDocument = useDeleteDocument();
  const queryClient = useQueryClient();

  const detail = documentQuery.data as DetailWithHistory | undefined;
  const receipt = detail ? normalizeReceipt(detail) : null;
  const reviewStatus = detail?.review_status;
  const isDraft = reviewStatus === "draft";
  const isConfirmed = reviewStatus === "confirmed";
  // Los documentos legacy (sin review_status) se tratan como confirmados pero editables.
  const isLegacy = reviewStatus === undefined;

  const [searchParams] = useSearchParams();
  /** `A05`: la cita enlaza `?page` (1-based) y `?chunk` (índice 0-based del backend). */
  const requestedPage = parsePositiveInt(searchParams.get("page"));
  const requestedChunk = parseNonNegativeInt(searchParams.get("chunk"));
  /** `CA-04`: «Revisar» desde `/import-review` conserva el lote vivo. */
  const fromImportReview = searchParams.get("from") === "import-review";
  /** Pie: destino explícito a Biblioteca o al lote. */
  const footerTarget = fromImportReview ? "/import-review" : "/library";
  /**
   * `IMP13-T02` Loop 1 (`H-01`): si Búsqueda dejó marcada una restauración,
   * «← Atrás» debe volver a `/search` (no a Biblioteca). El lote siempre manda.
   */
  const searchRestorePending = !fromImportReview && loadSearchRestore() !== null;
  const headerFallback = fromImportReview
    ? "/import-review"
    : searchRestorePending
      ? "/search"
      : "/library";
  const backArrowKey: TranslationKey = fromImportReview
    ? "viewer.backToBatchReviewArrow"
    : "viewer.backToLibraryArrow";

  const [selectedPage, setSelectedPage] = useState(requestedPage ?? 1);
  // `CA-01`: nivel de zoom vigente de la imagen (50..300, pasos de 25).
  const [zoom, setZoom] = useState(ZOOM_DEFAULT);
  // `CA-01` (`IMP11`): arrastre de la imagen ampliada con el botón primario.
  const [dragging, setDragging] = useState(false);
  const panRef = useRef<{
    pointerId: number;
    startX: number;
    startY: number;
    startLeft: number;
    startTop: number;
  } | null>(null);
  const [fieldValues, setFieldValues] = useState<Record<string, string>>({});
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [leaveOpen, setLeaveOpen] = useState(false);
  /** `IMP13-T02` (`CA-05`): si el diálogo salió de «← Atrás» o del pie. */
  const [leaveIntent, setLeaveIntent] = useState<"back" | "library">("library");
  const [deleteError, setDeleteError] = useState<TranslationKey | null>(null);
  const [saved, setSaved] = useState(false);
  const [saveError, setSaveError] = useState<TranslationKey | null>(null);
  /**
   * `CA-02` (`IMP16-T01`): resultado del reemplazo de duplicado a nivel de
   * visor; sobrevive al refresco del detalle para mostrar el mensaje.
   */
  const [duplicateOutcome, setDuplicateOutcome] = useState<
    "replaced" | "replaceError" | null
  >(null);
  const [downloading, setDownloading] = useState(false);
  const [downloadError, setDownloadError] = useState<TranslationKey | null>(null);
  // `detail` es `undefined` mientras la consulta está pendiente, por lo que
  // inicializar `editMode` con `isLegacy || isDraft` en el primer render
  // dejaría un documento confirmado bloqueado en modo edición para siempre
  // (`useState` no se reinicia al llegar los datos). Se sincroniza tras llegar `detail`.
  const [editMode, setEditMode] = useState(false);
  /**
   * `IMP10-T02` Loop 2: el modo de edición solo se sincroniza al entrar en un
   * documento/página concreto. Un refetch del mismo `detail` (invalidación de
   * React Query tras guardar o re-extraer) no debe expulsar al usuario de la
   * edición ni ocultar la confirmación de «Re-extraer datos».
   */
  const editModeSyncRef = useRef<string | null>(null);
  /** Documento + cita vigentes; identifica una entrada nueva, no un refetch. */
  const editModeSyncKey = `${id}|${requestedPage ?? ""}|${requestedChunk ?? ""}`;
  const [viewMode, setViewMode] = useState<"image" | "text">(
    requestedChunk !== null ? "text" : "image",
  );
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [previewError, setPreviewError] = useState<TranslationKey | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);
  const dialogRef = useRef<HTMLDivElement>(null);
  const leaveDialogRef = useRef<HTMLDivElement>(null);
  const objectUrlRef = useRef<string | null>(null);
  const previewAbortRef = useRef<AbortController | null>(null);
  const chunkFocusRef = useRef<HTMLLIElement | null>(null);

  /** Fragmentos visibles: chunks reales del detalle o párrafos como respaldo. */
  const chunkEntries = useMemo(() => {
    if (!detail) {
      return [];
    }
    const page =
      detail.pages.find((candidate) => candidate.page_number === selectedPage) ??
      detail.pages[0];
    if (!page) {
      return [];
    }
    const realChunks = detail.chunks ?? [];
    if (realChunks.length > 0) {
      return realChunks
        .filter((chunk) => chunk.page_number === page.page_number)
        .slice()
        .sort((left, right) => left.chunk_index - right.chunk_index)
        .map((chunk) => ({
          key: `${chunk.page_number}-${chunk.chunk_index}`,
          index: chunk.chunk_index,
          text: chunk.content,
        }));
    }
    return page.text
      .split(/\n\s*\n/)
      .map((chunk) => chunk.trim())
      .filter((chunk) => chunk !== "")
      .map((text, index) => ({ key: `${page.page_number}-${index}`, index, text }));
  }, [detail, selectedPage]);

  // `M06`: al cambiar de documento no debe quedar nada del anterior (preview,
  // página, pestaña, edición, errores). Se aborta la petición en vuelo y se
  // revoca el `ObjectURL` vigente antes de reiniciar el estado.
  useEffect(() => {
    previewAbortRef.current?.abort();
    previewAbortRef.current = null;
    if (objectUrlRef.current) {
      URL.revokeObjectURL(objectUrlRef.current);
      objectUrlRef.current = null;
    }
    setPreviewUrl(null);
    setPreviewLoading(false);
    setPreviewError(null);
    setSelectedPage(requestedPage ?? 1);
    setZoom(ZOOM_DEFAULT);
    panRef.current = null;
    setDragging(false);
    setViewMode(requestedChunk !== null ? "text" : "image");
    setEditMode(false);
    setFieldValues({});
    setConfirmOpen(false);
    setLeaveOpen(false);
    setDeleteError(null);
    setSaved(false);
    setSaveError(null);
    setDuplicateOutcome(null);
    setDownloadError(null);
  }, [id, requestedPage, requestedChunk]);

  useEffect(() => {
    if (!detail) {
      return;
    }
    setFieldValues(
      Object.fromEntries(detail.fields.map((field) => [field.name, field.value])),
    );    setSelectedPage((current) => {
      const pages = detail.pages;
      if (requestedPage !== null && pages.some((page) => page.page_number === requestedPage)) {
        return requestedPage;
      }
      if (pages.some((page) => page.page_number === current)) {
        return current;
      }
      return pages[0]?.page_number ?? 1;
    });
    // `IMP10-T02` Loop 2: solo se sincroniza al entrar en el documento/cita;
    // un refetch con el mismo detalle conserva el modo de edición vigente.
    if (editModeSyncRef.current !== editModeSyncKey) {
      editModeSyncRef.current = editModeSyncKey;
      setEditMode(isLegacy || isDraft);
    }
  }, [detail, requestedPage, isLegacy, isDraft, editModeSyncKey]);

  // `CA-01`: cambiar de documento o de página (PDF multipágina) vuelve a 100 %.
  useEffect(() => {
    setZoom(ZOOM_DEFAULT);
  }, [id, selectedPage]);

  // `CA-01` (`IMP11`): si el zoom baja a 100 % no puede quedar un arrastre vivo.
  useEffect(() => {
    if (zoom <= ZOOM_DEFAULT && panRef.current !== null) {
      panRef.current = null;
      setDragging(false);
    }
  }, [zoom]);

  useFocusTrap({
    active: confirmOpen,
    containerRef: dialogRef,
    onClose: () => setConfirmOpen(false),
    initialFocus: "container",
  });

  useFocusTrap({
    active: leaveOpen,
    containerRef: leaveDialogRef,
    onClose: () => setLeaveOpen(false),
    initialFocus: "container",
  });

  /**
   * `A01`/`A02`/`B04`: carga la vista previa al llegar el detalle, al cambiar
   * de página y al volver a la pestaña Imagen. En Texto OCR no se pide.
   */
  useEffect(() => {
    if (!detail || viewMode !== "image") {
      return;
    }
    const controller = new AbortController();
    previewAbortRef.current?.abort();
    previewAbortRef.current = controller;
    if (objectUrlRef.current) {
      URL.revokeObjectURL(objectUrlRef.current);
      objectUrlRef.current = null;
    }
    setPreviewUrl(null);
    setPreviewError(null);
    setPreviewLoading(true);
    void (async () => {
      try {
        const { blob } = await requestBlob(previewPath(id, selectedPage), controller.signal);
        if (controller.signal.aborted) {
          return;
        }
        const url = URL.createObjectURL(blob);
        objectUrlRef.current = url;
        setPreviewUrl(url);
      } catch (error) {
        if (controller.signal.aborted) {
          return;
        }
        setPreviewError(
          error instanceof ApiError && error.status === 401
            ? "viewer.download.expired"
            : "viewer.download.error",
        );
      } finally {
        if (!controller.signal.aborted) {
          setPreviewLoading(false);
        }
        if (previewAbortRef.current === controller) {
          previewAbortRef.current = null;
        }
      }
    })();
    return () => {
      controller.abort();
    };
  }, [detail, id, selectedPage, viewMode]);

  useEffect(() => {
    return () => {
      previewAbortRef.current?.abort();
      if (objectUrlRef.current) {
        URL.revokeObjectURL(objectUrlRef.current);
        objectUrlRef.current = null;
      }
    };
  }, []);

  // `A05`: enfoca el fragmento citado cuando la página y la pestaña ya lo muestran.
  useEffect(() => {
    if (requestedChunk === null || viewMode !== "text") {
      return;
    }
    chunkFocusRef.current?.focus();
  }, [requestedChunk, viewMode, selectedPage, chunkEntries]);

  if (documentQuery.isPending) {
    return (
      <section className="view">
        <p className="state-loading" role="status">
          {t("common.loading")}
        </p>
      </section>
    );
  }

  if (documentQuery.isError || !detail) {
    return (
      <section className="view">
        <div className="empty-state" role="alert">
          <h2>{t("viewer.notfound")}</h2>
        </div>
      </section>
    );
  }

  const pageCount = detail.page_count ?? detail.pages.length;
  const canDelete = canDeleteDocument(user, detail);
  const uploadedAt = formatUploadedAt(detail.created_at);
  const receiptSyncKey = detail.receipt ? JSON.stringify(detail.receipt) : "";
  const hasWarnings = detail.receipt ? detail.receipt.validation_warnings_json?.length ?? 0 : 0;
  const canEdit = isDraft || isLegacy || editMode;

  /**
   * `CA-01`: acerca/aleja en pasos de 25 % sin salir de 50..300.
   */
  function changeZoom(delta: number) {
    setZoom((current) => Math.min(ZOOM_MAX, Math.max(ZOOM_MIN, current + delta)));
  }

  /** `CA-01` (`IMP11`): solo se puede arrastrar por encima del encaje normal. */
  const canPan = zoom > ZOOM_DEFAULT;

  /**
   * `CA-01` (`IMP11`): inicia el arrastre con el botón primario. Con
   * `zoom <= 100` no se intercepta nada (el scroll normal sigue intacto).
   */
  function handlePanStart(event: ReactPointerEvent<HTMLDivElement>) {
    if (!canPan || event.button !== 0 || event.pointerType === "touch") {
      return;
    }
    const container = event.currentTarget;
    event.preventDefault();
    try {
      container.setPointerCapture(event.pointerId);
    } catch {
      // Navegadores sin captura de puntero: el arrastre sigue por eventos.
    }
    panRef.current = {
      pointerId: event.pointerId,
      startX: event.clientX,
      startY: event.clientY,
      startLeft: container.scrollLeft,
      startTop: container.scrollTop,
    };
    setDragging(true);
  }

  /**
   * `CA-01`: arrastrar a la derecha/abajo desplaza el contenido en ese mismo
   * sentido; por tanto el scroll disminuye (`startLeft - delta`).
   */
  function handlePanMove(event: ReactPointerEvent<HTMLDivElement>) {
    const pan = panRef.current;
    if (!pan || pan.pointerId !== event.pointerId) {
      return;
    }
    event.preventDefault();
    const container = event.currentTarget;
    container.scrollLeft = pan.startLeft - (event.clientX - pan.startX);
    container.scrollTop = pan.startTop - (event.clientY - pan.startY);
  }

  /** `CA-01`: `pointerup` y `pointercancel` cierran el mismo estado de arrastre. */
  function handlePanEnd(event: ReactPointerEvent<HTMLDivElement>) {
    const pan = panRef.current;
    if (!pan || pan.pointerId !== event.pointerId) {
      return;
    }
    const container = event.currentTarget;
    try {
      if (container.hasPointerCapture(event.pointerId)) {
        container.releasePointerCapture(event.pointerId);
      }
    } catch {
      // La captura ya no existe: no hay nada que liberar.
    }
    panRef.current = null;
    setDragging(false);
  }

  /**
   * `CA-05` (`IMP13-T02`): «← Atrás» vuelve a la página anterior real; si la
   * entrada fue directa, cae a `/search` cuando hay restauración pendiente o
   * al destino contextual (Biblioteca o lote).
   */
  function performBack() {
    goBackOrFallback(navigate, locationKey, headerFallback);
  }

  function requestHeaderBack() {
    if (canEdit) {
      setLeaveIntent("back");
      setLeaveOpen(true);
      return;
    }
    performBack();
  }

  /**
   * `CA-01`: regreso explícito a la Biblioteca/lote. En edición nunca se
   * descarta el trabajo sin confirmación: se respeta el flujo Guardar/Cancelar.
   */
  function handleBackToLibrary() {
    if (canEdit) {
      setLeaveIntent("library");
      setLeaveOpen(true);
      return;
    }
    void navigate(footerTarget);
  }

  function confirmLeave() {
    setLeaveOpen(false);
    if (leaveIntent === "back") {
      performBack();
      return;
    }
    void navigate(footerTarget);
  }

  async function handleDownload() {
    setDownloading(true);
    setDownloadError(null);
    try {
      const { blob, filename } = await requestBlob(endpoints.documentDownload(id));
      saveBlobAs(blob, filename ?? sanitizeFilename(detail?.title ?? "document"));
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        setDownloadError("viewer.download.expired");
      } else if (error instanceof ApiError && error.status === 403) {
        setDownloadError("viewer.download.forbidden");
      } else {
        setDownloadError("viewer.download.error");
      }
    } finally {
      setDownloading(false);
    }
  }

  async function saveFields() {
    setSaved(false);
    setSaveError(null);
    try {
      await updateFields.mutateAsync({
        fields: Object.entries(fieldValues).map(([name, value]) => ({ name, value })),
      });
      // Invalidar explícitamente la consulta del documento tras guardar campos.
      void queryClient.invalidateQueries({ queryKey: keys.document(id) });
      setSaved(true);
    } catch {
      setSaveError("state.error.title");
    }
  }

  function handleDelete() {
    setDeleteError(null);
    setConfirmOpen(true);
  }

  async function handleConfirmDelete() {
    setDeleteError(null);
    try {
      await deleteDocument.mutateAsync(id);
      setConfirmOpen(false);
      // `CA-04`: al borrar un borrador abierto desde el lote se vuelve al
      // lote; la revisión reconcilia el 404 del documento eliminado.
      void navigate(footerTarget);
    } catch (error) {
      // FIX-02 (`D05`): el rechazo del backend nunca se propaga como promesa
      // sin manejar; el diálogo se cierra y se explica la causa.
      setConfirmOpen(false);
      setDeleteError(
        error instanceof ApiError && error.status === 403
          ? "viewer.delete.forbidden"
          : "viewer.delete.error",
      );
    }
  }

  return (
    <section className="view">
      <header className="view-header document-header">
        <div>
          <h1>{detail.title}</h1>
          <p className="view-subtitle">{t("viewer.title")}</p>
          {uploadedAt ? (
            <p className="view-meta" data-testid="viewer-uploaded-at">
              <time dateTime={detail.created_at}>
                {t("viewer.uploadedAt", { date: uploadedAt })}
              </time>
            </p>
          ) : null}
          {isDraft ? (
            <div className={`status-banner status-banner-${hasWarnings > 0 ? "warnings" : "success"}`}>
              {hasWarnings > 0
                ? t("viewer.draft.banner.warnings")
                : t("viewer.draft.banner.success")}
            </div>
          ) : null}
          {duplicateOutcome === "replaced" ? (
            <p
              className="form-success"
              role="status"
              data-testid="viewer-duplicate-replaced"
            >
              {t("viewer.duplicates.replaced")}
            </p>
          ) : null}
          {duplicateOutcome === "replaceError" ? (
            <p className="form-error" role="alert" data-testid="viewer-duplicate-error">
              {t("viewer.duplicates.replaceError")}
            </p>
          ) : null}
        </div>
        <div className="document-actions">
          <BackButton
            fallback={headerFallback}
            onBack={requestHeaderBack}
            testId="viewer-back"
          />
          {!isDraft && (
            <>
              <button
                className="button-secondary"
                type="button"
                disabled={downloading}
                aria-busy={downloading}
                onClick={() => {
                  void handleDownload();
                }}
              >
                {downloading ? t("viewer.downloading") : t("viewer.download")}
              </button>
              {downloadError ? (
                <span className="form-error" role="alert">
                  {t(downloadError)}
                </span>
              ) : null}
              {receipt === null && isConfirmed && !editMode ? (
                <button
                  className="button-secondary"
                  type="button"
                  onClick={() => setEditMode(true)}
                >
                  {t("common.edit")}
                </button>
              ) : null}
            </>
          )}
          {!receipt && !isDraft && canDelete ? (
            <button
              className="button-danger"
              type="button"
              onClick={handleDelete}
            >
              {t("common.delete")}
            </button>
          ) : null}
          {deleteError ? (
            <span className="form-error" role="alert">
              {t(deleteError)}
            </span>
          ) : null}
        </div>
      </header>

      <div className="viewer-grid">
        {/* Columna izquierda: pestaña Imagen (archivo) o Texto OCR (fragmentos) */}
        <section className="viewer-pages" aria-label={t("viewer.pages")}>
          <div className="viewer-tabs" role="tablist" aria-label={t("viewer.title")}>
            <button
              role="tab"
              id="viewer-tab-image"
              aria-controls="viewer-panel-image"
              aria-selected={viewMode === "image"}
              tabIndex={viewMode === "image" ? 0 : -1}
              onClick={() => setViewMode("image")}
            >
              {t("viewer.mode.image")}
            </button>
            <button
              role="tab"
              id="viewer-tab-text"
              aria-controls="viewer-panel-text"
              aria-selected={viewMode === "text"}
              tabIndex={viewMode === "text" ? 0 : -1}
              onClick={() => setViewMode("text")}
            >
              {t("viewer.mode.text")}
            </button>
          </div>

          {viewMode === "image" ? (
            <>
              {/* `CA-01`: barra compacta de zoom sobre el visor de imagen. */}
              <div
                className="viewer-zoom"
                data-testid="viewer-zoom-controls"
                role="group"
                aria-label={t("viewer.zoom.label")}
              >
                <button
                  type="button"
                  className="button-secondary button-compact"
                  data-testid="viewer-zoom-out"
                  aria-label={t("viewer.zoom.out")}
                  disabled={zoom <= ZOOM_MIN}
                  onClick={() => changeZoom(-ZOOM_STEP)}
                >
                  −
                </button>
                <span
                  className="viewer-zoom-level"
                  data-testid="viewer-zoom-level"
                  aria-live="polite"
                  aria-atomic="true"
                >
                  {zoom} %
                </span>
                <button
                  type="button"
                  className="button-secondary button-compact"
                  data-testid="viewer-zoom-in"
                  aria-label={t("viewer.zoom.in")}
                  disabled={zoom >= ZOOM_MAX}
                  onClick={() => changeZoom(ZOOM_STEP)}
                >
                  +
                </button>
                <button
                  type="button"
                  className="button-secondary button-compact"
                  data-testid="viewer-zoom-reset"
                  aria-label={t("viewer.zoom.resetAria")}
                  disabled={zoom === ZOOM_DEFAULT}
                  onClick={() => setZoom(ZOOM_DEFAULT)}
                >
                  {t("viewer.zoom.reset")}
                </button>
              </div>
              <div
                className="image-container"
                id="viewer-panel-image"
                role="tabpanel"
                aria-labelledby="viewer-tab-image"
                aria-busy={previewLoading || undefined}
                data-testid="viewer-image-container"
                data-can-pan={canPan ? "true" : "false"}
                data-dragging={dragging ? "true" : "false"}
                onPointerDown={handlePanStart}
                onPointerMove={handlePanMove}
                onPointerUp={handlePanEnd}
                onPointerCancel={handlePanEnd}
              >
                {previewError ? (
                  <p className="image-placeholder image-placeholder-error" role="status">
                    {t(previewError)}
                  </p>
                ) : previewUrl ? (
                  <img
                    src={previewUrl}
                    alt={t("viewer.preview")}
                    draggable={false}
                    style={{
                      width: `${zoom}%`,
                      maxWidth: zoom > ZOOM_DEFAULT ? "none" : "100%",
                      maxHeight: zoom > ZOOM_DEFAULT ? "none" : "640px",
                    }}
                  />
                ) : (
                  <p className="image-placeholder" role="status">
                    {t("common.loading")}
                  </p>
                )}
              </div>
            </>
          ) : (
            <section
              className="ocr-panel"
              id="viewer-panel-text"
              role="tabpanel"
              aria-labelledby="viewer-tab-text"
            >
              <h3>{t("viewer.chunks")}</h3>
              {chunkEntries.length > 0 ? (
                <ol className="chunk-list">
                  {chunkEntries.map((chunk) => {
                    const highlighted = requestedChunk !== null && chunk.index === requestedChunk;
                    return (
                      <li
                        key={chunk.key}
                        className={highlighted ? "chunk chunk-highlight" : "chunk"}
                        tabIndex={highlighted ? -1 : undefined}
                        ref={highlighted ? chunkFocusRef : undefined}
                      >
                        {chunk.text}
                      </li>
                    );
                  })}
                </ol>
              ) : (
                <p className="cell-secondary">{t("viewer.chunks.empty")}</p>
              )}
            </section>
          )}

          {pageCount > 1 ? (
            <div className="page-selector" role="group" aria-label={t("viewer.pages")}>
              {detail.pages.map((candidate) => (
                <button
                  key={candidate.page_number}
                  type="button"
                  aria-current={candidate.page_number === selectedPage ? "page" : undefined}
                  onClick={() => setSelectedPage(candidate.page_number)}
                >
                  {t("viewer.page", { page: candidate.page_number })}
                </button>
              ))}
            </div>
          ) : null}
        </section>

        {/* Columna derecha: comprobante (edición o solo lectura) o campos legacy */}
        {receipt ? (
          <ReceiptEditor
            key={receiptSyncKey}
            source={detail}
            documentId={id}
            mode={isDraft || editMode ? "edit" : "read"}
            showActions={true}
            isDraft={isDraft}
            canDelete={canDeleteDocument(user, detail)}
            onEdit={() => setEditMode(true)}
            onCancel={() => setEditMode(false)}
            onDelete={handleDelete}
            onBackToLibrary={handleBackToLibrary}
            backToLibraryKey={fromImportReview ? backArrowKey : undefined}
            batchActions={fromImportReview}
            duplicateCheck={!fromImportReview && isDraft}
            onDuplicateResolved={(outcome) => {
              setDuplicateOutcome(outcome);
            }}
            onSaved={() => {
              void queryClient.invalidateQueries({ queryKey: keys.document(id) });
              setEditMode(false);
              // `CA-02` (`IMP11`): desde el lote el único «Guardar» conserva el
              // borrador, marca la fila como Editado y vuelve a la revisión;
              // la confirmación del lote pasa siempre por «Aceptar y guardar todo el lote».
              if (!fromImportReview) {
                return;
              }
              markBatchItemEdited(id);
              void navigate("/import-review");
            }}
          />
        ) : (
          <section className="panel viewer-fields" aria-label={t("viewer.fields")}>
            <h2>{t("viewer.fields")}</h2>
            <div className="field-list">
              {detail.fields.map((field, index) => (
                <div className="field" key={`${field.name}-${index}`}>
                  <label htmlFor={`field-${index}`}>{field.name}</label>
                  {canEdit ? (
                    <input
                      id={`field-${index}`}
                      value={fieldValues[field.name] ?? field.value}
                      onChange={(event) =>
                        setFieldValues((current) => ({
                          ...current,
                          [field.name]: event.target.value,
                        }))
                      }
                    />
                  ) : (
                    <span id={`field-${index}`} className="readonly-value" aria-readonly="true">
                      {fieldValues[field.name] ?? field.value}
                    </span>
                  )}
                </div>
              ))}
            </div>
            {canEdit ? (
              <div className="form-actions">
                <button
                  className="button-primary"
                  type="button"
                  disabled={updateFields.isPending}
                  onClick={() => {
                    void saveFields();
                  }}
                >
                  {t("viewer.fields.save")}
                </button>
                {saved ? (
                  <span className="inline-confirm" role="status">
                    {t("viewer.fields.saved")}
                  </span>
                ) : null}
                {saveError ? (
                  <span className="form-error" role="alert">
                    {t(saveError)}
                  </span>
                ) : null}
              </div>
            ) : null}

            <h3>{t("viewer.history")}</h3>
            {detail.history && detail.history.length > 0 ? (
              <ul className="history-list">
                {detail.history.map((entry, index) => (
                  <li key={`${entry.changed_at}-${index}`}>
                    {t("viewer.history.by", { who: entry.changed_by, when: entry.changed_at })}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="cell-secondary">{t("viewer.history.empty")}</p>
            )}
          </section>
        )}
      </div>

      {confirmOpen ? (
        <div className="dialog-backdrop">
          <div
            className="alertdialog"
            role="alertdialog"
            aria-modal="true"
            aria-labelledby="viewer-delete-title"
            aria-describedby="viewer-delete-description"
            tabIndex={-1}
            ref={dialogRef}
          >
            <h2 id="viewer-delete-title">{t("viewer.delete.title")}</h2>
            <p id="viewer-delete-description">{t("viewer.delete.description")}</p>
            <div className="form-actions">
              <button
                className="button-danger"
                type="button"
                onClick={() => {
                  void handleConfirmDelete();
                }}
              >
                {t("common.delete")}
              </button>
              <button
                className="button-secondary"
                type="button"
                onClick={() => setConfirmOpen(false)}
              >
                {t("common.cancel")}
              </button>
            </div>
          </div>
        </div>
      ) : null}

      {leaveOpen ? (
        <div className="dialog-backdrop">
          <div
            className="alertdialog"
            role="alertdialog"
            aria-modal="true"
            aria-labelledby="viewer-unsaved-title"
            aria-describedby="viewer-unsaved-description"
            tabIndex={-1}
            ref={leaveDialogRef}
          >
            <h2 id="viewer-unsaved-title">{t("viewer.unsaved.title")}</h2>
            <p id="viewer-unsaved-description">{t("viewer.unsaved.description")}</p>
            <div className="form-actions">
              <button
                className="button-primary"
                type="button"
                onClick={() => {
                  setLeaveOpen(false);
                  confirmLeave();
                }}
              >
                {t("viewer.unsaved.confirm")}
              </button>
              <button
                className="button-secondary"
                type="button"
                onClick={() => setLeaveOpen(false)}
              >
                {t("viewer.unsaved.keepEditing")}
              </button>
            </div>
          </div>
        </div>
      ) : null}
    </section>
  );
}
