import Link from "next/link";
import { SiteShell } from "@/components/SiteShell";
import styles from "./projects.module.css";

export const metadata = {
  alternates: { canonical: "/projects" },
  title: "Лаборатория — Serge Evdokimov",
  description:
    "Lab hub: SergeBot, Chess Risk, стек сайта — демо, метрики, GitHub",
};

const GITHUB = "https://github.com/SergeEvdokimov/Tahero4ek";

const KEYWORDS = ["Идеи", "Модели", "Инфраструктура", "Открытый код"] as const;

const SERGEBOT = {
  name: "SergeBot",
  eyebrow: "ML · шахматы",
  text: "Top-12 Stockfish → CatBoost под пулю / блиц / рапид. Часы, пауза, режимы стиля.",
  stats: ["5800+ партий", "~198k позиций", "Top-1 51.2% vs 41.6% SF"],
  sampleMoves: [
    { move: "1. e4", score: "0.42" },
    { move: "2. Nf3", score: "0.31" },
    { move: "3. d4", score: "0.18" },
    { move: "4. c4", score: "0.09" },
  ],
} as const;

const CHESS_RISK = {
  name: "Chess Risk",
  eyebrow: "ML · риск",
  text: "После партии: Stockfish → фичи → CatBoost → кривая риска. Live не трогает.",
  tags: ["Post-game пайплайн", "Отдельный ML worker", "Публичный risk API"],
} as const;

const SITE = {
  name: "Этот сайт",
  eyebrow: "Платформа",
  text: "Nginx → Next → Django → PG/Redis/Celery как в проде. Hardening — /security и /architecture.",
  tags: ["CSP · CSRF · cookies", "2FA · Axes · throttling", "Compose + Nginx"],
  flow: [
    { label: "Nginx", kind: "nginx" },
    { label: "Next.js", kind: "next" },
    { label: "Django REST", kind: "django" },
    { label: "PG/Redis/Celery", kind: "data" },
  ],
} as const;

const LOOK = [
  {
    href: "/chess/play",
    label: "Сыграть с SergeBot",
    path: "/chess/play",
    external: false,
    icon: "play",
  },
  {
    href: "/chess/games",
    label: "Архив партий",
    path: "/chess/games",
    external: false,
    icon: "archive",
  },
  {
    href: "/security",
    label: "Безопасность",
    path: "/security",
    external: false,
    icon: "shield",
  },
  {
    href: "/architecture",
    label: "Архитектура",
    path: "/architecture",
    external: false,
    icon: "layers",
  },
  {
    href: GITHUB,
    label: "Код на GitHub",
    path: "→",
    external: true,
    icon: "github",
  },
] as const;

function IconPlay() {
  return (
    <svg className={styles.lookIcon} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden>
      <circle cx="12" cy="12" r="8" />
      <path d="M10.2 9.2v5.6L15.2 12l-5-2.8Z" strokeLinejoin="round" />
    </svg>
  );
}

function IconArchive() {
  return (
    <svg className={styles.lookIcon} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden>
      <rect x="4.5" y="5" width="15" height="4" rx="1" />
      <path d="M6 9v8.5h12V9M10 12.5h4" strokeLinecap="round" />
    </svg>
  );
}

