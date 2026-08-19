import Link from "next/link";
import { notFound } from "next/navigation";
import { SiteShell } from "@/components/SiteShell";
import { ApiError } from "@/lib/api";
import { formatBytes, formatDate, getExperienceDetail } from "@/lib/portfolio";
import type { ExperienceDetail, ExperienceDocument } from "@/lib/types";
import { ShareExperienceButton } from "../ShareExperienceButton";
import styles from "../experience.module.css";

type Params = Promise<{ id: string }>;

const TYPE_LABELS: Record<string, string> = {
  work: "Работа",
  education: "Учёба",
  project: "Проект",
  certification: "Сертификация",
};

const LIST_ITEM_RE = /^([-*•●]|\d+[.)])\s+/;

type DescriptionBlock =
  | { type: "paragraph"; text: string }
  | { type: "list"; items: string[] };

/** Keep list items in place among paragraphs (do not hoist lists to the end). */
function parseDescription(description: string): DescriptionBlock[] {
  const raw = description.trim();
  if (!raw) return [];

  const lines = raw
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean);

  const blocks: DescriptionBlock[] = [];

  for (const line of lines) {
    if (LIST_ITEM_RE.test(line)) {
      const item = line.replace(LIST_ITEM_RE, "");
      const last = blocks[blocks.length - 1];
      if (last?.type === "list") {
        last.items.push(item);
      } else {
        blocks.push({ type: "list", items: [item] });
      }
    } else {
      blocks.push({ type: "paragraph", text: line });
    }
  }

  return blocks;
}

function fileExt(filename: string) {
  const part = filename.split(".").pop();
  return part ? part.toUpperCase() : "FILE";
}

function DocumentCard({ doc }: { doc: ExperienceDocument }) {
  return (
    <article className={styles.docCard}>
      <div className={styles.docHead}>
        <div className={styles.docIcon}>{fileExt(doc.filename).slice(0, 3)}</div>
        <div>
          <p className={styles.docName}>{doc.title || doc.filename}</p>
          <p className={styles.docMeta}>
            {fileExt(doc.filename)}
            {doc.size != null ? ` · ${formatBytes(doc.size)}` : ""}
            {` · ${formatDate(doc.uploaded_at)}`}
          </p>
        </div>
      </div>
      <a
        className={styles.docView}
        href={doc.view_url}
        target="_blank"
        rel="noopener noreferrer"
      >
        Открыть
      </a>
    </article>
  );
}

function previewFrameAccentClass(accent: string) {
  if (accent === "blue") return styles.previewFrameBlue;
  if (accent === "red") return styles.previewFrameRed;
  return styles.previewFrameOrdinary;
}

function HeroPreview({ item }: { item: ExperienceDetail }) {
  const primary = item.documents[0];
  return (
    <div className={styles.preview} aria-hidden>
      <div
        className={`${styles.previewFrame} ${previewFrameAccentClass(item.card_accent)}`}
      >
        <div className={styles.previewMark}>
          {item.experience_type === "certification"
            ? "DOC"
            : item.company.slice(0, 2).toUpperCase()}
        </div>
        <p className={styles.previewLabel}>
          {TYPE_LABELS[item.experience_type] || item.experience_type_display}
        </p>
        <p className={styles.previewTitle}>{item.title}</p>
        <p className={styles.previewMeta}>
          {item.company}
          <br />
          {primary
            ? primary.title || primary.filename
            : item.duration_display}
        </p>
      </div>
    </div>
  );
}

export async function generateMetadata({ params }: { params: Params }) {
  try {
    const { id } = await params;
    const item = await getExperienceDetail(id);
    return {
      title: `${item.title} — ${item.company} | Serge Evdokimov`,
      description: item.description.slice(0, 140) || item.title,
    };
  } catch {
    return { title: "Опыт — Serge Evdokimov" };
  }
}

