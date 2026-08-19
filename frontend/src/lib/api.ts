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
    ...init,
    headers: {
      Accept: "application/json",
      ...(init?.headers || {}),
    },
    cache: "no-store",
  });

  if (!response.ok) {
    throw new ApiError(
      `API ${normalizedPath} failed with ${response.status}`,
      response.status,
    );
  }

  return response.json() as Promise<T>;
}

export async function getHealth(): Promise<HealthResponse> {
  return apiGet<HealthResponse>("/health/");
}
