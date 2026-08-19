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
 * Ensure csrftoken exists (StaffMeView sets it via ensure_csrf_cookie).
 * Safe to call on staff pages that already passed requireVerifiedStaff.
 */
export async function ensureCsrfCookie(): Promise<string | null> {
  const existing = getCsrfToken();
  if (existing) return existing;

  await fetch("/api/auth/me/", {
    method: "GET",
    credentials: "include",
    headers: { Accept: "application/json" },
    cache: "no-store",
  });

  return getCsrfToken();
}
