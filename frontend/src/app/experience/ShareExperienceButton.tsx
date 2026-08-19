"use client";

import { useState } from "react";
import styles from "./experience.module.css";

export function ShareExperienceButton() {
  const [copied, setCopied] = useState(false);

  return (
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
      <svg
        viewBox="0 0 24 24"
        width="16"
        height="16"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.8"
        aria-hidden
      >
        <circle cx="18" cy="5" r="2.5" />
        <circle cx="6" cy="12" r="2.5" />
        <circle cx="18" cy="19" r="2.5" />
        <path d="M8.4 13.2 15.6 17.3M15.5 6.7 8.5 10.7" />
      </svg>
      {copied ? "Скопировано" : "Поделиться"}
    </button>
  );
}
