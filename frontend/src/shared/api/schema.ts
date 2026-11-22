// Generado por tools/scripts/export-contracts.py; no editar manualmente.

export interface components {
  schemas: {
    "ApiError":     {
      "error": {
      "code": string;
    };
    };
    "BackupResponse":     {
      "artifact_name": string;
      "backup_id": string;
      "integrity_verified": boolean;
      "objects_checked": number;
      "retained"?: true;
      "sha256": string;
      "size_bytes": number;
    };
    "Citation":     {
      "citation": string;
      "document_id": string;
      "page": number;
      "snippet": string;
      "title": string;
    };
    "DocumentChunkResponse":     {
      "char_end": number;
      "char_start": number;
      "chunk_index": number;
      "content": string;
      "page_number": number;
    };
    "DocumentDetailResponse":     {
      "can_delete": boolean;
      "chunks": Array<components["schemas"]["DocumentChunkResponse"]>;
      "created_at"?: string | null;
      "detected_format": string;
      "document_date"?: string | null;
      "fields": Array<components["schemas"]["DocumentFieldResponse"]>;
      "id": string;
      "mime_type": string;
      "ocr_engine"?: string | null;
      "ocr_status": string;
      "original_filename": string;
      "page_count"?: number | null;
      "pages": Array<components["schemas"]["DocumentPageResponse"]>;
      "profile_id": string;
      "size_bytes": number;
      "title": string;
      "updated_at"?: string | null;
      "uploaded_by": string;
    };
    "DocumentFieldResponse":     {
      "corrected_value"?: unknown;
      "extracted_value"?: unknown;
      "is_manually_edited"?: boolean;
      "key": string;
      "validation_errors"?: Array<string>;
      "validation_status"?: string;
    };
    "DocumentFieldsPatch":     {
      "document_date"?: string | null;
      "fields": Array<components["schemas"]["FieldCorrection"]>;
      "title"?: string | null;
    };
    "DocumentListResponse":     {
      "items": Array<components["schemas"]["DocumentSummaryResponse"]>;
      "page": number;
      "page_size": number;
      "total": number;
    };
    "DocumentPageResponse":     {
      "extracted_text"?: string | null;
      "page_number": number;
    };
    "DocumentSummaryResponse":     {
      "created_at"?: string | null;
      "document_date"?: string | null;
      "id": string;
      "page_count"?: number;
      "profile_id": string;
      "status": string;
      "title": string;
      "uploaded_by": string;
    };
    "EvalsMetrics":     {
      "citation_accuracy": number;
      "extraction_accuracy": number;
      "mrr": number;
      "ocr_cer": number;
      "ocr_wer": number;
      "recall_at_k": number;
    };
    "EvalsRun":     {
      "created_at": string;
      "finished_at": string | null;
      "id": string;
      "started_at": string | null;
      "status": string;
      "summary": components["schemas"]["EvalsMetrics"] | null;
    };
    "EvalsRunCreate":     {
      "profile_id"?: string | null;
      "suite"?: string | null;
    };
    "EvalsRunList":     {
      "items": Array<components["schemas"]["EvalsRun"]>;
      "total": number;
    };
    "FieldCorrection":     {
      "corrected_value"?: unknown;
      "key": string;
    };
    "FolderImportItem":     {
      "detail"?: string | null;
      "name": string;
      "reason": components["schemas"]["FolderImportReason"];
    };
    "FolderImportReason": "UNSUPPORTED_EXTENSION" | "DEPTH_EXCEEDED" | "NOT_A_REGULAR_FILE" | "FOLDER_UNREADABLE" | "UNREADABLE_FILE" | "FILE_TOO_LARGE" | "UNSUPPORTED_MEDIA_TYPE" | "INVALID_UPLOAD" | "PATH_OUTSIDE_ROOT" | "SYMLINK_ESCAPE" | "QUOTA_EXCEEDED" | "DISK_RESERVE_PROTECTED" | "OCR_FAILED" | "PERSISTENCE_FAILED" | "TOO_MANY_FILES" | "BATCH_TOO_LARGE" | "BATCH_TIME_BUDGET_EXCEEDED";
    "FolderImportRequest":     {
      "folder_path": string;
      "profile_id": string;
      "recursive"?: boolean;
    };
    "FolderImportResponse":     {
      "failed": Array<components["schemas"]["FolderImportItem"]>;
      "imported": number;
      "imported_documents": Array<string>;
      "skipped": Array<components["schemas"]["FolderImportItem"]>;
      "total_found": number;
    };
    "HTTPValidationError":     {
      "detail"?: Array<components["schemas"]["ValidationError"]>;
    };
    "HealthPayload":     {
      "db_backend": "sqlite" | "postgres";
      "llm_enabled": boolean;
      "status": "ok";
    };
    "LoginRequest":     {
      "password": string;
      "username": string;
    };
    "LoginResponse":     {
      "access_token": string;
      "expires_in": number;
      "token_type"?: string;
    };
    "PreferencesUpdate":     {
      "current_password"?: string | null;
      "new_password"?: string | null;
      "preferred_language"?: string | null;
      "preferred_theme"?: string | null;
    };
    "ProfileCreate":     {
      "description"?: string | null;
      "fields"?: Array<components["schemas"]["ProfileFieldInput"]>;
      "name_en": string;
      "name_es": string;
      "rules"?: Array<components["schemas"]["ProfileRuleInput"]>;
    };
    "ProfileFieldInput":     {
      "allowed_values"?: Array<string>;
      "field_type": string;
      "general_validator"?: string | null;
      "identity_doc_type"?: string | null;
      "key": string;
      "label_en": string;
      "label_es": string;
      "required"?: boolean;
    };
    "ProfileFieldResponse":     {
      "allowed_values"?: Array<string>;
      "field_type": string;
      "general_validator": string | null;
      "identity_doc_type"?: string | null;
      "key": string;
      "label_en": string;
      "label_es": string;
      "required": boolean;
    };
    "ProfileResponse":     {
      "description": string | null;
      "fields": Array<components["schemas"]["ProfileFieldResponse"]>;
      "id": string;
      "is_system_default": boolean;
      "name_en": string;
      "name_es": string;
      "slug": string;
    };
    "ProfileRuleInput":     {
      "fields": Array<string>;
      "kind": string;
    };
    "ProfileUpdate":     {
      "description"?: string | null;
      "fields"?: Array<components["schemas"]["ProfileFieldInput"]> | null;
      "name_en"?: string | null;
      "name_es"?: string | null;
      "rules"?: Array<components["schemas"]["ProfileRuleInput"]> | null;
    };
    "QueryFilters":     {
      "date_eq"?: string | null;
      "date_from"?: string | null;
      "date_to"?: string | null;
      "profile_id"?: string | null;
    };
    "QueryRequest":     {
      "external_llm_consent"?: boolean;
      "filters"?: components["schemas"]["QueryFilters"] | null;
      "mode"?: "local_extractive" | "llm_assisted";
      "question": string;
    };
    "QueryResponse":     {
      "answer": string;
      "citations": Array<components["schemas"]["Citation"]>;
      "mode_used": "local_extractive" | "llm_assisted";
      "provider": string | null;
    };
    "SearchRequest":     {
      "date_eq"?: string | null;
      "date_from"?: string | null;
      "date_to"?: string | null;
      "mode"?: "hybrid" | "lexical" | "semantic";
      "page"?: number;
      "page_size"?: number;
      "phrase"?: string | null;
      "profile_id"?: string | null;
      "query": string;
    };
    "SearchResponse":     {
      "items": Array<components["schemas"]["SearchResult"]>;
      "page": number;
      "page_size": number;
      "total": number;
    };
    "SearchResult":     {
      "citation": string;
      "document_id": string;
      "page": number;
      "score": number;
      "snippet": string;
      "title": string;
    };
    "SystemSettingsPatch":     {
      "llm_enabled"?: boolean | null;
      "llm_provider"?: "disabled" | "gemini" | "openai" | "deepseek" | null;
      "quota_mb"?: number | null;
      "semantic_enabled"?: boolean | null;
      "storage_path"?: string | null;
    };
    "SystemSettingsResponse":     {
      "disk_free_bytes": number;
      "llm_enabled": boolean;
      "llm_provider": "disabled" | "gemini" | "openai" | "deepseek";
      "quota_bytes": number;
      "quota_mb": number;
      "reserve_bytes": number;
      "semantic_enabled": boolean;
      "storage_path": string;
      "usage_ratio": number;
      "used_bytes": number;
      "warning_active": boolean;
    };
    "UserCreate":     {
      "display_name": string;
      "email"?: string | null;
      "password": string;
      "username": string;
    };
    "UserResponse":     {
      "display_name": string;
      "email": string | null;
      "id": string;
      "is_active": boolean;
      "preferred_language": string;
      "preferred_theme": string;
      "role": string;
      "username": string;
    };
    "UserUpdate":     {
      "display_name"?: string | null;
      "email"?: string | null;
      "is_active"?: boolean | null;
      "role"?: string | null;
    };
    "ValidationError":     {
      "ctx"?: Record<string, never>;
      "input"?: unknown;
      "loc": Array<string | number>;
      "msg": string;
      "type": string;
    };
  };
}
