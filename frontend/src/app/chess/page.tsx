import Link from "next/link";
import { BoardThumb } from "@/components/BoardThumb";
import { LichessRatingSyncButton } from "./LichessRatingSyncButton";
import { ChessRatingChart } from "@/components/ChessRatingChart";
import { SiteShell } from "@/components/SiteShell";
import { formatDate, getChessHome, getChessTimeline } from "@/lib/portfolio";
import { getVerifiedStaffOrNull } from "@/lib/staff";
import type { ChessPuzzle, ChessRating, FeaturedGame } from "@/lib/types";
import styles from "./chess.module.css";

export const metadata = {
  alternates: { canonical: "/chess" },
  title: "Шахматы — Serge Evdokimov",
  description:
    "Рейтинги, партии и SergeBot — персональная модель на пуле, блице и рапиде",
};

function resultClass(result: string) {
  if (result === "win") return styles.badgeWin;
  if (result === "loss") return styles.badgeLoss;
  if (result === "draw") return styles.badgeDraw;
  return styles.badge;
}

function RatingSection({
  title,
  ratings,
}: {
  title: string;
  ratings: ChessRating[];
}) {
  if (ratings.length === 0) return null;
  return (
    <div className={styles.platformBlock}>
      <p className={styles.platformName}>{title}</p>
      {ratings.map((r) => (
        <div
          key={`${r.platform}-${r.time_control}`}
          className={styles.ratingRow}
        >
          <span>{r.time_control_display}</span>
          <span className={styles.ratingValue}>{r.rating}</span>
          <span className={styles.ratingPeak}>
            пик {r.peak_rating ?? "—"}
          </span>
        </div>
      ))}
    </div>
  );
}

function PuzzleSection({ puzzles }: { puzzles: ChessPuzzle[] }) {
  if (puzzles.length === 0) return null;
  return (
    <div className={styles.platformBlock}>
      <p className={styles.platformName}>Задачи</p>
      {puzzles.map((p) => (
        <div
          key={`${p.platform}-${p.puzzle_rating}`}
          className={styles.ratingRow}
        >
          <span>{p.platform_display}</span>
          <span className={styles.ratingValue}>{p.puzzle_rating}</span>
          <span className={styles.ratingGames}>
            {p.puzzles_solved}
            {p.success_rate != null ? ` · ${p.success_rate}%` : ""}
          </span>
        </div>
      ))}
    </div>
  );
}

function FeaturedGameRow({ game }: { game: FeaturedGame }) {
  return (
    <Link href={`/chess/games/${game.slug}`} className={styles.gameItem}>
      <div className={styles.thumb}>
        <BoardThumb seed={game.slug} src={game.thumb_url} />
      </div>
      <div className={styles.gameBody}>
        <div className={styles.badgeRow}>
          <span className={`${styles.badge} ${resultClass(game.result)}`}>
            {game.result_display}
          </span>
        </div>
        <h3 className={styles.gameTitle}>{game.title}</h3>
        <p className={styles.gameMeta}>
          vs {game.opponent} · {game.time_control_display} ·{" "}
          {formatDate(game.date_played)}
        </p>
        {game.short_description ? (
          <p className={styles.gameDesc}>
            {game.short_description.length > 120
              ? `${game.short_description.slice(0, 120).trim()}…`
              : game.short_description}
          </p>
        ) : null}
      </div>
    </Link>
  );
}

