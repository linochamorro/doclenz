/**
 * IMP-T03 + IMP4-T02 — ficha de «Datos del comprobante» en modo edición o
 * solo lectura. Guarda cabecera e ítems mediante `useUpdateReceipt(id)` y
 * expone callbacks para que el visor controle los botones de acción.
 * Dirección A · cero gradientes.
 */

import { useEffect, useRef, useState } from "react";
import { flushSync } from "react-dom";

import { useCheckDuplicates, useConfirmBatch, useReextractReceipt, useUpdateReceipt } from "../../shared/api/hooks";
import { useI18n } from "../../shared/i18n/I18nProvider";
import type { TranslationKey } from "../../shared/i18n/dictionaries";
import type { DuplicateCandidate, DuplicateMatch } from "../../shared/api/v1-planned-types";
import { nextPaintFrame } from "../../shared/ui/paint";
import { formatDateDMY, parseDateDMYToISO } from "../../shared/ui/dates";
import {
  formatMoney,
  normalizeReceipt,
  reextractErrorKey,
  toPatchPayload,
  warningTranslationKey,
  type ReceiptItemView,
  type ReceiptView,
} from "../receipts/receiptModel";

export type ReceiptEditorMode = "edit" | "read";

/**
 * `IMP10-T02` (`CA-02`): resultado del guardado desde el lote.
 * - `draft`: se conserva el borrador (`keep_draft=true`).
 * - `confirmed`: se confirma el comprobante (`keep_draft=false`).
 */
export type ReceiptSaveOutcome = "draft" | "confirmed";

export interface ReceiptEditorProps {
  /** Respuesta de detalle del documento; se admite `receipt` anidado o plano. */
  source: unknown;
  documentId: string;
  /** "edit" muestra inputs editables y botones de acción; "read" muestra texto plano sin inputs. */
  mode?: ReceiptEditorMode;
  /** Si es false, no se renderiza el bloque de acciones inferior (lo gestiona DocumentView). */
  showActions?: boolean;
  /** Indica si el documento es borrador (draft). */
  isDraft?: boolean;
  /** Indica si el usuario puede eliminar el documento. */
  canDelete?: boolean;
  onSave?: () => void;
  onCancel?: () => void;
  onEdit?: () => void;
  onDelete?: () => void;
  /** `IMP10-T02`: recibe si se guardó como borrador o confirmado. */
  onSaved?: (outcome: ReceiptSaveOutcome) => void;
  /** `CA-01`: regreso explícito a la Biblioteca junto a Editar/Eliminar. */
  onBackToLibrary?: () => void;
  /**
   * `IMP7-T02` (`CA-04`): clave i18n del botón inferior de regreso. Por defecto
   * conserva «Volver a Biblioteca»; desde el lote usa «Volver a Revisión de
   * lote». Si se informa, el borrador editable también muestra ese botón.
   */
  backToLibraryKey?: TranslationKey;
  /**
   * `IMP10-T02` (`CA-02`) + `IMP11-T01` (`CA-02`): modo de acciones del lote.
   * El único botón primario `Guardar` guarda el borrador con
   * `keep_draft=true`; la confirmación del lote completo se hace en
   * `/import-review` con «Aceptar y guardar todo el lote». Fuera del lote el guardado confirma.
   */
  batchActions?: boolean;
  /**
   * `IMP16-T01` (`CA-02`): activa la consulta de duplicados del borrador. El
   * visor solo lo habilita para `review_status === "draft"` abierto fuera del
   * lote (`sin ?from=import-review`).
   */
  duplicateCheck?: boolean;
  /**
   * `IMP16-T01` (`CA-02`): resultado del reemplazo a nivel de visor, para que
   * sobreviva al refresco del detalle y muestre la confirmación/error.
   */
  onDuplicateResolved?: (outcome: "replaced" | "replaceError") => void;
}

type TextFieldKey =
  | "series"
  | "correlative"
  | "issue_date"
  | "issue_time"
  | "due_date"
  | "currency"
  | "payment_method"
  | "issuer_ruc"
  | "issuer_name"
  | "issuer_address"
  | "customer_doc_type"
  | "customer_doc_number"
  | "customer_name"
  | "customer_address"
  | "subtotal"
  | "tax_igv"
  | "discount_amount"
  | "other_charges"
  | "total_amount";

interface FieldDef {
  key: TextFieldKey;
  label: TranslationKey;
  date?: boolean;
  /**
   * `CA-03` (`IMP8-T01`): metadatos de layout para que los textos largos no se
   * corten. `full` ocupa toda la fila; `twoThirds` ocupa 2/3 en ≥1024 px y la
   * fila completa en pantallas menores.
   */
  layout?: "full" | "twoThirds";
  /** `CA-03`: en edición usa `<textarea rows={2}>` y en lectura texto multilínea. */
  multiline?: boolean;
}

const HEADER_FIELDS: readonly FieldDef[] = [
  { key: "series", label: "receiptField.series" },
  { key: "correlative", label: "receiptField.correlative" },
  { key: "issue_date", label: "receiptField.issue_date", date: true },
  { key: "issue_time", label: "receiptField.issue_time" },
  { key: "due_date", label: "receiptField.due_date", date: true },
  { key: "currency", label: "receiptField.currency" },
  { key: "payment_method", label: "receiptField.payment_method" },
];

