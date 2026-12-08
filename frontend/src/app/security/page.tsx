import Link from "next/link";
import type { ReactNode } from "react";
import { RequestPath } from "@/components/RequestPath";
import { SiteShell } from "@/components/SiteShell";
import styles from "./security.module.css";

export const metadata = {
  alternates: { canonical: "/security" },
  title: "Безопасность — Serge Evdokimov",
  description:
    "Реальные меры защиты стека: CSP, CSRF, cookies, 2FA, rate limits, Axes, private media",
};

type IconProps = { title?: string };

function IconShield({ title }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden={!title}>
      {title ? <title>{title}</title> : null}
      <path d="M12 3.5 19 6.5v5.2c0 4.2-2.9 7.4-7 8.8-4.1-1.4-7-4.6-7-8.8V6.5l7-3z" strokeLinejoin="round" />
      <path d="M9.2 12.2 11 14l3.8-3.8" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

function IconSwap({ title }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden={!title}>
      {title ? <title>{title}</title> : null}
      <path d="M7 7h11.5M15.5 4.5 18.5 7l-3 2.5" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M17 17H5.5M8.5 19.5 5.5 17l3-2.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

function IconCookie({ title }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden={!title}>
      {title ? <title>{title}</title> : null}
      <circle cx="12" cy="12" r="8" />
      <circle cx="9" cy="10" r="0.9" fill="currentColor" stroke="none" />
      <circle cx="14.2" cy="9.2" r="0.9" fill="currentColor" stroke="none" />
      <circle cx="11.5" cy="14.5" r="0.9" fill="currentColor" stroke="none" />
      <circle cx="15.2" cy="13.8" r="0.75" fill="currentColor" stroke="none" />
    </svg>
  );
}

function IconKey({ title }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden={!title}>
      {title ? <title>{title}</title> : null}
      <circle cx="8.5" cy="12" r="3.25" />
      <path d="M11.5 12h8.2M16.5 12v2.4M18.8 12v2.4" strokeLinecap="round" />
    </svg>
  );
}

function IconGauge({ title }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden={!title}>
      {title ? <title>{title}</title> : null}
      <path d="M5.2 16.2a7.5 7.5 0 1 1 13.6 0" strokeLinecap="round" />
      <path d="M12 14.5 15.2 9.8" strokeLinecap="round" />
      <circle cx="12" cy="14.5" r="1.1" fill="currentColor" stroke="none" />
    </svg>
  );
}

function IconLockout({ title }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden={!title}>
      {title ? <title>{title}</title> : null}
      <circle cx="12" cy="12" r="8" />
      <path d="M8.2 8.2 15.8 15.8" strokeLinecap="round" />
    </svg>
  );
}

function IconFolder({ title }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden={!title}>
      {title ? <title>{title}</title> : null}
      <path
        d="M4.5 8.2V7a1.5 1.5 0 0 1 1.5-1.5h4.1L12 7.2h6a1.5 1.5 0 0 1 1.5 1.5v8.3a1.5 1.5 0 0 1-1.5 1.5h-12A1.5 1.5 0 0 1 4.5 17V8.2Z"
        strokeLinejoin="round"
      />
      <path d="M10.2 13.2h3.6M12 11.4v3.6" strokeLinecap="round" />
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

function IconGlobe({ title }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden={!title}>
      {title ? <title>{title}</title> : null}
      <circle cx="12" cy="12" r="8" />
      <path d="M4.2 12h15.6M12 4.2c2.4 2.6 2.4 12.9 0 15.6M12 4.2c-2.4 2.6-2.4 12.9 0 15.6" />
    </svg>
  );
}

const CARDS = [
  {
    slot: "top-left",
    title: "CSP",
    text: "Собственный Content-Security-Policy middleware с nonce для скриптов.",
    details: ["Отдельные политики для публичных страниц и admin."],
    icon: "shield",
  },
  {
    slot: "top-center",
    title: "CSRF",
    text: "Django CsrfViewMiddleware на state-changing запросах.",
    details: ["CSRF trusted origins для Next.js.", "SameSite=Lax."],
    icon: "swap",
  },
  {
    slot: "top-right",
    title: "Secure cookies",
    text: "В production: Secure + HttpOnly session, CSRF cookie Secure.",
    details: ["HSTS.", "SSL redirect за reverse proxy."],
    icon: "cookie",
  },
  {
    slot: "mid-left",
    title: "Staff 2FA",
    text: "django-otp (TOTP): staff/admin доступ только после OTP.",
    details: ["Idle timeout сессии с обновлением на запросах."],
    icon: "key",
  },
  {
    slot: "mid-right",
    title: "Rate limits",
    text: "DRF throttling по scope (anon/user/health/import/SergeBot).",
    details: ["Отдельные app-level лимиты на чувствительные действия."],
    icon: "gauge",
  },
  {
    slot: "bot-left",
    title: "django-axes",
    text: "Блокировка после серии неудачных логинов (IP + username), cool-off, лог отказов.",
    details: ["Отдельные Telegram-алерты при подборе."],
    icon: "lockout",
  },
  {
    slot: "bot-center",
    title: "Private media",
    text: "Неопубликованные и чувствительные файлы вне публичного MEDIA_ROOT.",
    details: ["Скачивание через контролируемые токены/проверки."],
    icon: "folder",
  },
  {
    slot: "bot-right",
    title: "Контейнеры",
    text: "Docker Compose: изолированные сервисы (web, frontend, worker, redis, db, nginx, ML runtimes), healthchecks на ключевых узлах.",
    details: [
      "Backup / мониторинг: бэкапы и disk probes на ops-контуре staff; Telegram-уведомления по auth/lockout и критическим сбоям. Без публичного дампа внутренностей.",
    ],
    icon: "layers",
  },
] as const;

