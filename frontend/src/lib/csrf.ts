/** Read Django csrftoken cookie (readable: CSRF_COOKIE_HTTPONLY=False). */
export function getCsrfToken(): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
  if (!match) return null;
  try {
    return decodeURIComponent(match[1]);
  } catch {
    return match[1];
  }
}

/**
 * Ensure csrftoken exists via a GET that sets ensure_csrf_cookie.
 *
 * Staff pages: default `/api/auth/me/`.
 * Public forms (e.g. /hacked): pass `/api/incident/`.
 */
export async function ensureCsrfCookie(
  seedUrl = "/api/auth/me/",
): Promise<string | null> {
  const existing = getCsrfToken();
  if (existing) return existing;

  await fetch(seedUrl, {
    method: "GET",
    credentials: "include",
    headers: { Accept: "application/json" },
    cache: "no-store",
  });

  return getCsrfToken();
}
