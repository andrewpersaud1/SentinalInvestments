import type { ApiErrorBody } from "@/lib/types/auth";

export class ApiError extends Error {
  code: string;
  status: number;
  requestId: string | null;

  constructor(status: number, body: ApiErrorBody) {
    super(body.error.message);
    this.name = "ApiError";
    this.code = body.error.code;
    this.status = status;
    this.requestId = body.error.request_id;
  }
}

/**
 * For Client Components. Always call with a path relative to this origin
 * (e.g. "/api/v1/auth/login") — next.config.ts rewrites it to the backend.
 * Same-origin means the browser attaches the session cookie automatically;
 * `credentials: "include"` is set anyway so this keeps working if a route
 * is ever called cross-origin during local development.
 */
export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      "X-Sentinel-Client": "web",
      ...init?.headers,
    },
  });

  if (!response.ok) {
    const body = (await response.json()) as ApiErrorBody;
    throw new ApiError(response.status, body);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}