function IconShield() {
  return (
    <svg className={styles.lookIcon} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden>
      <path
        d="M12 3.5 19 6.5v5.2c0 4.2-2.9 7.4-7 8.8-4.1-1.4-7-4.6-7-8.8V6.5l7-3z"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function IconLayers() {
  return (
    <svg className={styles.lookIcon} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden>
      <path d="m12 4.5 8 4-8 4-8-4 8-4Z" strokeLinejoin="round" />
      <path d="m4 12.2 8 4 8-4M4 16.2l8 4 8-4" strokeLinejoin="round" />
    </svg>
  );
}

function IconGithub() {
  return (
    <svg className={styles.lookIcon} viewBox="0 0 24 24" fill="currentColor" aria-hidden>
      <path d="M12 2.2c-5.4 0-9.8 4.4-9.8 9.8 0 4.3 2.8 8 6.7 9.3.5.1.7-.2.7-.5v-1.8c-2.7.6-3.3-1.2-3.3-1.2-.4-1.1-1.1-1.4-1.1-1.4-.9-.6.1-.6.1-.6 1 .1 1.5 1 1.5 1 .9 1.5 2.3 1.1 2.9.8.1-.6.3-1.1.6-1.3-2.2-.2-4.5-1.1-4.5-4.9 0-1.1.4-2 1-2.7-.1-.3-.4-1.3.1-2.7 0 0 .8-.3 2.8 1 .8-.2 1.6-.3 2.5-.3s1.7.1 2.5.3c2-.1.8 1 2.8 1 .5 1.4.2 2.4.1 2.7.6.7 1 1.6 1 2.7 0 3.8-2.3 4.6-4.5 4.9.4.3.7.9.7 1.9v2.8c0 .3.2.6.7.5 3.9-1.3 6.7-5 6.7-9.3 0-5.4-4.4-9.8-9.8-9.8Z" />
    </svg>
  );
}

function LookIcon({ name }: { name: (typeof LOOK)[number]["icon"] }) {
  switch (name) {
    case "play":
      return <IconPlay />;
    case "archive":
      return <IconArchive />;
    case "shield":
      return <IconShield />;
    case "layers":
      return <IconLayers />;
    case "github":
      return <IconGithub />;
  }
}

function FlowGlyph({ kind }: { kind: (typeof SITE.flow)[number]["kind"] }) {
  if (kind === "nginx") {
    return (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden>
        <path d="M4 16.5 12 5.5l8 11H4Z" strokeLinejoin="round" />
        <path d="M12 9.5v5.2" strokeLinecap="round" />
      </svg>
    );
  }
  if (kind === "next") {
    return (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden>
        <circle cx="12" cy="12" r="8" />
        <path d="M9 15.5V8.5h1.6L15 15.5h-1.7l-1.1-1.9H9.9" strokeLinecap="round" strokeLinejoin="round" />
        <path d="M14.2 8.5V15" strokeLinecap="round" />
      </svg>
    );
  }
  if (kind === "django") {
    return (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden>
        <rect x="5" y="5" width="14" height="14" rx="3" />
        <path d="M9 9.2v5.6M9 9.2h2.2c1.4 0 2.3.8 2.3 2s-.9 2-2.3 2H9" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    );
  }
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden>
      <ellipse cx="12" cy="7" rx="6.5" ry="2.4" />
      <path d="M5.5 7v5c0 1.3 2.9 2.4 6.5 2.4s6.5-1.1 6.5-2.4V7" strokeLinecap="round" />
      <path d="M5.5 12v5c0 1.3 2.9 2.4 6.5 2.4s6.5-1.1 6.5-2.4v-5" strokeLinecap="round" />
    </svg>
  );
}

function RiskChart() {
  // Curve passes through peak (196, 28) — marker sits on-path.
  const curve =
    "M30 84 C 48 82, 58 70, 72 56 C 86 42, 98 26, 118 36 C 138 46, 152 72, 170 58 C 182 48, 190 34, 196 28 C 208 18, 232 44, 264 50";
  const area = `${curve} L264 96 L30 96 Z`;

  return (
    <div className={styles.riskChartWrap} aria-hidden>
      <svg className={styles.riskChart} viewBox="0 0 280 120" fill="none">
        <defs>
          <linearGradient id="riskFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="currentColor" stopOpacity="0.15" />
            <stop offset="100%" stopColor="currentColor" stopOpacity="0.015" />
          </linearGradient>
        </defs>

        <line x1="30" y1="36" x2="266" y2="36" stroke="currentColor" strokeOpacity="0.07" strokeDasharray="2 4" />
        <line x1="30" y1="56" x2="266" y2="56" stroke="currentColor" strokeOpacity="0.07" strokeDasharray="2 4" />
        <line x1="30" y1="76" x2="266" y2="76" stroke="currentColor" strokeOpacity="0.07" strokeDasharray="2 4" />

        <line x1="30" y1="96" x2="266" y2="96" stroke="currentColor" strokeOpacity="0.28" strokeWidth="1.1" />
        <line x1="30" y1="22" x2="30" y2="96" stroke="currentColor" strokeOpacity="0.28" strokeWidth="1.1" />

        <line x1="30" y1="36" x2="34" y2="36" stroke="currentColor" strokeOpacity="0.35" />
        <line x1="30" y1="56" x2="34" y2="56" stroke="currentColor" strokeOpacity="0.35" />
        <line x1="30" y1="76" x2="34" y2="76" stroke="currentColor" strokeOpacity="0.35" />
        <line x1="90" y1="96" x2="90" y2="99.5" stroke="currentColor" strokeOpacity="0.3" />
        <line x1="150" y1="96" x2="150" y2="99.5" stroke="currentColor" strokeOpacity="0.3" />
        <line x1="210" y1="96" x2="210" y2="99.5" stroke="currentColor" strokeOpacity="0.3" />

        <path d={area} fill="url(#riskFill)" stroke="none" />
        <path
          d={curve}
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          fill="none"
        />

        <line x1="196" y1="28" x2="196" y2="96" stroke="currentColor" strokeOpacity="0.14" strokeDasharray="2.5 3" />
        <circle cx="196" cy="28" r="5.2" fill="#fff" stroke="currentColor" strokeWidth="1.5" />
        <circle cx="196" cy="28" r="2.3" fill="currentColor" />

        <rect
          x="204"
          y="14"
          width="42"
          height="17"
          rx="4"
          fill="#fff"
          stroke="currentColor"
          strokeOpacity="0.4"
          strokeWidth="1"
        />
        <text x="225" y="25.5" textAnchor="middle" fill="currentColor" fontSize="9" fontWeight="700">
          Риск
        </text>

        <text x="32" y="112" fill="currentColor" fillOpacity="0.45" fontSize="9" fontWeight="600">
          Начало
        </text>
        <text x="264" y="112" textAnchor="end" fill="currentColor" fillOpacity="0.45" fontSize="9" fontWeight="600">
          Конец
        </text>
      </svg>
    </div>
  );
}

export default function ProjectsPage() {
  return (
    <SiteShell active="projects">
      <div className={styles.page}>
        <header className={styles.hero}>
          <div className={styles.heroText}>
            <p className={styles.eyebrow}>Lab</p>
            <h1 className={styles.title}>Лаборатория</h1>
            <p className={styles.lead}>
              Инженерный разбор трёх контуров: как устроен рантайм, что попробовать
              live и куда смотреть в коде.
            </p>
          </div>

          <ul className={styles.keywords} aria-hidden>
            {KEYWORDS.map((word, i) => (
              <li key={word} className={i === KEYWORDS.length - 1 ? styles.keywordActive : undefined}>
                {word}
              </li>
            ))}
          </ul>

          <div className={styles.heroVisualSlot} aria-hidden />
        </header>

        <section className={styles.labGrid} aria-label="Проекты">
          <article className={`${styles.card} ${styles.cardSerge}`}>
            <p className={styles.cardEyebrow}>{SERGEBOT.eyebrow}</p>
            <h2 className={styles.cardTitle}>{SERGEBOT.name}</h2>

            <div className={styles.sergeBody}>
              <p className={styles.cardText}>{SERGEBOT.text}</p>

              <div className={styles.knightVisualSlot} aria-hidden />

              <div className={styles.sergeFlow} aria-hidden>
                <span className={styles.flowNode}>Stockfish top-12</span>
                <span className={styles.flowDown} aria-hidden>
                  ↓
                </span>
                <span className={styles.flowNode}>CatBoost ранжирование</span>
                <span className={styles.flowDown} aria-hidden>
                  ↓
                </span>
                <ul className={styles.sampleMoves}>
                  {SERGEBOT.sampleMoves.map((row) => (
                    <li key={row.move}>
                      <span>{row.move}</span>
                      <span className={styles.moveScore}>{row.score}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>

            <ul className={styles.stats}>
              {SERGEBOT.stats.map((stat) => (
                <li key={stat}>{stat}</li>
              ))}
            </ul>

            <div className={styles.ctaRow}>
              <Link className={styles.btnPrimary} href="/chess/play">
                Сыграть →
              </Link>
              <a
                className={styles.btnGhost}
                href={GITHUB}
                target="_blank"
                rel="noopener noreferrer"
              >
                Код →
              </a>
            </div>
          </article>

          <article className={`${styles.card} ${styles.cardRisk}`}>
            <p className={styles.cardEyebrow}>{CHESS_RISK.eyebrow}</p>
            <h2 className={styles.cardTitle}>{CHESS_RISK.name}</h2>

            <div className={styles.riskBody}>
              <p className={styles.cardText}>{CHESS_RISK.text}</p>
              <RiskChart />
            </div>

            <ul className={styles.stats}>
              {CHESS_RISK.tags.map((tag) => (
                <li key={tag}>{tag}</li>
              ))}
            </ul>

            <div className={styles.links}>
              <Link className={styles.link} href="/chess/games">
                Архив партий →
              </Link>
              <Link className={styles.link} href="/chess">
                Раздел шахмат →
              </Link>
              <a
                className={styles.link}
                href={GITHUB}
                target="_blank"
                rel="noopener noreferrer"
              >
                Код →
              </a>
            </div>
          </article>

          <article className={`${styles.card} ${styles.cardSite}`}>
            <p className={styles.cardEyebrow}>{SITE.eyebrow}</p>
            <h2 className={styles.cardTitle}>{SITE.name}</h2>

            <div className={styles.siteBody}>
              <p className={styles.cardText}>{SITE.text}</p>
              <div className={styles.siteFlow} aria-hidden>
                <span className={styles.siteFlowTrack} />
                {SITE.flow.map((node, i) => {
                  const accent =
                    i % 2 === 0 ? styles.siteFlowIconFilled : styles.siteFlowIconSoft;
                  return (
                    <div key={node.label} className={styles.siteFlowItem}>
                      {i > 0 ? (
                        <span className={styles.flowConnector} aria-hidden>
                          <svg className={styles.flowConnectorSvg} viewBox="0 0 20 10" fill="none">
                            <path
                              d="M1 5h14.5"
                              stroke="currentColor"
                              strokeWidth={i === 2 ? 1.7 : 1.25}
                              strokeLinecap="round"
                              opacity={i === 2 ? 0.7 : 0.45}
                            />
                            <path
                              d="M13.2 2.2 17.5 5l-4.3 2.8"
                              stroke="currentColor"
                              strokeWidth={i === 2 ? 1.7 : 1.25}
                              strokeLinecap="round"
                              strokeLinejoin="round"
                              opacity={i === 2 ? 0.7 : 0.45}
                            />
                          </svg>
                        </span>
                      ) : null}
                      <div className={styles.siteFlowNode}>
                        <span className={`${styles.siteFlowIcon} ${accent}`}>
                          <FlowGlyph kind={node.kind} />
                          <span className={styles.siteFlowDot} />
                        </span>
                        <span className={styles.siteFlowLabel}>{node.label}</span>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            <ul className={styles.stats}>
              {SITE.tags.map((tag) => (
                <li key={tag}>{tag}</li>
              ))}
            </ul>

            <div className={styles.links}>
              <Link className={styles.link} href="/security">
                Безопасность →
              </Link>
              <Link className={styles.link} href="/architecture">
                Архитектура →
              </Link>
              <a
                className={styles.link}
                href={GITHUB}
                target="_blank"
                rel="noopener noreferrer"
              >
                GitHub →
              </a>
            </div>
          </article>
        </section>

        <section className={styles.lookStrip} aria-label="Что посмотреть">
          <div className={styles.lookIntro}>
            <h2 className={styles.lookTitle}>Что посмотреть</h2>
            <p className={styles.lookLead}>
              Быстрые ссылки на ключевые разделы лаборатории.
            </p>
          </div>
          <ul className={styles.lookList}>
            {LOOK.map((item) => {
              const inner = (
                <>
                  <LookIcon name={item.icon} />
                  <span className={styles.lookCopy}>
                    <span className={styles.lookLabel}>{item.label}</span>
                    <span className={styles.lookPath}>{item.path}</span>
                  </span>
                </>
              );
              return (
                <li key={item.href + item.label}>
                  {item.external ? (
                    <a
                      className={styles.lookItem}
                      href={item.href}
                      target="_blank"
                      rel="noopener noreferrer"
                    >
                      {inner}
                    </a>
                  ) : (
                    <Link className={styles.lookItem} href={item.href}>
                      {inner}
                    </Link>
                  )}
                </li>
              );
            })}
          </ul>
        </section>
      </div>
    </SiteShell>
  );
}
