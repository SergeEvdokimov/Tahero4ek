import Image from "next/image";
import Link from "next/link";
import { SiteFooter } from "@/components/SiteFooter";
import { AppHeader } from "@/components/AppHeader";
import { apiGet } from "@/lib/api";
import { formatExperiencePeriod } from "@/lib/portfolio";
import styles from "./home.module.css";

type ExperienceItem = {
  id: number;
  title: string;
  company: string;
  start_date: string;
  end_date: string | null;
  currently_working: boolean;
  experience_type: string;
  experience_type_display: string;
  highlight?: string;
};

type ExperienceListResponse = {
  results: ExperienceItem[];
};

/** Реальные записи с сайта — fallback, если API недоступен */
const EXPERIENCE_FALLBACK: ExperienceItem[] = [
  {
    id: 19,
    title: "Собственный сайт",
    company: "Django",
    start_date: "2025-11-01",
    end_date: null,
    currently_working: true,
    experience_type: "project",
    experience_type_display: "Проект",
  },
  {
    id: 17,
    title: "Стажер-разработчик",
    company: "ФСК СЗ",
    start_date: "2025-07-01",
    end_date: "2025-08-01",
    currently_working: false,
    experience_type: "work",
    experience_type_display: "Работа",
  },
  {
    id: 21,
    title: "WEB разработка на Django",
    company: "Яндекс Лицей",
    start_date: "2024-09-01",
    end_date: "2024-12-01",
    currently_working: false,
    experience_type: "education",
    experience_type_display: "Образование",
  },
];

/** Фигуры на доске: index 0 = a8 … 63 = h1 */
const CHESS_PIECES: { index: number; piece: string }[] = [
  { index: 0, piece: "♜" },
  { index: 4, piece: "♚" },
  { index: 7, piece: "♜" },
  { index: 8, piece: "♟" },
  { index: 11, piece: "♟" },
  { index: 12, piece: "♟" },
  { index: 15, piece: "♟" },
  { index: 18, piece: "♞" },
  { index: 27, piece: "♝" },
  { index: 36, piece: "♙" },
  { index: 42, piece: "♘" },
  { index: 45, piece: "♗" },
  { index: 48, piece: "♙" },
  { index: 52, piece: "♙" },
  { index: 55, piece: "♙" },
  { index: 56, piece: "♖" },
  { index: 59, piece: "♕" },
  { index: 60, piece: "♔" },
  { index: 63, piece: "♖" },
];

const pieceBySquare = new Map(CHESS_PIECES.map((p) => [p.index, p.piece]));

async function loadExperiencePreview(): Promise<ExperienceItem[]> {
  try {
    const data = await apiGet<ExperienceListResponse>("/experience/?page=1");
    const real = data.results.filter(
      (item) =>
        item.title.trim().length > 2 &&
        item.company.trim().length > 1 &&
        !["AC", "SecAudit"].includes(item.title),
    );
    return (real.length > 0 ? real : EXPERIENCE_FALLBACK).slice(0, 3);
  } catch {
    return EXPERIENCE_FALLBACK.slice(0, 3);
  }
}

export const metadata = {
  alternates: { canonical: "/" },
  title: "Serge Evdokimov",
  description: "Портфолио: разработка и информационная безопасность",
};

