import { CopyrightYears } from "@/components/CopyrightYears";
import packageInfo from "../../package.json";
import styles from "./site.module.css";

type SiteFooterProps = {
  showQuotes?: boolean;
};

const QUOTES = [
  {
    text: "Джанго - это непросто",
    credit: "© Коммитет джангистов (autumn 2024)",
  },
  {
    text: "Saint P. for life, Saint P. phenomenon, baby",
    credit: "© EK (autumn 2025)",
  },
] as const;

export function SiteFooter({ showQuotes = true }: SiteFooterProps) {
  return (
    <footer className={styles.footer} id="contacts" tabIndex={-1}>
      <div className={styles.footerInner}>
        <div className={styles.footerTop}>
          <a href="mailto:SergeyEwdokimow@ya.ru">SergeyEwdokimow@ya.ru</a>
          <a
            href="https://t.me/SergeEvdokimov"
            target="_blank"
            rel="noopener noreferrer"
          >
            Telegram
          </a>
          <a
            href="https://github.com/SergeEvdokimov"
            target="_blank"
            rel="noopener noreferrer"
          >
            GitHub
          </a>
          <div className={styles.footerResumes}>
            <a
              href="https://spb.hh.ru/resume/bd7af406ff0ffbae8d0039ed1f483647666f63"
              target="_blank"
              rel="noopener noreferrer"
              aria-label="Резюме на HeadHunter"
            >
              HH
            </a>
            <a
              href="https://spb.hh.ru/resume/503ccce4ff117fb2400039ed1f43386c794d43"
              target="_blank"
              rel="noopener noreferrer"
              aria-label="Второе резюме на HeadHunter"
            >
              HH
            </a>
          </div>
          <a href="/projects">Лаборатория</a>
          <a href="/architecture">Архитектура</a>
        </div>
        {showQuotes ? (
          <div className={styles.footerQuotes}>
            {QUOTES.map((quote) => (
              <p key={quote.credit} className={styles.quote}>
                <span className={styles.quoteText}>{quote.text}</span>
                <span className={styles.quoteCredit}>{quote.credit}</span>
              </p>
            ))}
          </div>
        ) : null}
        <div className={styles.footerBottom}>
          <span>
            © <CopyrightYears /> Serge Evdokimov{` · v${packageInfo.version}`}
          </span>
          <span>Код. Архитектура. Безопасность.</span>
        </div>
      </div>
    </footer>
  );
}