const ISSUER_FIELDS: readonly FieldDef[] = [
  { key: "issuer_ruc", label: "receiptField.issuer_ruc" },
  { key: "issuer_name", label: "receiptField.issuer_name", layout: "twoThirds" },
  {
    key: "issuer_address",
    label: "receiptField.issuer_address",
    layout: "full",
    multiline: true,
  },
];

const CUSTOMER_FIELDS: readonly FieldDef[] = [
  { key: "customer_doc_type", label: "receiptField.customer_doc_type" },
  { key: "customer_doc_number", label: "receiptField.customer_doc_number" },
  { key: "customer_name", label: "receiptField.customer_name", layout: "full" },
  {
    key: "customer_address",
    label: "receiptField.customer_address",
    layout: "full",
    multiline: true,
  },
];

const AMOUNT_FIELDS: readonly FieldDef[] = [
  { key: "subtotal", label: "receiptField.subtotal" },
  { key: "tax_igv", label: "receiptField.tax_igv" },
  { key: "discount_amount", label: "receiptField.discount_amount" },
  { key: "other_charges", label: "receiptField.other_charges" },
  { key: "total_amount", label: "receiptField.total_amount" },
];

/**
 * `CA-03`: la barra arranca en 10 %, sube suave hasta 92 % mientras el OCR
 * responde y se fija en 100 % (con `flushSync` + frame) antes de limpiarse.
 */
const REEXTRACT_START = 10;
const REEXTRACT_CAP = 92;
const REEXTRACT_STEP = 7;
const REEXTRACT_TICK_MS = 250;

/**
 * `IMP16-T01` (`CA-02`): la consulta de duplicados se agrupa mientras el
 * usuario escribe tipo/serie/correlativo (una sola petición por ráfaga).
 */
const DUPLICATE_CHECK_DELAY_MS = 200;

/**
 * FIX-07 (`U01`): validación local por campo antes del PATCH. El modelo admite
 * vacío (se envía como `null`), pero un importe informado debe ser un decimal
 * no negativo; se rechazan texto, signos y separadores no admitidos por el API.
 */
function validateAmount(value: string): TranslationKey | null {
  const text = value.trim();
  if (text === "") {
    return null;
  }
  if (!/^\d+(?:\.\d+)?$/.test(text)) {
    return "viewer.receipt.amountInvalid";
  }
  const numeric = Number(text);
  if (!Number.isFinite(numeric) || numeric < 0) {
    return "viewer.receipt.amountInvalid";
  }
  return null;
}

/**
 * `IMP19-T02` (`CA-03`): las fechas de emisión y vencimiento se editan y se
 * leen en `DD-MM-AAAA`. El formulario guarda ese formato y la conversión a ISO
 * ocurre solo al construir el PATCH; la BD/API nunca ven `DD-MM-AAAA`.
 */
function toEditorReceipt(source: unknown): ReceiptView | null {
  const normalized = normalizeReceipt(source);
  if (!normalized) {
    return null;
  }
  return {
    ...normalized,
    issue_date: formatDateDMY(normalized.issue_date) ?? "",
    due_date: formatDateDMY(normalized.due_date) ?? "",
  };
}

/** ISO para el PATCH: vacío → `null`; inválido → `null` (la validación lo bloquea). */
function dateToPatch(value: string): string | null {
  const iso = parseDateDMYToISO(value);
  return iso === null || iso === "" ? null : iso;
}

/** Payload del PATCH con las fechas visibles convertidas a ISO `YYYY-MM-DD`. */
function buildPatchPayload(receipt: ReceiptView) {
  return {
    ...toPatchPayload(receipt),
    issue_date: dateToPatch(receipt.issue_date),
    due_date: dateToPatch(receipt.due_date),
  };
}

/**
 * `IMP19-T02` (`CA-03`): valida `DD-MM-AAAA` con calendario real.
 * Vacío se admite (viaja como `null`); `30-02-2026`, `32-01-2026`, un ISO o
 * texto libre se rechazan antes del PATCH.
 */
function validateDateDMY(value: string): TranslationKey | null {
  if (value.trim() === "") {
    return null;
  }
  return parseDateDMYToISO(value) === null ? "viewer.receipt.dateInvalid" : null;
}

function isDateField(key: TextFieldKey): boolean {
  return HEADER_FIELDS.some((field) => field.key === key && field.date === true);
}

/** Secciones renderizadas de forma uniforme (cabecera, emisor, cliente, montos). */
const FIELD_SECTIONS: readonly {
  slug: "header" | "issuer" | "customer" | "amounts";
  title: TranslationKey;
  fields: readonly FieldDef[];
}[] = [
  { slug: "header", title: "viewer.receipt.section.header", fields: HEADER_FIELDS },
  { slug: "issuer", title: "viewer.receipt.section.issuer", fields: ISSUER_FIELDS },
  { slug: "customer", title: "viewer.receipt.section.customer", fields: CUSTOMER_FIELDS },
  { slug: "amounts", title: "viewer.receipt.section.amounts", fields: AMOUNT_FIELDS },
];

