import Link from "next/link";
import { dict } from "@/i18n";
import type { Schemas } from "@/lib/api";
import { savePct, toi } from "@/lib/format";
import { type Lang, playerUrl } from "@/lib/urls";

type Props = {
  team: Schemas["TeamRef"];
  skaters: Schemas["SkaterLine"][];
  goalies: Schemas["GoalieLine"][];
  lang: Lang;
};

const signed = (n: number) => (n > 0 ? `+${n}` : String(n));

/** One team's skater and goalie lines. */
export default function BoxScore({ team, skaters, goalies, lang }: Props) {
  const t = dict(lang);
  const c = t.cols;
  const name = (p: Schemas["PlayerRef"]) => <Link href={playerUrl(lang, p)}>{p.name}</Link>;
  return (
    <section className="box-score">
      <h3>{team.name}</h3>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>{t.skaters}</th><th>{c.g}</th><th>{c.a}</th><th>{c.p}</th><th>{c.s}</th><th>{c.toi}</th>
              <th>{c.pm}</th><th>{c.hit}</th><th>{c.blk}</th><th>{c.pim}</th>
            </tr>
          </thead>
          <tbody>
            {skaters.map((s) => (
              <tr key={s.player.player_id}>
                <td>{name(s.player)} <small>{s.player.position}</small></td>
                <td>{s.goals}</td><td>{s.assists}</td><td>{s.points}</td><td>{s.shots}</td><td>{toi(s.toi_seconds)}</td>
                <td>{signed(s.plus_minus)}</td><td>{s.hits}</td><td>{s.blocked_shots}</td><td>{s.pim}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>{t.goalies}</th><th>{c.sa}</th><th>{c.sv}</th><th>{c.svPct}</th><th>{c.ga}</th><th>{c.toi}</th><th>{c.dec}</th>
            </tr>
          </thead>
          <tbody>
            {goalies.map((g) => (
              <tr key={g.player.player_id}>
                <td>{name(g.player)}</td>
                <td>{g.shots_against}</td><td>{g.saves}</td><td>{savePct(g.save_pct)}</td><td>{g.goals_against}</td>
                <td>{toi(g.toi_seconds)}</td><td>{g.decision ?? ""}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
