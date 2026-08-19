"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useMemo, useState } from "react";
import { BoardThumb } from "@/components/BoardThumb";
import { getChessGames } from "@/lib/portfolio";
import type { ChessGamesListResponse, GameCard } from "@/lib/types";
import styles from "./games.module.css";

type Filters = ChessGamesListResponse["filters"];

type Props = {
  initial: ChessGamesListResponse;
};

function formatDate(value: string) {
  return new Date(value).toLocaleDateString("ru-RU", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

function resultBadgeClass(result: string) {
  if (result === "win") return styles.badgeWin;
  if (result === "loss") return styles.badgeLoss;
  if (result === "draw") return styles.badgeDraw;
  return styles.badgeNeutral;
}

function buildHref(filters: Filters) {
  const q = new URLSearchParams();
  if (filters.platform) q.set("platform", filters.platform);
  if (filters.result) q.set("result", filters.result);
  if (filters.time_control) q.set("time_control", filters.time_control);
  if (filters.search) q.set("search", filters.search);
  if (filters.sort) q.set("sort", filters.sort);
  const s = q.toString();
  return s ? `/chess/games?${s}` : "/chess/games";
}

function emptyFilters(sort = "-date_played"): Filters {
  return {
    platform: "",
    result: "",
    time_control: "",
    search: "",
    sort,
  };
}

function activeFilterChips(
  filters: Filters,
  choices: ChessGamesListResponse["filter_choices"],
) {
  const chips: { key: keyof Filters; label: string }[] = [];

  if (filters.platform) {
    const label =
      choices.platform.find(([v]) => v === filters.platform)?.[1] ??
      filters.platform;
    chips.push({ key: "platform", label });
  }
  if (filters.result) {
    const label =
      choices.result.find(([v]) => v === filters.result)?.[1] ?? filters.result;
    chips.push({ key: "result", label });
  }
  if (filters.time_control) {
    const label =
      choices.time_control?.find(([v]) => v === filters.time_control)?.[1] ??
      filters.time_control;
    chips.push({ key: "time_control", label });
  }
  if (filters.search) {
    chips.push({ key: "search", label: `«${filters.search}»` });
  }

  return chips;
}

function appendUnique(existing: GameCard[], incoming: GameCard[]) {
  const seen = new Set(existing.map((game) => game.slug));
  const next = [...existing];
  for (const game of incoming) {
    if (seen.has(game.slug)) continue;
    seen.add(game.slug);
    next.push(game);
  }
  return next;
}

export function ChessGamesArchive({ initial }: Props) {
  const router = useRouter();
  const appliedFilters = useMemo<Filters>(
    () => ({
      platform: initial.filters.platform ?? "",
      result: initial.filters.result ?? "",
      time_control: initial.filters.time_control ?? "",
      search: initial.filters.search ?? "",
      sort: initial.filters.sort || "-date_played",
    }),
    [
      initial.filters.platform,
      initial.filters.result,
      initial.filters.time_control,
      initial.filters.search,
      initial.filters.sort,
    ],
  );
  const [searchDraft, setSearchDraft] = useState(appliedFilters.search);
  const [games, setGames] = useState(initial.results);
  const [page, setPage] = useState(initial.page);
  const [hasMore, setHasMore] = useState(initial.page < initial.num_pages);
  const [loadingMore, setLoadingMore] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);

  const appliedChips = useMemo(
    () => activeFilterChips(appliedFilters, initial.filter_choices),
    [appliedFilters, initial.filter_choices],
  );

  const applyFilters = (next: Filters) => {
    router.push(buildHref(next));
  };

  const patchFilters = (patch: Partial<Filters>) => {
    applyFilters({ ...appliedFilters, ...patch });
  };

  const clearOne = (key: keyof Filters) => {
    const next = {
      ...appliedFilters,
      [key]: key === "sort" ? appliedFilters.sort : "",
    };
    if (key === "search") setSearchDraft("");
    applyFilters(next);
  };

  const submitSearch = () => {
    const nextSearch = searchDraft.trim();
    setSearchDraft(nextSearch);
    patchFilters({ search: nextSearch });
  };

  const clearSearch = () => {
    setSearchDraft("");
    if (appliedFilters.search) {
      patchFilters({ search: "" });
    }
  };

  const loadMore = async () => {
    if (loadingMore || !hasMore) return;

    setLoadingMore(true);
    setLoadError(null);
    try {
      const nextPage = page + 1;
      const data = await getChessGames({
        platform: appliedFilters.platform || undefined,
        result: appliedFilters.result || undefined,
        time_control: appliedFilters.time_control || undefined,
        search: appliedFilters.search || undefined,
        sort: appliedFilters.sort || undefined,
        page: nextPage,
      });
      setGames((prev) => appendUnique(prev, data.results));
      setPage(data.page);
      setHasMore(data.page < data.num_pages);
    } catch {
      setLoadError("Не удалось подгрузить партии. Попробуй ещё раз.");
    } finally {
      setLoadingMore(false);
    }
  };

  return (
    <div className={styles.layout}>
      <aside className={styles.sidebar}>
        <Link className={styles.back} href="/chess">
          ← К шахматам
        </Link>
        <p className={styles.eyebrow}>Шахматы</p>
        <h1 className={styles.title}>Архив партий</h1>
        <p className={styles.lead}>
          Партии с фильтрами по платформе, результату и контролю времени. Клик
          по карточке открывает детальную страницу.
        </p>

        <div className={styles.filterGroup}>
          <label className={styles.filterLabel} htmlFor="game-search">
            Поиск
          </label>
          <div className={styles.searchWrap}>
            <span className={styles.searchIcon} aria-hidden>
              ⌕
            </span>
            <input
              id="game-search"
              className={styles.searchInput}
              value={searchDraft}
              onChange={(e) => setSearchDraft(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  e.preventDefault();
                  submitSearch();
                }
              }}
              placeholder="Соперник, дебют, название…"
            />
            {searchDraft ? (
              <button
                type="button"
                className={styles.searchClear}
                onClick={clearSearch}
                aria-label="Очистить поиск"
              >
                ×
              </button>
            ) : null}
          </div>
        </div>

        <div className={styles.filterGroup}>
          <p className={styles.filterLabel}>Платформа</p>
          <div className={styles.chips}>
            <button
              type="button"
              className={
                !appliedFilters.platform ? styles.chipActive : styles.chip
              }
              onClick={() => patchFilters({ platform: "" })}
            >
              Все
            </button>
            {initial.filter_choices.platform.map(([value, label]) => (
              <button
                key={value}
                type="button"
                className={
                  appliedFilters.platform === value
                    ? styles.chipActive
                    : styles.chip
                }
                onClick={() => patchFilters({ platform: value })}
              >
                {label}
              </button>
            ))}
          </div>
        </div>

        <div className={styles.filterGroup}>
          <p className={styles.filterLabel}>Результат</p>
          <div className={styles.chips}>
            <button
              type="button"
              className={
                !appliedFilters.result ? styles.chipActive : styles.chip
              }
              onClick={() => patchFilters({ result: "" })}
            >
              Все
            </button>
            {initial.filter_choices.result.map(([value, label]) => (
              <button
                key={value}
                type="button"
                className={
                  appliedFilters.result === value
                    ? styles.chipActive
                    : styles.chip
                }
                onClick={() => patchFilters({ result: value })}
              >
                {label}
              </button>
            ))}
          </div>
        </div>

        <div className={styles.filterGroup}>
          <p className={styles.filterLabel}>Контроль времени</p>
          <div className={styles.chips}>
            <button
              type="button"
              className={
                !appliedFilters.time_control ? styles.chipActive : styles.chip
              }
              onClick={() => patchFilters({ time_control: "" })}
            >
              Все
            </button>
            {(initial.filter_choices.time_control ?? []).map(
              ([value, label]) => (
                <button
                  key={value}
                  type="button"
                  className={
                    appliedFilters.time_control === value
                      ? styles.chipActive
                      : styles.chip
                  }
                  onClick={() => patchFilters({ time_control: value })}
                >
                  {label}
                </button>
              ),
            )}
          </div>
        </div>

        <div className={styles.filterGroup}>
          <label className={styles.filterLabel} htmlFor="game-sort-side">
            Сортировка
          </label>
          <select
            id="game-sort-side"
            className={styles.select}
            value={appliedFilters.sort || "-date_played"}
            onChange={(e) => patchFilters({ sort: e.target.value })}
          >
            {initial.filter_choices.sort.map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </div>

        <div className={styles.btnRow}>
          <button
            type="button"
            className={styles.btnGhost}
            onClick={() => {
              setSearchDraft("");
              applyFilters(emptyFilters());
            }}
          >
            Сбросить
          </button>
        </div>
      </aside>

      <section className={styles.main}>
        <div className={styles.toolbar}>
          <div className={styles.toolbarLeft}>
            <p className={styles.found}>
              Найдено партий: <strong>{initial.count}</strong>
            </p>
            {appliedChips.length > 0 ? (
              <div className={styles.activeFilters}>
                <span className={styles.activeLabel}>Активные фильтры</span>
                {appliedChips.map((chip) => (
                  <button
                    key={chip.key}
                    type="button"
                    className={styles.activeChip}
                    onClick={() => clearOne(chip.key)}
                  >
                    {chip.label}
                    <span aria-hidden>×</span>
                  </button>
                ))}
                <Link className={styles.clearAll} href="/chess/games">
                  Сбросить все
                </Link>
              </div>
            ) : null}
          </div>

          <label className={styles.toolbarSort}>
            <span>Сортировка</span>
            <select
              value={appliedFilters.sort || "-date_played"}
              onChange={(e) =>
                applyFilters({ ...appliedFilters, sort: e.target.value })
              }
            >
              {initial.filter_choices.sort.map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </label>
        </div>

        {games.length === 0 ? (
          <p className={styles.empty}>Партий по этим фильтрам нет.</p>
        ) : (
          <ul className={styles.gameList}>
            {games.map((game) => (
              <li key={game.slug}>
                <Link
                  href={`/chess/games/${game.slug}`}
                  className={styles.gameCard}
                >
                  <div className={styles.gameBody}>
                    <div className={styles.gameTop}>
                      <span
                        className={`${styles.resultBadge} ${resultBadgeClass(game.result)}`}
                      >
                        {game.result_display}
                      </span>
                      <span className={styles.gameWhen}>
                        {game.platform_display} ·{" "}
                        {formatDate(game.date_played)}
                      </span>
                    </div>
                    <h3 className={styles.gameTitle}>{game.title}</h3>
                    <p className={styles.gameMeta}>
                      vs {game.opponent}
                      {game.opening ? ` · ${game.opening}` : ""}
                      {game.time_control_display
                        ? ` · ${game.time_control_display}`
                        : ""}
                    </p>
                    <div className={styles.gameStats}>
                      <span>
                        Мой рейтинг{" "}
                        <strong>{game.my_rating ?? "—"}</strong>
                      </span>
                      <span>
                        Соперник{" "}
                        <strong>{game.opponent_rating ?? "—"}</strong>
                      </span>
                      <span>
                        Ходов <strong>{game.moves ?? "—"}</strong>
                      </span>
                      <span>
                        Точность{" "}
                        <strong>
                          {game.my_accuracy != null
                            ? `${game.my_accuracy}%`
                            : "—"}
                        </strong>
                      </span>
                    </div>
                  </div>
                  <div className={styles.gameThumb}>
                    <BoardThumb seed={game.slug} src={game.thumb_url} />
                  </div>
                </Link>
              </li>
            ))}
          </ul>
        )}

        {hasMore || loadError ? (
          <div className={styles.pager}>
            {loadError ? (
              <p className={styles.loadError} role="alert">
                {loadError}
              </p>
            ) : null}
            {hasMore ? (
              <button
                type="button"
                className={styles.btnGhostWide}
                onClick={loadMore}
                disabled={loadingMore}
              >
                {loadingMore ? "Загружаю…" : "Показать ещё"}
              </button>
            ) : null}
          </div>
        ) : null}
      </section>
    </div>
  );
}
