/**
 * IMP12-T02 (`CA-05`) — modal «Editar en lote» de `/search`.
 *
 * Propaga solo los campos marcados a los comprobantes seleccionados mediante
 * `POST receipts/bulk-update`. Presentacional: la vista ejecuta la mutación y
 * aporta el comprobante de referencia (el primero seleccionado). El foco queda
 * atrapado, Escape cierra y los errores/confirmaciones usan códigos estables.
 * Dirección A Navy, tokens semánticos, 0 gradientes y 0 overflow a 360 px.
 */

import { useEffect, useRef, useState } from "react";

import { useFocusTrap } from "../../../shared/a11y/useFocusTrap";
import type {
  BulkUpdateFields,
  BulkUpdateResponse,
  SearchReceipt,
} from "../../../shared/api/v1-planned-types";
import type { TranslationKey } from "../../../shared/i18n/dictionaries";
import { useI18n } from "../../../shared/i18n/I18nProvider";

export type BulkEditField =
  | "issuer_ruc"
  | "issuer_name"
  | "issuer_address"
  | "payment_method"
  | "currency"
  | "customer_doc_type"
  | "customer_doc_number"
  | "customer_name"
  | "customer_address";

interface FieldDefinition {
  key: BulkEditField;
  labelKey: TranslationKey;
  kind: "text" | "select";
}

/** Los 9 campos comunes seguros que acepta el contrato de `bulk-update`. */
const FIELD_DEFINITIONS: FieldDefinition[] = [
  { key: "issuer_ruc", labelKey: "bulk.field.issuer_ruc", kind: "text" },
  { key: "issuer_name", labelKey: "bulk.field.issuer_name", kind: "text" },
  { key: "issuer_address", labelKey: "bulk.field.issuer_address", kind: "text" },
  { key: "payment_method", labelKey: "bulk.field.payment_method", kind: "text" },
  { key: "currency", labelKey: "bulk.field.currency", kind: "text" },
  { key: "customer_doc_type", labelKey: "bulk.field.customer_doc_type", kind: "select" },
  { key: "customer_doc_number", labelKey: "bulk.field.customer_doc_number", kind: "text" },
  { key: "customer_name", labelKey: "bulk.field.customer_name", kind: "text" },
  { key: "customer_address", labelKey: "bulk.field.customer_address", kind: "text" },
];

const DOC_TYPE_OPTIONS = ["", "RUC", "DNI", "CE", "PASAPORTE", "SIN_DOC"] as const;

export interface BulkEditDialogProps {
  /** Comprobantes seleccionados al abrir (estable aunque la selección se limpie). */
  count: number;
  /** Seleccionados que el RBAC no permitirá modificar. */
  forbiddenCount: number;
  /** Primer comprobante seleccionado: referencia editable precargada. */
  reference: SearchReceipt | null;
  busy: boolean;
  error: boolean;
  result: BulkUpdateResponse | null;
  onClose: () => void;
  onApply: (fields: BulkUpdateFields) => void;
}

/**
 * Valores iniciales desde el DTO de búsqueda. Dirección, forma de pago y
 * dirección del cliente no viajan en `SearchReceipt`: quedan vacíos para que
 * el usuario los escriba al marcar su campo (nunca se inventan valores).
 */
function initialValues(reference: SearchReceipt | null): Record<BulkEditField, string> {
  return {
    issuer_ruc: reference?.issuer_ruc ?? "",
    issuer_name: reference?.issuer_name ?? "",
    issuer_address: "",
    payment_method: "",
    currency: reference?.currency ?? "",
    customer_doc_type: reference?.customer_doc_type ?? "",
    customer_doc_number: reference?.customer_doc_number ?? "",
    customer_name: reference?.customer_name ?? "",
    customer_address: "",
  };
}

