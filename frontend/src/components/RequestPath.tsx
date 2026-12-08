import styles from "./site.module.css";

const REQUEST_PATH = ["Браузер", "Nginx", "Next.js", "Django"];

export function RequestPath() {
  return (
    <section className={styles.requestPath} aria-label="Путь запроса страницы опыта">
      <h2>Путь запроса страницы опыта</h2>
      <ol>
        {REQUEST_PATH.map((step) => <li key={step}>{step}</li>)}
      </ol>
      <p>Nginx принимает HTTPS. Next.js собирает страницу, а Django отдаёт данные для неё.</p>
    </section>
  );
}
