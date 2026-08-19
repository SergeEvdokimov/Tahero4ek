"use client";

import Link from "next/link";
import { BackButton } from "@/components/BackButton";
import { BrokenQueenIllustration } from "@/components/BrokenQueenIllustration";
import { SiteHeader } from "@/components/SiteHeader";
import styles from "./status.module.css";

export default function Error({
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <div className={styles.page}>
      <SiteHeader />
      <main className={styles.main}>
        <div className={styles.content}>
          <p className={styles.code}>500</p>
          <h1 className={styles.title}>Back-end уволился</h1>
          <p className={styles.lead}>
            На сервере что-то пошло не так. Можно обновить страницу или
            вернуться на главную — обычно это быстро проходит.
          </p>

          <div className={styles.actions}>
            <button type="button" className={styles.btnPrimary} onClick={reset}>
              Попробовать снова
            </button>
            <Link className={styles.btnGhost} href="/">
              На главную
            </Link>
            <BackButton className={styles.btnGhost}>Назад</BackButton>
          </div>

          <div className={styles.divider}>
            <span className={styles.dividerIcon} aria-hidden>
              ♛
            </span>
          </div>

          <p className={styles.note}>
            Ошибка 500 — сервер споткнулся, маршрут ещё на месте.
          </p>
        </div>

        <div className={styles.art}>
          <BrokenQueenIllustration className={styles.illustration} />
        </div>
      </main>
    </div>
  );
}
