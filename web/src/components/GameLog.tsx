import Link from "next/link";
import { dict } from "@/i18n";
import type { Schemas } from "@/lib/api";
import { savePct, shortDate, toi } from "@/lib/format";
import { gameUrl, type Lang } from "@/lib/urls";

type Row = Schemas["SkaterLogRow"] | Schemas["GoalieLogRow"];

const isSkater = (r: Row): r is Schemas["SkaterLogRow"] => "points" in r.line;

/** A player's games, newest first; the score is from the player's team's side. */
export default function GameLog({ rows, lang, teams }: { rows: Row[]; lang: Lang; teams: Record<number, string> }) {
  const t = dict(lang);
  const c = t.cols;
  const skater = rows.length > 0 && isSkater(rows[0]);
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>{c.date}</th>
            <th className="left">{c.opp}</th>
            <th>{c.score}</th>
            {skater
              ? [c.g, c.a, c.p, c.s, c.toi, c.pm].map((h) => <th key={h}>{h}</th>)
              : [c.sa, c.sv, c.svPct, c.ga, c.dec].map((h) => <th key={h}>{h}</th>)}
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => {
            const g = r.game;
            const team = teams[r.line.team_id] ?? "";
            const link = {
              game_id: g.game_id,
              game_date: g.game_date,
              home_abbrev: g.is_home ? team : g.opponent.abbrev,
              away_abbrev: g.is_home ? g.opponent.abbrev : team,
            };
            const result = g.team_score > g.opponent_score ? "W" : "L";
            return (
              <tr key={g.game_id}>
                <td>{shortDate(g.game_date, lang)}</td>
                <td className="left">{g.is_home ? t.vs : t.at} {g.opponent.abbrev}</td>
                <td>
                  <Link href={gameUrl(lang, link)}>
                    {result} {g.team_score}–{g.opponent_score}
                    {g.outcome && g.outcome !== "REG" ? ` ${g.outcome}` : ""}
                  </Link>
                </td>
                {isSkater(r)
                  ? [r.line.goals, r.line.assists, r.line.points, r.line.shots, toi(r.line.toi_seconds), r.line.plus_minus].map((v, i) => <td key={i}>{v}</td>)
                  : [r.line.shots_against, r.line.saves, savePct(r.line.save_pct), r.line.goals_against, r.line.decision ?? ""].map((v, i) => <td key={i}>{v}</td>)}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