export function BulkEditDialog({
  count,
  forbiddenCount,
  reference,
  busy,
  error,
  result,
  onClose,
  onApply,
}: BulkEditDialogProps) {
  const { t } = useI18n();
  const dialogRef = useRef<HTMLDivElement>(null);
  const [values, setValues] = useState(() => initialValues(reference));
  const [enabled, setEnabled] = useState<Set<BulkEditField>>(() => new Set());
  /**
   * `IMP16-T01` (`CA-04`): tras un guardado exitoso se bloquea «Aplicar» hasta
   * que el usuario modifique algún campo; evita reenvíos accidentales.
   */
  const [applied, setApplied] = useState(false);

  useEffect(() => {
    if (result) {
      setApplied(true);
    }
  }, [result]);

  function markDirty() {
    setApplied(false);
  }

  useFocusTrap({
    active: true,
    containerRef: dialogRef,
    onClose,
    initialFocus: "container",
  });

  function toggleField(key: BulkEditField, checked: boolean) {
    markDirty();
    setEnabled((current) => {
      const next = new Set(current);
      if (checked) {
        next.add(key);
      } else {
        next.delete(key);
      }
      return next;
    });
  }

  function handleApply() {
    if (busy || enabled.size === 0 || applied) {
      return;
    }
    // `customer_doc_type` es un enum del contrato; el resto son textos. El
    // valor del `<select>` ya está limitado a las opciones válidas.
    const fields: Record<string, string> = {};
    for (const definition of FIELD_DEFINITIONS) {
      if (enabled.has(definition.key)) {
        fields[definition.key] = values[definition.key].trim();
      }
    }
    if (Object.keys(fields).length === 0) {
      return;
    }
    onApply(fields as BulkUpdateFields);
  }

  const updated = result?.updated_ids?.length ?? 0;
  const forbidden = result?.forbidden_ids?.length ?? 0;
  const notFound = result?.not_found_ids?.length ?? 0;

  return (
    <div className="dialog-backdrop">
      <div
        className="dialog bulk-edit-dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="bulk-edit-title"
        aria-describedby="bulk-edit-description"
        tabIndex={-1}
        ref={dialogRef}
      >
        <h2 id="bulk-edit-title">{t("bulk.title")}</h2>
        <p id="bulk-edit-description" className="cell-secondary">
          {t("bulk.description")}
        </p>

        <p className="import-count" data-testid="bulk-count">
          {t("bulk.count", { count })}
        </p>
        {forbiddenCount > 0 ? (
          <p className="notice" role="note" data-testid="bulk-forbidden-warning">
            {t("bulk.foreignWarning", { count: forbiddenCount })}
          </p>
        ) : null}

        <fieldset className="bulk-edit-fields">
          <legend>{t("bulk.fields.legend")}</legend>
          {FIELD_DEFINITIONS.map((definition) => {
            const label = t(definition.labelKey);
            const inputId = `bulk-field-${definition.key}`;
            const checkId = `bulk-apply-${definition.key}`;
            return (
              <div className="bulk-field-row" key={definition.key}>
                <input
                  id={checkId}
                  type="checkbox"
                  className="bulk-field-check"
                  checked={enabled.has(definition.key)}
                  onChange={(event) => toggleField(definition.key, event.target.checked)}
                  aria-label={t("bulk.selectField", { field: label })}
                />
                <label htmlFor={inputId}>{label}</label>
                {definition.kind === "select" ? (
                  <select
                    id={inputId}
                    value={values[definition.key]}
                    onChange={(event) => {
                      markDirty();
                      setValues((current) => ({
                        ...current,
                        [definition.key]: event.target.value,
                      }));
                    }}
                    disabled={busy || !enabled.has(definition.key)}
                  >
                    {DOC_TYPE_OPTIONS.map((option) => (
                      <option key={option || "empty"} value={option}>
                        {option || "—"}
                      </option>
                    ))}
                  </select>
                ) : (
                  <input
                    id={inputId}
                    type="text"
                    value={values[definition.key]}
                    onChange={(event) => {
                      markDirty();
                      setValues((current) => ({
                        ...current,
                        [definition.key]: event.target.value,
                      }));
                    }}
                    disabled={busy || !enabled.has(definition.key)}
                  />
                )}
              </div>
            );
          })}
        </fieldset>

        {/* `CA-04`: error y resultado nunca se pintan a la vez. */}
        {error && !result ? (
          <p className="form-error" role="alert" data-testid="bulk-error">
            {t("bulk.error")}
          </p>
        ) : null}

        {result && !error ? (
          <div className="selection-notice" role="status" data-testid="bulk-result">
            <p className="form-success">{t("bulk.result.title")}</p>
            <p>{t("bulk.result.updated", { count: updated })}</p>
            <p>{t("bulk.result.forbidden", { count: forbidden })}</p>
            <p>{t("bulk.result.notFound", { count: notFound })}</p>
          </div>
        ) : null}

        <div className="form-actions">
          <button
            type="button"
            className="button-primary"
            data-testid="bulk-apply"
            disabled={busy || enabled.size === 0 || applied}
            aria-busy={busy}
            onClick={handleApply}
          >
            {busy ? t("bulk.applying") : t("bulk.apply")}
          </button>
          <button
            type="button"
            className="button-secondary"
            data-testid="bulk-close"
            onClick={onClose}
            disabled={busy}
          >
            {t("bulk.close")}
          </button>
        </div>
      </div>
    </div>
  );
}
