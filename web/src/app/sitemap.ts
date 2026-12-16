import type { MetadataRoute } from "next";
import { apiGet } from "@/lib/api";
import { COUNTRIES } from "@/lib/countries";
import { SITE_URL } from "@/lib/seo";
import { countryUrl, gameUrl, homeUrl, type Lang, LANGS, playerUrl } from "@/lib/urls";

// Built on request, not at build time: the API isn't there during `next build`.
export const dynamic = "force-dynamic";

type Entry = MetadataRoute.Sitemap[number];

function both(path: (lang: Lang) => string, extra: Partial<Entry> = {}): Entry[] {
  const languages = Object.fromEntries(LANGS.map((l) => [l, `${SITE_URL()}${path(l)}`]));
  return LANGS.map((l) => ({ url: `${SITE_URL()}${path(l)}`, alternates: { languages }, ...extra }));
}

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const entries = await apiGet("/sitemap-entries", { revalidate: 3600 });
  return [
    ...both(homeUrl, { changeFrequency: "hourly" }),
    ...COUNTRIES.flatMap((c) => both((l) => countryUrl(l, c), { changeFrequency: "daily" })),
    ...(entries?.games ?? []).flatMap((g) => both((l) => gameUrl(l, g), { lastModified: g.game_date })),
    ...(entries?.players ?? []).flatMap((p) => both((l) => playerUrl(l, p), { changeFrequency: "daily" })),
  ];
}
