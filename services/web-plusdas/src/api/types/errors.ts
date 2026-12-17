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
  /** A machine-readable reason, when the client must react to it: intelli-gateway's
   * `mfa_required` (401: send the login again with a code) and `mfa_setup_required` (403: set up
   * two-factor sign-in first); `cross_site` (403) from the cross-site request check. */
  code?: string;
}
