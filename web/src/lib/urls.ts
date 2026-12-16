import type { Country } from "./countries";

export type Lang = "sk" | "en";
export const LANGS: readonly Lang[] = ["sk", "en"];

export function isLang(s: string): s is Lang {
  return (LANGS as readonly string[]).includes(s);
}

/** Path segments per language; routes live under the English names, Slovak ones are rewrites. */
export const SEGMENTS = {
  games: { sk: "zapasy", en: "games" },
  game: { sk: "zapas", en: "game" },
  player: { sk: "hrac", en: "player" },
} as const satisfies Record<string, Record<Lang, string>>;

export function slugify(s: string): string {
  return s
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");
}

export type GameLink = { game_id: number; game_date: string; home_abbrev: string; away_abbrev: string };
export type PlayerLink = { player_id: number; name: string };

export const homeUrl = (lang: Lang) => `/${lang}`;
export const dateUrl = (lang: Lang, date: string) => `/${lang}/${SEGMENTS.games[lang]}/${date}`;

export function gameUrl(lang: Lang, g: GameLink): string {
  const slug = slugify(`${g.game_id}-${g.away_abbrev}-${g.home_abbrev}-${g.game_date}`);
  return `/${lang}/${SEGMENTS.game[lang]}/${slug}`;
}

export function playerUrl(lang: Lang, p: PlayerLink): string {
  return `/${lang}/${SEGMENTS.player[lang]}/${slugify(`${p.player_id} ${p.name}`)}`;
}

export const countryUrl = (lang: Lang, c: Country) => `/${lang}/${c.slug[lang]}`;

/** The leading positive id of an "id-anything" slug, else null. */
export function parseIdSlug(slug: string): number | null {
  const m = /^(\d+)(?:-|$)/.exec(slug);
  if (!m) return null;
  const id = Number(m[1]);
  return Number.isSafeInteger(id) && id > 0 ? id : null;
}

/** A real YYYY-MM-DD calendar date, else null. */
export function parseDate(s: string): string | null {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(s)) return null;
  const d = new Date(`${s}T00:00:00Z`);
  return !Number.isNaN(d.getTime()) && d.toISOString().slice(0, 10) === s ? s : null;
}
