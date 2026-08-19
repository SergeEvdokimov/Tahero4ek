import { apiGet } from "./api";
import type {
  ChessGameDetail,
  ChessGamesListResponse,
  ChessHomeResponse,
  ChessTimelineEventsResponse,
  ChessTimelineResponse,
  ExperienceDetail,
  ExperienceListResponse,
} from "./types";

function toQuery(params: Record<string, string | number | undefined | null>) {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined || value === null || value === "") continue;
    search.set(key, String(value));
  }
  const q = search.toString();
  return q ? `?${q}` : "";
}

export async function getExperienceList(params: {
  type?: string;
  page?: number | string;
}) {
  return apiGet<ExperienceListResponse>(
    `/experience/${toQuery({ type: params.type, page: params.page })}`,
  );
}

export async function getExperienceDetail(id: string | number) {
  return apiGet<ExperienceDetail>(`/experience/${id}/`);
}

export async function getChessHome() {
  return apiGet<ChessHomeResponse>("/chess/home/");
}

export async function getChessTimeline() {
  return apiGet<ChessTimelineResponse>("/chess/timeline");
}

export async function getChessTimelineEvents(params: {
  series?: string;
  platform?: string;
  rating_type?: string;
  page?: number | string;
}) {
  return apiGet<ChessTimelineEventsResponse>(
    `/chess/timeline/events${toQuery(params)}`,
  );
}

export async function getChessGames(params: {
  platform?: string;
  result?: string;
  time_control?: string;
  search?: string;
  sort?: string;
  page?: number | string;
}) {
  return apiGet<ChessGamesListResponse>(
    `/chess/games${toQuery(params)}`,
  );
}

export async function getChessGame(slug: string) {
  return apiGet<ChessGameDetail>(`/chess/games/${slug}/`);
}

export function formatBytes(size: number | null): string {
  if (size == null || size <= 0) return "—";
  if (size < 1024) return `${size} B`;
  if (size < 1024 * 1024) return `${(size / 1024).toFixed(1)} KB`;
  return `${(size / (1024 * 1024)).toFixed(1)} MB`;
}

export function formatDate(value: string | null | undefined): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleDateString("ru-RU", {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}
