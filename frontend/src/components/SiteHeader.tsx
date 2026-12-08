"use client";

import Link from "next/link";
import { useEffect, useId, useRef, useState } from "react";
import { getApiBaseUrl } from "@/lib/api";
import styles from "./site.module.css";

const NAV = [
  { href: "/projects", label: "Лаборатория", key: "projects" },
  { href: "/experience", label: "Опыт", key: "experience" },
  { href: "/chess", label: "Шахматы", key: "chess" },
] as const;

const STAFF_NAV = [
  { href: "/admin/", label: "Админка" },
  { href: "/admin/ops/", label: "Ops" },
] as const;

const SECTION_NAV = [
  { fragment: "#about", label: "Обо мне" },
  { fragment: "#contacts", label: "Контакты" },
] as const;

const TECH_NAV = [
  { href: "/architecture", label: "Архитектура", key: "architecture" },
  { href: "/security", label: "Безопасность", key: "security" },
  { href: "/hacked", label: "Сообщить об уязвимости", key: "hacked" },
] as const;

type SiteHeaderProps = {
  active?:
    | "home"
    | "experience"
    | "chess"
    | "projects"
    | "security"
    | "hacked"
    | "architecture";
  showAdmin?: boolean;
};

function TechnicalNav({ active, onNavigate }: { active: SiteHeaderProps["active"]; onNavigate?: () => void }) {
  const details = useRef<HTMLDetailsElement>(null);
  const summary = useRef<HTMLElement>(null);

  function close() {
    details.current?.removeAttribute("open");
  }

  return (
    <details
      className={styles.technicalNav}
      ref={details}
      onBlur={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget)) close();
      }}
      onKeyDown={(event) => {
        if (event.key === "Escape" && details.current?.open) {
          event.stopPropagation();
          close();
          summary.current?.focus();
        }
      }}
    >
      <summary ref={summary} className={TECH_NAV.some((item) => item.key === active) ? styles.navActive : undefined}>
        О сайте
      </summary>
      <div className={styles.technicalLinks}>
        {TECH_NAV.map((item) => (
          <Link
            key={item.key}
            href={item.href}
            aria-current={active === item.key ? "page" : undefined}
            className={active === item.key ? styles.navActive : undefined}
            onClick={() => { close(); onNavigate?.(); }}
          >
            {item.label}
          </Link>
        ))}
      </div>
    </details>
  );
}

export function SiteHeader({ active, showAdmin }: SiteHeaderProps) {
  const [open, setOpen] = useState(false);
  const [verifiedStaff, setVerifiedStaff] = useState(false);
  const staffNav = showAdmin ?? verifiedStaff;
  const menuId = useId();

  useEffect(() => {
    if (showAdmin !== undefined) return;

    let cancelled = false;

    fetch(`${getApiBaseUrl()}/auth/me/`, {
      credentials: "include",
      headers: { Accept: "application/json" },
      cache: "no-store",
    })
      .then((response) => (response.ok ? response.json() : null))
      .then((me: { is_staff?: boolean; is_verified?: boolean } | null) => {
        if (cancelled) return;
        setVerifiedStaff(me?.is_staff === true && me.is_verified === true);
      })
      .catch(() => {});

    return () => {
      cancelled = true;
    };
  }, [showAdmin]);

  useEffect(() => {
    if (!open) return;

    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpen(false);
    };

    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    window.addEventListener("keydown", onKey);

    return () => {
      document.body.style.overflow = prevOverflow;
      window.removeEventListener("keydown", onKey);
    };
  }, [open]);

  useEffect(() => {
    const mq = window.matchMedia("(min-width: 860px)");
    const onChange = () => {
      if (mq.matches) setOpen(false);
    };
    mq.addEventListener("change", onChange);
    return () => mq.removeEventListener("change", onChange);
  }, []);

  const close = () => setOpen(false);
  const staffLinks = staffNav
    ? STAFF_NAV.map(({ href, label }) => (
        <a key={href} href={href} onClick={close}>
          {label}
        </a>
      ))
    : null;
  const sectionLinks = SECTION_NAV.map(({ fragment, label }) => (
    <a key={fragment} href={active === "home" ? fragment : `/${fragment}`} onClick={close}>
      {label}
    </a>
  ));

  return (
    <header className={styles.headerBar}>
      <div className={styles.header}>
        <Link className={styles.logo} href="/" onClick={close}>
          SergeEvdokimov
        </Link>

        <nav className={styles.navDesktop} aria-label="Основная навигация">
          {staffLinks}
          {NAV.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className={active === item.key ? styles.navActive : undefined}
            >
              {item.label}
            </Link>
          ))}
          <TechnicalNav active={active} />
          {sectionLinks}
        </nav>

        <button
          type="button"
          className={styles.menuButton}
          aria-expanded={open}
          aria-controls={menuId}
          aria-label={open ? "Закрыть меню" : "Открыть меню"}
          onClick={() => setOpen((value) => !value)}
        >
          <span className={open ? styles.menuIconOpen : styles.menuIcon} />
        </button>
      </div>

      <div
        className={`${styles.menuBackdrop} ${open ? styles.menuBackdropOpen : ""}`}
        onClick={close}
        aria-hidden={!open}
      />

      <nav
        id={menuId}
        className={`${styles.navMobile} ${open ? styles.navMobileOpen : ""}`}
        aria-label="Мобильная навигация"
        aria-hidden={!open}
        inert={!open}
      >
        {staffLinks}
        {NAV.map((item) => (
          <Link
            key={item.href}
            href={item.href}
            className={active === item.key ? styles.navActive : undefined}
            onClick={close}
          >
            {item.label}
          </Link>
        ))}
        <TechnicalNav active={active} onNavigate={close} />
        {sectionLinks}
      </nav>
    </header>
  );
}
