import Link from "next/link";
import type { Schemas } from "@/lib/api";
import { gameUrl, type Lang } from "@/lib/urls";
import LocalTime from "./LocalTime";

type Game = Schemas["GameSummary"];

export const gameLink = (g: Game) => ({
  game_id: g.game_id,
  game_date: g.game_date,
  home_abbrev: g.home.abbrev,
  away_abbrev: g.away.abbrev,
});

/** "4–3" plus " OT"/" SO" for a final game, else null. Away score first, as in "BOS @ TOR". */
export function scoreText(g: Game): string | null {
  if (g.state !== "final" || g.home_score == null || g.away_score == null) return null;
  return `${g.away_score}–${g.home_score}${g.outcome && g.outcome !== "REG" ? ` ${g.outcome}` : ""}`;
}

function Team({ team }: { team: Game["home"] }) {
  return (
    <span className="team">
      {/* eslint-disable-next-line @next/next/no-img-element -- NHL's SVG logos, hot-linked */}
      <img src={team.logo_url} alt="" width={28} height={28} />
      <abbr title={team.name}>{team.abbrev}</abbr>
    </span>
  );
}

export default function GameCard({ game, lang }: { game: Game; lang: Lang }) {
  const score = scoreText(game);
  return (
    <Link href={gameUrl(lang, gameLink(game))} className="game-card">
      <Team team={game.away} />
      <span className="middle">
        {score ?? (game.start_time_utc ? <LocalTime iso={game.start_time_utc} lang={lang} /> : "—")}
      </span>
      <Team team={game.home} />
    </Link>
  );
}