function FieldGroup({
  receipt,
  fields,
  errors,
  onChange,
  editable,
}: {
  receipt: ReceiptView;
  fields: readonly FieldDef[];
  errors: Partial<Record<TextFieldKey, TranslationKey>>;
  onChange: (key: TextFieldKey, value: string) => void;
  editable: boolean;
}) {
  const { t } = useI18n();
  return (
    <div className="receipt-field-grid">
      {fields.map((field) => {
        const error = editable ? errors[field.key] : undefined;
        const inputId = `receipt-${field.key}`;
        const errorId = `${inputId}-error`;
        const fieldClassName =
          field.layout === "full"
            ? "field receipt-cell field-full"
            : field.layout === "twoThirds"
              ? "field receipt-cell field-two-thirds"
              : "field receipt-cell";
        return (
          <div className={fieldClassName} key={field.key}>
            <label htmlFor={inputId}>{t(field.label)}</label>
            {editable ? (
              <>
                {field.multiline ? (
                  <textarea
                    id={inputId}
                    rows={2}
                    className="field-textarea"
                    value={receipt[field.key]}
                    aria-invalid={error ? "true" : undefined}
                    aria-describedby={error ? errorId : undefined}
                    onChange={(event) => onChange(field.key, event.target.value)}
                  />
                ) : (
                  <input
                    id={inputId}
                    type="text"
                    inputMode={field.date ? "numeric" : "decimal"}
                    className={field.date ? "receipt-date-input" : undefined}
                    placeholder={
                      field.date ? t("receiptField.datePlaceholder") : undefined
                    }
                    value={receipt[field.key]}
                    aria-invalid={error ? "true" : undefined}
                    aria-describedby={error ? errorId : undefined}
                    onChange={(event) => onChange(field.key, event.target.value)}
                  />
                )}
                {error ? (
                  <span id={errorId} className="form-error" role="alert">
                    {t(error)}
                  </span>
                ) : null}
              </>
            ) : (
              <span
                id={inputId}
                className={
                  field.multiline
                    ? "readonly-value readonly-value-multiline"
                    : "readonly-value"
                }
                aria-readonly="true"
              >
                {receipt[field.key]}
              </span>
            )}
          </div>
        );
      })}
    </div>
  );
}

/** Controles y estados de la re-extracción, aislados del formulario editable. */
function ReextractActions({
  busy,
  progress,
  reextracted,
  error,
  onReextract,
  visible,
}: {
  busy: boolean;
  progress: number | null;
  reextracted: boolean;
  error: TranslationKey | null;
  onReextract: () => void;
  visible: boolean;
}) {
  const { t } = useI18n();
  if (!visible) {
    return null;
  }
  return (
    <div className="receipt-reextract">
      <button
        className="button-secondary"
        type="button"
        disabled={busy}
        aria-busy={busy}
        onClick={onReextract}
      >
        {t("viewer.receipt.reextract")}
      </button>
      {/* `CA-03`: barra y texto vivo únicos mientras responde el servidor. */}
      {progress !== null ? (
        <div className="receipt-reextract-track">
          <progress
            className="receipt-reextract-progress"
            data-testid="receipt-reextract-progress"
            value={progress}
            max={100}
            aria-valuenow={progress}
            aria-valuemin={0}
            aria-valuemax={100}
          />
          <span
            className="receipt-reextract-status"
            data-testid="receipt-reextract-status"
            role="status"
            aria-live="polite"
            aria-atomic="true"
          >
            {t("viewer.receipt.reextractProgress", { percent: progress })}
          </span>
        </div>
      ) : null}
      {reextracted && progress === null ? (
        <span
          className="inline-confirm"
          data-testid="receipt-reextract-done"
          role="status"
        >
          {t("viewer.receipt.reextracted")}
        </span>
      ) : null}
      {error ? (
        <span className="form-error" role="alert">
          {t(error)}
        </span>
      ) : null}
    </div>
  );
}

