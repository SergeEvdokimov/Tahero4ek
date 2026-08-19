"use client";

import { useState } from "react";
import styles from "./game.module.css";

type Props = {
  gameUrl: string | null;
};

export function GameActions({ gameUrl }: Props) {
  const [copied, setCopied] = useState(false);

  return (
    <div className={styles.actionStack}>
      {gameUrl ? (
        <a
          className={styles.btnPrimary}
          href={gameUrl}
          target="_blank"
          rel="noopener noreferrer"
        >
          Открыть на платформе ↗
        </a>
      ) : null}
      <button
        type="button"
        className={styles.btnGhost}
        onClick={async () => {
          try {
            await navigator.clipboard.writeText(window.location.href);
            setCopied(true);
            window.setTimeout(() => setCopied(false), 1500);
          } catch {
            setCopied(false);
          }
        }}
      >
        {copied ? "Ссылка скопирована" : "Копировать ссылку"}
      </button>
    </div>
  );
}
