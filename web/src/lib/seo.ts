import type { Metadata } from "next";
import type { Lang } from "./urls";

export const SITE_URL = () => process.env.SITE_URL ?? "http://localhost:3000";

/** Title, description, canonical URL and hreflang alternates for one page in one language. */
export function pageMetadata(
  lang: Lang,
  { title, description, path }: { title: string; description: string; path: Record<Lang, string> },
): Metadata {
  return {
    title: `${title} | PuckRadar`,
    description,
    alternates: {
      canonical: path[lang],
      languages: { sk: path.sk, en: path.en, "x-default": path.en },
    },
    openGraph: { title, description, url: path[lang], siteName: "PuckRadar", locale: lang === "sk" ? "sk_SK" : "en_US" },
  };
}
