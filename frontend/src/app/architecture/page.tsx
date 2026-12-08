import Link from "next/link";
import type { ReactNode } from "react";
import { RequestPath } from "@/components/RequestPath";
import { SiteShell } from "@/components/SiteShell";
import styles from "./architecture.module.css";

export const metadata = {
  alternates: { canonical: "/architecture" },
  title: "Архитектура — Serge Evdokimov",
  description:
    "Развёртывание и поток запросов: Nginx, Next.js, Django, PostgreSQL 18, Redis, Celery, SergeBot",
};

type IconProps = { title?: string };

function IconUser({ title }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden={!title}>
      {title ? <title>{title}</title> : null}
      <circle cx="12" cy="8" r="3.25" />
      <path d="M5.5 19.25c1.6-3.1 4-4.75 6.5-4.75s4.9 1.65 6.5 4.75" strokeLinecap="round" />
    </svg>
  );
}

function IconShield({ title }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden={!title}>
      {title ? <title>{title}</title> : null}
      <path d="M12 3.5 19 6.5v5.2c0 4.2-2.9 7.4-7 8.8-4.1-1.4-7-4.6-7-8.8V6.5l7-3z" strokeLinejoin="round" />
    </svg>
  );
}

function IconKnight({ title }: IconProps) {
  return (
    <span className={styles.pieceGlyph} aria-hidden={!title} title={title}>
      ♘
    </span>
  );
}

function IconChat({ title }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden={!title}>
      {title ? <title>{title}</title> : null}
      <path
        d="M5.5 17.5 4 20l3.2-.8A7.5 7.5 0 1 0 5.5 17.5Z"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function IconPlane({ title }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden={!title}>
      {title ? <title>{title}</title> : null}
      <path d="m21 4-9.2 16.2-2.1-6.4L3 11.5 21 4Z" strokeLinejoin="round" />
      <path d="m9.7 13.8 11.3-9.8" strokeLinecap="round" />
    </svg>
  );
}

function IconGithub({ title }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden={!title}>
      {title ? <title>{title}</title> : null}
      <path d="M12 2.2c-5.4 0-9.8 4.4-9.8 9.8 0 4.3 2.8 8 6.7 9.3.5.1.7-.2.7-.5v-1.8c-2.7.6-3.3-1.2-3.3-1.2-.4-1.1-1.1-1.4-1.1-1.4-.9-.6.1-.6.1-.6 1 .1 1.5 1 1.5 1 .9 1.5 2.3 1.1 2.9.8.1-.6.3-1.1.6-1.3-2.2-.2-4.5-1.1-4.5-4.9 0-1.1.4-2 1-2.7-.1-.3-.4-1.3.1-2.7 0 0 .8-.3 2.8 1 .8-.2 1.6-.3 2.5-.3s1.7.1 2.5.3c2-.1.8 1 2.8 1 .5 1.4.2 2.4.1 2.7.6.7 1 1.6 1 2.7 0 3.8-2.3 4.6-4.5 4.9.4.3.7.9.7 1.9v2.8c0 .3.2.6.7.5 3.9-1.3 6.7-5 6.7-9.3 0-5.4-4.4-9.8-9.8-9.8Z" />
    </svg>
  );
}

function IconClock({ title }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden={!title}>
      {title ? <title>{title}</title> : null}
      <circle cx="12" cy="12" r="8" />
      <path d="M12 8v4.2l2.8 1.6" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

function IconNginx({ title }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden={!title}>
      {title ? <title>{title}</title> : null}
      <path d="M4.5 16.5 12 4.5l7.5 12H4.5Z" strokeLinejoin="round" />
      <path d="M12 9.5v6.2" strokeLinecap="round" />
    </svg>
  );
}

function IconNext({ title }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden={!title}>
      {title ? <title>{title}</title> : null}
      <circle cx="12" cy="12" r="8" />
      <path d="M9 16V8h.4L15 16h.5V8" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

function IconDjango({ title }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden={!title}>
      {title ? <title>{title}</title> : null}
      <rect x="5.5" y="4.5" width="13" height="15" rx="2" />
      <path d="M9.2 8.2v7.6M9.2 8.2h2.1c1.5 0 2.5.8 2.5 2.1s-1 2.1-2.5 2.1H9.2" strokeLinecap="round" />
    </svg>
  );
}

function IconDb({ title }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden={!title}>
      {title ? <title>{title}</title> : null}
      <ellipse cx="12" cy="6.5" rx="6.5" ry="2.3" />
      <path d="M5.5 6.5v11c0 1.3 2.9 2.3 6.5 2.3s6.5-1 6.5-2.3v-11" />
      <path d="M5.5 12c0 1.3 2.9 2.3 6.5 2.3s6.5-1 6.5-2.3" />
    </svg>
  );
}

