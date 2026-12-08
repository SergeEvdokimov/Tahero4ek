import type { MetadataRoute } from "next";
import { connection } from "next/server";
import { getExperienceList } from "@/lib/portfolio";
import { SITE_ORIGIN } from "@/lib/site";

const publicPaths = [
  "/",
  "/projects",
  "/experience",
  "/architecture",
  "/security",
  "/hacked",
  "/chess",
  "/chess/play",
  "/chess/games",
  "/chess/timeline",
];

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  // The experience API may be unavailable during a standalone frontend build.
  await connection();
  const paths = new Set(publicPaths);
  const fetchOptions: RequestInit = {
    cache: "force-cache",
    next: { revalidate: 300 },
    signal: AbortSignal.timeout(4000),
  };

  try {
    const first = await getExperienceList({ page: 1 }, fetchOptions);
    for (const { id } of first.results) paths.add(`/experience/${id}`);

    for (let page = 2; page <= first.num_pages; page++) {
      const { results } = await getExperienceList({ page }, fetchOptions);
      for (const { id } of results) paths.add(`/experience/${id}`);
    }
  } catch {
    // Keep serving the core sitemap if the experience catalog is unavailable.
  }

  return Array.from(paths, (path) => ({ url: `${SITE_ORIGIN}${path}` }));
}
