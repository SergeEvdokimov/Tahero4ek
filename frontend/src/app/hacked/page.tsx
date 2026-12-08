import { SiteShell } from "@/components/SiteShell";
import { HackedReportForm } from "./HackedReportForm";
import styles from "./hacked.module.css";

export const metadata = {
  alternates: { canonical: "/hacked" },
  title: "Сообщить об уязвимости — Serge Evdokimov",
  description:
    "Форма для сообщений об уязвимостях и инцидентах безопасности на tahero4ek.ru",
};

function IconShield() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden>
      <path d="M12 3.5 19 6.5v5.2c0 4.2-2.9 7.4-7 8.8-4.1-1.4-7-4.6-7-8.8V6.5l7-3z" strokeLinejoin="round" />
      <path d="M9.2 12.2 11 14l3.8-3.8" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

function IconList() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden>
      <path d="M8 7h12M8 12h12M8 17h12" strokeLinecap="round" />
      <circle cx="4.5" cy="7" r="1" fill="currentColor" stroke="none" />
      <circle cx="4.5" cy="12" r="1" fill="currentColor" stroke="none" />
      <circle cx="4.5" cy="17" r="1" fill="currentColor" stroke="none" />
    </svg>
  );
}

const STEPS = [
  {
    title: "Отправьте заявку",
    text: "Категория, тема и шаги воспроизведения — без чужих данных.",
  },
  {
    title: "Проверка сообщения",
    text: "Заявка попадёт в очередь на проверку. Срочность укажите в описании.",
  },
  {
    title: "Секретная ссылка",
    text: "Откройте личную ссылку, чтобы посмотреть статус заявки.",
  },
] as const;

const REPORT_TOPICS = [
  "Auth / доступ",
  "IDOR",
  "XSS / инъекции",
  "CSRF / сессии",
  "Rate limit",
  "Утечки",
  "Инфра",
  "Баги UI",
  "Abuse",
] as const;

export default function HackedPage() {
  return (
    <SiteShell active="hacked">
      <div className={styles.page}>
        <header className={styles.hero}>
          <div className={styles.heroText}>
            <h1 className={styles.title}>Сообщить об уязвимости</h1>
            <p className={styles.lead}>
              Эта форма принимает сообщения об уязвимостях и инцидентах на
              tahero4ek.ru. После отправки вы получите личную ссылку на статус
              заявки.
            </p>
          </div>
        </header>

        <div className={styles.layout}>
          <section className={styles.panel} aria-label="Форма заявки">
            <HackedReportForm />
          </section>

          <aside className={styles.aside}>
            <div className={styles.asideCard}>
              <div className={styles.asideHead}>
                <span className={styles.asideHeadIcon}>
                  <IconShield />
                </span>
                <h2 className={styles.asideTitle}>Как это работает</h2>
              </div>
              <ol className={styles.steps}>
                {STEPS.map((step, index) => (
                  <li key={step.title} className={styles.step}>
                    <span className={styles.stepNum}>{index + 1}</span>
                    <div>
                      <p className={styles.stepTitle}>{step.title}</p>
                      <p className={styles.stepText}>{step.text}</p>
                    </div>
                  </li>
                ))}
              </ol>
            </div>

            <div className={styles.asideCard}>
              <div className={styles.asideHead}>
                <span className={styles.asideHeadIcon}>
                  <IconList />
                </span>
                <h2 className={styles.asideTitle}>Что можно сообщить</h2>
              </div>
              <div className={styles.chips}>
                {REPORT_TOPICS.map((topic) => (
                  <span key={topic} className={styles.chip}>
                    {topic}
                  </span>
                ))}
              </div>
            </div>

            <p className={styles.priority}>
              <IconShield />
              <span>
                Если ситуация критичная — укажите это в описании. Разберём в
                приоритетном порядке.
              </span>
            </p>
          </aside>
        </div>
      </div>
    </SiteShell>
  );
}
