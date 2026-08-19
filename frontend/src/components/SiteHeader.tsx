"use client";

import Link from "next/link";
import { useEffect, useId, useState } from "react";
import { getApiBaseUrl } from "@/lib/api";
import styles from "./site.module.css";

const NAV = [
  { href: "/#about", label: "Обо мне", key: "about" },
  { href: "/experience", label: "Опыт", key: "experience" },
  { href: "/chess", label: "Шахматы", key: "chess" },
  { href: "/#contacts", label: "Контакты", key: "contacts" },
] as const;

type SiteHeaderProps = {
  active?: "home" | "experience" | "chess";
  showAdmin?: boolean;
};

export function SiteHeader({ active, showAdmin }: SiteHeaderProps) {
  const [open, setOpen] = useState(false);
  const [staffNav, setStaffNav] = useState(showAdmin === true);
  const menuId = useId();

  useEffect(() => {
    setStaffNav(showAdmin === true);
  }, [showAdmin]);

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
        if (cancelled || !me) return;
        if (me.is_staff && me.is_verified) setStaffNav(true);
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

  return (
    <header className={styles.headerBar}>
      <div className={styles.header}>
        <Link className={styles.logo} href="/" onClick={close}>
          SergeEvdokimov
        </Link>

        <nav className={styles.navDesktop} aria-label="Основная навигация">
          {NAV.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className={active === item.key ? styles.navActive : undefined}
            >
              {item.label}
            </Link>
          ))}
          {staffNav ? <a href="/admin/">Админка</a> : null}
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
      >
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
        {staffNav ? (
          <a href="/admin/" onClick={close}>
            Админка
          </a>
        ) : null}
      </nav>
    </header>
  );
}
