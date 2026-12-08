"use client";

import { useEffect, useRef, useState } from "react";
import { BoardThumb } from "@/components/BoardThumb";
import styles from "./game.module.css";

type Props = {
  embedUrl: string;
  gameUrl: string | null;
  title: string;
  thumbUrl?: string | null;
  seed: string;
};

/**
 * Lichess iframes stack poorly under ~640px.
 * Mobile: board preview + open on Lichess (no in-page widget).
 * Desktop: ResizeObserver-sized iframe.
 */
export function LichessEmbed({
  embedUrl,
  gameUrl,
  title,
  thumbUrl,
  seed,
}: Props) {
  const [narrow, setNarrow] = useState<boolean | null>(null);
  const wrapRef = useRef<HTMLDivElement>(null);
  const [height, setHeight] = useState(480);

  useEffect(() => {
    const mq = window.matchMedia("(max-width: 640px)");
    const apply = () => setNarrow(mq.matches);
    apply();
    mq.addEventListener("change", apply);
    return () => mq.removeEventListener("change", apply);
  }, []);

  useEffect(() => {
    if (narrow !== false) return;
    const el = wrapRef.current;
    if (!el) return;

    const update = () => {
      const w = el.clientWidth;
      if (w <= 0) return;
      setHeight(Math.max(420, Math.round((w * 10) / 16)));
    };

    update();
    const ro = new ResizeObserver(update);
    ro.observe(el);
    return () => ro.disconnect();
  }, [narrow]);

  if (narrow === null || narrow) {
    return (
      <div className={styles.mobileEmbed}>
        <div className={styles.mobileBoard}>
          <BoardThumb seed={seed} src={thumbUrl} />
        </div>
        <div className={styles.mobileEmbedActions}>
          {gameUrl ? (
            <a
              className={styles.btnPrimary}
              href={gameUrl}
              target="_blank"
              rel="noopener noreferrer"
            >
              Смотреть на Lichess ↗
            </a>
          ) : null}
        </div>
      </div>
    );
  }

  return (
    <div className={styles.embedBlock}>
      <div
        ref={wrapRef}
        className={styles.embed}
        style={{ height, minHeight: height }}
      >
        <iframe
          src={embedUrl}
          title={`Партия ${title}`}
          allowFullScreen
        />
      </div>
    </div>
  );
}
