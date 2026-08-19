"use client";

import { useState } from "react";
import styles from "@/app/portfolio.module.css";

export function CopyPgn({ pgn }: { pgn: string }) {
  const [done, setDone] = useState(false);

  if (!pgn) return null;

  return (
    <div>
      <div className={`${styles.btnRow} ${styles.btnRowBeforePgn}`}>
        <button
          type="button"
          className={styles.btnGhost}
          onClick={async () => {
            try {
              await navigator.clipboard.writeText(pgn);
              setDone(true);
              window.setTimeout(() => setDone(false), 1500);
            } catch {
              setDone(false);
            }
          }}
        >
          {done ? "Скопировано" : "Копировать PGN"}
        </button>
      </div>
      <pre className={styles.pgn}>{pgn}</pre>
    </div>
  );
}
