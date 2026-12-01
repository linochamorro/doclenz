/**
 * Adaptadores de la respuesta real de la API v1 a los DTO congelados de la UI.
 * La API expone `extracted_text`/`key`/`name_es`; la UI consume `text`/`name`.
 */

import type {
  DocumentChunkDto,
  DocumentDetail,
  DocumentSummary,
  FieldPatch,
  Profile,
  ProfileFieldRule,
  ProfileList,
} from "./v1-planned-types";

interface RawPage {
  page_number: number;
  extracted_text?: string | null;
}

interface RawChunk {
  page_number: number;
  chunk_index: number;
  char_start: number;
  char_end: number;
  content: string;
}

interface RawField {
  key: string;
  extracted_value?: unknown;
  corrected_value?: unknown;
}

export interface RawDocumentDetail {
  id: string;
  title: string;
  profile_id: string;
  uploaded_by: string;
  document_date?: string | null;
  ocr_status: string;
  page_count?: number | null;
  created_at?: string | null;
  /** IMP4-T02: `draft` hasta confirmar; `undefined` en documentos legacy. */
  review_status?: "draft" | "confirmed";
  pages?: RawPage[];
  fields?: RawField[];
  chunks?: RawChunk[];
}

interface RawProfileField {
  key: string;
  label_es?: string;
  label_en?: string;
  field_type: string;
  required?: boolean;
  general_validator?: string | null;
}

interface RawProfile {
  id: string;
  slug?: string;
  name_es: string;
  name_en?: string;
  description?: string | null;
  fields?: RawProfileField[];
}

function asText(value: unknown): string {
  if (value === null || value === undefined) {
    return "";
  }
  return typeof value === "string" ? value : String(value);
}

export function adaptDocumentDetail(raw: RawDocumentDetail): DocumentDetail {
  const base: DocumentSummary = {
    id: raw.id,
    title: raw.title,
    profile_id: raw.profile_id,
    document_date: raw.document_date ?? null,
    status: raw.ocr_status,
    page_count: raw.page_count ?? 0,
    uploaded_by: raw.uploaded_by,
    created_at: raw.created_at ?? "",
    review_status: raw.review_status,
  };
  return {
    ...base,
    pages: (raw.pages ?? []).map((page) => ({
      page_number: page.page_number,
      text: page.extracted_text ?? "",
      image_url: null,
    })),
    fields: (raw.fields ?? []).map((field) => ({
      name: field.key,
      value: asText(field.corrected_value ?? field.extracted_value),
      page: null,
      confidence: null,
    })),
    chunks: (raw.chunks ?? []).map(
      (chunk): DocumentChunkDto => ({
        page_number: chunk.page_number,
        chunk_index: chunk.chunk_index,
        char_start: chunk.char_start,
        char_end: chunk.char_end,
        content: chunk.content,
      }),
    ),
  };
}

function adaptProfile(raw: RawProfile): Profile {
  const rules: ProfileFieldRule[] = (raw.fields ?? []).map((field) => ({
    name: field.key,
    label: field.label_es || field.label_en || field.key,
    type: field.field_type,
    required: Boolean(field.required),
    pattern: field.general_validator ?? null,
  }));
  return {
    id: raw.id,
    name: raw.name_es,
    description: raw.description ?? null,
    rules,
    created_at: "",
    updated_at: "",
  };
}

export function adaptProfileList(raw: unknown): ProfileList {
  const items = Array.isArray(raw)
    ? raw
    : (((raw as { items?: unknown[] } | null)?.items ?? []) as RawProfile[]);
  const profiles = items.map((item) => adaptProfile(item as RawProfile));
  return { items: profiles, total: profiles.length };
}

export interface ApiFieldPatch {
  key: string;
  corrected_value: string;
}

export function adaptFieldPatches(fields: FieldPatch[]): ApiFieldPatch[] {
  return fields.map((field) => ({ key: field.name, corrected_value: field.value }));
}
