import Link from "next/link";
import styles from "./site.module.css";

type PaginationProps = {
  page: number;
  numPages: number;
  hrefForPage: (page: number) => string;
};

export function Pagination({ page, numPages, hrefForPage }: PaginationProps) {
  if (numPages <= 1) return null;

  const prev = page > 1 ? page - 1 : null;
  const next = page < numPages ? page + 1 : null;

  return (
    <nav className={styles.pagination} aria-label="Пагинация">
      {prev ? (
        <Link href={hrefForPage(prev)}>← Назад</Link>
      ) : (
        <span className={styles.pageDisabled}>← Назад</span>
      )}
      <span className={styles.pageStatus}>
        {page} / {numPages}
      </span>
      {next ? (
        <Link href={hrefForPage(next)}>Вперёд →</Link>
      ) : (
        <span className={styles.pageDisabled}>Вперёд →</span>
      )}
    </nav>
  );
}
