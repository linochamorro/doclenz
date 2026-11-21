// Generado por tools/scripts/export-contracts.py; no editar manualmente.

export interface components {
  schemas: {
    "ApiError":     {
      "error": {
      "code": string;
    };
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
