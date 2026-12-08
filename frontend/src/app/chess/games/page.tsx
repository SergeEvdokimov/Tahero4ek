import { SiteShell } from "@/components/SiteShell";
import { getChessGames } from "@/lib/portfolio";
import { ChessGamesArchive } from "./ChessGamesArchive";
import styles from "./games.module.css";

export const metadata = {
  alternates: { canonical: "/chess/games" },
  title: "Архив партий — Serge Evdokimov",
  description: "Фильтры и архив шахматных партий",
};

type SearchParams = Promise<{
  platform?: string;
  result?: string;
  time_control?: string;
  search?: string;
  sort?: string;
}>;

export default async function ChessGamesPage({
  searchParams,
}: {
  searchParams: SearchParams;
}) {
  const params = await searchParams;
  const data = await getChessGames({
    platform: params.platform,
    result: params.result,
    time_control: params.time_control,
    search: params.search,
    sort: params.sort,
    page: 1,
  });

  const archiveKey = [
    params.platform ?? "",
    params.result ?? "",
    params.time_control ?? "",
    params.search ?? "",
    params.sort ?? "",
  ].join("|");

  return (
    <SiteShell active="chess">
      <div className={styles.page}>
        <ChessGamesArchive key={archiveKey} initial={data} />
      </div>
    </SiteShell>
  );
}