export default async function HomePage() {
  const experiences = await loadExperiencePreview();

  return (
    <div className={styles.page}>
      <AppHeader active="home" />

      <main id="top">
        <section className={styles.hero}>
          <div className={styles.heroText}>
            <p className={styles.hello}>Привет! Я Serge</p>
            <h1 className={styles.headline}>
              Веб-разработка, где интерфейс и безопасность работают вместе
            </h1>
            <p className={styles.lead}>
              Делаю понятные интерфейсы и надёжную архитектуру. Учусь ИБ в
              ИТМО — смотрю на код и инфраструктуру как на единую систему,
              которую нужно защищать с первого коммита. Стек: Django, REST
              API, PostgreSQL, Docker, Linux. Отдельно — ML-интеграции и
              безопасность веб-приложений.
            </p>
            <div className={styles.ctaRow}>
              <a
                className={styles.btnPrimary}
                href="https://t.me/SergeEvdokimov"
                target="_blank"
                rel="noopener noreferrer"
              >
                Написать мне
              </a>
              <a
                className={styles.btnGhost}
                href="https://github.com/SergeEvdokimov/Tahero4ek"
                target="_blank"
                rel="noopener noreferrer"
              >
                Исходный код
              </a>
            </div>
          </div>

          <div className={styles.heroVisual} aria-hidden>
            <div className={styles.hackerCard}>
              <Image
                className={styles.hackerImage}
                src="/home/hero-security-bg.jpg"
                alt=""
                fill
                sizes="(max-width: 920px) 70vw, 340px"
                priority
              />
            </div>

            <div className={styles.codeCard}>
              <Image
                src="/home/handler-code.jpg"
                alt="handler.ts — secure request handler"
                width={900}
                height={600}
                className={styles.codeImage}
                sizes="(max-width: 920px) 70vw, 300px"
              />
            </div>

            <div className={styles.checklist}>
              <p className={styles.checklistTitle}>Security</p>
              <ul>
                <li>OWASP Top 10</li>
                <li>HTTPS / TLS</li>
                <li>CSP · CSRF · XSS</li>
                <li>Auth & access control</li>
              </ul>
            </div>
          </div>
        </section>

        <section className={styles.projects} aria-label="Проекты">
          <div className={styles.projectsHead}>
            <h2 className={styles.projectsTitle}>Что сделано</h2>
            <p className={styles.projectsLead}>
              Живые технические проекты, а не только описание фокуса.{" "}
              <Link className={styles.projectLink} href="/projects">
                Лаборатория →
              </Link>
            </p>
          </div>
          <div className={styles.projectGrid}>
            <article className={styles.projectCard}>
              <p className={styles.projectEyebrow}>ML · шахматы</p>
              <h3 className={styles.projectName}>SergeBot</h3>
              <p className={styles.projectText}>
                Персональная модель на моих пуле / блице / рапиде: Stockfish
                top-12 + CatBoost, часы и режимы стиля, отдельный runtime.
              </p>
              <ul className={styles.projectStats}>
                <li>5800+ партий</li>
                <li>~198k позиций</li>
                <li>Top-1 51.2% vs 41.6% SF</li>
              </ul>
              <Link className={styles.projectLink} href="/chess/play">
                Сыграть →
              </Link>
            </article>
            <article className={styles.projectCard}>
              <p className={styles.projectEyebrow}>ML · риск</p>
              <h3 className={styles.projectName}>Chess Risk</h3>
              <p className={styles.projectText}>
                Прогноз риска ошибки на горизонте ходов: Stockfish-разметка,
                CatBoost, график на странице партии.
              </p>
              <ul className={styles.projectStats}>
                <li>Post-game анализ</li>
                <li>Отдельный ML worker</li>
                <li>Публичный risk API</li>
              </ul>
              <Link className={styles.projectLink} href="/chess/games">
                К архиву партий →
              </Link>
            </article>
            <article className={styles.projectCard}>
              <p className={styles.projectEyebrow}>Платформа</p>
              <h3 className={styles.projectName}>Этот сайт</h3>
              <p className={styles.projectText}>
                Django REST + Next.js + PostgreSQL + Redis/Celery + Docker,
                с упором на hardening и staff 2FA.
              </p>
              <ul className={styles.projectStats}>
                <li>CSP · CSRF · cookies</li>
                <li>2FA · rate limits</li>
                <li>Nginx · Compose</li>
              </ul>
              <a
                className={styles.projectLink}
                href="https://github.com/SergeEvdokimov/Tahero4ek"
                target="_blank"
                rel="noopener noreferrer"
              >
                Код на GitHub →
              </a>
            </article>
          </div>
        </section>

        <section className={styles.notices} aria-label="Статус проекта">
          <article className={styles.notice}>
            <span className={styles.noticeLabel}>Учебный проект</span>
            <p>
              Сайт создан в учебных целях для демонстрации навыков разработки и
              информационной безопасности.
            </p>
          </article>
          <article className={`${styles.notice} ${styles.noticeAlert}`}>
            <span className={styles.noticeLabel}>Пентест приветствуется</span>
            <p>
              Ищите уязвимости. Нашли дыру или успешно атаковали — напишите.
              Фидбек усиливает проект.
            </p>
            <ul className={styles.badges}>
              <li>SQLi</li>
              <li>XSS</li>
              <li>CSRF</li>
              <li>IDOR</li>
              <li>Auth</li>
            </ul>
          </article>
        </section>

        <section className={styles.grid} id="about" tabIndex={-1}>
          <article className={styles.card}>
            <div className={styles.cardIcon} aria-hidden>
              <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" strokeWidth="1.6">
                <circle cx="12" cy="8" r="3.5" />
                <path d="M5 19c1.8-3.2 4-4.8 7-4.8S17.2 15.8 19 19" />
              </svg>
            </div>
            <h2>Обо мне</h2>
            <p>
              Разработчик и специалист по ИБ в процессе обучения. Фокус — веб,
              чистая архитектура и безопасность как часть процесса, а не
              отдельный этап.
            </p>
            <p>
              Backend на Django и REST API, PostgreSQL, Docker, Linux. Отдельно
              занимаюсь ML-интеграциями (SergeBot, Chess Risk) и прикладной
              безопасностью веб-приложений.
            </p>
            <p className={styles.metaLine}>
              <span>Санкт-Петербург / ИТМО</span>
              <span>Открыт к диалогу</span>
            </p>
          </article>

          <article className={styles.card} id="experience">
            <div className={styles.cardIcon} aria-hidden>
              <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" strokeWidth="1.6">
                <rect x="3" y="7" width="18" height="13" rx="2" />
                <path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
              </svg>
            </div>
            <h2>Опыт</h2>
            <ul className={styles.timeline}>
              {experiences.map((item) => (
                <li key={item.id}>
                  <Link
                    href={`/experience/${item.id}`}
                    className={styles.timelineLink}
                  >
                    <strong>
                      {item.title}
                      {item.company && item.company !== item.title ? ` · ${item.company}` : ""}
                    </strong>
                    <span>
                      {formatExperiencePeriod(item)} · {item.experience_type_display}
                    </span>
                    {item.highlight?.trim() ? (
                      <span className={styles.timelineHighlight}>
                        {item.highlight.trim()}
                      </span>
                    ) : null}
                  </Link>
                </li>
              ))}
            </ul>
            <Link className={styles.cardLink} href="/experience">
              Весь опыт →
            </Link>
          </article>

          <article className={styles.card}>
            <div className={styles.cardIcon} aria-hidden>
              <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" strokeWidth="1.6">
                <path d="M12 3l8 4v5c0 5-3.5 8.5-8 10-4.5-1.5-8-5-8-10V7l8-4z" />
                <path d="M9 12l2 2 4-4" />
              </svg>
            </div>
            <h2>Безопасность</h2>
            <p>
              Интересуют прикладные уязвимости веб-приложений, контроль доступа,
              hardening и понятные отчёты. Этот сайт — полигон для учёбы и
              обратной связи.
            </p>
            <ul className={styles.certList}>
              <li>Практика OWASP / WSTG</li>
              <li>Django security controls</li>
              <li>Ответственное раскрытие уязвимостей</li>
            </ul>
            <Link className={styles.cardLink} href="/security">
              Меры на сайте →
            </Link>
          </article>
        </section>

        <section className={styles.chess} id="chess">
          <div className={styles.chessCopy}>
            <h2>Шахматы</h2>
            <p>
              Шахматы — игра и система: рейтинги, партии и прогресс собраны в
              отдельном разделе. Логика, дисциплина и длинные партии.
            </p>
            <Link className={styles.btnPrimary} href="/chess">
              Перейти к разделу
            </Link>
          </div>
          <div className={styles.chessArt} aria-hidden>
            <div className={styles.board}>
              {Array.from({ length: 64 }).map((_, index) => {
                const piece = pieceBySquare.get(index);
                const isLight = Math.floor(index / 8) % 2 === index % 2;
                return (
                  <span
                    key={index}
                    className={isLight ? styles.light : styles.dark}
                  >
                    {piece ? (
                      <span className={styles.piece}>{piece}</span>
                    ) : null}
                  </span>
                );
              })}
            </div>
          </div>
        </section>
      </main>

      <SiteFooter />
    </div>
  );
}
