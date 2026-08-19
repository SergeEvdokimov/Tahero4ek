import { AppHeader } from "./AppHeader";
import { SiteFooter } from "./SiteFooter";
import styles from "./site.module.css";

type SiteShellProps = {
  children: React.ReactNode;
  active?: "home" | "experience" | "chess";
  className?: string;
};

export function SiteShell({ children, active, className }: SiteShellProps) {
  return (
    <div className={[styles.shell, className].filter(Boolean).join(" ")}>
      <AppHeader active={active} />
      <main className={styles.main}>{children}</main>
      <SiteFooter />
    </div>
  );
}
