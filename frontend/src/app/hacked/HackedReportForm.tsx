"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  FormEvent,
  useEffect,
  useState,
} from "react";
import { getApiBaseUrl } from "@/lib/api";
import { ensureCsrfCookie } from "@/lib/csrf";
import styles from "./hacked.module.css";

type CreateResponse = {
  ok: boolean;
  token?: string;
  status_url?: string;
  errors?: Record<string, string>;
};

const CATEGORIES = [
  { value: "auth", label: "Auth / доступ" },
  { value: "idor", label: "IDOR / чужие объекты" },
  { value: "injection", label: "XSS / инъекции" },
  { value: "csrf", label: "CSRF / сессии" },
  { value: "rate_limit", label: "Rate limit / брутфорс" },
  { value: "info_leak", label: "Утечка данных / логов" },
  { value: "infra", label: "Инфра / мисконфиг" },
  { value: "bug", label: "Функциональный баг" },
  { value: "abuse", label: "Abuse / спам" },
  { value: "other", label: "Другое" },
] as const;

function IconShield() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden>
      <path d="M12 3.5 19 6.5v5.2c0 4.2-2.9 7.4-7 8.8-4.1-1.4-7-4.6-7-8.8V6.5l7-3z" strokeLinejoin="round" />
    </svg>
  );
}

function IconDoc() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden>
      <path d="M7 4.5h7.2L17.5 8v11.5H7V4.5Z" strokeLinejoin="round" />
      <path d="M14 4.5V8h3.5M9.5 12h5M9.5 15.5h5" strokeLinecap="round" />
    </svg>
  );
}

function IconAlign() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden>
      <path d="M5 7h14M5 12h10M5 17h12" strokeLinecap="round" />
    </svg>
  );
}

function IconMail() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden>
      <rect x="3.5" y="5.5" width="17" height="13" rx="1.5" />
      <path d="m4.5 7.5 7.5 6 7.5-6" strokeLinejoin="round" />
    </svg>
  );
}

function IconUser() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden>
      <circle cx="12" cy="8.5" r="3" />
      <path d="M5.5 19c.6-3.2 3-5 6.5-5s5.9 1.8 6.5 5" strokeLinecap="round" />
    </svg>
  );
}

function IconSend() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden>
      <path d="m4 11 15.5-6.5L15 20l-3.2-6.5L4 11Z" strokeLinejoin="round" />
    </svg>
  );
}

function IconLock() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden>
      <rect x="5.5" y="10.5" width="13" height="9" rx="1.5" />
      <path d="M8.5 10.5V8a3.5 3.5 0 0 1 7 0v2.5" strokeLinecap="round" />
    </svg>
  );
}

const INCIDENT_CSRF_SEED = "/api/incident/";

