import Link from "next/link";
import { notFound, permanentRedirect } from "next/navigation";
import GameLog from "@/components/GameLog";
import ShotMap from "@/components/ShotMap";
import { GoalieTotalsTable, SkaterTotalsTable } from "@/components/TotalsTable";
import { dict } from "@/i18n";
import { apiGet } from "@/lib/api";
import { countryByCode } from "@/lib/countries";
import { longDate } from "@/lib/format";
import { pageMetadata } from "@/lib/seo";
import { countryUrl, type Lang, parseIdSlug, playerUrl } from "@/lib/urls";

export const revalidate = 3600;

// Render each path on its first request, then cache it (ISR). Nothing is fetched at build time,
// so `next build` needs no API.
export function generateStaticParams() {
  return [];
}

export async function loadPlayer(lang: Lang, slug: string) {
  const id = parseIdSlug(slug);
  if (id == null) notFound();
  const detail = await apiGet("/players/{player_id}", { path: { player_id: id }, revalidate });
  if (!detail) notFound();
  const canonical = playerUrl(lang, detail.player);
  return { detail, canonical, isCanonical: canonical.endsWith(`/${slug}`) };
}

export async function generateMetadata({ params }: PageProps<"/[lang]/player/[slug]">) {
  const { lang: l, slug } = await params;
  const lang = l as Lang;
  const { detail } = await loadPlayer(lang, slug);
  const t = dict(lang);
  const p = detail.player;
  return pageMetadata(lang, {
    title: t.titles.player(p.name),
    description: t.titles.playerDescription(p.name),
    path: { sk: playerUrl("sk", p), en: playerUrl("en", p) },
  });
}

const seasonLabel = (season: number) => `${String(season).slice(0, 4)}/${String(season).slice(6)}`;

export default async function PlayerPage({ params }: PageProps<"/[lang]/player/[slug]">) {
  const { lang: l, slug } = await params;
  const lang = l as Lang;
  const { detail, canonical, isCanonical } = await loadPlayer(lang, slug);
  if (!isCanonical) permanentRedirect(canonical);
  const t = dict(lang);
  const p = detail.player;
  const isGoalie = p.position === "G";
  const [shots, teamList] = await Promise.all([
    isGoalie ? Promise.resolve([]) : apiGet("/players/{player_id}/shots", { path: { player_id: p.player_id }, query: { season: detail.season }, revalidate }),
    apiGet("/teams", { revalidate }),
  ]);
  const teams = Object.fromEntries((teamList ?? []).map((x) => [x.team_id, x.abbrev]));
  const country = p.birth_country ? countryByCode(p.birth_country) : undefined;
  const log = isGoalie ? detail.goalie_log : detail.skater_log;

  return (
    <article>
      <header className="player-head">
        {p.headshot_url && (
          // eslint-disable-next-line @next/next/no-img-element -- NHL headshots, hot-linked
          <img src={p.headshot_url} alt="" width={120} height={120} />
        )}
        <div>
          <h1>{p.name}</h1>
          <dl className="bio">
            {p.position && (<><dt>{t.position}</dt><dd>{p.position}</dd></>)}
            {p.shoots_catches && (<><dt>{isGoalie ? t.catches : t.shoots}</dt><dd>{p.shoots_catches}</dd></>)}
            {p.birth_date && (<><dt>{t.born}</dt><dd>{longDate(p.birth_date, lang)}</dd></>)}
            {p.birth_country && (
              <>
                <dt>{t.birthCountry}</dt>
                <dd>{country ? <Link href={countryUrl(lang, country)}>{country.name[lang]}</Link> : p.birth_country}</dd>
              </>
            )}
          </dl>
        </div>
      </header>

      <h2>
        {t.season} {detail.season ? seasonLabel(detail.season) : ""}
      </h2>
      {log.length === 0 && <p>{t.noGamesThisSeason}</p>}
      {detail.skater_totals.length > 0 && <SkaterTotalsTable totals={detail.skater_totals} lang={lang} />}
      {detail.goalie_totals.length > 0 && <GoalieTotalsTable totals={detail.goalie_totals} lang={lang} />}

      {!isGoalie && shots && shots.length > 0 && (
        <>
          <h2>{t.shotMap}</h2>
          <ShotMap shots={shots} lang={lang} title={p.name} />
        </>
      )}

      {log.length > 0 && (
        <>
          <h2>{t.gameLog}</h2>
          <GameLog rows={log} lang={lang} teams={teams} />
        </>
      )}
    </article>
  );
}
