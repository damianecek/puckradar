import type { Lang } from "./urls";

/** Countries with a page: every birth country with at least 5 NHL players. Hand-written copy. */
export type Country = {
  code: string;
  slug: Record<Lang, string>;
  /** The country's name, e.g. for a player's birth country. */
  name: Record<Lang, string>;
  /** "born in …": Slovak locative ("na Slovensku"), English country name. */
  bornIn: Record<Lang, string>;
  heading: Record<Lang, string>;
  intro: Record<Lang, string>;
};

type Row = [code: string, sk: [demonym: string, slug: string, name: string, bornIn: string], en: [demonym: string, name: string]];

const ROWS: Row[] = [
  ["SVK", ["Slováci", "slovaci-v-nhl", "Slovensko", "na Slovensku"], ["Slovaks", "Slovakia"]],
  ["CZE", ["Česi", "cesi-v-nhl", "Česko", "v Česku"], ["Czechs", "Czechia"]],
  ["FIN", ["Fíni", "fini-v-nhl", "Fínsko", "vo Fínsku"], ["Finns", "Finland"]],
  ["SWE", ["Švédi", "svedi-v-nhl", "Švédsko", "vo Švédsku"], ["Swedes", "Sweden"]],
  ["CAN", ["Kanaďania", "kanadania-v-nhl", "Kanada", "v Kanade"], ["Canadians", "Canada"]],
  ["USA", ["Američania", "americania-v-nhl", "USA", "v USA"], ["Americans", "the United States"]],
  ["RUS", ["Rusi", "rusi-v-nhl", "Rusko", "v Rusku"], ["Russians", "Russia"]],
  ["CHE", ["Švajčiari", "svajciari-v-nhl", "Švajčiarsko", "vo Švajčiarsku"], ["Swiss", "Switzerland"]],
  ["BLR", ["Bielorusi", "bielorusi-v-nhl", "Bielorusko", "v Bielorusku"], ["Belarusians", "Belarus"]],
  ["DEU", ["Nemci", "nemci-v-nhl", "Nemecko", "v Nemecku"], ["Germans", "Germany"]],
  ["LVA", ["Lotyši", "lotysi-v-nhl", "Lotyšsko", "v Lotyšsku"], ["Latvians", "Latvia"]],
  ["DNK", ["Dáni", "dani-v-nhl", "Dánsko", "v Dánsku"], ["Danes", "Denmark"]],
  ["NOR", ["Nóri", "nori-v-nhl", "Nórsko", "v Nórsku"], ["Norwegians", "Norway"]],
  ["AUT", ["Rakúšania", "rakusania-v-nhl", "Rakúsko", "v Rakúsku"], ["Austrians", "Austria"]],
];

export const COUNTRIES: Country[] = ROWS.map(([code, [skDemonym, skSlug, skName, skBornIn], [enDemonym, enName]]) => ({
  code,
  slug: { sk: skSlug, en: `${enDemonym.toLowerCase()}-in-nhl` },
  name: { sk: skName, en: enName },
  bornIn: { sk: skBornIn, en: enName },
  heading: { sk: `${skDemonym} v NHL`, en: `${enDemonym} in the NHL` },
  intro: {
    sk: `Všetci hráči narodení ${skBornIn}, ktorí v tejto sezóne hrali v NHL: ako sa im darilo na poslednom hracom dni a ich štatistiky v sezóne.`,
    en: `Every player born in ${enName} who has played in the NHL this season: how they did on the last game day, and their season stats.`,
  },
}));

export const countryBySlug = (lang: Lang, slug: string) => COUNTRIES.find((c) => c.slug[lang] === slug);
export const countryByCode = (code: string) => COUNTRIES.find((c) => c.code === code);
