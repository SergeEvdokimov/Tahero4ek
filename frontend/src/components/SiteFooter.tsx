import { CopyrightYears } from "@/components/CopyrightYears";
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
    <footer className={styles.footer} id="contacts">
      <div className={styles.footerInner}>
        <div className={styles.footerTop}>
          <a href="mailto:serge2k7@gmail.com">serge2k7@gmail.com</a>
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
          <span>Saint Petersburg</span>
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
            © <CopyrightYears /> Serge Evdokimov
          </span>
          <span>Код. Архитектура. Безопасность.</span>
        </div>
      </div>
    </footer>
  );
}
