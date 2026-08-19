"use client";

import { useState } from "react";
import styles from "./BoardThumb.module.css";

/**
 * Board preview: real image when available, otherwise a deterministic
 * placeholder pattern. Falls back to placeholder if the image URL 404s.
 */
export function BoardThumb({
  seed,
  src,
}: {
  seed: string;
  src?: string | null;
}) {
  const [failed, setFailed] = useState(false);
  const showImage = Boolean(src) && !failed;

  if (showImage) {
    return (
      // eslint-disable-next-line @next/next/no-img-element
      <img
        src={src as string}
        alt=""
        aria-hidden
        draggable={false}
        onError={() => setFailed(true)}
        className={styles.image}
      />
    );
  }

  const hash = [...seed].reduce((acc, ch) => acc + ch.charCodeAt(0), 0);
  const variant = hash % 3;
  const offset = variant;

  const piecesSets: Array<Array<[number, string]>> = [
    [
      [0, "♜"],
      [4, "♚"],
      [18, "♞"],
      [27, "♝"],
      [36, "♙"],
      [45, "♘"],
      [52, "♙"],
      [60, "♔"],
    ],
    [
      [1, "♞"],
      [4, "♚"],
      [12, "♟"],
      [28, "♛"],
      [35, "♙"],
      [42, "♘"],
      [51, "♗"],
      [59, "♕"],
      [61, "♔"],
    ],
    [
      [0, "♜"],
      [7, "♜"],
      [11, "♟"],
      [20, "♝"],
      [33, "♘"],
      [37, "♙"],
      [44, "♗"],
      [56, "♖"],
      [60, "♔"],
    ],
  ];

  const pieces = new Map(piecesSets[offset]);

  return (
    <div aria-hidden className={styles.grid}>
      {Array.from({ length: 64 }).map((_, index) => {
        const isLight = Math.floor(index / 8) % 2 === index % 2;
        const piece = pieces.get(index);
        return (
          <span
            key={index}
            className={
              `${styles.square} ${isLight ? styles.light : styles.dark}`
            }
          >
            {piece ?? ""}
          </span>
        );
      })}
    </div>
  );
}
