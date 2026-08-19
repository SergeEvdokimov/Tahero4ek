"use client";

import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import { getApiBaseUrl } from "@/lib/api";
import { ensureCsrfCookie } from "@/lib/csrf";
import styles from "./import.module.css";

type ImportSuccess = {
  ok: true;
  message: string;
  ready_to_publish: boolean;
  slug_note?: string | null;
  game: {
    id: number;
    slug: string;
    title: string;
    lichess_id: string;
    rating_delta: number | null;
    ready_to_publish: boolean;
    description_status?: string;
    description_error?: string;
    archive_path: string | null;
    admin_url: string;
  };
};

type ImportFailure = {
  detail?: string;
};

function titleNeedsAsciiSlugFallback(title: string): boolean {
  const trimmed = title.trim();
  if (!trimmed) return false;
  // Same idea as Django slugify(allow_unicode=False): only latin/digits/_/- remain.
  return trimmed.replace(/[^A-Za-z0-9\s_-]+/g, "").replace(/[\s_-]+/g, "-").replace(/^-+|-+$/g, "") === "";
}

function djangoAdminOrigin(apiBase: string): string {
  const fromEnv = (process.env.NEXT_PUBLIC_DJANGO_ORIGIN || "").replace(
    /\/$/,
    "",
  );
  if (fromEnv) return fromEnv;

  // Local Next (:3000) → Django admin lives on :8000.
  if (typeof window !== "undefined" && window.location.port === "3000") {
    return `${window.location.protocol}//${window.location.hostname}:8000`;
  }

  // Same-origin deploy (or absolute API base): derive from API if possible.
  if (apiBase.startsWith("http")) {
    try {
      return new URL(apiBase).origin;
    } catch {
      /* fall through */
    }
  }

  if (typeof window !== "undefined") {
    return window.location.origin;
  }
  return "";
}

