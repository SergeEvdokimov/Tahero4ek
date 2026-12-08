import Link from "next/link";
import { notFound } from "next/navigation";
import { BoardThumb } from "@/components/BoardThumb";
import { SiteShell } from "@/components/SiteShell";
import { ApiError } from "@/lib/api";
import { formatDate, getChessGame, getChessGameRisk } from "@/lib/portfolio";
import { GameActions } from "./GameActions";
import { LichessEmbed } from "./LichessEmbed";
import { PgnBlock } from "./PgnBlock";
import { RiskAnalysis } from "./RiskAnalysis";
import styles from "./game.module.css";

type Params = Promise<{ slug: string }>;

function parsePgnTags(pgn: string) {
  const tags: Record<string, string> = {};
  const re = /\[(\w+)\s+"([^"]*)"\]/g;
  let match: RegExpExecArray | null;
  while ((match = re.exec(pgn))) {
    tags[match[1]] = match[2];
  }
  return tags;
}

export async function generateMetadata({ params }: { params: Params }) {
  try {
    const { slug } = await params;
    const game = await getChessGame(slug);
    return {
      title: `${game.title} — Serge Evdokimov`,
      description: game.description.slice(0, 140) || game.title,
      alternates: { canonical: `/chess/games/${encodeURIComponent(game.slug)}` },
    };
  } catch {
    return { title: "Партия — Serge Evdokimov" };
  }
}

export default async function ChessGameDetailPage({
  params,
}: {
  params: Params;
}) {
  const { slug } = await params;

  let game;
  try {
    game = await getChessGame(slug);
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) notFound();
    throw error;
  }

  let risk = null;
  try {
    risk = await getChessGameRisk(slug);
  } catch {
    // Risk analysis is an enhancement: never break the public game page when
    // the worker/runtime is temporarily unavailable during rollout.
    risk = null;
  }

  const tags = game.pgn ? parsePgnTags(game.pgn) : {};
  const openingLabel = tags.Opening || game.opening || "—";
  const whiteLabel = tags.White
    ? `${tags.White}${tags.WhiteElo ? ` (${tags.WhiteElo})` : ""}`
    : "—";
  const blackLabel = tags.Black
    ? `${tags.Black}${tags.BlackElo ? ` (${tags.BlackElo})` : ""}`
    : "—";

  return (
    <SiteShell active="chess">
      <div className={styles.page}>
        <Link className={styles.back} href="/chess/games">
          ← К архиву партий
        </Link>

        <span className={styles.resultBadge}>{game.result_display}</span>
        <h1 className={styles.title}>{game.title}</h1>
        <p className={styles.lead}>
          vs {game.opponent} · {game.platform_display} ·{" "}
          {formatDate(game.date_played)}
          {openingLabel && openingLabel !== "—" ? ` · ${openingLabel}` : ""}
        </p>

        <div className={styles.layout}>
          <div className={styles.stack}>
            {game.lichess?.embed_url ? (
              <LichessEmbed
                embedUrl={game.lichess.embed_url}
                gameUrl={game.game_url}
                title={game.title}
                thumbUrl={game.main_image_url || game.thumb_url}
                seed={game.slug}
              />
            ) : game.main_image_url ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img className={styles.media} src={game.main_image_url} alt="" />
            ) : null}

            <RiskAnalysis risk={risk} />

            {game.description ? (
              <section className={styles.panel}>
                <h2 className={styles.panelTitle}>Кратко о партии</h2>
                <p className={styles.prose}>{game.description}</p>
              </section>
            ) : null}

            {game.pgn ? (
              <section className={styles.panel}>
                <h2 className={styles.panelTitle}>PGN и экспорт</h2>
                <div className={styles.exportGrid}>
                  <dl className={styles.metaTable}>
                    <div className={styles.metaRow}>
                      <dt>Event</dt>
                      <dd>{tags.Event || "—"}</dd>
                    </div>
                    <div className={styles.metaRow}>
                      <dt>Site</dt>
                      <dd>{tags.Site || game.platform_display}</dd>
                    </div>
                    <div className={styles.metaRow}>
                      <dt>Date</dt>
                      <dd>{tags.Date || formatDate(game.date_played)}</dd>
                    </div>
                    <div className={styles.metaRow}>
                      <dt>White</dt>
                      <dd>{whiteLabel}</dd>
                    </div>
                    <div className={styles.metaRow}>
                      <dt>Black</dt>
                      <dd>{blackLabel}</dd>
                    </div>
                    <div className={styles.metaRow}>
                      <dt>Result</dt>
                      <dd>{tags.Result || game.result_display}</dd>
                    </div>
                    <div className={styles.metaRow}>
                      <dt>ECO</dt>
                      <dd>{tags.ECO || "—"}</dd>
                    </div>
                    <div className={styles.metaRow}>
                      <dt>TimeControl</dt>
                      <dd>{tags.TimeControl || game.time_control_display}</dd>
                    </div>
                  </dl>
                  <div className={styles.pgnCol}>
                    <PgnBlock pgn={game.pgn} />
                  </div>
                </div>
              </section>
            ) : null}
          </div>

          <aside className={styles.side}>
            <section className={styles.panel}>
              <h2 className={styles.panelTitle}>Сводка</h2>
              <ul className={styles.sideList}>
                <li>
                  <strong>Результат</strong>
                  <span className={styles.pill}>{game.result_display}</span>
                </li>
                <li>
                  <strong>Мой рейтинг</strong>
                  <span>
                    {game.my_rating ?? "—"}
                    {game.rating_delta != null
                      ? ` (${game.rating_delta > 0 ? "+" : ""}${game.rating_delta})`
                      : ""}
                  </span>
                </li>
                <li>
                  <strong>Соперник</strong>
                  <span>{game.opponent_rating ?? "—"}</span>
                </li>
                <li>
                  <strong>Точность</strong>
                  <span>
                    {game.my_accuracy != null ? `${game.my_accuracy}%` : "—"}
                    {game.opponent_accuracy != null
                      ? ` / ${game.opponent_accuracy}%`
                      : ""}
                  </span>
                </li>
                <li>
                  <strong>Контроль</strong>
                  <span>{game.time_control_display}</span>
                </li>
                <li>
                  <strong>Дебют</strong>
                  <span>{game.opening || "—"}</span>
                </li>
                <li>
                  <strong>Длительность</strong>
                  <span>
                    {game.moves != null ? `${game.moves} ходов` : "—"}
                  </span>
                </li>
              </ul>
            </section>

            {game.similar_games.length > 0 ? (
              <section className={styles.panel}>
                <h2 className={styles.panelTitle}>Похожие партии</h2>
                <ul className={styles.similarList}>
                  {game.similar_games.map((item) => (
                    <li key={item.slug}>
                      <Link
                        href={`/chess/games/${item.slug}`}
                        className={styles.similarItem}
                      >
                        <div className={styles.similarThumb}>
                          <BoardThumb seed={item.slug} src={item.thumb_url} />
                        </div>
                        <div>
                          <p className={styles.similarTitle}>{item.title}</p>
                          <p className={styles.similarMeta}>
                            {item.result_display} · {item.platform_display} ·{" "}
                            {formatDate(item.date_played)}
                          </p>
                        </div>
                        <span className={styles.chevron} aria-hidden>
                          ›
                        </span>
                      </Link>
                    </li>
                  ))}
                </ul>
              </section>
            ) : null}

            <section className={styles.panel}>
              <h2 className={styles.panelTitle}>Действия</h2>
              <GameActions gameUrl={game.game_url} />
            </section>
          </aside>
        </div>
      </div>
    </SiteShell>
  );
}
