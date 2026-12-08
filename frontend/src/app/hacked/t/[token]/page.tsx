import type { Metadata } from "next";
import { SiteShell } from "@/components/SiteShell";
import { getApiBaseUrl } from "@/lib/api";
import {
  HackedStatusClient,
  type StatusPayload,
} from "./HackedStatusClient";

export const metadata: Metadata = {
  title: "Статус сообщения об уязвимости",
  description: "Секретная ссылка статуса disclosure-заявки",
  referrer: "no-referrer",
  robots: { index: false, follow: false },
};

async function loadStatus(token: string): Promise<StatusPayload | null> {
  try {
    const response = await fetch(
      `${getApiBaseUrl()}/incident/t/${encodeURIComponent(token)}/`,
      {
        headers: { Accept: "application/json" },
        cache: "no-store",
      },
    );
    if (!response.ok) return null;
    return (await response.json()) as StatusPayload;
  } catch {
    return null;
  }
}

export default async function HackedStatusPage({
  params,
}: {
  params: Promise<{ token: string }>;
}) {
  const { token } = await params;
  const data = await loadStatus(token);

  return (
    <SiteShell active="hacked" showFooterQuotes={false}>
      <HackedStatusClient token={token} initial={data} />
    </SiteShell>
  );
}
