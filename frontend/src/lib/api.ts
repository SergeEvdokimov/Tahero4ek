export type HealthResponse = {
  status: string;
};

function trimTrailingSlash(url: string): string {
  return url.replace(/\/$/, "");
}

/**
 * Server components talk to Django directly.
 * Browser code uses same-origin `/api` (proxied by next.config rewrites).
 */
export function getApiBaseUrl(): string {
  if (typeof window === "undefined") {
    return trimTrailingSlash(
      process.env.DJANGO_API_URL || "http://127.0.0.1:8000/api",
    );
  }

  return trimTrailingSlash(
    process.env.NEXT_PUBLIC_API_BASE_URL || "/api",
  );
}

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export async function apiGet<T>(path: string, init?: RequestInit): Promise<T> {
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  const url = `${getApiBaseUrl()}${normalizedPath}`;

  const response = await fetch(url, {
    cache: "no-store",
    ...init,
    headers: {
      Accept: "application/json",
      ...(init?.headers || {}),
    },
  });

  if (!response.ok) {
    throw new ApiError(
      `API ${normalizedPath} failed with ${response.status}`,
      response.status,
    );
  }

  return response.json() as Promise<T>;
}

export async function apiPost<T>(
  path: string,
  body: unknown,
  init?: RequestInit,
): Promise<T> {
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  const url = `${getApiBaseUrl()}${normalizedPath}`;

  const response = await fetch(url, {
    method: "POST",
    credentials: "include",
    ...init,
    headers: {
      Accept: "application/json",
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
    body: JSON.stringify(body),
    cache: "no-store",
  });

  if (!response.ok) {
    let detail = `API ${normalizedPath} failed with ${response.status}`;
    try {
      const payload = (await response.json()) as { detail?: unknown };
      if (typeof payload?.detail === "string" && payload.detail.trim()) {
        detail = payload.detail;
      }
    } catch {
      /* keep default */
    }
    throw new ApiError(detail, response.status);
  }

  return response.json() as Promise<T>;
}

export async function getHealth(): Promise<HealthResponse> {
  return apiGet<HealthResponse>("/health/");
}
