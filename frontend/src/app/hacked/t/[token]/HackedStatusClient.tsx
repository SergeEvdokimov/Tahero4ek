"use client";

import Link from "next/link";
import { useSyncExternalStore } from "react";
import styles from "../../hacked.module.css";

export type StatusPayload = {
  status: string;
  status_display: string;
  category: string;
  category_display: string;
  title: string;
  author: string;
  created_at: string;
  updated_at: string;
  replies?: { message: string; created_at: string }[];
  timeline?: { status: string; label: string; created_at: string }[];
};

type Props = {
  token: string;
  initial: StatusPayload | null;
};

export function HackedStatusClient({ initial }: Props) {
  const data = initial;
  const author = (data?.author || "").trim();
  const replies = (data?.replies || []).filter((row) => row.message.trim());
  const timeline = data?.timeline || [];

  return (
    <div className={`${styles.page} ${styles.statusPage}`}>
      <p className={styles.statusBack}>
        <Link href="/hacked">← К форме</Link>
      </p>
      <p className={styles.statusKicker}>INCIDENT</p>
      <div className={styles.heroText}>
        <h1 className={styles.statusTitle}>
          {data ? data.title.trim() || "Без темы" : "Заявка не найдена"}
        </h1>
        {data ? (
          <div className={styles.statusHeroRow}>
            <span className={styles.statusBadge} data-status={data.status}>
              <IconDot />
              {data.status_display}
            </span>
            {author ? (
              <p className={styles.statusAuthor}>
                <span>Автор</span>
                {author}
              </p>
            ) : null}
          </div>
        ) : (
          <p className={styles.lead}>
            Проверьте ссылку или создайте новую заявку.
          </p>
        )}
      </div>
      <div className={styles.heroVisual} aria-hidden />

      {data ? (
        <div className={styles.statusLower}>
          {timeline.length ? (
            <ol className={styles.timeline}>
              {timeline.map((item) => (
                <li
                  key={`${item.status}-${item.created_at}`}
                  data-status={item.status}
                >
                  <span className={styles.timelineDot} />
                  <div>
                    <strong>{item.label}</strong>
                    <LocalStamp iso={item.created_at} />
                  </div>
                </li>
              ))}
            </ol>
          ) : (
            <span />
          )}
          <dl className={styles.statusStrip}>
            <div>
              <span className={styles.statusStripIcon}>
                <IconLayers />
              </span>
              <div>
                <dt>Категория</dt>
                <dd>{data.category_display}</dd>
              </div>
            </div>
          </dl>
        </div>
      ) : null}

      {replies.length ? (
        <section className={styles.statusReplies}>
          <h2>Ответ</h2>
          {replies.map((row) => (
            <p key={row.created_at + row.message}>{row.message}</p>
          ))}
        </section>
      ) : null}
    </div>
  );
}

// The local time zone is available only in the browser. Keep SSR and
// hydration on the same placeholder until the client snapshot is read.
const subscribeToLocalStamp = () => () => {};
const serverStamp = () => "—";

function LocalStamp({ iso }: { iso: string }) {
  return useSyncExternalStore(
    subscribeToLocalStamp,
    () => formatStamp(iso),
    serverStamp,
  );
}

function formatStamp(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  const pad = (value: number) => String(value).padStart(2, "0");
  return (
    `${pad(date.getDate())}.${pad(date.getMonth() + 1)}.${date.getFullYear()}, ` +
    `${pad(date.getHours())}:${pad(date.getMinutes())}`
  );
}

function IconDot() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden>
      <circle cx="12" cy="12" r="7" />
      <circle cx="12" cy="12" r="2.25" fill="currentColor" stroke="none" />
    </svg>
  );
}

function IconLayers() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden>
      <path d="m12 4 8 4-8 4-8-4 8-4Z" strokeLinejoin="round" />
      <path d="m4 12 8 4 8-4M4 16l8 4 8-4" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

