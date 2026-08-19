"use client";

import { useEffect, useId, useState } from "react";
import styles from "./game.module.css";

type Props = {
  pgn: string;
};

export function PgnBlock({ pgn }: Props) {
  const [copied, setCopied] = useState(false);
  const [open, setOpen] = useState(false);
  const titleId = useId();

  useEffect(() => {
    if (!open) return;

    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpen(false);
    };
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    window.addEventListener("keydown", onKey);

    return () => {
      document.body.style.overflow = prev;
      window.removeEventListener("keydown", onKey);
    };
  }, [open]);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(pgn);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1500);
    } catch {
      setCopied(false);
    }
  };

  return (
    <>
      <div className={styles.pgnHead}>
        <h3 className={styles.pgnTitle}>PGN</h3>
        <button type="button" className={styles.btnGhostSm} onClick={copy}>
          {copied ? "Скопировано" : "Копировать PGN"}
        </button>
      </div>

      <pre className={styles.pgnPreview} tabIndex={0}>
        {pgn}
      </pre>

      <button
        type="button"
        className={styles.btnGhostWide}
        onClick={() => setOpen(true)}
      >
        Показать весь текст
      </button>

      {open ? (
        <div
          className={styles.modalBackdrop}
          role="presentation"
          onClick={() => setOpen(false)}
        >
          <div
            className={styles.modal}
            role="dialog"
            aria-modal="true"
            aria-labelledby={titleId}
            onClick={(event) => event.stopPropagation()}
          >
            <div className={styles.modalHead}>
              <h3 id={titleId}>Полный PGN</h3>
              <div className={styles.modalActions}>
                <button
                  type="button"
                  className={styles.btnGhostSm}
                  onClick={copy}
                >
                  {copied ? "Скопировано" : "Копировать"}
                </button>
                <button
                  type="button"
                  className={styles.btnGhostSm}
                  onClick={() => setOpen(false)}
                >
                  Закрыть
                </button>
              </div>
            </div>
            <pre className={styles.pgnFull}>{pgn}</pre>
          </div>
        </div>
      ) : null}
    </>
  );
}