function IconLayers({ title }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden={!title}>
      {title ? <title>{title}</title> : null}
      <path d="m12 4.5 8 4-8 4-8-4 8-4Z" strokeLinejoin="round" />
      <path d="m4 12.2 8 4 8-4M4 16.2l8 4 8-4" strokeLinejoin="round" />
    </svg>
  );
}

function IconGear({ title }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden={!title}>
      {title ? <title>{title}</title> : null}
      <circle cx="12" cy="12" r="2.4" />
      <path
        d="M12 4.8v1.6M12 17.6v1.6M4.8 12h1.6M17.6 12h1.6M6.9 6.9l1.1 1.1M16 16l1.1 1.1M17.1 6.9 16 8M8 16l-1.1 1.1"
        strokeLinecap="round"
      />
      <circle cx="12" cy="12" r="7.2" />
    </svg>
  );
}

function IconBot({ title }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden={!title}>
      {title ? <title>{title}</title> : null}
      <rect x="5.5" y="8" width="13" height="10" rx="2.2" />
      <path d="M12 8V5.5M9.2 12.5h.01M14.8 12.5h.01M8.5 16h7" strokeLinecap="round" />
      <circle cx="9.2" cy="12.5" r="0.7" fill="currentColor" stroke="none" />
      <circle cx="14.8" cy="12.5" r="0.7" fill="currentColor" stroke="none" />
    </svg>
  );
}

function ArrowRight({ label }: { label?: string }) {
  return (
    <div className={styles.flowArrowH} aria-hidden>
      {label ? <span className={styles.flowArrowLabel}>{label}</span> : null}
      <svg className={styles.flowArrowSvg} viewBox="0 0 48 12" fill="none">
        <path d="M1 6h42" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
        <path d="M39 2.5 45.5 6 39 9.5" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    </div>
  );
}

function ArrowDown({ label }: { label?: string }) {
  return (
    <div className={styles.flowArrowV} aria-hidden>
      {label ? <span className={styles.flowArrowLabel}>{label}</span> : null}
      <svg className={styles.flowArrowSvgV} viewBox="0 0 12 36" fill="none">
        <path d="M6 1v30" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
        <path d="M2.5 27.5 6 34.5l3.5-7" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    </div>
  );
}

const STRIP = [
  { label: "Browser", icon: <IconUser /> },
  { label: "Staff admin", icon: <IconShield /> },
  { label: "Lichess", icon: <IconKnight /> },
  { label: "GigaChat", icon: <IconChat /> },
  { label: "Telegram", icon: <IconPlane /> },
  { label: "GitHub Actions", icon: <IconGithub /> },
  { label: "host cron", icon: <IconClock /> },
] as const;

const ACTORS: { label: ReactNode; icon: ReactNode; flow?: string }[] = [
  {
    label: (
      <>
        Browser <span className={styles.actorMuted}>(публичный)</span>
      </>
    ),
    icon: <IconUser />,
    flow: "HTTPS",
  },
  { label: "Staff admin", icon: <IconShield />, flow: "admin" },
  { label: "Lichess", icon: <IconKnight />, flow: "API" },
  { label: "GigaChat", icon: <IconChat />, flow: "API" },
  { label: "Telegram", icon: <IconPlane />, flow: "bot" },
];

const ROUTES = [
  { from: "/", to: "frontend (Next.js)" },
  { from: "/api, /admin, /account, /download", to: "web (Django)" },
  { from: "/static", to: "volume: static" },
  { from: "/media", to: "volume: media" },
] as const;

const LEGEND = [
  {
    path: "actors → nginx",
    note: "TLS / routing",
  },
  {
    path: "nginx → frontend | web",
    note: "по публичным путям",
  },
  {
    path: "web → sergebot",
    note: "POST /move — ход SergeBot",
  },
  {
    path: "web → redis → worker",
    note: "Celery broker → задачи",
  },
  {
    path: "web → db",
    note: "ORM / миграции",
  },
  {
    path: "worker → GigaChat / Lichess",
    note: "описания + Chess Risk",
  },
] as const;

const CI_STEPS = [
  "push main",
  "rsync на VPS",
  "deploy_docker.sh",
  "Telegram уведомление",
] as const;

