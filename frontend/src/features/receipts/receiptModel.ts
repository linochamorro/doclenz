/**
 * IMP-T03 — modelo de vista local de los comprobantes SUNAT.
 *
 * Capa de normalización pura: adapta la respuesta del API (cabecera, emisor,
 * cliente, montos, ítems y warnings) a un modelo estable para la UI y construye
 * el payload de `PATCH /documents/{id}/receipt`. No define hooks ni llama a la
 * red; el Developer expone los hooks en `shared/api/hooks.ts`.
 */

import type { TranslationKey } from "../../shared/i18n/dictionaries";

export interface ReceiptItemView {
  line_number: number;
  quantity: string;
  unit: string;
  description: string;
  unit_price: string;
  line_total: string;
}

export interface ReceiptView {
  receipt_type: "boleta" | "factura";
  series: string;
  correlative: string;
  receipt_number: string;
  issue_date: string;
  issue_time: string;
  due_date: string;
  currency: string;
  payment_method: string;
  issuer_ruc: string;
  issuer_name: string;
  issuer_address: string;
  customer_doc_type: string;
  customer_doc_number: string;
  customer_name: string;
  customer_address: string;
  subtotal: string;
  tax_igv: string;
  discount_amount: string;
  other_charges: string;
  total_amount: string;
  warnings: string[];
  items: ReceiptItemView[];
  is_manually_edited: boolean;
}

export interface ReceiptItemPatch {
  line_number: number;
  quantity: string | null;
  unit: string | null;
  description: string;
  unit_price: string | null;
  line_total: string | null;
}

export interface ReceiptPatchPayload {
  receipt_type: "boleta" | "factura";
  series: string | null;
  correlative: string | null;
  issue_date: string | null;
  issue_time: string | null;
  due_date: string | null;
  currency: string;
  payment_method: string | null;
  issuer_ruc: string | null;
  issuer_name: string | null;
  issuer_address: string | null;
  customer_doc_type: string | null;
  customer_doc_number: string | null;
  customer_name: string | null;
  customer_address: string | null;
  subtotal: string | null;
  tax_igv: string | null;
  discount_amount: string | null;
  other_charges: string | null;
  total_amount: string | null;
  items: ReceiptItemPatch[];
}

type RecordValue = Record<string, unknown>;

function asRecord(value: unknown): RecordValue | null {
  return typeof value === "object" && value !== null ? (value as RecordValue) : null;
}

function asText(value: unknown): string {
  if (value === null || value === undefined) {
    return "";
  }
  return typeof value === "string" ? value : String(value);
}

function optionalText(value: unknown): string | null {
  const text = asText(value).trim();
  return text === "" ? null : text;
}

/** Acepta tanto el objeto `receipt` anidado como un DTO plano de comprobante. */
export function normalizeReceipt(source: unknown): ReceiptView | null {
  const outer = asRecord(source);
  if (!outer) {
    return null;
  }
  const raw = asRecord(outer.receipt) ?? outer;
  if (!("receipt_type" in raw) && !("receipt_number" in raw)) {
    return null;
  }

  const warnings = Array.isArray(raw.validation_warnings_json)
    ? raw.validation_warnings_json.map(asText).filter((code) => code !== "")
    : [];

  const items = Array.isArray(raw.items)
    ? raw.items.map((entry, index): ReceiptItemView => {
        const item = asRecord(entry) ?? {};
        const line = Number(item.line_number);
        return {
          line_number: Number.isFinite(line) && line > 0 ? line : index + 1,
          quantity: asText(item.quantity),
          unit: asText(item.unit),
          description: asText(item.description),
          unit_price: asText(item.unit_price),
          line_total: asText(item.line_total),
        };
      })
    : [];

  const receiptType = asText(raw.receipt_type) === "boleta" ? "boleta" : "factura";

  return {
    receipt_type: receiptType,
    series: asText(raw.series),
    correlative: asText(raw.correlative),
    receipt_number: asText(raw.receipt_number),
    issue_date: asText(raw.issue_date),
    issue_time: asText(raw.issue_time),
    due_date: asText(raw.due_date),
    currency: asText(raw.currency) || "PEN",
    payment_method: asText(raw.payment_method),
    issuer_ruc: asText(raw.issuer_ruc),
    issuer_name: asText(raw.issuer_name),
    issuer_address: asText(raw.issuer_address),
    customer_doc_type: asText(raw.customer_doc_type),
    customer_doc_number: asText(raw.customer_doc_number),
    customer_name: asText(raw.customer_name),
    customer_address: asText(raw.customer_address),
    subtotal: asText(raw.subtotal),
    tax_igv: asText(raw.tax_igv),
    discount_amount: asText(raw.discount_amount),
    other_charges: asText(raw.other_charges),
    total_amount: asText(raw.total_amount),
    warnings,
    items,
    is_manually_edited: raw.is_manually_edited === true,
  };
}

