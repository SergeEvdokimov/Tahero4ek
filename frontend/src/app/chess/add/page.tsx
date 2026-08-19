import { AppHeader } from "@/components/AppHeader";
import { requireVerifiedStaff } from "@/lib/staff";
import { LichessImportForm } from "./LichessImportForm";
import styles from "./import.module.css";

export const metadata = {
  title: "Добавить партию — Serge Evdokimov",
  description: "Staff-only PGN import from a Lichess game URL",
  robots: { index: false, follow: false },
};

export default async function ChessAddGamePage() {
  await requireVerifiedStaff();

  return (
    <div className={styles.root}>
      <AppHeader active="chess" />
      <main className={styles.page}>
        <p className={styles.eyebrow}>Staff</p>
        <h1 className={styles.title}>Добавить партию</h1>
        <p className={styles.lead}>
          Вставь ссылку Lichess: PGN скачается, поля заполнятся сами. С
          названием партия сразу появится в архиве.
        </p>
        <LichessImportForm />
      </main>
    </div>
  );
}