export function LichessImportForm() {
  const [gameUrl, setGameUrl] = useState("");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [isFeatured, setIsFeatured] = useState(false);
  const [showOnHome, setShowOnHome] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [toastLeaving, setToastLeaving] = useState(false);
  const [result, setResult] = useState<ImportSuccess | null>(null);

  useEffect(() => {
    void ensureCsrfCookie();
  }, []);

  useEffect(() => {
    if (!error) return;

    setToastLeaving(false);
    const leaveTimer = window.setTimeout(() => setToastLeaving(true), 4600);
    const clearTimer = window.setTimeout(() => {
      setError(null);
      setToastLeaving(false);
    }, 5000);

    return () => {
      window.clearTimeout(leaveTimer);
      window.clearTimeout(clearTimer);
    };
  }, [error]);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setPending(true);
    setError(null);
    setToastLeaving(false);
    setResult(null);

    try {
      const csrf = await ensureCsrfCookie();
      if (!csrf) {
        setError(
          "Нет CSRF-токена. Обнови страницу или зайди через /account/login/.",
        );
        return;
      }

      const response = await fetch(
        `${getApiBaseUrl()}/staff/chess/games/import`,
        {
          method: "POST",
          credentials: "include",
          headers: {
            Accept: "application/json",
            "Content-Type": "application/json",
            "X-CSRFToken": csrf,
          },
          body: JSON.stringify({
            game_url: gameUrl.trim(),
            title: title.trim(),
            description: description.trim(),
            is_featured: isFeatured,
            show_on_home: showOnHome,
          }),
        },
      );

      const payload = (await response.json().catch(() => ({}))) as
        | ImportSuccess
        | ImportFailure;

      if (!response.ok) {
        let detail: string | null = null;
        if (
          payload &&
          typeof payload === "object" &&
          "detail" in payload &&
          typeof (payload as ImportFailure).detail === "string"
        ) {
          detail = (payload as ImportFailure).detail ?? null;
        }
        setError(detail || `Ошибка импорта (${response.status})`);
        return;
      }

      setResult(payload as ImportSuccess);
      setGameUrl("");
      setTitle("");
      setDescription("");
      setIsFeatured(false);
      setShowOnHome(false);
    } catch {
      setError("Не удалось связаться с API. Проверь, что Django запущен.");
    } finally {
      setPending(false);
    }
  }

  const adminHref = result
    ? `${djangoAdminOrigin(getApiBaseUrl())}${result.game.admin_url}`
    : null;

  const cyrillicTitleWarning = titleNeedsAsciiSlugFallback(title);

  return (
    <div className={styles.shell}>
      {error ? (
        <div
          className={`${styles.toastHost}${toastLeaving ? ` ${styles.toastLeaving}` : ""}`}
          role="status"
          aria-live="polite"
        >
          <div className={styles.toast} role="alert">
            {error}
          </div>
        </div>
      ) : null}

      <div
        className={`${styles.wrap}${result ? ` ${styles.wrapWithResult}` : ""}`}
      >
        {result ? (
          <div
            className={`${styles.result}${
              result.ready_to_publish
                ? ` ${styles.success}`
                : ` ${styles.warning}`
            }`}
            role="status"
          >
            <p className={styles.resultMessage}>
              {result.ready_to_publish
                ? "Все получилось, партия уже доступна"
                : "Партия требует ручной донастройки"}
            </p>
            {result.game.description_status === "pending" ||
            result.game.description_status === "running" ? (
              <p className={styles.meta}>
                AI-описание генерируется в фоне — обнови страницу партии чуть
                позже.
              </p>
            ) : null}
            <div className={styles.actions}>
              {adminHref ? (
                <a className={styles.actionPrimary} href={adminHref}>
                  Открыть в админке
                </a>
              ) : null}
              {result.game.archive_path ? (
                <Link
                  className={styles.actionGhost}
                  href={result.game.archive_path}
                >
                  Показать в архиве
                </Link>
              ) : null}
            </div>
          </div>
        ) : null}

        <form className={styles.form} onSubmit={onSubmit}>
          <label className={`${styles.field} ${styles.fieldUrl}`}>
            <span className={styles.labelRow}>
              Ссылка Lichess
              <span className={styles.labelHint}>
                можно с <code>{"/white#42"}</code>
              </span>
            </span>
            <input
              className={styles.input}
              value={gameUrl}
              onChange={(e) => setGameUrl(e.target.value)}
              placeholder="https://lichess.org/xxxxxxxx"
              required
              autoComplete="off"
            />
          </label>

          <div className={styles.fieldsRow}>
            <label className={`${styles.field} ${styles.fieldTitle}`}>
              <span>
                Название <em>(если пусто — из дебюта и соперника)</em>
              </span>
              <input
                className={styles.input}
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Например: Красивый мат на 1800"
                autoComplete="off"
              />
              {cyrillicTitleWarning ? (
                <p className={styles.fieldHint} role="status">
                  Без латиницы slug будет <code>lichess-…</code> — название
                  сохранится, slug можно поправить в админке.
                </p>
              ) : null}
            </label>

            <label className={`${styles.field} ${styles.fieldDesc}`}>
              <span>
                Описание <em>(если пусто — напишет GigaChat)</em>
              </span>
              <textarea
                className={styles.textarea}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                rows={4}
                placeholder="Свой текст не перезаписывается. Пустое поле — очередь GigaChat."
              />
            </label>
          </div>

          <div className={styles.formFooter}>
            <div className={styles.checks}>
              <label className={styles.check}>
                <input
                  type="checkbox"
                  checked={isFeatured}
                  onChange={(e) => setIsFeatured(e.target.checked)}
                />
                <span>Избранная</span>
              </label>
              <label className={styles.check}>
                <input
                  type="checkbox"
                  checked={showOnHome}
                  onChange={(e) => setShowOnHome(e.target.checked)}
                />
                <span>На главной шахмат</span>
              </label>
            </div>

            <button className={styles.submit} type="submit" disabled={pending}>
              {pending ? "Импортирую…" : "Импортировать"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
