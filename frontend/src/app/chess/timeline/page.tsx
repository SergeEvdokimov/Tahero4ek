import Link from "next/link";
import { SiteShell } from "@/components/SiteShell";
import { getChessTimeline, getChessTimelineEvents } from "@/lib/portfolio";
import { ChessTimelineView } from "./ChessTimelineView";
import styles from "./timeline.module.css";

export const metadata = {
  alternates: { canonical: "/chess/timeline" },
  title: "Прогресс рейтинга — Serge Evdokimov",
  description: "Таймлайн шахматного рейтинга по платформам и контролям",
};

function defaultSeriesKey(
  options: { key: string; display: string }[],
): string {
  return (
    options.find((option) => option.key.includes("rapid"))?.key ??
    options[0]?.key ??
    ""
  );
}

export default async function ChessTimelinePage() {
  const data = await getChessTimeline();
  const series = defaultSeriesKey(data.dropdown_options);
  const initialEvents = await getChessTimelineEvents({
    series: series || undefined,
    page: 1,
  });

  return (
    <SiteShell active="chess">
      <div className={styles.page}>
        <Link className={styles.back} href="/chess">
          ← К шахматам
        </Link>
        <p className={styles.eyebrow}>Шахматы</p>
        <h1 className={styles.title}>
          {data.page_title || "Прогресс рейтинга"}
        </h1>
        <p className={styles.lead}>
          Динамика по платформам и контролям времени — график, ключевые метки и
          события.
        </p>

        <ChessTimelineView
          data={data}
          initialEvents={initialEvents}
          initialSeriesKey={series}
        />
      </div>
    </SiteShell>
  );
}