export default async function ChessHomePage() {
  const [data, timeline, staff] = await Promise.all([
    getChessHome(),
    getChessTimeline(),
    getVerifiedStaffOrNull(),
  ]);

  return (
    <SiteShell active="chess">
      <div className={styles.page}>
        <section className={styles.hero}>
          <div>
            <p className={styles.eyebrow}>Шахматы</p>
            <h1 className={styles.title}>
              {data.page_title || "Шахматный профиль"}
            </h1>
            <p className={styles.lead}>
              Рейтинги, избранные партии и прогресс по контролям. Коротко и по
              делу — без лишней статы сверху.
            </p>
            {staff ? (
              <div className={styles.heroActions}>
                <Link className={styles.btnStaff} href="/chess/add">
                  Добавить партию
                </Link>
                <LichessRatingSyncButton />
              </div>
            ) : null}
          </div>
          <div className={styles.heroArt} aria-hidden>
            <div className={styles.heroGrid} />
            <span className={styles.heroKnight}>♞</span>
          </div>
        </section>

        <section className={styles.sergebotCta}>
          <div className={styles.sergebotCtaText}>
            <h2 className={styles.sergebotCtaTitle}>Сыграть и разобрать партию</h2>
            <div className={styles.chessActions}>
              <Link className={styles.btnPrimary} href="/chess/play">Сыграть с SergeBot</Link>
              <Link className={styles.btnGhost} href="/chess/games">Разобрать партию</Link>
            </div>
            <p className={styles.sergebotCtaLead}>
              SergeBot учится на моих партиях пули, блица и рапида.
              Stockfish предлагает ходы, CatBoost выбирает те, которые ближе
              к моему стилю. В архиве Chess Risk показывает, где вырос риск ошибки.
            </p>
            <ul className={styles.sergebotStats}>
              <li>5800+ партий</li>
              <li>~198k позиций</li>
              <li>Top-1 51.2% vs 41.6% SF</li>
              <li>Пуля · блиц · рапид</li>
            </ul>
          </div>
        </section>

        <div className={styles.layout}>
          <aside>
            <section className={styles.panel}>
              <div className={styles.panelHead}>
                <h2 className={styles.panelTitle}>Рейтинги</h2>
                <span className={styles.panelIcon} aria-hidden>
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
                    <path d="M8 21h8" />
                    <path d="M12 17v4" />
                    <path d="M7 4h10v5a5 5 0 0 1-10 0V4Z" />
                    <path d="M7 6H5a2 2 0 0 0 2 4" />
                    <path d="M17 6h2a2 2 0 0 1-2 4" />
                  </svg>
                </span>
              </div>
              <RatingSection title="Lichess" ratings={data.lichess_ratings} />
              <RatingSection
                title="Chess.com"
                ratings={data.chesscom_ratings}
              />
              <PuzzleSection puzzles={data.puzzles} />
              {data.lichess_ratings.length === 0 &&
              data.chesscom_ratings.length === 0 &&
              data.puzzles.length === 0 ? (
                <p className={styles.empty}>Рейтинги пока не загружены.</p>
              ) : null}
            </section>
          </aside>

          <section className={styles.gamesCol}>
            <div className={styles.panel}>
              <div className={styles.gamesHead}>
                <div className={styles.gamesHeadLeft}>
                  <h2 className={styles.panelTitle}>Избранные партии</h2>
                  <Link href="/chess/games">Смотреть все</Link>
                </div>
                <span className={styles.panelIcon} aria-hidden>
                  <svg
                    viewBox="0 0 24 24"
                    width="16"
                    height="16"
                    fill="currentColor"
                  >
                    <path d="M6.5 3.75A1.75 1.75 0 0 0 4.75 5.5v14.1c0 .55.6.9 1.07.62L12 16.7l6.18 3.52c.47.28 1.07-.07 1.07-.62V5.5A1.75 1.75 0 0 0 17.5 3.75h-11Z" />
                  </svg>
                </span>
              </div>

              {data.featured_games.length === 0 ? (
                <p className={styles.empty}>Избранных партий пока нет.</p>
              ) : (
                <div className={styles.gameList}>
                  {data.featured_games.map((game) => (
                    <FeaturedGameRow key={game.slug} game={game} />
                  ))}
                </div>
              )}

              <div className={styles.gamesFooter}>
                <Link className={styles.btnGhost} href="/chess/games">
                  Смотреть все партии →
                </Link>
              </div>
            </div>
          </section>

          <aside>
            <section className={styles.panel}>
              <ChessRatingChart data={timeline} />
              <div className={styles.chartFooter}>
                <Link className={styles.btnGhost} href="/chess/timeline">
                  Полный таймлайн →
                </Link>
              </div>
            </section>
          </aside>
        </div>
      </div>
    </SiteShell>
  );
}