const CRON_JOBS = [
  { name: "Backup", desc: "БД и media" },
  { name: "Health", desc: "Проверка /api/health/" },
  { name: "Disk", desc: "Контроль места" },
  { name: "Celery ping", desc: "Проверка воркера" },
  { name: "Thumbs", desc: "Генерация миниатюр" },
  { name: "Secure cookies", desc: "Проверка Secure cookies" },
] as const;

export default function ArchitecturePage() {
  return (
    <SiteShell active="architecture">
      <div className={styles.page}>
        <header className={styles.header}>
          <div className={styles.headerText}>
            <h1 className={styles.title}>Архитектура сайта</h1>
            <p className={styles.subtitle}>Страницы отдаёт Next.js, данные хранит PostgreSQL, фоновые задачи выполняет Celery.</p>
          </div>
        </header>

        <RequestPath />

        <ul className={styles.iconStrip} aria-label="Внешние акторы и ops">
            {STRIP.map((item) => (
              <li key={item.label}>
                <span className={styles.iconBubble}>{item.icon}</span>
                <span className={styles.iconLabel}>{item.label}</span>
              </li>
            ))}
          </ul>

        <div className={styles.scroll}>
          <div className={styles.board} role="img" aria-label="Схема развёртывания tahero4ek.ru">
            <aside className={styles.actorsCol}>
              <p className={styles.colTitle}>Внешние акторы</p>
              <ul className={styles.actors}>
                {ACTORS.map((actor, index) => (
                  <li key={index} className={styles.actorRow}>
                    <div className={styles.actor}>
                      {actor.icon}
                      <span>{actor.label}</span>
                    </div>
                    <div className={styles.actorArrow} aria-hidden>
                      <span className={styles.actorArrowLabel}>{actor.flow}</span>
                      <svg viewBox="0 0 36 12" fill="none" className={styles.actorArrowSvg}>
                        <path d="M1 6h28" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
                        <path
                          d="M25 2.5 33 6l-8 3.5"
                          stroke="currentColor"
                          strokeWidth="1.5"
                          strokeLinecap="round"
                          strokeLinejoin="round"
                        />
                      </svg>
                    </div>
                  </li>
                ))}
              </ul>
            </aside>

            <section className={styles.vps} aria-label="VPS Docker Compose">
              <p className={styles.vpsTitle}>VPS (Beget) — Docker Compose</p>

              <div className={styles.edgeRow}>
                <article className={styles.node}>
                  <div className={styles.nodeHead}>
                    <IconNginx />
                    <div>
                      <p className={styles.nodeName}>Nginx</p>
                      <p className={styles.nodePorts}>:80 / :443</p>
                    </div>
                  </div>
                  <p className={styles.nodeDesc}>TLS, routing, static/media</p>
                </article>

                <div className={styles.routes}>
                  <p className={styles.routesTitle}>Публичные пути (Nginx)</p>
                  <ul className={styles.routesList}>
                    {ROUTES.map((route) => (
                      <li key={route.from}>
                        <span className={styles.routeFrom}>{route.from}</span>
                        <span className={styles.routeArrow} aria-hidden>
                          →
                        </span>
                        <span className={styles.routeTo}>{route.to}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>

              <ArrowDown label="route" />

              <div className={styles.appRow}>
                <article className={styles.node}>
                  <div className={styles.nodeHead}>
                    <IconNext />
                    <div>
                      <p className={styles.nodeName}>frontend</p>
                      <p className={styles.nodePorts}>Next.js 16 · :3000</p>
                    </div>
                  </div>
                  <p className={styles.nodeDesc}>UI (публичный)</p>
                </article>
                <div className={styles.bridge} aria-hidden>
                  <span className={styles.bridgeLabel}>SSR / BFF</span>
                  <svg viewBox="0 0 48 12" fill="none" className={styles.bridgeSvg}>
                    <path d="M1 6h46" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
                    <path d="M6 2.5 1 6l5 3.5M42 2.5 47 6l-5 3.5" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
                  </svg>
                </div>
                <article className={styles.node}>
                  <div className={styles.nodeHead}>
                    <IconDjango />
                    <div>
                      <p className={styles.nodeName}>web</p>
                      <p className={styles.nodePorts}>Django / Gunicorn / DRF · :8000</p>
                    </div>
                  </div>
                  <p className={styles.nodeDesc}>API, admin, download</p>
                </article>
              </div>

              <div className={styles.fanOut}>
                <div className={styles.fanItem}>
                  <ArrowDown label="ORM" />
                </div>
                <div className={styles.fanItem}>
                  <ArrowDown label="broker" />
                </div>
                <div className={`${styles.fanItem} ${styles.fanSpacer}`} aria-hidden />
                <div className={styles.fanItem} aria-hidden />
                <div className={styles.fanItem}>
                  <ArrowDown label="POST /move" />
                </div>
              </div>

              <div className={styles.infraRow}>
                <article className={styles.node}>
                  <div className={styles.nodeHead}>
                    <IconDb />
                    <div>
                      <p className={styles.nodeName}>db</p>
                      <p className={styles.nodePorts}>PostgreSQL 18</p>
                    </div>
                  </div>
                  <p className={styles.nodeDesc}>основное хранилище</p>
                </article>
                <article className={styles.node}>
                  <div className={styles.nodeHead}>
                    <IconLayers />
                    <div>
                      <p className={styles.nodeName}>redis</p>
                      <p className={styles.nodePorts}>Redis 7</p>
                    </div>
                  </div>
                  <p className={styles.nodeDesc}>Celery broker</p>
                </article>
                <div className={styles.infraBridge} aria-hidden>
                  <ArrowRight label="queue" />
                </div>
                <article className={styles.node}>
                  <div className={styles.nodeHead}>
                    <IconGear />
                    <div>
                      <p className={styles.nodeName}>worker</p>
                      <p className={styles.nodePorts}>Celery</p>
                    </div>
                  </div>
                  <p className={styles.nodeDesc}>описания + risk (Chess Risk внутри)</p>
                </article>
                <article className={styles.node}>
                  <div className={styles.nodeHead}>
                    <IconBot />
                    <div>
                      <p className={styles.nodeName}>sergebot</p>
                      <p className={styles.nodePorts}>Stockfish + CatBoost</p>
                    </div>
                  </div>
                  <p className={styles.nodeDesc}>
                    пуля/блиц/рапид · только внутренняя сеть
                  </p>
                </article>
              </div>

              <div className={styles.extFlows} aria-label="Исходящие вызовы worker">
                <p className={styles.extFlowsTitle}>worker → внешние API</p>
                <div className={styles.extFlowRow}>
                  <span className={styles.extChip}>
                    <IconChat /> GigaChat
                  </span>
                  <span className={styles.extArrow} aria-hidden>
                    ←
                  </span>
                  <span className={styles.extHub}>worker</span>
                  <span className={styles.extArrow} aria-hidden>
                    →
                  </span>
                  <span className={styles.extChip}>
                    <IconKnight /> Lichess
                  </span>
                </div>
              </div>
            </section>

            <aside>
              <p className={styles.colTitle}>Потоки данных</p>
              <ul className={styles.legend}>
                {LEGEND.map((item) => (
                  <li key={item.path} className={styles.legendItem}>
                    <p className={styles.legendPath}>{item.path}</p>
                    <p className={styles.legendNote}>{item.note}</p>
                  </li>
                ))}
              </ul>
            </aside>
          </div>
        </div>

        <div className={styles.bottom}>
          <section className={styles.strip} aria-label="CI/CD">
            <div className={styles.stripHead}>
              <IconGithub />
              <h2 className={styles.stripTitle}>CI/CD (GitHub Actions)</h2>
            </div>
            <div className={styles.flow}>
              {CI_STEPS.flatMap((step, index) => {
                const items = [
                  <span key={step} className={styles.flowStep}>
                    {step}
                  </span>,
                ];
                if (index < CI_STEPS.length - 1) {
                  items.push(
                    <span key={`${step}-arrow`} className={styles.ciArrow} aria-hidden>
                      →
                    </span>,
                  );
                }
                return items;
              })}
            </div>
          </section>

          <section className={styles.strip} aria-label="Host cron">
            <div className={styles.stripHead}>
              <IconClock />
              <h2 className={styles.stripTitle}>Cron (host)</h2>
            </div>
            <div className={styles.cronGrid}>
              {CRON_JOBS.map((job) => (
                <article key={job.name} className={styles.cronItem}>
                  <p className={styles.cronName}>{job.name}</p>
                  <p className={styles.cronDesc}>{job.desc}</p>
                </article>
              ))}
            </div>
          </section>
        </div>

        <p className={styles.footerLinks}>
          <Link className={styles.linkMuted} href="/security">
            Безопасность
          </Link>
          {" · "}
          <Link className={styles.linkMuted} href="/projects">
            Лаборатория
          </Link>
          {" · "}
          <a
            className={styles.linkMuted}
            href="https://github.com/SergeEvdokimov/Tahero4ek"
            target="_blank"
            rel="noopener noreferrer"
          >
            GitHub
          </a>
        </p>
      </div>
    </SiteShell>
  );
}
