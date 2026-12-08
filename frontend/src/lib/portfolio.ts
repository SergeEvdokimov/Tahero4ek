import { apiGet, apiPost } from "./api";
import type { ChessRiskResponse } from "./chessRiskTypes";
import type {
  ChessGameDetail,
  ChessGamesListResponse,
  ChessHomeResponse,
  ChessTimelineEventsResponse,
  ChessTimelineResponse,
  ExperienceDetail,
  ExperienceListResponse,
} from "./types";

export type SergeBotMode = {
  id: string;
  label: string;
};

export type SergeBotTimeControl = {
  id: string;
  label: string;
};

export type SergeBotConfig = {
  enabled: boolean;
  modes: SergeBotMode[];
  default_mode: string;
  time_controls?: SergeBotTimeControl[];
  default_time_control?: string;
};

export type SergeBotMoveRequest = {
  fen: string;
  mode: string;
  bot_color: "white" | "black";
  time_control: "bullet" | "blitz" | "rapid";
};

export type SergeBotMoveResponse = {
  move: string;
  san: string;
  mode: string;
  thinking_ms: number;
  source: string;
  opening_prior_used?: boolean;
};

function toQuery(params: Record<string, string | number | undefined | null>) {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined || value === null || value === "") continue;
    search.set(key, String(value));
  }
  const q = search.toString();
  return q ? `?${q}` : "";
}

export async function getExperienceList(
  params: { type?: string; page?: number | string },
  init?: RequestInit,
) {
  return apiGet<ExperienceListResponse>(
    `/experience/${toQuery({ type: params.type, page: params.page })}`,
    init,
  );
}

export async function getExperienceDetail(id: string | number) {
  return apiGet<ExperienceDetail>(`/experience/${id}/`);
}

export async function getChessHome() {
  return apiGet<ChessHomeResponse>("/chess/home/");
}

export async function getChessTimeline() {
  return apiGet<ChessTimelineResponse>("/chess/timeline/");
}

export async function getChessTimelineEvents(params: {
  series?: string;
  platform?: string;
  rating_type?: string;
  page?: number | string;
}) {
  return apiGet<ChessTimelineEventsResponse>(
    `/chess/timeline/events/${toQuery(params)}`,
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
    `/chess/games/${toQuery(params)}`,
  );
}

export async function getChessGame(slug: string) {
  return apiGet<ChessGameDetail>(`/chess/games/${slug}/`);
}

export async function getChessGameRisk(slug: string) {
  return apiGet<ChessRiskResponse>(`/chess/games/${slug}/risk/`);
}

export async function getSergeBotConfig() {
  return apiGet<SergeBotConfig>("/chess/sergebot/config/");
}

export async function postSergeBotMove(body: SergeBotMoveRequest) {
  return apiPost<SergeBotMoveResponse>("/chess/sergebot/move/", body);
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

const experienceMonth = new Intl.DateTimeFormat("ru-RU", {
  month: "long",
  timeZone: "UTC",
});

export function formatExperiencePeriod(item: Pick<ExperienceDetail, "start_date" | "end_date" | "currently_working">) {
  function month(value: string) {
    const date = new Date(value);
    return Number.isNaN(date.getTime()) ? value : `${experienceMonth.format(date)} ${date.getUTCFullYear()}`;
  }

  const start = month(item.start_date);
  if (item.currently_working) return `${start} — настоящее время`;
  if (!item.end_date || item.start_date.slice(0, 7) === item.end_date.slice(0, 7)) return start;
  return `${start} — ${month(item.end_date)}`;
}