const ICONS: Record<(typeof CARDS)[number]["icon"], (props: IconProps) => ReactNode> = {
  shield: IconShield,
  swap: IconSwap,
  cookie: IconCookie,
  key: IconKey,
  gauge: IconGauge,
  lockout: IconLockout,
  folder: IconFolder,
  layers: IconLayers,
};

function SecurityCard({
  title,
  text,
  details,
  icon,
}: {
  title: string;
  text: string;
  details: readonly string[];
  icon: (typeof CARDS)[number]["icon"];
}) {
  const Icon = ICONS[icon];
  return (
    <article className={styles.card}>
      <div className={styles.cardHead}>
        <span className={styles.cardIcon} aria-hidden>
          <Icon />
        </span>
        <h2 className={styles.cardTitle}>{title}</h2>
      </div>
      <p className={styles.cardText}>{text}</p>
      <ul className={styles.details}>
        {details.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </article>
  );
}

export default function SecurityPage() {
  const bySlot = Object.fromEntries(CARDS.map((c) => [c.slot, c])) as Record<
    (typeof CARDS)[number]["slot"],
    (typeof CARDS)[number]
  >;

  return (
    <SiteShell active="security">
      <div className={styles.page}>
        <header className={styles.header}>
          <h1 className={styles.title}>Что защищено на сайте</h1>
          <p className={styles.lead}>
            Вход сотрудников защищён двухфакторной аутентификацией. Django
            проверяет права доступа к закрытым документам и ограничивает частоту
            запросов. Между браузером и сайтом используется HTTPS.
          </p>
        </header>

        <RequestPath />

        <section className={styles.diagram} aria-label="Контроли">
          <svg
            className={styles.connectors}
            viewBox="0 0 1000 720"
            preserveAspectRatio="none"
            aria-hidden
          >
            {/* Top row → hub */}
            <line x1="170" y1="160" x2="500" y2="360" className={styles.lineSolid} />
            <line x1="500" y1="160" x2="500" y2="300" className={styles.lineDotted} />
            <line x1="830" y1="160" x2="500" y2="360" className={styles.lineSolid} />
            {/* Mid flanks → hub */}
            <line x1="280" y1="360" x2="400" y2="360" className={styles.lineDotted} />
            <line x1="720" y1="360" x2="600" y2="360" className={styles.lineDotted} />
            {/* Bottom row → hub */}
            <line x1="170" y1="560" x2="500" y2="400" className={styles.lineSolid} />
            <line x1="500" y1="560" x2="500" y2="420" className={styles.lineDotted} />
            <line x1="830" y1="560" x2="500" y2="400" className={styles.lineSolid} />
          </svg>

          <div className={styles.rowTop}>
            <SecurityCard {...bySlot["top-left"]} />
            <SecurityCard {...bySlot["top-center"]} />
            <SecurityCard {...bySlot["top-right"]} />
          </div>

          <div className={styles.rowMid}>
            <SecurityCard {...bySlot["mid-left"]} />
            <div className={styles.hub}>
              <span className={styles.hubIcon} aria-hidden>
                <IconGlobe />
              </span>
              <p className={styles.hubTitle}>Сайт</p>
              <p className={styles.hubSubtitle}>Django + Next.js + Nginx</p>
              <p className={styles.hubFooter}>
                Меры уже в коде и compose — не маркетинговый чеклист, а то, что
                реально включено в стеке.
              </p>
            </div>
            <SecurityCard {...bySlot["mid-right"]} />
          </div>

          <div className={styles.rowBot}>
            <SecurityCard {...bySlot["bot-left"]} />
            <SecurityCard {...bySlot["bot-center"]} />
            <SecurityCard {...bySlot["bot-right"]} />
          </div>
        </section>

        <section className={styles.section} aria-label="Сообщить о находке">
          <h2 className={styles.sectionTitle}>Как сообщить о находке</h2>
          <div className={styles.contactBox}>
            <p>
              Учебный проект: ответственное раскрытие приветствуется. Опишите
              шаги воспроизведения, затронутый endpoint и ожидаемый vs
              фактический результат — без массового сканирования и без
              затрагивания чужих данных.
            </p>
            <p>
              Форма:{" "}
              <Link className={styles.link} href="/hacked">
                Сообщить об уязвимости
              </Link>
              {" — заявка со статусом по секретной ссылке."}
            </p>
            <p>
              Контакты:{" "}
              <a className={styles.link} href="mailto:SergeyEwdokimow@ya.ru">
                SergeyEwdokimow@ya.ru
              </a>
              {" · "}
              <a
                className={styles.link}
                href="https://t.me/SergeEvdokimov"
                target="_blank"
                rel="noopener noreferrer"
              >
                Telegram
              </a>
            </p>
            <p>
              См. также{" "}
              <Link className={styles.linkMuted} href="/architecture">
                архитектуру
              </Link>
              {" и "}
              <Link className={styles.linkMuted} href="/projects">
                лабораторию
              </Link>
              .
            </p>
          </div>
        </section>
      </div>
    </SiteShell>
  );
}
