"use client";

import { useEffect, useMemo, useState } from "react";
import { getChessTimelineEvents } from "@/lib/portfolio";
import type {
  ChessTimelineEventsResponse,
  ChessTimelineResponse,
  TimelinePoint,
} from "@/lib/types";
import styles from "./timeline.module.css";

type Props = {
  data: ChessTimelineResponse;
  initialEvents: ChessTimelineEventsResponse;
  initialSeriesKey: string;
};

const PLATFORM_FILTERS = [
  { value: "all", label: "Все" },
  { value: "lichess", label: "Lichess" },
  { value: "chesscom", label: "Chess.com" },
] as const;

const CONTROL_FILTERS = [
  { value: "all", label: "Все" },
  { value: "rapid", label: "Rapid" },
  { value: "blitz", label: "Blitz" },
  { value: "bullet", label: "Bullet" },
  { value: "classical", label: "Classical" },
] as const;

function formatMonthYear(value: string) {
  const date = new Date(value);
  const label = date.toLocaleDateString("ru-RU", {
    month: "long",
    year: "numeric",
  });
  return label.charAt(0).toUpperCase() + label.slice(1);
}

function formatShortDate(value: string) {
  return new Date(value).toLocaleDateString("ru-RU", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

function monthKey(value: string) {
  const d = new Date(value);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
}

function deltaClass(delta: number | null) {
  if (delta == null || delta === 0) return styles.deltaFlat;
  return delta > 0 ? styles.deltaUp : styles.deltaDown;
}

function formatDelta(delta: number | null) {
  if (delta == null) return "—";
  if (delta > 0) return `+${delta}`;
  return String(delta);
}

function appendUniqueEvents(
  existing: TimelinePoint[],
  incoming: TimelinePoint[],
) {
  const seen = new Set(
    existing.map(
      (row) =>
        `${row.platform_raw}-${row.rating_type_raw}-${row.date}-${row.created_at}`,
    ),
  );
  const next = [...existing];
  for (const row of incoming) {
    const key = `${row.platform_raw}-${row.rating_type_raw}-${row.date}-${row.created_at}`;
    if (seen.has(key)) continue;
    seen.add(key);
    next.push(row);
  }
  return next;
}

export function ChessTimelineView({
  data,
  initialEvents,
  initialSeriesKey,
}: Props) {
  const [platform, setPlatform] =
    useState<(typeof PLATFORM_FILTERS)[number]["value"]>("all");
  const [control, setControl] =
    useState<(typeof CONTROL_FILTERS)[number]["value"]>("all");

  const filteredOptions = useMemo(() => {
    return data.dropdown_options.filter((opt) => {
      const [p, c] = opt.key.split("_");
      if (platform !== "all" && p !== platform) return false;
      if (control !== "all" && c !== control) return false;
      return true;
    });
  }, [control, data.dropdown_options, platform]);

  const [seriesKey, setSeriesKey] = useState(initialSeriesKey);

  const activeSeriesKey = useMemo(() => {
    if (filteredOptions.some((o) => o.key === seriesKey)) return seriesKey;
    return filteredOptions[0]?.key ?? "";
  }, [filteredOptions, seriesKey]);

  const series = activeSeriesKey ? data.series[activeSeriesKey] : undefined;

  const [events, setEvents] = useState(initialEvents.results);
  const [eventsPage, setEventsPage] = useState(initialEvents.page);
  const [eventsHasMore, setEventsHasMore] = useState(
    initialEvents.page < initialEvents.num_pages,
  );
  const [eventsCount, setEventsCount] = useState(initialEvents.count);
  const [loadingEvents, setLoadingEvents] = useState(false);
  const [loadingMoreEvents, setLoadingMoreEvents] = useState(false);
  const [eventsError, setEventsError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function loadFirstPage() {
      if (!activeSeriesKey) {
        setEvents([]);
        setEventsPage(1);
        setEventsHasMore(false);
        setEventsCount(0);
        return;
      }

      if (
        activeSeriesKey === initialSeriesKey &&
        initialEvents.filters.series === initialSeriesKey
      ) {
        setEvents(initialEvents.results);
        setEventsPage(initialEvents.page);
        setEventsHasMore(initialEvents.page < initialEvents.num_pages);
        setEventsCount(initialEvents.count);
        setEventsError(null);
        return;
      }

      setLoadingEvents(true);
      setEventsError(null);
      try {
        const payload = await getChessTimelineEvents({
          series: activeSeriesKey,
          page: 1,
        });
        if (cancelled) return;
        setEvents(payload.results);
        setEventsPage(payload.page);
        setEventsHasMore(payload.page < payload.num_pages);
        setEventsCount(payload.count);
      } catch {
        if (cancelled) return;
        setEventsError("Не удалось загрузить события.");
        setEvents([]);
        setEventsHasMore(false);
      } finally {
        if (!cancelled) setLoadingEvents(false);
      }
    }

    void loadFirstPage();
    return () => {
      cancelled = true;
    };
  }, [activeSeriesKey, initialEvents, initialSeriesKey]);

  const monthGroups = useMemo(() => {
    const map = new Map<string, TimelinePoint[]>();
    for (const row of events) {
      const key = monthKey(row.date);
      const list = map.get(key) ?? [];
      list.push(row);
      map.set(key, list);
    }
    return [...map.entries()];
  }, [events]);

  const loadMoreEvents = async () => {
    if (loadingMoreEvents || !eventsHasMore || !activeSeriesKey) return;

    setLoadingMoreEvents(true);
    setEventsError(null);
    try {
      const payload = await getChessTimelineEvents({
        series: activeSeriesKey,
        page: eventsPage + 1,
      });
      setEvents((prev) => appendUniqueEvents(prev, payload.results));
      setEventsPage(payload.page);
      setEventsHasMore(payload.page < payload.num_pages);
      setEventsCount(payload.count);
    } catch {
      setEventsError("Не удалось подгрузить события. Попробуй ещё раз.");
    } finally {
      setLoadingMoreEvents(false);
    }
  };

  const chart = useMemo(() => {
    const points = series?.points ?? [];
    if (points.length < 1) return null;

    const ratings = points.map((p) => p.rating);
    const min = Math.min(...ratings);
    const max = Math.max(...ratings);
    const pad = Math.max(20, (max - min) * 0.12 || 40);
    const lo = Math.floor((min - pad) / 50) * 50;
    const hi = Math.ceil((max + pad) / 50) * 50;
    const mid = Math.round((lo + hi) / 2);

    const w = 720;
    const h = 260;
    const left = 44;
    const right = 16;
    const top = 16;
    const bottom = 32;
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

    const xTickIndexes =
      points.length <= 4
        ? points.map((_, i) => i)
        : [0, Math.floor((points.length - 1) / 3), Math.floor(((points.length - 1) * 2) / 3), points.length - 1];

    return {
      w,
      h,
      left,
      top,
      innerW,
      innerH,
      path,
      coords,
      yTicks: [hi, mid, lo].map((value) => ({ value, y: yFor(value) })),
      xTicks: [...new Set(xTickIndexes)].map((i) => ({
        x:
          left +
          (points.length === 1
            ? innerW / 2
            : (i / (points.length - 1)) * innerW),
        label: new Date(points[i].date).toLocaleDateString("ru-RU", {
          month: "short",
          year: "2-digit",
        }),
      })),
    };
  }, [series]);

  const stats = series?.stats;
  const currentRating = series?.points?.length
    ? series.points[series.points.length - 1].rating
    : null;
  const sinceLabel = series?.points?.length
    ? formatShortDate(series.points[0].date)
    : null;

  return (
    <div className={styles.layout}>
      <aside>
        <section className={styles.panel}>
          <h2 className={styles.panelTitle}>Фильтры</h2>

          <div className={styles.filterGroup}>
            <p className={styles.filterLabel}>Платформа</p>
            <div className={styles.chips}>
              {PLATFORM_FILTERS.map((item) => (
                <button
                  key={item.value}
                  type="button"
                  className={
                    platform === item.value ? styles.chipActive : styles.chip
                  }
                  onClick={() => setPlatform(item.value)}
                >
                  {item.label}
                </button>
              ))}
            </div>
          </div>

          <div className={styles.filterGroup}>
            <p className={styles.filterLabel}>Контроль времени</p>
            <div className={styles.chips}>
              {CONTROL_FILTERS.map((item) => (
                <button
                  key={item.value}
                  type="button"
                  className={
                    control === item.value ? styles.chipActive : styles.chip
                  }
                  onClick={() => setControl(item.value)}
                >
                  {item.label}
                </button>
              ))}
            </div>
          </div>
        </section>

        <section className={styles.panel}>
          <h2 className={styles.panelTitle}>Сводка</h2>
          {stats && currentRating != null ? (
            <ul className={styles.summaryList}>
              <li>
                <span>Текущий</span>
                <strong>{currentRating}</strong>
              </li>
              <li>
                <span>Пик</span>
                <strong>{stats.best_rating}</strong>
              </li>
              <li>
                <span>Записей</span>
                <strong>{stats.total_records}</strong>
              </li>
              <li>
                <span>Рост</span>
                <strong>
                  {stats.rating_change > 0 ? "+" : ""}
                  {stats.rating_change}
                </strong>
              </li>
            </ul>
          ) : (
            <p className={styles.empty}>Выберите серию с данными.</p>
          )}

          <div className={styles.infoBox}>
            <span className={styles.infoIcon} aria-hidden>
              <svg
                viewBox="0 0 24 24"
                width="14"
                height="14"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.8"
              >
                <circle cx="12" cy="12" r="8" />
                <path d="M12 10v5" />
                <path d="M12 7.5h.01" />
              </svg>
            </span>
            <p>
              Таймлайн показывает ключевые изменения рейтинга и события. Δ
              считается между соседними точками одной серии.
            </p>
          </div>
        </section>
      </aside>

      <div className={styles.mainCol}>
        <section className={styles.panel}>
          <div className={styles.chartPanelHead}>
            <h2 className={styles.panelTitle}>
              График
            </h2>
            {filteredOptions.length > 0 ? (
              <select
                className={styles.select}
                value={activeSeriesKey}
                onChange={(e) => setSeriesKey(e.target.value)}
                aria-label="Серия рейтинга"
              >
                {filteredOptions.map((opt) => (
                  <option key={opt.key} value={opt.key}>
                    {opt.display}
                  </option>
                ))}
              </select>
            ) : null}
          </div>

          {!data.rating_history_exists || !chart ? (
            <p className={styles.empty}>Нет точек для выбранных фильтров.</p>
          ) : (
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
                  />
                  <text
                    className={styles.chartAxisText}
                    x={chart.left - 8}
                    y={tick.y + 3}
                    textAnchor="end"
                    fontSize="11"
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
                strokeWidth="2.4"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
              {chart.coords.map((c, i) => (
                <circle key={i} cx={c.x} cy={c.y} r="3" fill="#111" />
              ))}
              {chart.xTicks.map((tick, i) => (
                <text
                  key={`x-${i}`}
                  className={styles.chartAxisText}
                  x={tick.x}
                  y={chart.top + chart.innerH + 20}
                  textAnchor="middle"
                  fontSize="11"
                  fill="#5c5c5c"
                >
                  {tick.label}
                </text>
              ))}
            </svg>
          )}
        </section>

        {stats && currentRating != null ? (
          <div className={styles.statsRow}>
            <article className={styles.statCard}>
              <span>Текущий рейтинг</span>
              <strong>{currentRating}</strong>
            </article>
            <article className={styles.statCard}>
              <span>Пик</span>
              <strong>{stats.best_rating}</strong>
              <em>{formatShortDate(stats.best_date)}</em>
            </article>
            <article className={styles.statCard}>
              <span>Изменение</span>
              <strong>
                {stats.rating_change > 0 ? "+" : ""}
                {stats.rating_change}
              </strong>
              <em>
                {stats.change_percentage > 0 ? "+" : ""}
                {stats.change_percentage.toFixed(1)}%
              </em>
            </article>
            <article className={styles.statCard}>
              <span>Записей</span>
              <strong>{stats.total_records}</strong>
              {sinceLabel ? <em>с {sinceLabel}</em> : null}
            </article>
          </div>
        ) : null}

        <section className={styles.panel}>
          <div className={styles.eventsHead}>
            <h2 className={styles.timelineTitle}>События</h2>
            <p className={styles.found}>
              Событий: <strong>{eventsCount}</strong>
            </p>
          </div>

          {loadingEvents ? (
            <p className={styles.empty}>Загружаю…</p>
          ) : monthGroups.length === 0 ? (
            <p className={styles.empty}>Событий по фильтрам нет.</p>
          ) : (
            monthGroups.map(([key, rows]) => (
              <div key={key} className={styles.monthBlock}>
                <div className={styles.monthRow}>
                  <div className={styles.monthMeta}>
                    <span className={styles.monthDot} />
                    <p className={styles.monthLabel}>
                      {formatMonthYear(rows[0].date)}
                    </p>
                    <p className={styles.monthCount}>
                      {rows.length}{" "}
                      {rows.length === 1
                        ? "событие"
                        : rows.length < 5
                          ? "события"
                          : "событий"}
                    </p>
                  </div>
                  <ul className={styles.eventList}>
                    {rows.map((row) => (
                      <li
                        key={`${row.platform_raw}-${row.rating_type_raw}-${row.date}-${row.created_at}`}
                        className={styles.eventItem}
                      >
                        <span className={styles.eventRating}>{row.rating}</span>
                        <span className={deltaClass(row.delta)}>
                          {formatDelta(row.delta)}
                        </span>
                        <p className={styles.eventMeta}>
                          {row.platform} · {row.rating_type}
                          <br />
                          {formatShortDate(row.date)}
                          {row.type_display ? ` · ${row.type_display}` : ""}
                        </p>
                        <p className={styles.eventNotes}>
                          {row.notes?.trim() || row.event}
                        </p>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            ))
          )}

          {eventsHasMore || eventsError ? (
            <div className={styles.pager}>
              {eventsError ? (
                <p className={styles.loadError} role="alert">
                  {eventsError}
                </p>
              ) : null}
              {eventsHasMore ? (
                <button
                  type="button"
                  className={styles.btnGhostWide}
                  onClick={loadMoreEvents}
                  disabled={loadingMoreEvents || loadingEvents}
                >
                  {loadingMoreEvents ? "Загружаю…" : "Показать ещё"}
                </button>
              ) : null}
            </div>
          ) : null}
        </section>
      </div>
    </div>
  );
}
