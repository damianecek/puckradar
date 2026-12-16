import Link from "next/link";
import { dict } from "@/i18n";
import type { Schemas } from "@/lib/api";
import { type Lang, playerUrl } from "@/lib/urls";

export const periodLabel = (period: number, periodType: string) => (periodType === "REG" ? String(period) : periodType);

export default function GoalList({ goals, teams, lang }: {
  goals: Schemas["Goal"][];
  teams: Record<number, Schemas["TeamRef"]>;
  lang: Lang;
}) {
  const t = dict(lang);
  if (!goals.length) return <p>{t.noGoals}</p>;
  return (
    <div className="table-wrap">
      <table className="goals">
        <tbody>
          {goals.map((g, i) => (
            <tr key={i}>
              <td>{periodLabel(g.period, g.period_type)}. {g.time_in_period}</td>
              <td>{teams[g.team_id]?.abbrev}</td>
              <td className="left">
                <Link href={playerUrl(lang, g.scorer)}>{g.scorer.name}</Link>
              </td>
              <td>
                {g.strength === "PP" || g.strength === "SH" ? g.strength : ""}
                {g.empty_net ? ` ${t.emptyNet}` : ""}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