export default async function ExperienceDetailPage({
  params,
}: {
  params: Params;
}) {
  const { id } = await params;

  let item: ExperienceDetail;
  try {
    item = await getExperienceDetail(id);
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) notFound();
    throw error;
  }

  const typeLabel =
    TYPE_LABELS[item.experience_type] || item.experience_type_display;
  const primaryDoc = item.documents[0] ?? null;
  const descriptionBlocks = parseDescription(item.description);

  return (
    <SiteShell active="experience">
      <div className={styles.page}>
        <Link className={styles.back} href="/experience">
          ← К списку опыта
        </Link>

        <section className={styles.heroCase}>
          <HeroPreview item={item} />

          <div className={styles.heroCopy}>
            <div className={styles.badgeRow}>
              <span className={styles.badge}>{typeLabel}</span>
              {item.currently_working ? (
                <span className={`${styles.badge} ${styles.badgeDark}`}>
                  Сейчас
                </span>
              ) : null}
            </div>

            <h1 className={styles.caseTitle}>{item.title}</h1>
            <p className={styles.caseCompany}>{item.company}</p>
            <p className={styles.casePeriod}>{item.duration_display}</p>

            <div className={styles.actions}>
              {primaryDoc ? (
                <a
                  className={styles.btnPrimary}
                  href={primaryDoc.download_url}
                  download
                >
                  <svg
                    viewBox="0 0 24 24"
                    width="16"
                    height="16"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="1.8"
                    aria-hidden
                  >
                    <path d="M7 3.5h7l4 4V20a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1V4.5a1 1 0 0 1 1-1Z" />
                    <path d="M14 3.5V8h4" />
                  </svg>
                  Скачать документ
                </a>
              ) : null}
              <ShareExperienceButton />
            </div>
          </div>
        </section>

        <div className={styles.detailLayout}>
          <div className={styles.mainCol}>
            <section className={styles.panel}>
              <h2 className={styles.panelTitle}>Описание</h2>
              {descriptionBlocks.length === 0 ? (
                <p className={styles.prose}>Описание пока не добавлено.</p>
              ) : (
                <div className={styles.descriptionBody}>
                  {descriptionBlocks.map((block, index) =>
                    block.type === "paragraph" ? (
                      <p key={`p-${index}`} className={styles.prose}>
                        {block.text}
                      </p>
                    ) : (
                      <ul key={`l-${index}`} className={styles.checkList}>
                        {block.items.map((point, pointIndex) => (
                          <li key={`${pointIndex}-${point.slice(0, 24)}`}>
                            <span className={styles.checkIcon}>
                              <svg
                                viewBox="0 0 24 24"
                                width="12"
                                height="12"
                                fill="none"
                                stroke="currentColor"
                                strokeWidth="3"
                                aria-hidden
                              >
                                <path d="M5 12.5 10 17l9-10" />
                              </svg>
                            </span>
                            <span>{point}</span>
                          </li>
                        ))}
                      </ul>
                    ),
                  )}
                </div>
              )}
            </section>

            {item.skills.length > 0 ? (
              <section className={styles.panel}>
                <h2 className={styles.panelTitle}>Навыки и темы</h2>
                <ul className={styles.skillTags}>
                  {item.skills.map((skill) => (
                    <li key={skill.id}>{skill.name}</li>
                  ))}
                </ul>
              </section>
            ) : null}
          </div>

          <aside>
            <section className={styles.panel}>
              <h2 className={styles.panelTitle}>Документы</h2>
              {item.documents.length === 0 ? (
                <p className={styles.prose}>Документов пока нет.</p>
              ) : (
                item.documents.map((doc) => (
                  <DocumentCard key={doc.id} doc={doc} />
                ))
              )}
            </section>
          </aside>

          <aside>
            <section className={styles.panel}>
              <h2 className={styles.panelTitle}>Детали</h2>
              <ul className={styles.sideList}>
                <li>
                  <strong>Тип</strong>
                  <span>{typeLabel}</span>
                </li>
                <li>
                  <strong>Период</strong>
                  <span>{item.duration_display}</span>
                </li>
                <li>
                  <strong>Организация</strong>
                  <span>{item.company}</span>
                </li>
                {item.location ? (
                  <li>
                    <strong>Локация</strong>
                    <span>{item.location}</span>
                  </li>
                ) : null}
                <li>
                  <strong>Обновлено</strong>
                  <span>{formatDate(item.updated_at)}</span>
                </li>
              </ul>
            </section>
          </aside>
        </div>
      </div>
    </SiteShell>
  );
}
