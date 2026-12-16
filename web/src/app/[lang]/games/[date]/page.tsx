import Link from "next/link";
import { notFound } from "next/navigation";
import GameList from "@/components/GameList";
import { dict } from "@/i18n";
import { apiGet } from "@/lib/api";
import { datePageStatus } from "@/lib/datePage";
import { longDate, todayNy } from "@/lib/format";
import { pageMetadata } from "@/lib/seo";
import { dateUrl, type Lang, parseDate } from "@/lib/urls";

export const revalidate = 300;

// Render each path on its first request, then cache it (ISR). Nothing is fetched at build time,
// so `next build` needs no API.
export function generateStaticParams() {
  return [];
}

export async function generateMetadata({ params }: PageProps<"/[lang]/games/[date]">) {
  const { lang: l, date: raw } = await params;
  const lang = l as Lang;
  const date = parseDate(raw);
  if (!date) notFound();
  const data = await apiGet("/games", { query: { date }, revalidate });
  if (!data) notFound();
  const status = datePageStatus(data, date, todayNy());
  if (status === "notfound") notFound();
  const t = dict(lang);
  const day = longDate(date, lang);
  return {
    ...pageMetadata(lang, {
      title: t.titles.date(day),
      description: t.titles.dateDescription(day),
      path: { sk: dateUrl("sk", date), en: dateUrl("en", date) },
    }),
    ...(status === "noindex" ? { robots: { index: false, follow: true } } : {}),
  };
}

export default async function GamesOnDate({ params }: PageProps<"/[lang]/games/[date]">) {
  const { lang: l, date: raw } = await params;
  const lang = l as Lang;
  const date = parseDate(raw);
  if (!date) notFound();
  const data = await apiGet("/games", { query: { date }, revalidate });
  if (!data || datePageStatus(data, date, todayNy()) === "notfound") notFound();
  const t = dict(lang);

  return (
    <section>
      <h1>{t.titles.date(longDate(date, lang))}</h1>
      {data.games.length ? <GameList games={data.games} lang={lang} /> : <p>{t.noGames}</p>}
      <nav className="pager">
        {data.prev_date && <Link href={dateUrl(lang, data.prev_date)}>← {longDate(data.prev_date, lang)}</Link>}
        {data.next_date && <Link href={dateUrl(lang, data.next_date)}>{longDate(data.next_date, lang)} →</Link>}
      </nav>
    </section>
  );
}
