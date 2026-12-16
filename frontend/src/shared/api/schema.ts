// Generado por tools/scripts/export-contracts.py; no editar manualmente.

export interface components {
  schemas: {
    "ApiError":     {
      "error": {
      "code": string;
    };
    };
    "BackupArtifact":     {
      "created_at": string;
      "filename": string;
      "size_bytes": number;
    };
    "BackupListResponse":     {
      "backups": Array<components["schemas"]["BackupArtifact"]>;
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
    "Body_apply_update":     {
      "confirm"?: boolean;
      "file": string;
    };
    "Body_inspect_update":     {
      "file": string;
    };
    "Body_restore_backup_api_v1_settings_restore_post":     {
      "backup_name"?: string | null;
      "file"?: string | null;
    };
    "BulkDeleteRequest":     {
      "document_ids": Array<string>;
    };
    "BulkDeleteResponse":     {
      "deleted_ids"?: Array<string>;
      "forbidden_ids"?: Array<string>;
      "not_found_ids"?: Array<string>;
    };
    "BulkUpdateFields":     {
      "currency"?: string | null;
      "customer_address"?: string | null;
      "customer_doc_number"?: string | null;
      "customer_doc_type"?: "RUC" | "DNI" | "CE" | "PASAPORTE" | "SIN_DOC" | null;
      "customer_name"?: string | null;
      "issuer_address"?: string | null;
      "issuer_name"?: string | null;
      "issuer_ruc"?: string | null;
      "payment_method"?: string | null;
    };
    "BulkUpdateRequest":     {
      "document_ids": Array<string>;
      "fields": components["schemas"]["BulkUpdateFields"];
    };
    "BulkUpdateResponse":     {
      "forbidden_ids"?: Array<string>;
      "not_found_ids"?: Array<string>;
      "updated_ids"?: Array<string>;
    };
    "Citation":     {
      "chunk_index": number;
      "citation": string;
      "document_id": string;
      "page": number;
      "snippet": string;
      "title": string;
    };
    "ConfirmBatchRequest":     {
      "document_ids": Array<string>;
      "replace_pairs"?: Array<components["schemas"]["ReplacePair"]>;
    };
    "ConfirmBatchResponse":     {
      "confirmed": number;
      "document_ids": Array<string>;
      "ignored_ids": Array<string>;
    };
    "CurrencyTotal":     {
      "currency": string;
      "total": string;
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
      "receipt"?: components["schemas"]["ReceiptResponse"] | null;
      "review_status"?: "draft" | "confirmed";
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
      "receipt"?: components["schemas"]["ReceiptResponse"] | null;
      "review_status"?: "draft" | "confirmed";
      "status": string;
      "title": string;
      "uploaded_by": string;
    };
    "DuplicateCandidate":     {
      "correlative"?: string | null;
      "document_id": string;
      "receipt_type"?: "boleta" | "factura" | null;
      "series"?: string | null;
    };
    "DuplicateCheckItem":     {
      "batch_duplicate_ids"?: Array<string>;
      "correlative"?: string | null;
      "document_id": string;
      "matches"?: Array<components["schemas"]["DuplicateMatch"]>;
      "receipt_type"?: "boleta" | "factura" | null;
      "series"?: string | null;
    };
    "DuplicateCheckRequest":     {
      "candidates"?: Array<components["schemas"]["DuplicateCandidate"]>;
      "document_ids": Array<string>;
    };
    "DuplicateCheckResponse":     {
      "items"?: Array<components["schemas"]["DuplicateCheckItem"]>;
    };
    "DuplicateMatch":     {
      "can_replace": boolean;
      "document_id": string;
      "issue_date"?: string | null;
      "issuer_name"?: string | null;
      "receipt_number"?: string | null;
      "total_amount"?: string | null;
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
    "ExportSelectionRequest":     {
      "document_ids": Array<string>;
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
    "FolderImportReason": "UNSUPPORTED_EXTENSION" | "DEPTH_EXCEEDED" | "NOT_A_REGULAR_FILE" | "FOLDER_UNREADABLE" | "UNREADABLE_FILE" | "FILE_TOO_LARGE" | "UNSUPPORTED_MEDIA_TYPE" | "INVALID_UPLOAD" | "PATH_OUTSIDE_ROOT" | "SYMLINK_ESCAPE" | "QUOTA_EXCEEDED" | "DISK_RESERVE_PROTECTED" | "OCR_FAILED" | "PERSISTENCE_FAILED" | "TOO_MANY_FILES" | "BATCH_TOO_LARGE" | "BATCH_TIME_BUDGET_EXCEEDED" | "NOT_A_RECEIPT" | "UNREADABLE_RECEIPT";
    "FolderImportRequest":     {
      "as_draft"?: boolean;
      "folder_path": string;
      "profile_id"?: string | null;
      "recursive"?: boolean;
    };
    "FolderImportResponse":     {
      "failed": Array<components["schemas"]["FolderImportItem"]>;
      "imported": number;
      "imported_documents": Array<string>;
      "imported_items"?: Array<components["schemas"]["FolderImportSuccessItem"]>;
      "skipped": Array<components["schemas"]["FolderImportItem"]>;
      "total_found": number;
    };
    "FolderImportSuccessItem":     {
      "document_id": string;
      "name": string;
      "receipt_number"?: string | null;
      "receipt_type": "boleta" | "factura";
      "validation_warnings"?: Array<string>;
    };
    "FolderPreviewIssue":     {
      "name": string;
      "reason": components["schemas"]["FolderImportReason"];
    };
    "FolderPreviewRequest":     {
      "folder_path": string;
      "recursive"?: boolean;
    };
    "FolderPreviewResponse":     {
      "files"?: Array<string>;
      "folder_name": string;
      "ignored_count": number;
      "issues"?: Array<components["schemas"]["FolderPreviewIssue"]>;
      "supported_count": number;
    };
    "HTTPValidationError":     {
      "detail"?: Array<components["schemas"]["ValidationError"]>;
    };
    "HealthPayload":     {
      "db_backend": "sqlite" | "postgres";
      "llm_enabled": boolean;
      "status": "ok";
      "version": string;
    };
    "ImportBatchResponse":     {
      "batch_id": string;
      "document_ids"?: Array<string>;
      "failed": Array<components["schemas"]["FolderImportItem"]>;
      "imported": number;
      "imported_documents": Array<string>;
      "imported_items"?: Array<components["schemas"]["FolderImportSuccessItem"]>;
      "skipped": Array<components["schemas"]["FolderImportItem"]>;
      "total_found": number;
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
    "PickFolderResponse":     {
      "cancelled": boolean;
      "folder_path"?: string | null;
      "supported": boolean;
    };
    "PreferencesUpdate":     {
      "current_password"?: string | null;
      "new_password"?: string | null;
      "preferred_language"?: string | null;
      "preferred_theme"?: string | null;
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
    "ProfileUpdate":     {
      "display_name"?: string | null;
      "email"?: string | null;
      "username"?: string | null;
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
    "QuotaResponse":     {
      "alert_threshold": number;
      "blocked": boolean;
      "quota_bytes": number;
      "quota_mb": number;
      "usage_ratio": number;
      "used_bytes": number;
      "used_mb": number;
    };
    "ReceiptItemInput":     {
      "description": string;
      "line_number": number;
      "line_total"?: number | string | null;
      "quantity"?: number | string | null;
      "unit"?: string | null;
      "unit_price"?: number | string | null;
    };
    "ReceiptItemResponse":     {
      "description": string;
      "line_number": number;
      "line_total"?: string | null;
      "quantity"?: string | null;
      "unit"?: string | null;
      "unit_price"?: string | null;
    };
    "ReceiptPatchRequest":     {
      "correlative"?: string | null;
      "currency"?: string;
      "customer_address"?: string | null;
      "customer_doc_number"?: string | null;
      "customer_doc_type"?: "RUC" | "DNI" | "CE" | "PASAPORTE" | "SIN_DOC" | null;
      "customer_name"?: string | null;
      "discount_amount"?: number | string | null;
      "due_date"?: string | null;
      "issue_date"?: string | null;
      "issue_time"?: string | null;
      "issuer_address"?: string | null;
      "issuer_name"?: string | null;
      "issuer_ruc"?: string | null;
      "items"?: Array<components["schemas"]["ReceiptItemInput"]>;
      "keep_draft"?: boolean;
      "other_charges"?: number | string | null;
      "payment_method"?: string | null;
      "receipt_type": "boleta" | "factura";
      "series"?: string | null;
      "subtotal"?: number | string | null;
      "tax_igv"?: number | string | null;
      "total_amount"?: number | string | null;
    };
    "ReceiptResponse":     {
      "correlative"?: string | null;
      "currency"?: string;
      "customer_address"?: string | null;
      "customer_doc_number"?: string | null;
      "customer_doc_type"?: string | null;
      "customer_name"?: string | null;
      "discount_amount"?: string | null;
      "due_date"?: string | null;
      "extraction_confidence"?: number | null;
      "id": string;
      "is_manually_edited"?: boolean;
      "issue_date"?: string | null;
      "issue_time"?: string | null;
      "issuer_address"?: string | null;
      "issuer_name"?: string | null;
      "issuer_ruc"?: string | null;
      "items"?: Array<components["schemas"]["ReceiptItemResponse"]>;
      "other_charges"?: string | null;
      "payment_method"?: string | null;
      "receipt_number"?: string | null;
      "receipt_type": "boleta" | "factura";
      "series"?: string | null;
      "subtotal"?: string | null;
      "tax_igv"?: string | null;
      "total_amount"?: string | null;
      "updated_by"?: string | null;
      "validation_warnings_json"?: Array<string>;
    };
    "ReceiptSummaryResponse":     {
      "boleta_count": number;
      "factura_count": number;
      "generated_at"?: string | null;
      "recent"?: Array<components["schemas"]["RecentReceipt"]>;
      "total_count": number;
      "totals_by_currency"?: Array<components["schemas"]["CurrencyTotal"]>;
    };
    "RecentReceipt":     {
      "currency"?: string;
      "document_id": string;
      "id": string;
      "issue_date"?: string | null;
      "issuer_name"?: string | null;
      "issuer_ruc"?: string | null;
      "receipt_number"?: string | null;
      "receipt_type": "boleta" | "factura";
      "total_amount"?: string | null;
    };
    "ReplacePair":     {
      "document_id": string;
      "replace_document_id": string;
    };
    "RestoreResponse":     {
      "pre_restore_backup": string | null;
      "restored_documents": number;
      "restored_receipts": number;
    };
    "SearchReceipt":     {
      "correlative"?: string | null;
      "currency"?: string;
      "customer_doc_number"?: string | null;
      "customer_doc_type"?: string | null;
      "customer_name"?: string | null;
      "issue_date"?: string | null;
      "issuer_name"?: string | null;
      "issuer_ruc"?: string | null;
      "matched_items"?: Array<components["schemas"]["SearchReceiptItem"]>;
      "receipt_number"?: string | null;
      "receipt_type": "boleta" | "factura";
      "series"?: string | null;
      "subtotal"?: string | null;
      "tax_igv"?: string | null;
      "total_amount"?: string | null;
    };
    "SearchReceiptItem":     {
      "description": string;
      "line_number": number;
      "line_total"?: string | null;
      "quantity"?: string | null;
      "unit"?: string | null;
      "unit_price"?: string | null;
    };
    "SearchRequest":     {
      "amount_max"?: number | string | null;
      "amount_min"?: number | string | null;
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
      "can_delete"?: boolean;
      "chunk_index": number;
      "citation": string;
      "document_id": string;
      "page": number;
      "receipt"?: components["schemas"]["SearchReceipt"] | null;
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
    "UpdateApplyResponse":     {
      "backup_created": boolean;
      "previous_version": string;
      "restart_required": boolean;
      "status": "applied" | "restarting";
      "target_version": string;
    };
    "UpdateInspectionResponse":     {
      "current_version": string;
      "file_count": number;
      "is_downgrade": boolean;
      "is_same_version": boolean;
      "sha256_verified": boolean;
      "target_version": string;
      "total_bytes": number;
      "valid": boolean;
    };
    "UpdateStatusResponse":     {
      "current_version": string;
      "last_update_status": "applied" | "restarting" | "failed" | null;
      "update_supported": boolean;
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
