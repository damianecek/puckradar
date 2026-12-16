import type { ReactNode } from "react";
import { dict } from "@/i18n";
import type { Schemas } from "@/lib/api";
import { savePct, toi } from "@/lib/format";
import type { Lang } from "@/lib/urls";

type Skater = Schemas["SkaterTotals"];
type Goalie = Schemas["GoalieTotals"];

const signed = (n: number) => (n > 0 ? `+${n}` : String(n));
const gaa = (n: number | null | undefined) => (n == null ? "–" : n.toFixed(2));

/** Column headers and cells shared by the player and country tables. */
export function skaterHead(lang: Lang): string[] {
  const c = dict(lang).cols;
  return [c.gp, c.g, c.a, c.p, c.s, c.pm, c.avgToi];
}
export const skaterCells = (t: Skater): ReactNode[] => [
  t.games, t.goals, t.assists, t.points, t.shots, signed(t.plus_minus), toi(t.avg_toi_seconds),
];

export function goalieHead(lang: Lang): string[] {
  const c = dict(lang).cols;
  return [c.gp, c.svPct, c.gaa, c.record];
}
export const goalieCells = (t: Goalie): ReactNode[] => [
  t.games, savePct(t.save_pct), gaa(t.gaa), `${t.wins}-${t.losses}-${t.ot_losses}`,
];

function Table({ first, head, rows }: { first: string; head: string[]; rows: [string, ReactNode[]][] }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>{first}</th>
            {head.map((h) => <th key={h}>{h}</th>)}
          </tr>
        </thead>
        <tbody>
          {rows.map(([label, cells]) => (
            <tr key={label}>
              <td>{label}</td>
              {cells.map((c, i) => <td key={i}>{c}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

const label = (lang: Lang, gameType: string) => (gameType === "playoff" ? dict(lang).playoffs : dict(lang).regularSeason);

export function SkaterTotalsTable({ totals, lang }: { totals: Skater[]; lang: Lang }) {
  return <Table first={dict(lang).season} head={skaterHead(lang)} rows={totals.map((t) => [label(lang, t.game_type), skaterCells(t)])} />;
}

export function GoalieTotalsTable({ totals, lang }: { totals: Goalie[]; lang: Lang }) {
  return <Table first={dict(lang).season} head={goalieHead(lang)} rows={totals.map((t) => [label(lang, t.game_type), goalieCells(t)])} />;
}
