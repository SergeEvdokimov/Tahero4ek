"use client";

import { useMemo, useState } from "react";
import type { ChessTimelineResponse } from "@/lib/types";
import styles from "@/app/chess/chess.module.css";

type Props = {
  data: ChessTimelineResponse;
};

function monthLabel(value: string) {
  return new Date(value).toLocaleDateString("ru-RU", {
    month: "short",
  });
}

export function ChessRatingChart({ data }: Props) {
  const options = data.dropdown_options;
  const defaultKey =
    options.find((o) => o.key.includes("rapid"))?.key ?? options[0]?.key ?? "";
  const [key, setKey] = useState(defaultKey);
  const series = data.series[key];

  const chart = useMemo(() => {
    const points = series?.points ?? [];
    if (points.length < 1) return null;

    const ratings = points.map((p) => p.rating);
    const min = Math.min(...ratings);
    const max = Math.max(...ratings);
    const pad = Math.max(15, (max - min) * 0.15 || 30);
    const lo = Math.floor((min - pad) / 10) * 10;
    const hi = Math.ceil((max + pad) / 10) * 10;
    const mid = Math.round((lo + hi) / 2);

    const w = 340;
    const h = 180;
    const left = 40;
    const right = 28;
    const top = 14;
    const bottom = 28;
    const innerW = w - left - right;
    const innerH = h - top - bottom;

    const yFor = (rating: number) =>
      top + ((hi - rating) / (hi - lo || 1)) * innerH;

    const coords = points.map((p, i) => {
      const x =
        left +
        (points.length === 1 ? innerW / 2 : (i / (points.length - 1)) * innerW);
      return { x, y: yFor(p.rating) };
    });

    const path = coords
      .map((c, i) => `${i === 0 ? "M" : "L"} ${c.x.toFixed(1)} ${c.y.toFixed(1)}`)
      .join(" ");

    const yTicks = [hi, mid, lo];
    const xTickIndexes =
      points.length <= 3
        ? points.map((_, i) => i)
        : [0, Math.floor((points.length - 1) / 2), points.length - 1];

    const xTicks = [...new Set(xTickIndexes)].map((i, order, all) => {
      const x =
        left +
        (points.length === 1 ? innerW / 2 : (i / (points.length - 1)) * innerW);
      const anchor: "start" | "middle" | "end" =
        all.length === 1
          ? "middle"
          : order === 0
            ? "start"
            : order === all.length - 1
              ? "end"
              : "middle";
      return {
        x,
        label: monthLabel(points[i].date),
        anchor,
      };
    });

    return {
      w,
      h,
      path,
      coords,
      left,
      top,
      innerH,
      innerW,
      yTicks: yTicks.map((value) => ({ value, y: yFor(value) })),
      xTicks,
    };
  }, [series]);

  if (!data.rating_history_exists || options.length === 0) {
    return <p className={styles.muted}>История рейтинга пока пуста.</p>;
  }

  return (
    <div className={styles.chartBlock}>
      <div className={styles.chartHead}>
        <div className={styles.chartHeadTop}>
          <h3 className={styles.sideTitle}>Прогресс рейтинга</h3>
          <span className={styles.panelIcon} aria-hidden title="Прогресс">
            <svg
              viewBox="0 0 24 24"
              width="16"
              height="16"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.7"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <path d="M4 19h16" />
              <path d="M5 15l4-4 3 3 6-7" />
              <path d="M15 7h3v3" />
            </svg>
          </span>
        </div>
        <select
          className={styles.select}
          value={key}
          onChange={(e) => setKey(e.target.value)}
          aria-label="Категория рейтинга"
        >
          {options.map((opt) => (
            <option key={opt.key} value={opt.key}>
              {opt.display}
            </option>
          ))}
        </select>
      </div>

      {chart ? (
        <>
          <svg
            className={styles.chartSvg}
            viewBox={`0 0 ${chart.w} ${chart.h}`}
            role="img"
            aria-label="График рейтинга"
          >
            {chart.yTicks.map((tick) => (
              <g key={`y-${tick.value}`}>
                <line
                  x1={chart.left}
                  x2={chart.left + chart.innerW}
                  y1={tick.y}
                  y2={tick.y}
                  stroke="#ececec"
                  strokeWidth="1"
                />
                <text
                  className={styles.chartAxisText}
                  x={chart.left - 6}
                  y={tick.y + 3}
                  textAnchor="end"
                  fontSize="10"
                  fill="#5c5c5c"
                >
                  {tick.value}
                </text>
              </g>
            ))}

            <path
              d={chart.path}
              fill="none"
              stroke="#111"
              strokeWidth="2.2"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
            {chart.coords.map((c, i) => (
              <circle key={i} cx={c.x} cy={c.y} r="2.4" fill="#111" />
            ))}

            {chart.xTicks.map((tick, i) => (
              <text
                key={`x-${i}-${tick.label}`}
                className={styles.chartAxisText}
                x={tick.x}
                y={chart.top + chart.innerH + 18}
                textAnchor={tick.anchor}
                fontSize="10"
                fill="#5c5c5c"
              >
                {tick.label}
              </text>
            ))}
          </svg>
          {series ? (
            <p className={styles.chartStats}>
              {series.stats.rating_change > 0 ? "+" : ""}
              {series.stats.rating_change} · пик {series.stats.best_rating}
            </p>
          ) : null}
        </>
      ) : (
        <p className={styles.muted}>Нет точек для этой категории.</p>
      )}
    </div>
  );
}
