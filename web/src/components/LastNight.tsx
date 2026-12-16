import Link from "next/link";
import { dict } from "@/i18n";
import type { Schemas } from "@/lib/api";
import type { Country } from "@/lib/countries";
import { longDate, savePct, toi } from "@/lib/format";
import { gameUrl, type Lang, playerUrl } from "@/lib/urls";

type Row = Schemas["CountryNightRow"];

function statLine(r: Row, lang: Lang): string {
  const c = dict(lang).cols;
  if (r.skater) {
    const s = r.skater;
    return `${s.goals} ${c.g}, ${s.assists} ${c.a}, ${s.shots} ${c.s}, ${toi(s.toi_seconds)}, ${s.plus_minus > 0 ? "+" : ""}${s.plus_minus}`;
  }
  if (r.goalie) {
    const g = r.goalie;
    return `${g.saves}/${g.shots_against} ${c.sv}, ${savePct(g.save_pct)}${g.decision ? `, ${g.decision}` : ""}`;
  }
  return "";
}

/** One line per player from `country` who played on the league's last game day. */
export default function LastNight({ rows, date, country, lang }: { rows: Row[]; date: string; country: Country; lang: Lang }) {
  const t = dict(lang);
  const day = longDate(date, lang);
  if (!rows.length) return <p>{t.nobodyPlayed(day, country.bornIn[lang])}</p>;
  return (
    <ul className="last-night">
      {rows.map((r) => {
        const home = r.is_home ? r.team : r.opponent;
        const away = r.is_home ? r.opponent : r.team;
        const link = { game_id: r.game_id, game_date: date, home_abbrev: home.abbrev, away_abbrev: away.abbrev };
        return (
          <li key={`${r.player.player_id}-${r.game_id}`}>
            <Link href={playerUrl(lang, r.player)}>
              <strong>{r.player.name}</strong>
            </Link>{" "}
            <span className="muted">
              ({r.team.abbrev} {r.is_home ? t.vs : t.at} {r.opponent.abbrev},{" "}
              <Link href={gameUrl(lang, link)}>
                {r.team_score}–{r.opponent_score}
                {r.outcome && r.outcome !== "REG" ? ` ${r.outcome}` : ""}
              </Link>
              )
            </span>{" "}
            {statLine(r, lang)}
          </li>
        );
      })}
    </ul>
  );
}