/** Construye el cuerpo del PATCH: vacío → null, ítems con descripción obligatoria. */
export function toPatchPayload(receipt: ReceiptView): ReceiptPatchPayload {
  return {
    receipt_type: receipt.receipt_type,
    series: optionalText(receipt.series),
    correlative: optionalText(receipt.correlative),
    issue_date: optionalText(receipt.issue_date),
    issue_time: optionalText(receipt.issue_time),
    due_date: optionalText(receipt.due_date),
    currency: receipt.currency.trim() || "PEN",
    payment_method: optionalText(receipt.payment_method),
    issuer_ruc: optionalText(receipt.issuer_ruc),
    issuer_name: optionalText(receipt.issuer_name),
    issuer_address: optionalText(receipt.issuer_address),
    customer_doc_type: optionalText(receipt.customer_doc_type),
    customer_doc_number: optionalText(receipt.customer_doc_number),
    customer_name: optionalText(receipt.customer_name),
    customer_address: optionalText(receipt.customer_address),
    subtotal: optionalText(receipt.subtotal),
    tax_igv: optionalText(receipt.tax_igv),
    discount_amount: optionalText(receipt.discount_amount),
    other_charges: optionalText(receipt.other_charges),
    total_amount: optionalText(receipt.total_amount),
    items: receipt.items.map((item, index) => ({
      line_number: item.line_number > 0 ? item.line_number : index + 1,
      quantity: optionalText(item.quantity),
      unit: optionalText(item.unit),
      description: item.description.trim() || "-",
      unit_price: optionalText(item.unit_price),
      line_total: optionalText(item.line_total),
    })),
  };
}

/** Códigos estables del backend → claves i18n (nunca se muestra str(exc)). */
export function uploadErrorKey(error: unknown): TranslationKey {
  const indirect = asRecord(asRecord(error)?.cause);
  const code = asText(asRecord(error)?.code || indirect?.code).toUpperCase();
  switch (code) {
    case "NOT_A_RECEIPT":
      return "receipt.error.NOT_A_RECEIPT";
    case "UNREADABLE_RECEIPT":
      return "receipt.error.UNREADABLE_RECEIPT";
    // IMP23-T02 (CA-02): modelos OCR locales ausentes (503); nunca «ilegible».
    case "OCR_MODEL_UNAVAILABLE":
      return "receipt.error.OCR_MODEL_UNAVAILABLE";
    case "UNSUPPORTED_MEDIA_TYPE":
    case "HTTP_415":
      return "receipt.error.UNSUPPORTED_MEDIA_TYPE";
    // IMP5-T03 (`U05`): archivos vacíos, corruptos o demasiado grandes.
    case "INVALID_UPLOAD":
      return "receipt.error.INVALID_UPLOAD";
    case "INVALID_IMAGE":
      return "receipt.error.INVALID_IMAGE";
    case "PDF_TOO_MANY_PAGES":
      return "receipt.error.PDF_TOO_MANY_PAGES";
    case "FILE_TOO_LARGE":
      return "receipt.error.FILE_TOO_LARGE";
    case "QUOTA_EXCEEDED":
    case "STORAGE_QUOTA_EXCEEDED":
      return "receipt.error.STORAGE_QUOTA_EXCEEDED";
    case "DISK_RESERVE_PROTECTED":
      return "receipt.error.DISK_RESERVE_PROTECTED";
    case "INVALID_MULTIPART":
      return "receipt.error.INVALID_MULTIPART";
    case "INVALID_FILE_FIELD":
    case "INVALID_FORM_FIELD":
      return "receipt.error.INVALID_FILE_FIELD";
    case "OCR_FAILED":
      return "receipt.error.OCR_FAILED";
    case "STORAGE_UNAVAILABLE":
      return "receipt.error.STORAGE_UNAVAILABLE";
    default:
      return "receipt.error.UNKNOWN";
  }
}

/**
 * IMP23-T02 (CA-02): `true` cuando el fallo trae el código estable
 * `OCR_MODEL_UNAVAILABLE` (modelos OCR locales ausentes, HTTP 503 o evento de
 * stream). Nunca expone el mensaje del servidor.
 */
export function isOcrModelUnavailable(error: unknown): boolean {
  const indirect = asRecord(asRecord(error)?.cause);
  const code = asText(asRecord(error)?.code || indirect?.code).toUpperCase();
  return code === "OCR_MODEL_UNAVAILABLE";
}

/**
 * IMP23-T02 (CA-02): clave i18n del fallo de re-extracción. El código estable
 * `OCR_MODEL_UNAVAILABLE` (503) muestra el mensaje accionable del motor OCR;
 * cualquier otro fallo conserva el aviso genérico.
 */
export function reextractErrorKey(error: unknown): TranslationKey {
  return isOcrModelUnavailable(error)
    ? "viewer.receipt.reextractError.ocrUnavailable"
    : "viewer.receipt.reextractError";
}

const WARNING_KEYS: Record<string, TranslationKey> = {
  TOTAL_MISMATCH: "receiptWarning.TOTAL_MISMATCH",
  MISSING_ISSUER_RUC: "receiptWarning.MISSING_ISSUER_RUC",
  INVALID_RUC_CHECK_DIGIT: "receiptWarning.INVALID_RUC_CHECK_DIGIT",
  MISSING_ISSUE_DATE: "receiptWarning.MISSING_ISSUE_DATE",
};

export function warningTranslationKey(code: string): TranslationKey {
  return WARNING_KEYS[code] ?? "receiptWarning.UNKNOWN";
}

/** Importe legible sin convertir Decimal en float (evita pérdida de precisión). */
export function formatMoney(value: string | null | undefined): string {
  const text = (value ?? "").trim();
  return text === "" ? "—" : text;
}
