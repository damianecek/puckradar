import { notFound } from "next/navigation";
import LastNight from "@/components/LastNight";
import SeasonTable from "@/components/SeasonTable";
import { dict } from "@/i18n";
import { apiGet } from "@/lib/api";
import { countryBySlug } from "@/lib/countries";
import { longDate } from "@/lib/format";
import { pageMetadata } from "@/lib/seo";
import { countryUrl, type Lang } from "@/lib/urls";

export const revalidate = 900;

// Render each path on its first request, then cache it (ISR). Nothing is fetched at build time,
// so `next build` needs no API.
export function generateStaticParams() {
  return [];
}

export async function generateMetadata({ params }: PageProps<"/[lang]/[country]">) {
  const { lang: l, country: slug } = await params;
  const lang = l as Lang;
  const country = countryBySlug(lang, slug);
  if (!country) notFound();
  return pageMetadata(lang, {
    title: dict(lang).titles.country(country.heading[lang]),
    description: country.intro[lang],
    path: { sk: countryUrl("sk", country), en: countryUrl("en", country) },
  });
}

export default async function CountryPage({ params }: PageProps<"/[lang]/[country]">) {
  const { lang: l, country: slug } = await params;
  const lang = l as Lang;
  const country = countryBySlug(lang, slug);
  if (!country) notFound();
  const data = await apiGet("/countries/{code}", { path: { code: country.code }, revalidate });
  if (!data) notFound();
  const t = dict(lang);

  return (
    <article>
      <h1>{country.heading[lang]}</h1>
      <p className="intro">{country.intro[lang]}</p>

      {data.last_game_date && (
        <section>
          <h2>{t.lastGameDay(longDate(data.last_game_date, lang))}</h2>
          <LastNight rows={data.last_night} date={data.last_game_date} country={country} lang={lang} />
        </section>
      )}

      <section>
        <h2>{t.regularSeason}</h2>
        {data.skaters.length > 0 && <SeasonTable rows={data.skaters} kind="skaters" lang={lang} />}
        {data.goalies.length > 0 && <SeasonTable rows={data.goalies} kind="goalies" lang={lang} />}
        {data.skaters.length + data.goalies.length === 0 && <p>{t.noGamesThisSeason}</p>}
      </section>

      {data.playoff_skaters.length + data.playoff_goalies.length > 0 && (
        <section>
          <h2>{t.playoffs}</h2>
          {data.playoff_skaters.length > 0 && <SeasonTable rows={data.playoff_skaters} kind="skaters" lang={lang} />}
          {data.playoff_goalies.length > 0 && <SeasonTable rows={data.playoff_goalies} kind="goalies" lang={lang} />}
        </section>
      )}
    </article>
  );
}