export function HackedReportForm() {
  const router = useRouter();
  const [category, setCategory] = useState("");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [login, setLogin] = useState("");
  const [contact, setContact] = useState("");
  const [honeypot, setHoneypot] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [done, setDone] = useState<{ statusUrl: string } | null>(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    void ensureCsrfCookie(INCIDENT_CSRF_SEED);
  }, []);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setFieldErrors({});
    try {
      const csrf = await ensureCsrfCookie(INCIDENT_CSRF_SEED);
      if (!csrf) {
        setError("Не удалось получить CSRF. Обновите страницу.");
        return;
      }

      const response = await fetch(`${getApiBaseUrl()}/incident/`, {
        method: "POST",
        credentials: "include",
        headers: {
          Accept: "application/json",
          "Content-Type": "application/json",
          "X-CSRFToken": csrf,
        },
        body: JSON.stringify({
          category,
          title,
          description,
          login: login.trim() || undefined,
          contact: contact.trim() || undefined,
          website: honeypot,
        }),
      });

      const payload = (await response.json().catch(() => ({}))) as CreateResponse;

      if (response.status === 429) {
        setError(payload.errors?.detail || "Слишком много заявок. Позже.");
        return;
      }

      if (!response.ok || !payload.ok) {
        if (payload.errors) {
          setFieldErrors(payload.errors);
          setError(payload.errors.detail || "Проверьте поля формы.");
        } else {
          setError("Не удалось отправить. Попробуйте ещё раз.");
        }
        return;
      }

      const statusUrl = payload.status_url || "/hacked";
      setDone({ statusUrl });
      // Prefer the secret status page as the next step.
      router.push(statusUrl);
    } catch {
      setError("Сеть недоступна. Попробуйте позже.");
    } finally {
      setBusy(false);
    }
  }

  async function copyLink() {
    if (!done) return;
    const absolute =
      typeof window !== "undefined"
        ? `${window.location.origin}${done.statusUrl}`
        : done.statusUrl;
    try {
      await navigator.clipboard.writeText(absolute);
      setCopied(true);
    } catch {
      setCopied(false);
    }
  }

  if (done) {
    return (
      <>
        <div className={styles.panelHead}>
          <span className={styles.panelIcon}>
            <IconShield />
          </span>
          <div>
            <h2 className={styles.panelTitle}>Заявка принята</h2>
            <p className={styles.panelHint}>
              Сохраните ссылку на статус — по ней можно следить за реакцией.
            </p>
          </div>
        </div>
        <p className={styles.statusLink}>
          <Link href={done.statusUrl}>{done.statusUrl}</Link>
        </p>
        <div className={styles.actions}>
          <Link className={styles.primaryBtn} href={done.statusUrl}>
            Открыть статус →
          </Link>
          <button type="button" className={styles.ghostBtn} onClick={copyLink}>
            {copied ? "Скопировано" : "Копировать ссылку"}
          </button>
        </div>
      </>
    );
  }

  return (
    <form onSubmit={onSubmit} noValidate>
      <div className={styles.panelHead}>
        <span className={styles.panelIcon}>
          <IconShield />
        </span>
        <div>
          <h2 className={styles.panelTitle}>Что произошло</h2>
          <p className={styles.panelHint}>
            Укажите страницу, действия и результат. Уберите из примеров пароли,
            токены и чужие данные.
          </p>
        </div>
      </div>

      <div className={styles.fieldRow}>
        <label className={styles.field}>
          <span>Категория</span>
          <select
            className={styles.categorySelect}
            value={category}
            onChange={(event) => setCategory(event.target.value)}
            disabled={busy}
            required
            aria-invalid={Boolean(fieldErrors.category)}
            aria-describedby={fieldErrors.category ? "report-category-error" : undefined}
          >
            <option value="" disabled>Выберите категорию</option>
            {CATEGORIES.map((item) => (
              <option key={item.value} value={item.value}>{item.label}</option>
            ))}
          </select>
          <span id="report-category-error" className={styles.fieldError} aria-hidden={!fieldErrors.category}>
            {fieldErrors.category || "\u00a0"}
          </span>
        </label>

        <label className={styles.field}>
          <span>Тема</span>
          <span className={styles.control}>
            <span className={styles.controlIcon}>
              <IconDoc />
            </span>
            <input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              maxLength={200}
              required
              disabled={busy}
              autoComplete="off"
              placeholder="Кратко о находке"
            />
          </span>
          <span className={styles.fieldError} aria-hidden={!fieldErrors.title}>
            {fieldErrors.title || "\u00a0"}
          </span>
        </label>
      </div>

      <label className={styles.field}>
        <span>Описание</span>
        <span className={styles.control}>
          <span className={styles.controlIcon}>
            <IconAlign />
          </span>
          <textarea
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            rows={6}
            required
            disabled={busy}
            placeholder="Шаги воспроизведения, endpoint, ожидаемое vs факт"
          />
        </span>
        <span
          className={styles.fieldError}
          aria-hidden={!fieldErrors.description}
        >
          {fieldErrors.description || "\u00a0"}
        </span>
      </label>

      <div className={styles.fieldRow}>
        <label className={styles.field}>
          <span>Ник (по желанию)</span>
          <span className={styles.control}>
            <span className={styles.controlIcon}>
              <IconUser />
            </span>
            <input
              type="text"
              value={login}
              onChange={(e) => setLogin(e.target.value)}
              maxLength={150}
              disabled={busy}
              autoComplete="off"
              placeholder="Как вас называть"
            />
          </span>
          <span className={styles.fieldError} aria-hidden={!fieldErrors.login}>
            {fieldErrors.login || "\u00a0"}
          </span>
        </label>

        <label className={styles.field}>
          <span>Контакт (по желанию)</span>
          <span className={styles.control}>
            <span className={styles.controlIcon}>
              <IconMail />
            </span>
            <input
              type="text"
              value={contact}
              onChange={(e) => setContact(e.target.value)}
              maxLength={200}
              disabled={busy}
              autoComplete="off"
              placeholder="@telegram / email…"
            />
          </span>
          <span className={styles.fieldError} aria-hidden={!fieldErrors.contact}>
            {fieldErrors.contact || "\u00a0"}
          </span>
        </label>
      </div>
      <p className={styles.fieldHint}>
        Ник и контакт не публикуются. Ник — если хотите назваться; контакт —
        если можно уточнить детали. Можно оставить пустыми — статус по
        секретной ссылке.
      </p>

      <label className={styles.honeypot} aria-hidden="true">
        <span>Website</span>
        <input
          tabIndex={-1}
          autoComplete="off"
          value={honeypot}
          onChange={(e) => setHoneypot(e.target.value)}
        />
      </label>

      <p className={styles.formError} aria-hidden={!error}>
        {error || "\u00a0"}
      </p>

      <div className={styles.actions}>
        <button type="submit" className={styles.primaryBtn} disabled={busy}>
          <IconSend />
          {busy ? "Отправка…" : "Отправить"}
        </button>
        <p className={styles.privacyNote}>
          <IconLock />
          <span>Данные защищены. Публичного листинга не будет.</span>
        </p>
      </div>
    </form>
  );
}
