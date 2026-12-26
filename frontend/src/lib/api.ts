// Client for the FastAPI backend. Every response is { message, success, data }.

const TOKEN_KEY = "access_token";

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string) {
  window.localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken() {
  window.localStorage.removeItem(TOKEN_KEY);
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

function redirectToLogin() {
  clearToken();
  if (window.location.pathname !== "/auth/login") {
    window.location.href = "/auth/login";
  }
}

// Raw fetch with the Bearer token attached. Use for binary responses (PDF).
export async function authFetch(path: string, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers);
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (init.body && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");

  const response = await fetch(path, { ...init, headers });
  if (response.status === 401 && !path.startsWith("/api/auth/")) {
    redirectToLogin();
  }
  return response;
}

// JSON request that unwraps `data` from the core_response envelope.
export async function apiFetch<T = unknown>(path: string, init: RequestInit = {}): Promise<T> {
  const response = await authFetch(path, init);
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    const message = body?.message || body?.detail || `Request failed (${response.status})`;
    throw new ApiError(typeof message === "string" ? message : JSON.stringify(message), response.status);
  }
  return body?.data as T;
}

export async function downloadInvoicePdf(id: number | null) {
  const response = await authFetch(`/api/pdf?id=${id}`);
  if (!response.ok) throw new ApiError("Failed to fetch PDF", response.status);

  const blob = await response.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `invoice-${id}.pdf`;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  window.URL.revokeObjectURL(url);
}
