import Link from "next/link";
import { apiGet, ApiError } from "@/lib/api";
import { requireVerifiedStaff } from "@/lib/staff";
import { AppHeader } from "@/components/AppHeader";
import styles from "./smoke.module.css";

export const metadata = {
  title: "Smoke checks — Dev",
  description: "Internal status page for read API routes",
  robots: { index: false, follow: false },
};

type EndpointCheck = {
  path: string;
  label: string;
  ok: boolean;
  status: number | null;
  keys: string[];
  detail: string;
};

type Group = {
  id: string;
  title: string;
  items: EndpointCheck[];
};

async function checkEndpoint(
  path: string,
  label: string,
): Promise<EndpointCheck> {
  try {
    const data = await apiGet<Record<string, unknown>>(path);
    const keys = Object.keys(data);
    return {
      path,
      label,
      ok: true,
      status: 200,
      keys,
      detail: `200 · keys: ${keys.slice(0, 8).join(", ")}`,
    };
  } catch (error) {
    const status = error instanceof ApiError ? error.status : null;
    return {
      path,
      label,
      ok: false,
      status,
      keys: [],
      detail:
        error instanceof Error
          ? error.message
          : "failed",
    };
  }
}

function formatCheckedAt(date: Date) {
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${pad(date.getDate())}.${pad(date.getMonth() + 1)}.${date.getFullYear()} ${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}`;
}

function StatusBadge({ ok }: { ok: boolean }) {
  return (
    <span className={ok ? styles.badgeOk : styles.badgeFail}>
      {ok ? "ok" : "fail"}
    </span>
  );
}

export default async function ApiSmokePage() {
  await requireVerifiedStaff();

  const checkedAt = formatCheckedAt(new Date());
  const environment =
    process.env.NODE_ENV === "production" ? "production" : "local";

  const core = [
    await checkEndpoint("/health/", "Service health and basic status"),
    await checkEndpoint("/homepage/", "Homepage content and metadata"),
  ];

  const chessHome = await checkEndpoint(
    "/chess/home/",
    "Chess dashboard overview",
  );
  const chessTimeline = await checkEndpoint(
    "/chess/timeline/",
    "Chess timeline data",
  );
  const chessGames = await checkEndpoint(
    "/chess/games/",
    "Games list and filters",
  );

  let chessGameDetail: EndpointCheck = {
    path: "/chess/games/<slug>/",
    label: "Single game detail",
    ok: false,
    status: null,
    keys: [],
    detail: "skipped · no game slug available",
  };

  if (chessGames.ok) {
    try {
      const list = await apiGet<{ results?: { slug?: string }[] }>(
        "/chess/games/",
      );
      const slug = list.results?.[0]?.slug;
      if (slug) {
        chessGameDetail = await checkEndpoint(
          `/chess/games/${slug}/`,
          "Single game detail",
        );
      }
    } catch {
      // keep skipped/fail detail
    }
  }

  const experienceList = await checkEndpoint(
    "/experience/",
    "Experience list & filters",
  );

  let experienceDetail: EndpointCheck = {
    path: "/experience/<id>/",
    label: "Experience case detail",
    ok: false,
    status: null,
    keys: [],
    detail: "skipped · no experience id available",
  };

  if (experienceList.ok) {
    try {
      const list = await apiGet<{ results?: { id?: number }[] }>("/experience/");
      const id = list.results?.[0]?.id;
      if (id != null) {
        experienceDetail = await checkEndpoint(
          `/experience/${id}/`,
          "Experience case detail",
        );
      }
    } catch {
      // keep skipped/fail detail
    }
  }

  const groups: Group[] = [
    { id: "core", title: "Core", items: core },
    {
      id: "chess",
      title: "Chess",
      items: [chessHome, chessTimeline, chessGames, chessGameDetail],
    },
    {
      id: "portfolio",
      title: "Portfolio",
      items: [experienceList, experienceDetail],
    },
  ];

  const allChecks = groups.flatMap((g) => g.items);
  const allOk = allChecks.every((item) => item.ok);
  const failed = allChecks.filter((item) => !item.ok);

  const payloadPreview = [
    { name: "homepage", keys: core[1]?.keys ?? [] },
    { name: "timeline", keys: chessTimeline.keys },
    { name: "games", keys: chessGames.keys },
    { name: "game detail", keys: chessGameDetail.keys },
    { name: "experience", keys: experienceList.keys },
    { name: "experience detail", keys: experienceDetail.keys },
  ].filter((row) => row.keys.length > 0);

  const notes = allOk
    ? [
        "All endpoints responded successfully.",
        `Checked ${allChecks.length} read API routes.`,
        "Detail routes resolved from first list items.",
      ]
    : [
        `${failed.length} of ${allChecks.length} checks failed.`,
        ...failed.slice(0, 4).map((item) => `${item.path}: ${item.detail}`),
      ];

  return (
    <div className={styles.root}>
      <AppHeader />
      <div className={styles.page}>
        <aside className={styles.sidebar}>
          <section className={styles.statCard}>
            <p className={styles.statLabel}>Overall status</p>
            <div className={styles.statValueRow}>
              <span
                className={allOk ? styles.statusDotOk : styles.statusDotFail}
                aria-hidden
              />
              <strong className={allOk ? styles.okText : styles.failText}>
                {allOk ? "ok" : "fail"}
              </strong>
            </div>
          </section>

          <section className={styles.statCard}>
            <p className={styles.statLabel}>Environment</p>
            <strong>{environment}</strong>
          </section>

          <section className={styles.statCard}>
            <p className={styles.statLabel}>Last check</p>
            <strong className={styles.mono}>{checkedAt}</strong>
          </section>

          <nav className={styles.sideNav} aria-label="Smoke sections">
            <a className={styles.sideNavActive} href="#overview">
              Overview
            </a>
            <a href="#endpoints">Endpoints</a>
            <a href="#payload">Payload keys</a>
          </nav>
        </aside>

        <div className={styles.main}>
          <header id="overview" className={styles.hero}>
            <p className={styles.eyebrow}>Dev / Internal</p>
            <h1 className={styles.title}>Smoke checks</h1>
            <p className={styles.lead}>
              Internal status page for read API routes used by the Next
              portfolio.
            </p>
          </header>

          <section id="endpoints" className={styles.groups}>
            {groups.map((group) => (
              <div key={group.id} className={styles.group}>
                <h2 className={styles.groupTitle}>{group.title}</h2>
                <ul className={styles.endpointList}>
                  {group.items.map((item) => (
                    <li key={item.path} className={styles.endpointRow}>
                      <div className={styles.endpointMain}>
                        <code className={styles.path}>{item.path}</code>
                        <span className={styles.endpointLabel}>
                          {item.label}
                        </span>
                      </div>
                      <StatusBadge ok={item.ok} />
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </section>

          <section className={styles.bottomGrid}>
            <article id="payload" className={styles.panel}>
              <h2 className={styles.panelTitle}>Payload keys preview</h2>
              {payloadPreview.length === 0 ? (
                <p className={styles.muted}>No successful payloads yet.</p>
              ) : (
                <ul className={styles.keysList}>
                  {payloadPreview.map((row) => (
                    <li key={row.name}>
                      <strong>{row.name}</strong>
                      <span>{row.keys.slice(0, 8).join(", ")}</span>
                    </li>
                  ))}
                </ul>
              )}
            </article>

            <article className={styles.panel}>
              <h2 className={styles.panelTitle}>Latest check notes</h2>
              <ul className={styles.notesList}>
                {notes.map((note) => (
                  <li key={note}>{note}</li>
                ))}
              </ul>
            </article>
          </section>
        </div>
      </div>

      <footer className={styles.footer}>
        <span>Internal use only</span>
        <div className={styles.footerRight}>
          <span className={styles.mono}>Last check {checkedAt}</span>
          <Link className={styles.refresh} href="/dev/smoke" title="Refresh">
            ↻
          </Link>
        </div>
      </footer>
    </div>
  );
}
