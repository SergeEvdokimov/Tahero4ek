import Link from "next/link";
import { BackButton } from "@/components/BackButton";
import { KnightIllustration } from "@/components/KnightIllustration";
import { AppHeader } from "@/components/AppHeader";
import styles from "./status.module.css";

export default function NotFound() {
  return (
    <div className={styles.page}>
      <AppHeader />
      <main className={styles.main}>
        <div className={styles.content}>
          <p className={styles.code}>404</p>
          <h1 className={styles.title}>Такое я пока что не вайбкодил...</h1>
          <p className={styles.lead}>
            Похоже, вы ушли не по тому маршруту. Возможно, страница была
            перемещена или ссылка устарела.
          </p>

          <div className={styles.actions}>
            <Link className={styles.btnPrimary} href="/">
              На главную
            </Link>
            <BackButton className={styles.btnGhost}>Назад</BackButton>
          </div>

          <div className={styles.divider}>
            <span className={styles.dividerIcon} aria-hidden>
              ♟
            </span>
          </div>

          <p className={styles.note}>
            Ошибка 404 — ничего критичного, просто вернитесь на маршрут.
          </p>
        </div>

        <div className={styles.art}>
          <KnightIllustration className={styles.illustration} />
        </div>
      </main>
    </div>
  );
}
