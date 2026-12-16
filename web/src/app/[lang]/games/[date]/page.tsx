import Link from "next/link";
import { notFound } from "next/navigation";
import GameList from "@/components/GameList";
import { dict } from "@/i18n";
import { apiGet } from "@/lib/api";
import { longDate } from "@/lib/format";
import { dateUrl, type Lang, parseDate } from "@/lib/urls";

export const revalidate = 300;

export default async function GamesOnDate({ params }: PageProps<"/[lang]/games/[date]">) {
  const { lang: l, date: raw } = await params;
  const lang = l as Lang;
  const date = parseDate(raw);
  if (!date) notFound();
  const data = await apiGet("/games", { query: { date }, revalidate });
  if (!data) notFound();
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
