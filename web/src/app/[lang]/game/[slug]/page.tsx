import { notFound, permanentRedirect } from "next/navigation";
import BoxScore from "@/components/BoxScore";
import { gameLink, scoreText } from "@/components/GameCard";
import GoalList from "@/components/GoalList";
import LocalTime from "@/components/LocalTime";
import ShotMap from "@/components/ShotMap";
import { dict } from "@/i18n";
import { apiGet } from "@/lib/api";
import { longDate } from "@/lib/format";
import { pageMetadata } from "@/lib/seo";
import { gameUrl, type Lang, parseIdSlug } from "@/lib/urls";

export const revalidate = 3600;

// Render each path on its first request, then cache it (ISR). Nothing is fetched at build time,
// so `next build` needs no API.
export function generateStaticParams() {
  return [];
}

export async function loadGame(lang: Lang, slug: string) {
  const id = parseIdSlug(slug);
  if (id == null) notFound();
  const game = await apiGet("/games/{game_id}", { path: { game_id: id }, revalidate });
  if (!game) notFound();
  const canonical = gameUrl(lang, gameLink(game.summary));
  return { game, canonical, isCanonical: canonical.endsWith(`/${slug}`) };
}

export async function generateMetadata({ params }: PageProps<"/[lang]/game/[slug]">) {
  const { lang: l, slug } = await params;
  const lang = l as Lang;
  const { game } = await loadGame(lang, slug);
  const s = game.summary;
  const t = dict(lang);
  const date = longDate(s.game_date, lang);
  return pageMetadata(lang, {
    title: t.titles.game(s.away.name, s.home.name, date),
    description: t.titles.gameDescription(s.away.name, s.home.name, date),
    path: { sk: gameUrl("sk", gameLink(s)), en: gameUrl("en", gameLink(s)) },
  });
}

export default async function GamePage({ params }: PageProps<"/[lang]/game/[slug]">) {
  const { lang: l, slug } = await params;
  const lang = l as Lang;
  const { game, canonical, isCanonical } = await loadGame(lang, slug);
  if (!isCanonical) permanentRedirect(canonical);
  const t = dict(lang);
  const { summary: s } = game;
  const teams = { [s.home.team_id]: s.home, [s.away.team_id]: s.away };
  const date = longDate(s.game_date, lang);

  return (
    <article>
      <h1>
        {s.away.name} {t.at} {s.home.name}
      </h1>
      <p className="game-meta">
        {date}
        {s.venue ? ` · ${s.venue}` : ""}
        {s.state === "scheduled" && s.start_time_utc && (
          <>
            {" · "}
            <LocalTime iso={s.start_time_utc} lang={lang} />
          </>
        )}
      </p>
      {s.state === "final" ? (
        <>
          <p className="final-score">
            <span>{s.away.abbrev}</span> <strong>{scoreText(s)}</strong> <span>{s.home.abbrev}</span>
            <small> {t.final}</small>
          </p>
          <h2>{t.goals}</h2>
          <GoalList goals={game.goals} teams={teams} lang={lang} />
          <h2>{t.shotMap}</h2>
          <div className="maps">
            {[s.away, s.home].map((team) => (
              <ShotMap
                key={team.team_id}
                title={team.name}
                lang={lang}
                shots={game.shots.filter((x) => x.team_id === team.team_id)}
              />
            ))}
          </div>
          <h2>{t.boxScore}</h2>
          {[s.away, s.home].map((team) => (
            <BoxScore
              key={team.team_id}
              team={team}
              lang={lang}
              skaters={game.skaters.filter((x) => x.team_id === team.team_id)}
              goalies={game.goalies.filter((x) => x.team_id === team.team_id)}
            />
          ))}
        </>
      ) : (
        <p>{t.statsAfterGame}</p>
      )}
    </article>
  );
}
