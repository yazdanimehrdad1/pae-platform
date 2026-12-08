// FastAPI's JSON error body: `detail` is a message, a structured object (backend-ot's
// `{error, message, ...}`), or a list of validation issues. intelli-gateway adds `request_id` to
// server-side failures. The client throws it as an `ApiError` (src/api/client.ts).
export interface ValidationIssue {
  loc?: (string | number)[];
  msg: string;
  type?: string;
}

export interface StructuredErrorDetail {
  error?: string;
  message?: string;
  [field: string]: unknown;
}

export interface ApiErrorBody {
  detail?: string | StructuredErrorDetail | ValidationIssue[];
  request_id?: string;
}
