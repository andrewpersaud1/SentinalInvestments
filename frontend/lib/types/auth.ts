// Mirrors backend/app/schemas/auth.py::UserResponse. Hand-written for now —
// once the API surface grows, generating this from FastAPI's OpenAPI schema
// (openapi-typescript) keeps the two from drifting silently.
export interface User {
  id: string;
  email: string;
  is_active: boolean;
  email_verified_at: string | null;
  created_at: string;
}

// Mirrors backend/app/core/exceptions.py's error response shape.
export interface ApiErrorBody {
  error: {
    code: string;
    message: string;
    request_id: string | null;
  };
}
