import Link from "next/link";
import { notFound } from "next/navigation";
import { Pagination } from "@/components/Pagination";
import { SiteShell } from "@/components/SiteShell";
import { ApiError } from "@/lib/api";
import { formatExperiencePeriod, getExperienceList } from "@/lib/portfolio";
import type { ExperienceCard } from "@/lib/types";
import styles from "./experience.module.css";

const experienceMetadata = {
  title: "Опыт — Serge Evdokimov",
  description: "Опыт работы, образование, проекты и сертификации",
};

const TYPE_ORDER = ["work", "education", "project", "certification"] as const;

const TYPE_LABELS: Record<string, string> = {
  work: "Работа",
  education: "Учёба",
  project: "Проект",
  certification: "Сертификат",
};

type SearchParams = Promise<{ type?: string; page?: string }>;

function experienceHref(type: string | null, page: number) {
  const query = new URLSearchParams();
  if (type) query.set("type", type);
  if (page > 1) query.set("page", String(page));
  const search = query.toString();
  return search ? `/experience?${search}` : "/experience";
}

async function loadExperiencePage(searchParams: SearchParams) {
  const { type, page } = await searchParams;
  try {
    return await getExperienceList({ type: type || undefined, page: page || "1" });
  } catch (error) {
    if (error instanceof ApiError && error.status === 400) notFound();
    throw error;
  }
}

export async function generateMetadata({ searchParams }: { searchParams: SearchParams }) {
  const data = await loadExperiencePage(searchParams);
  return {
    ...experienceMetadata,
    alternates: { canonical: experienceHref(data.current_type, data.page) },
  };
}

function TypeIcon({ type }: { type: string }) {
  const common = {
    viewBox: "0 0 24 24",
    width: 18,
    height: 18,
    fill: "none",
    stroke: "currentColor",
    strokeWidth: 1.7,
    strokeLinecap: "round" as const,
    strokeLinejoin: "round" as const,
    "aria-hidden": true as const,
  };

  if (type === "education") {
    return (
      <svg {...common}>
        <path d="M3 9.5 12 4l9 5.5-9 5.5L3 9.5Z" />
        <path d="M7 12.2v4.3c0 .8 2.2 2 5 2s5-1.2 5-2v-4.3" />
        <path d="M21 10v6" />
      </svg>
    );
  }

  if (type === "project") {
    return (
      <svg {...common}>
        <path d="M4 8h16v11H4z" />
        <path d="M9 8V6.5A1.5 1.5 0 0 1 10.5 5h3A1.5 1.5 0 0 1 15 6.5V8" />
      </svg>
    );
  }

  if (type === "certification") {
    return (
      <svg {...common}>
        <circle cx="12" cy="10" r="5.5" />
        <path d="M9.5 14.5 8 20l4-2 4 2-1.5-5.5" />
      </svg>
    );
  }

  return (
    <svg {...common}>
      <rect x="4" y="8" width="16" height="11" rx="1.5" />
      <path d="M9 8V6.8A1.8 1.8 0 0 1 10.8 5h2.4A1.8 1.8 0 0 1 15 6.8V8" />
      <path d="M4 12h16" />
    </svg>
  );
}

function truncate(text: string, max = 160) {
  if (text.length <= max) return text;
  return `${text.slice(0, max).trim()}…`;
}

function ribbonClass(accent: string) {
  if (accent === "blue") return styles.ribbonBlue;
  if (accent === "red") return styles.ribbonRed;
  return null;
}

function ExperienceCardView({ item }: { item: ExperienceCard }) {
  const typeLabel =
    TYPE_LABELS[item.experience_type] || item.experience_type_display;
  const ribbon = ribbonClass(item.card_accent);

  return (
    <Link href={`/experience/${item.id}`} className={styles.card}>
      {ribbon ? <span className={`${styles.ribbon} ${ribbon}`} aria-hidden /> : null}
      <div className={styles.cardTop}>
        <div className={styles.typeRow}>
          <span className={styles.typeIcon}>
            <TypeIcon type={item.experience_type} />
          </span>
          <span className={styles.typeBadge}>{typeLabel}</span>
        </div>
        <span className={styles.date}>{formatExperiencePeriod(item)}</span>
      </div>

      <h2 className={styles.cardTitle}>{item.title}</h2>
      {(item.company !== item.title || item.location) && (
        <p className={styles.cardSub}>
          {[item.company !== item.title && item.company, item.location].filter(Boolean).join(" · ")}
        </p>
      )}

      {item.description ? (
        <p className={styles.cardDesc}>{truncate(item.description)}</p>
      ) : null}

      {item.skills.length > 0 ? (
        <ul className={styles.tags}>
          {item.skills.map((skill) => (
            <li key={skill.id}>{skill.name}</li>
          ))}
          {item.skills_total > item.skills.length ? (
            <li>+{item.skills_total - item.skills.length}</li>
          ) : null}
        </ul>
      ) : null}

      {item.document_count > 0 ? (
        <p className={styles.docs}>Документов: {item.document_count}</p>
      ) : null}
    </Link>
  );
}

export default async function ExperienceListPage({
  searchParams,
}: {
  searchParams: SearchParams;
}) {
  const data = await loadExperiencePage(searchParams);

  const totalCount =
    Object.values(data.active_types).reduce((sum, n) => sum + n, 0) ||
    data.count;

  const filterTypes = TYPE_ORDER.filter((key) => data.active_types[key] != null);

  return (
    <SiteShell active="experience">
      <div className={styles.page}>
        <header className={styles.hero}>
          <p className={styles.eyebrow}>Опыт</p>
          <h1 className={styles.title}>Работа, учёба и проекты</h1>
          <p className={styles.lead}>
            Путь в разработке и информационной безопасности — без лишней статы,
            только факты.
          </p>
        </header>

        <div className={styles.filters} role="navigation" aria-label="Фильтр опыта">
          <Link
            href="/experience"
            className={!data.current_type ? styles.filterActive : styles.filter}
          >
            Все <span>{totalCount}</span>
          </Link>
          {filterTypes.map((key) => (
            <Link
              key={key}
              href={`/experience?type=${key}`}
              className={
                data.current_type === key ? styles.filterActive : styles.filter
              }
            >
              {TYPE_LABELS[key]} <span>{data.active_types[key]}</span>
            </Link>
          ))}
        </div>

        {data.results.length === 0 ? (
          <p className={styles.empty}>Пока ничего нет в этой категории.</p>
        ) : (
          <div className={styles.grid}>
            {data.results.map((item) => (
              <ExperienceCardView key={item.id} item={item} />
            ))}
          </div>
        )}

        <Pagination
          page={data.page}
          numPages={data.num_pages}
          hrefForPage={(page) => experienceHref(data.current_type, page)}
        />
      </div>
    </SiteShell>
  );
}
