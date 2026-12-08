"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { getApiBaseUrl } from "@/lib/api";
import { ensureCsrfCookie } from "@/lib/csrf";
import styles from "./chess.module.css";

type SyncResponse = {
  ok?: boolean;
  message?: string;
  detail?: string;
  ratings?: Array<{
    time_control: string;
    rating: number;
    games_played: number;
    changed: boolean;
  }>;
  puzzle?: {
    rating: number;
    changed: boolean;
  } | null;
};

export function LichessRatingSyncButton() {
  const router = useRouter();
  const [pending, setPending] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function syncRatings() {
    if (pending) return;
    setPending(true);
    setMessage(null);
    setError(null);

    try {
      const csrf = await ensureCsrfCookie();
      if (!csrf) {
        setError("Не удалось получить CSRF-токен.");
        return;
      }

      const response = await fetch(
        getApiBaseUrl() + "/staff/chess/ratings/sync/",
        {
          method: "POST",
          credentials: "include",
          headers: {
            Accept: "application/json",
            "Content-Type": "application/json",
            "X-CSRFToken": csrf,
          },
          body: "{}",
          cache: "no-store",
        },
      );

      const payload = (await response.json().catch(() => ({}))) as SyncResponse;
      if (!response.ok) {
        setError(payload.detail || "Ошибка обновления (" + response.status + ")");
        return;
      }

      const changed =
        payload.ratings?.filter((item) => item.changed).length ?? 0;
      const puzzleChanged = payload.puzzle?.changed ? 1 : 0;
      setMessage(
        changed + puzzleChanged > 0
          ? "Обновлено: " + (changed + puzzleChanged)
          : "Уже актуально",
      );
      router.refresh();
    } catch {
      setError("Не удалось связаться с API.");
    } finally {
      setPending(false);
    }
  }

  return (
    <div className={styles.ratingSyncWrap}>
      <button
        type="button"
        className={styles.btnStaff}
        onClick={syncRatings}
        disabled={pending}
      >
        {pending ? "Обновляю…" : "Обновить Lichess"}
      </button>
      {message ? (
        <span className={styles.ratingSyncStatus} role="status">
          {message}
        </span>
      ) : null}
      {error ? (
        <span className={styles.ratingSyncError} role="alert">
          {error}
        </span>
      ) : null}
    </div>
  );
}