export function ReceiptEditor({
  source,
  documentId,
  mode = "edit",
  showActions = true,
  isDraft = false,
  canDelete = true,
  onSave,
  onCancel,
  onEdit,
  onDelete,
  onSaved,
  onBackToLibrary,
  backToLibraryKey,
  batchActions = false,
  duplicateCheck = false,
  onDuplicateResolved,
}: ReceiptEditorProps) {
  const { t } = useI18n();
  const editable = mode === "edit";
  const update = useUpdateReceipt(documentId);
  const reextract = useReextractReceipt(documentId);
  const checkDuplicates = useCheckDuplicates();
  const confirmBatch = useConfirmBatch();
  const [receipt, setReceipt] = useState<ReceiptView>(() => {
    const normalized = toEditorReceipt(source);
    if (!normalized) {
      throw new Error("ReceiptEditor requiere un comprobante normalizable");
    }
    return normalized;
  });
  const [saved, setSaved] = useState(false);
  const [saveError, setSaveError] = useState<TranslationKey | null>(null);
  const [fieldErrors, setFieldErrors] = useState<
    Partial<Record<TextFieldKey, TranslationKey>>
  >({});
  const [itemErrors, setItemErrors] = useState<Record<number, TranslationKey>>({});
  const [reextracting, setReextracting] = useState(false);
  const [reextracted, setReextracted] = useState(false);
  const [reextractError, setReextractError] = useState<TranslationKey | null>(null);
  // `CA-03`: `null` oculta la barra; 10..92 mientras responde; 100 antes de limpiar.
  const [reextractProgress, setReextractProgress] = useState<number | null>(null);
  /**
   * `CA-02` (`IMP16-T01`): coincidencias confirmadas contra la Biblioteca y la
   * decisión explícita del usuario (`keep` | `replace`). Sin decisión el
   * guardado queda bloqueado.
   */
  const [duplicateMatches, setDuplicateMatches] = useState<DuplicateMatch[]>([]);
  const [duplicateDecision, setDuplicateDecision] = useState<"keep" | "replace" | null>(null);
  /**
   * `L01` (`IMP16-T01`): si la consulta falla, el estado de duplicados es
   * **desconocido**; se avisa con `role="alert"`, se ofrece `Reintentar` y el
   * guardado queda bloqueado hasta confirmarlo, para no confirmar un posible
   * duplicado a ciegas.
   */
  const [duplicateCheckError, setDuplicateCheckError] = useState(false);
  const [replacing, setReplacing] = useState(false);
  const [duplicateCheckToken, setDuplicateCheckToken] = useState(0);
  const duplicateSeqRef = useRef(0);
  const checkDuplicatesRef = useRef(checkDuplicates.mutateAsync);
  checkDuplicatesRef.current = checkDuplicates.mutateAsync;
  /**
   * `M01` (`IMP16-T01`): la tupla SUNAT que viaja en `candidates` son los
   * valores **locales** del formulario, no los persistidos.
   */
  const duplicateCandidateRef = useRef<DuplicateCandidate | null>(null);
  duplicateCandidateRef.current = {
    document_id: documentId,
    receipt_type: receipt.receipt_type,
    series: receipt.series,
    correlative: receipt.correlative,
  };
  const reextractTimerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const mountedRef = useRef(true);
  const reextractBusy = reextracting || reextract.isPending;
  const updateBusy = update.isPending;
  // `CA-02`: identidad SUNAT editada; cualquier cambio re-evalúa duplicados.
  const duplicateKey = `${receipt.receipt_type}|${receipt.series.trim()}|${receipt.correlative.trim()}`;
  const duplicateMatchSignature = duplicateMatches.map((match) => match.document_id).join("|");
  const hasDuplicate = duplicateCheck && duplicateMatches.length > 0;
  const canReplaceDuplicate = duplicateMatches.some((match) => match.can_replace);
  const replaceTargetId = duplicateMatches.find((match) => match.can_replace)?.document_id ?? null;
  const duplicateBlocked = hasDuplicate && duplicateDecision === null;
  /** `L01`: con la consulta caída el estado es desconocido y no se permite guardar. */
  const duplicateUnknown = duplicateCheck && duplicateCheckError;
  const saveBlocked = duplicateBlocked || duplicateUnknown;
  const duplicateSaveBlockedId = `viewer-duplicate-blocked-${documentId}`;
  const duplicateUnknownBlockedId = `viewer-duplicate-unknown-${documentId}`;

  function stopReextractTimer() {
    if (reextractTimerRef.current !== null) {
      clearInterval(reextractTimerRef.current);
      reextractTimerRef.current = null;
    }
  }

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      // `B06`: el temporizador del progreso nunca sobrevive al desmontaje.
      mountedRef.current = false;
      stopReextractTimer();
    };
  }, []);

  /** Vuelve a los valores de `source` descartando cambios locales no guardados. */
  function resetFromSource() {
    const normalized = toEditorReceipt(source);
    if (normalized) {
      setReceipt(normalized);
    }
    setSaved(false);
    setSaveError(null);
    setFieldErrors({});
    setItemErrors({});
    setReextractError(null);
  }

  // `M02`: entrar o salir de edición (o recibir un `source` nuevo) descarta
  // cualquier valor stale; el modo lectura nunca muestra cambios sin guardar.
  useEffect(() => {
    resetFromSource();
  }, [source, mode]);

  // `IMP10-T02` Loop 1: el refetch de `source` tras re-extraer solo reinicia el
  // formulario; la confirmación se retira al cambiar de modo (Editar/Cancelar).
  useEffect(() => {
    setReextracted(false);
  }, [mode]);

  // `CA-02` (`IMP16-T01`): una tupla SUNAT distinta o un conjunto de
  // coincidencias distinto invalida la decisión anterior.
  useEffect(() => {
    setDuplicateDecision(null);
  }, [duplicateKey, duplicateMatchSignature]);

  /**
   * `CA-02` (`IMP16-T01`): consulta `check-duplicates` al cargar, al editar
   * tipo/serie/correlativo y tras «Re-extraer datos». La respuesta se agrupa
   * brevemente y una respuesta vieja nunca pisa a la más reciente.
   *
   * `M01`: cada consulta reenvía la tupla SUNAT local en `candidates`.
   * `L01`: un fallo deja el estado como desconocido (aviso + `Reintentar`) y
   * bloquea el guardado; solo un éxito limpia el aviso.
   */
  useEffect(() => {
    if (!duplicateCheck) {
      setDuplicateMatches([]);
      setDuplicateCheckError(false);
      duplicateSeqRef.current += 1;
      return;
    }
    const sequence = duplicateSeqRef.current + 1;
    duplicateSeqRef.current = sequence;
    const timer = setTimeout(() => {
      void (async () => {
        try {
          const candidate = duplicateCandidateRef.current;
          const response = await checkDuplicatesRef.current({
            document_ids: [documentId],
            candidates: candidate ? [candidate] : undefined,
          });
          if (!mountedRef.current || duplicateSeqRef.current !== sequence) {
            return;
          }
          const item = (response?.items ?? []).find(
            (entry) => entry.document_id === documentId,
          );
          setDuplicateMatches(item?.matches ?? []);
          setDuplicateCheckError(false);
        } catch {
          if (!mountedRef.current || duplicateSeqRef.current !== sequence) {
            return;
          }
          // `L01`: sin respuesta no se sabe si es duplicado; se avisa y se bloquea.
          setDuplicateCheckError(true);
        }
      })();
    }, DUPLICATE_CHECK_DELAY_MS);
    return () => {
      clearTimeout(timer);
    };
  }, [duplicateCheck, documentId, duplicateKey, duplicateCheckToken]);

  function cancelEdit() {
    setReextracted(false);
    resetFromSource();
    onCancel?.();
  }

  async function reextractData() {
    setSaved(false);
    setSaveError(null);
    setReextracted(false);
    setReextractError(null);
    setReextracting(true);
    // El primer 10 % se pinta de forma síncrona al pulsar.
    flushSync(() => setReextractProgress(REEXTRACT_START));
    stopReextractTimer();
    reextractTimerRef.current = setInterval(() => {
      setReextractProgress((current) =>
        current === null ? current : Math.min(REEXTRACT_CAP, current + REEXTRACT_STEP),
      );
    }, REEXTRACT_TICK_MS);
    try {
      await reextract.mutateAsync();
      stopReextractTimer();
      if (!mountedRef.current) {
        return;
      }
      // El 100 % se pinta antes de limpiar la barra y mostrar la confirmación.
      flushSync(() => setReextractProgress(100));
      await nextPaintFrame();
      if (!mountedRef.current) {
        return;
      }
      setReextractProgress(null);
      setReextracted(true);
      // `CA-02`: la nueva lectura puede cambiar la tupla SUNAT; se re-evalúa
      // aunque los valores coincidan con los anteriores.
      setDuplicateCheckToken((current) => current + 1);
    } catch (error) {
      stopReextractTimer();
      if (!mountedRef.current) {
        return;
      }
      setReextractProgress(null);
      // IMP23-T02 (CA-02): 503 `OCR_MODEL_UNAVAILABLE` → mensaje accionable.
      setReextractError(reextractErrorKey(error));
    } finally {
      if (mountedRef.current) {
        setReextracting(false);
      }
    }
  }

  function setField(key: TextFieldKey, value: string) {
    setSaved(false);
    // `IMP10-T02` Loop 1: editar descarta la confirmación de re-extracción.
    setReextracted(false);
    // Al corregir un monto o una fecha, se retira su error hasta el próximo
    // guardado (`IMP15-T02`, `CA-02`).
    setFieldErrors((current) => {
      if (!(key in current)) {
        return current;
      }
      const next = { ...current };
      delete next[key];
      return next;
    });
    setReceipt((current) => ({ ...current, [key]: value }));
  }

  function setItem(index: number, key: keyof ReceiptItemView, value: string) {
    setSaved(false);
    setReextracted(false);
    if (key === "description") {
      // `D03`: al escribir una descripción se retira el aviso de esa línea.
      setItemErrors((current) => {
        if (!(index in current)) {
          return current;
        }
        const next = { ...current };
        delete next[index];
        return next;
      });
    }
    setReceipt((current) => ({
      ...current,
      items: current.items.map((item, position) =>
        position === index ? { ...item, [key]: value } : item,
      ),
    }));
  }

  function addItem() {
    setSaved(false);
    setReextracted(false);
    setReceipt((current) => {
      const nextLine = current.items.reduce((max, item) => Math.max(max, item.line_number), 0) + 1;
      return {
        ...current,
        items: [
          ...current.items,
          {
            line_number: nextLine,
            quantity: "",
            unit: "",
            description: "",
            unit_price: "",
            line_total: "",
          },
        ],
      };
    });
  }

  function removeItem(index: number) {
    setSaved(false);
    setReextracted(false);
    setReceipt((current) => ({
      ...current,
      items: current.items
        .filter((_item, position) => position !== index)
        .map((item, position) => ({ ...item, line_number: position + 1 })),
    }));
  }

  /**
   * `CA-02` (`IMP16-T01`): guarda el borrador editado (`keep_draft=true`) y
   * confirma el par de reemplazo en una sola operación de lote. Si el PATCH o
   * el `confirm-batch` fallan, el borrador editado permanece en la BD.
   */
  async function saveReplacing(targetId: string) {
    setReplacing(true);
    setSaved(false);
    setSaveError(null);
    try {
      type Vars = Parameters<typeof update.mutateAsync>[0];
      await update.mutateAsync({
        ...buildPatchPayload(receipt),
        keep_draft: true,
      } as unknown as Vars);
    } catch {
      setSaveError("viewer.receipt.saveError");
      if (mountedRef.current) {
        setReplacing(false);
      }
      return;
    }
    try {
      await confirmBatch.mutateAsync({
        document_ids: [documentId],
        replace_pairs: [{ document_id: documentId, replace_document_id: targetId }],
      });
      if (mountedRef.current) {
        setSaved(true);
        setDuplicateDecision(null);
      }
      onDuplicateResolved?.("replaced");
      void onSaved?.("confirmed");
    } catch {
      // El PATCH ya se aplicó: el borrador editado se conserva y puede reintentarse.
      if (onDuplicateResolved) {
        onDuplicateResolved("replaceError");
      } else if (mountedRef.current) {
        setSaveError("viewer.duplicates.replaceError");
      }
    } finally {
      if (mountedRef.current) {
        setReplacing(false);
      }
    }
  }

  async function save(outcome: ReceiptSaveOutcome = "confirmed") {
    setSaved(false);
    setSaveError(null);
    // `D03`: la descripción del ítem es obligatoria; no se sustituye por «-».
    const itemIssues: Record<number, TranslationKey> = {};
    receipt.items.forEach((item, index) => {
      if (item.description.trim() === "") {
        itemIssues[index] = "viewer.receipt.itemDescriptionRequired";
      }
    });
    setItemErrors(itemIssues);
    if (Object.keys(itemIssues).length > 0) {
      return;
    }
    const errors: Partial<Record<TextFieldKey, TranslationKey>> = {};
    for (const field of AMOUNT_FIELDS) {
      const error = validateAmount(receipt[field.key]);
      if (error) {
        errors[field.key] = error;
      }
    }
    // `IMP19-T02` (`CA-03`): las fechas usan `DD-MM-AAAA` con calendario real;
    // vacío es válido y se enviará como `null` (el vencimiento es opcional).
    for (const field of HEADER_FIELDS) {
      if (!isDateField(field.key)) {
        continue;
      }
      const error = validateDateDMY(receipt[field.key]);
      if (error) {
        errors[field.key] = error;
      }
    }
    setFieldErrors(errors);
    if (Object.keys(errors).length > 0) {
      // FIX-07 (`U01`) + `CA-02`: sin PATCH con montos o fechas inválidas.
      return;
    }
    // `CA-02` (`IMP16-T01`): un duplicado sin decisión bloquea el guardado.
    if (duplicateUnknown) {
      // `L01`: sin estado fiable de duplicados no se confirma nada.
      return;
    }
    if (hasDuplicate) {
      if (duplicateDecision === null) {
        return;
      }
      if (duplicateDecision === "replace" && replaceTargetId) {
        await saveReplacing(replaceTargetId);
        return;
      }
    }
    if (onSave) {
      onSave();
      return;
    }
    // `CA-02`: desde el lote se distingue el borrador de la confirmación.
    const payload = batchActions
      ? { ...buildPatchPayload(receipt), keep_draft: outcome === "draft" }
      : buildPatchPayload(receipt);
    try {
      type Vars = Parameters<typeof update.mutateAsync>[0];
      await update.mutateAsync(payload as unknown as Vars);
      setSaved(true);
      void onSaved?.(outcome);
    } catch {
      setSaveError("viewer.receipt.saveError");
    }
  }

  return (
    <section className="panel receipt-editor" aria-label={t("viewer.receipt.title")}>
      <div className="receipt-editor-header">
        <div>
          <h2>{t("viewer.receipt.title")}</h2>
          <p className="view-subtitle">{t("viewer.receipt.subtitle")}</p>
        </div>
        <ReextractActions
          busy={reextractBusy}
          progress={reextractProgress}
          reextracted={reextracted}
          error={reextractError}
          onReextract={() => {
            void reextractData();
          }}
          visible={editable}
        />
      </div>

      {/* `CA-02` (`IMP16-T01`): duplicado confirmado en la Biblioteca. */}
      {hasDuplicate ? (
        <section
          className="import-duplicate viewer-duplicate"
          data-testid="viewer-duplicate"
          aria-label={t("view.importReview.duplicates.badge")}
        >
          <span className="badge badge-warnings">{t("view.importReview.duplicates.badge")}</span>
          <ul className="import-duplicate-detail">
            {duplicateMatches.map((match) => (
              <li key={match.document_id}>
                {t("view.importReview.duplicates.existingDetail", {
                  number: match.receipt_number ?? "—",
                  issuer: match.issuer_name ?? "—",
                  date: formatDateDMY(match.issue_date) ?? "—",
                  total: formatMoney(match.total_amount),
                })}
              </li>
            ))}
          </ul>
          <div
            className="import-duplicate-actions"
            role="group"
            aria-label={t("view.importReview.duplicates.actions")}
          >
            <button
              type="button"
              className={duplicateDecision === "keep" ? "button-primary" : "button-secondary"}
              aria-pressed={duplicateDecision === "keep"}
              onClick={() => setDuplicateDecision("keep")}
            >
              {duplicateDecision === "keep" ? (
                <span className="duplicate-decision-mark" aria-hidden="true">
                  ✓
                </span>
              ) : null}
              {t("view.importReview.duplicates.keep")}
            </button>
            <button
              type="button"
              className={duplicateDecision === "replace" ? "button-primary" : "button-secondary"}
              aria-pressed={duplicateDecision === "replace"}
              disabled={!canReplaceDuplicate}
              aria-describedby={
                !canReplaceDuplicate ? `viewer-duplicate-reason-${documentId}` : undefined
              }
              onClick={() => setDuplicateDecision("replace")}
            >
              {duplicateDecision === "replace" ? (
                <span className="duplicate-decision-mark" aria-hidden="true">
                  ✓
                </span>
              ) : null}
              {t("view.importReview.duplicates.replace")}
            </button>
          </div>
          {!canReplaceDuplicate ? (
            <p id={`viewer-duplicate-reason-${documentId}`} className="import-duplicate-reason">
              {t("view.importReview.duplicates.replaceBlocked")}
            </p>
          ) : null}
          {duplicateBlocked ? (
            <p
              id={duplicateSaveBlockedId}
              className="import-duplicate-reason"
              data-testid="viewer-duplicate-save-blocked"
              role="status"
            >
              {t("viewer.duplicates.saveBlocked")}
            </p>
          ) : null}
        </section>
      ) : null}

      {/* `L01` (`IMP16-T01`): la consulta falló; el estado es desconocido. */}
      {duplicateUnknown ? (
        <div
          className="viewer-duplicate-check-error"
          data-testid="viewer-duplicate-check-error"
          role="alert"
        >
          <span>{t("viewer.duplicates.checkError")}</span>
          <button
            type="button"
            className="button-secondary button-compact"
            onClick={() => setDuplicateCheckToken((current) => current + 1)}
          >
            {t("viewer.duplicates.retry")}
          </button>
        </div>
      ) : null}
      {duplicateUnknown ? (
        <p
          id={duplicateUnknownBlockedId}
          className="import-duplicate-reason"
          data-testid="viewer-duplicate-unknown"
          role="status"
        >
          {t("viewer.duplicates.saveBlockedUnknown")}
        </p>
      ) : null}

      {receipt.warnings.length > 0 ? (
        <section
          className="receipt-warnings"
          role="region"
          aria-label={t("viewer.receipt.warnings")}
        >
          <h3>{t("viewer.receipt.warnings")}</h3>
          <ul>
            {receipt.warnings.map((code, index) => (
              <li key={`${code}-${index}`}>{t(warningTranslationKey(code))}</li>
            ))}
          </ul>
        </section>
      ) : null}

      {FIELD_SECTIONS.map((section) => (
        <section
          className="receipt-card"
          key={section.title}
          data-testid={`receipt-card-${section.slug}`}
          aria-labelledby={`receipt-card-${section.slug}-title`}
        >
          <header className="receipt-card-header">
            <h3 id={`receipt-card-${section.slug}-title`}>{t(section.title)}</h3>
          </header>
          <div className="receipt-card-body">
            {section.slug === "header" ? (
              <div className="receipt-field-grid">
                <div className="field receipt-cell">
                  <label htmlFor="receipt-receipt_type">{t("receiptField.receipt_type")}</label>
                  {editable ? (
                    <select
                      id="receipt-receipt_type"
                      value={receipt.receipt_type}
                      onChange={(event) => {
                        setSaved(false);
                        setReextracted(false);
                        setReceipt((current) => ({
                          ...current,
                          receipt_type: event.target.value === "boleta" ? "boleta" : "factura",
                        }));
                      }}
                    >
                      <option value="factura">{t("receipt.type.factura")}</option>
                      <option value="boleta">{t("receipt.type.boleta")}</option>
                    </select>
                  ) : (
                    <span id="receipt-receipt_type" className="readonly-value" aria-readonly="true">
                      {t(
                        receipt.receipt_type === "boleta"
                          ? "receipt.type.boleta"
                          : "receipt.type.factura",
                      )}
                    </span>
                  )}
                </div>
              </div>
            ) : null}
            <FieldGroup
              receipt={receipt}
              fields={section.fields}
              errors={fieldErrors}
              onChange={setField}
              editable={editable}
            />
          </div>
        </section>
      ))}

      <section
        className="receipt-card receipt-card-items"
        data-testid="receipt-card-items"
        aria-labelledby="receipt-card-items-title"
      >
        <header className="receipt-card-header">
          <h3 id="receipt-card-items-title">{t("viewer.receipt.section.items")}</h3>
        </header>
        <div className="receipt-card-body receipt-card-body-items">
          <div className="table-scroll">
            <table className="data-table items-table" aria-label={t("viewer.receipt.section.items")}>
              <thead>
            <tr>
              <th scope="col">{t("receiptItem.line_number")}</th>
              <th scope="col">{t("receiptItem.quantity")}</th>
              <th scope="col">{t("receiptItem.unit")}</th>
              <th scope="col">{t("receiptItem.description")}</th>
              <th scope="col">{t("receiptItem.unit_price")}</th>
              <th scope="col">{t("receiptItem.line_total")}</th>
              <th scope="col">
                <span className="sr-only">{t("common.actions")}</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {receipt.items.map((item, index) => (
              <tr key={`${item.line_number}-${index}`}>
                <td>{item.line_number}</td>
                <td>
                  <label className="sr-only" htmlFor={`item-quantity-${index}`}>
                    {t("receiptItem.quantity")} {index + 1}
                  </label>
                  {editable ? (
                    <input
                      id={`item-quantity-${index}`}
                      inputMode="decimal"
                      value={item.quantity}
                      onChange={(event) => setItem(index, "quantity", event.target.value)}
                    />
                  ) : (
                    <span className="readonly-value" aria-readonly="true">
                      {item.quantity}
                    </span>
                  )}
                </td>
                <td>
                  <label className="sr-only" htmlFor={`item-unit-${index}`}>
                    {t("receiptItem.unit")} {index + 1}
                  </label>
                  {editable ? (
                    <input
                      id={`item-unit-${index}`}
                      value={item.unit}
                      onChange={(event) => setItem(index, "unit", event.target.value)}
                    />
                  ) : (
                    <span className="readonly-value" aria-readonly="true">
                      {item.unit}
                    </span>
                  )}
                </td>
                <td className="item-description-cell">
                  <label className="sr-only" htmlFor={`item-description-${index}`}>
                    {t("receiptItem.description")} {index + 1}
                  </label>
                  {editable ? (
                    <>
                      <textarea
                        id={`item-description-${index}`}
                        rows={2}
                        className="item-description"
                        value={item.description}
                        aria-invalid={itemErrors[index] ? "true" : undefined}
                        aria-describedby={
                          itemErrors[index] ? `item-description-${index}-error` : undefined
                        }
                        onChange={(event) => setItem(index, "description", event.target.value)}
                      />
                      {itemErrors[index] ? (
                        <span
                          id={`item-description-${index}-error`}
                          className="form-error"
                          role="alert"
                        >
                          {t(itemErrors[index])}
                        </span>
                      ) : null}
                    </>
                  ) : (
                    <span className="readonly-value readonly-value-multiline" aria-readonly="true">
                      {item.description}
                    </span>
                  )}
                </td>
                <td>
                  <label className="sr-only" htmlFor={`item-price-${index}`}>
                    {t("receiptItem.unit_price")} {index + 1}
                  </label>
                  {editable ? (
                    <input
                      id={`item-price-${index}`}
                      inputMode="decimal"
                      value={item.unit_price}
                      onChange={(event) => setItem(index, "unit_price", event.target.value)}
                    />
                  ) : (
                    <span className="readonly-value" aria-readonly="true">
                      {item.unit_price}
                    </span>
                  )}
                </td>
                <td>
                  <label className="sr-only" htmlFor={`item-total-${index}`}>
                    {t("receiptItem.line_total")} {index + 1}
                  </label>
                  {editable ? (
                    <input
                      id={`item-total-${index}`}
                      inputMode="decimal"
                      value={item.line_total}
                      onChange={(event) => setItem(index, "line_total", event.target.value)}
                    />
                  ) : (
                    <span className="readonly-value" aria-readonly="true">
                      {item.line_total}
                    </span>
                  )}
                </td>
                <td>
                  {editable ? (
                    <button
                      type="button"
                      className="button-danger button-compact"
                      aria-label={t("receiptItem.remove", { line: index + 1 })}
                      onClick={() => removeItem(index)}
                    >
                      {t("common.delete")}
                    </button>
                  ) : null}
                </td>
              </tr>
            ))}
            </tbody>
          </table>
          </div>
        </div>
      </section>
      {showActions ? (
        <div className="form-actions">
          {editable ? (
            <>
              <button type="button" className="button-add-item" onClick={addItem}>
                {t("receiptItem.add")}
              </button>
              {onDelete && canDelete ? (
                <button
                  type="button"
                  className="button-danger"
                  onClick={onDelete}
                >
                  {t("common.delete")}
                </button>
              ) : null}
              {!isDraft && onCancel ? (
                <button type="button" className="button-secondary" onClick={cancelEdit}>
                  {t("common.cancel")}
                </button>
              ) : null}
              <button
                type="button"
                className="button-primary"
                disabled={updateBusy || replacing || saveBlocked}
                aria-busy={updateBusy || replacing}
                aria-describedby={
                  duplicateBlocked
                    ? duplicateSaveBlockedId
                    : duplicateUnknown
                      ? duplicateUnknownBlockedId
                      : undefined
                }
                onClick={() => {
                  // `CA-02` (`IMP11`): desde el lote el único «Guardar»
                  // conserva el borrador (`keep_draft=true`); confirmar el
                  // lote completo es responsabilidad de «Aceptar y guardar todo el lote».
                  void (batchActions ? save("draft") : save());
                }}
              >
                {updateBusy || replacing
                  ? t("viewer.receipt.saving")
                  : t("common.save")}
              </button>
              {onBackToLibrary ? (
                <button
                  type="button"
                  className="button-secondary button-back"
                  onClick={onBackToLibrary}
                >
                  {t(backToLibraryKey ?? "viewer.backToLibraryArrow")}
                </button>
              ) : null}
            </>
          ) : null}
          {!editable ? (
            <>
              {onEdit ? (
                <button type="button" className="button-secondary" onClick={onEdit}>
                  {t("common.edit")}
                </button>
              ) : null}
              {onDelete && canDelete ? (
                <button
                  type="button"
                  className="button-danger"
                  onClick={onDelete}
                >
                  {t("common.delete")}
                </button>
              ) : null}
              {onBackToLibrary ? (
                <button
                  type="button"
                  className="button-secondary button-back"
                  onClick={onBackToLibrary}
                >
                  {t(backToLibraryKey ?? "viewer.backToLibraryArrow")}
                </button>
              ) : null}
            </>
          ) : null}
          {saved ? (
            <span className="inline-confirm" role="status">
              {t("viewer.receipt.saved")}
            </span>
          ) : null}
          {saveError ? (
            <span className="form-error" role="alert">
              {t(saveError)}
            </span>
          ) : null}
        </div>
      ) : null}
    </section>
  );
}
