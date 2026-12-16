import Link from "next/link";
import { dict } from "@/i18n";
import type { Schemas } from "@/lib/api";
import { type Lang, playerUrl } from "@/lib/urls";
import { goalieCells, goalieHead, skaterCells, skaterHead } from "./TotalsTable";

type Row = Schemas["SkaterSeasonRow"] | Schemas["GoalieSeasonRow"];

/** A country's players, one row each, with the same columns as the player page totals. */
export default function SeasonTable({ rows, kind, lang }: { rows: Row[]; kind: "skaters" | "goalies"; lang: Lang }) {
  const t = dict(lang);
  const head = kind === "skaters" ? skaterHead(lang) : goalieHead(lang);
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>{kind === "skaters" ? t.skaters : t.goalies}</th>
            <th>{t.cols.team}</th>
            {head.map((h) => <th key={h}>{h}</th>)}
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.player.player_id}>
              <td>
                <Link href={playerUrl(lang, r.player)}>{r.player.name}</Link> <small>{r.player.position}</small>
              </td>
              <td>{r.team.abbrev}</td>
              {("points" in r.totals ? skaterCells(r.totals) : goalieCells(r.totals as Schemas["GoalieTotals"])).map(
                (c, i) => <td key={i}>{c}</td>,
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
