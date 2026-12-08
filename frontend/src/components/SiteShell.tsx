import { AppHeader } from "./AppHeader";
import { SiteFooter } from "./SiteFooter";
import styles from "./site.module.css";

type SiteShellProps = {
  children: React.ReactNode;
  active?:
    | "home"
    | "experience"
    | "chess"
    | "projects"
    | "security"
    | "hacked"
    | "architecture";
  className?: string;
  showFooterQuotes?: boolean;
};

export function SiteShell({
  children,
  active,
  className,
  showFooterQuotes = true,
}: SiteShellProps) {
  return (
    <div className={[styles.shell, className].filter(Boolean).join(" ")}>
      <AppHeader active={active} />
      <main className={styles.main}>{children}</main>
      <SiteFooter showQuotes={showFooterQuotes} />
    </div>
  );
}
