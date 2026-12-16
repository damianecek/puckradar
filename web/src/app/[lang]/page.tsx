import Link from "next/link";
import GameCard from "@/components/GameCard";
import GameList from "@/components/GameList";
import { dict } from "@/i18n";
import { apiGet } from "@/lib/api";
import { longDate, shortDate, todayNy } from "@/lib/format";
import { pageMetadata } from "@/lib/seo";
import { dateUrl, homeUrl, isLang, type Lang } from "@/lib/urls";

export const revalidate = 300;

// Render each path on its first request, then cache it (ISR). Nothing is fetched at build time,
// so `next build` needs no API.
export function generateStaticParams() {
  return [];
}

export async function generateMetadata({ params }: PageProps<"/[lang]">) {
  const lang = (await params).lang as Lang;
  const t = dict(lang);
  return pageMetadata(lang, {
    title: t.titles.home,
    description: t.titles.homeDescription,
    path: { sk: homeUrl("sk"), en: homeUrl("en") },
  });
}

export default async function Home({ params }: PageProps<"/[lang]">) {
  const lang = (await params).lang as Lang;
  if (!isLang(lang)) return null; // the layout already answered 404
  const t = dict(lang);
  const [upcoming, recent] = await Promise.all([
    apiGet("/games/upcoming", { query: { days: 7 }, revalidate }),
    apiGet("/games/recent", { query: { dates: 7 }, revalidate }),
  ]);
  const today = todayNy();
  const todays = upcoming?.find((d) => d.date === today);
  const later = upcoming?.filter((d) => d.date !== today) ?? [];
  const oldest = recent?.at(-1)?.date;

  return (
    <>
      <h1 className="visually-hidden">{t.titles.home}</h1>
      <section>
        <h2>{t.today}</h2>
        {todays ? (
          <div className="cards">
            {todays.games.map((g) => (
              <GameCard key={g.game_id} game={g} lang={lang} />
            ))}
          </div>
        ) : (
          <p>{t.noGames}</p>
        )}
      </section>
      <section>
        <h2>{t.upcoming}</h2>
        {later.length === 0 && <p>{t.noUpcoming}</p>}
        {later.map((day) => (
          <div key={day.date} className="day">
            <h3>{longDate(day.date, lang)}</h3>
            <div className="cards">
              {day.games.map((g) => (
                <GameCard key={g.game_id} game={g} lang={lang} />
              ))}
            </div>
          </div>
        ))}
      </section>
      <section>
        <h2>{t.pastGames}</h2>
        {recent?.map((day) => (
          <div key={day.date} className="day past">
            <h3>
              <Link href={dateUrl(lang, day.date)}>{shortDate(day.date, lang)}</Link>
            </h3>
            <GameList games={day.games} lang={lang} />
          </div>
        ))}
        {oldest && <DayBefore lang={lang} date={oldest} label={t.older} />}
      </section>
    </>
  );
}

function DayBefore({ lang, date, label }: { lang: Lang; date: string; label: string }) {
  const d = new Date(`${date}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() - 1);
  return (
    <p>
      <Link href={dateUrl(lang, d.toISOString().slice(0, 10))}>{label} →</Link>
    </p>
  );
}
