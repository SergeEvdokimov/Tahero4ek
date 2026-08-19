import { cookies } from "next/headers";
import { notFound } from "next/navigation";
import { getApiBaseUrl } from "@/lib/api";

export type StaffMeResponse = {
  authenticated: boolean;
  is_staff: boolean;
  is_verified: boolean;
  username: string;
};

async function fetchStaffMe(): Promise<StaffMeResponse | null> {
  const cookieStore = await cookies();
  const cookieHeader = cookieStore
    .getAll()
    .map((cookie) => `${cookie.name}=${cookie.value}`)
    .join("; ");

  const response = await fetch(`${getApiBaseUrl()}/auth/me/`, {
    headers: {
      Accept: "application/json",
      ...(cookieHeader ? { Cookie: cookieHeader } : {}),
    },
    cache: "no-store",
  });

  if (!response.ok) {
    return null;
  }

  const payload = (await response.json()) as StaffMeResponse;
  if (
    !payload.authenticated ||
    !payload.is_staff ||
    !payload.is_verified
  ) {
    return null;
  }

  return payload;
}

/**
 * Soft staff probe for public pages: returns null for guests / unverified.
 */
export async function getVerifiedStaffOrNull(): Promise<StaffMeResponse | null> {
  return fetchStaffMe();
}

/**
 * Gate staff-only Next pages using the Django session + OTP-verified staff check.
 * Unauthorized visitors get a 404 so the route stays unadvertised.
 */
export async function requireVerifiedStaff(): Promise<StaffMeResponse> {
  const staff = await fetchStaffMe();
  if (!staff) {
    notFound();
  }
  return staff;
}
