import type { Lang } from "./urls";

/** The fixed zone start times are written in on the server; the browser then localizes them. */
export const ZONES: Record<Lang, string> = { sk: "Europe/Bratislava", en: "America/New_York" };
export const LOCALES: Record<Lang, string> = { sk: "sk-SK", en: "en-US" };

export function toi(seconds: number): string {
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
}

export function savePct(n: number | null | undefined): string {
  if (n == null) return "–";
  return n >= 1 ? n.toFixed(3) : n.toFixed(3).replace(/^0/, "");
}

const spaces = (s: string) => s.replace(/[  ]/g, " ");

export function startTime(iso: string, lang: Lang, timeZone: string = ZONES[lang]): string {
  return spaces(
    new Intl.DateTimeFormat(LOCALES[lang], { hour: "numeric", minute: "2-digit", timeZone }).format(new Date(iso)),
  );
}

/** An NHL date (YYYY-MM-DD) as words, e.g. "14. 12. 2026" / "Dec 14, 2026". Never shifted by zone. */
export function longDate(date: string, lang: Lang): string {
  return spaces(
    new Intl.DateTimeFormat(LOCALES[lang], { year: "numeric", month: lang === "en" ? "short" : "numeric", day: "numeric", timeZone: "UTC" }).format(
      new Date(`${date}T00:00:00Z`),
    ),
  );
}

export function shortDate(date: string, lang: Lang): string {
  return spaces(
    new Intl.DateTimeFormat(LOCALES[lang], { month: lang === "en" ? "short" : "numeric", day: "numeric", timeZone: "UTC" }).format(
      new Date(`${date}T00:00:00Z`),
    ),
  );
}

/** Today's date on the NHL's calendar (New York), YYYY-MM-DD. */
export function todayNy(now: Date = new Date()): string {
  return new Intl.DateTimeFormat("en-CA", { timeZone: "America/New_York" }).format(now);
}
