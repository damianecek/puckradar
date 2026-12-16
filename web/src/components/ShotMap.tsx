"use client";

import { useState } from "react";
import { dict } from "@/i18n";
import type { Schemas } from "@/lib/api";
import { filterShots, heightFor, STRENGTH_FILTERS, type StrengthFilter, toSvg } from "@/lib/shotmap";
import type { Lang } from "@/lib/urls";
import Rink from "./Rink";

const W = 600;

/** Shots on a rink, each team attacking the right-hand end. Goals filled, other shots hollow. */
export default function ShotMap({ shots, lang, title }: { shots: Schemas["Shot"][]; lang: Lang; title: string }) {
  const t = dict(lang);
  const [filter, setFilter] = useState<StrengthFilter>("all");
  const placed = filterShots(shots, filter).filter((s) => s.x_norm != null && s.y_norm != null);
  // draw goals last so they sit on top
  placed.sort((a, b) => Number(a.is_goal) - Number(b.is_goal));

  return (
    <figure className="shot-map">
      <figcaption>
        <strong>{title}</strong>
        <span className="filters" role="group" aria-label={t.strength.all}>
          {STRENGTH_FILTERS.map((f) => (
            <button key={f} type="button" aria-pressed={filter === f} onClick={() => setFilter(f)}>
              {t.strength[f]}
            </button>
          ))}
        </span>
      </figcaption>
      <svg viewBox={`0 0 ${W} ${heightFor(W)}`} role="img" aria-label={title}>
        <Rink width={W} />
        {placed.map((s) => {
          const { cx, cy } = toSvg(s.x_norm!, s.y_norm!, W);
          return (
            <circle key={`${s.game_id}-${s.event_id}`} className={s.is_goal ? "shot goal" : "shot"} cx={cx} cy={cy} r={s.is_goal ? 7 : 5}>
              <title>
                {`${s.shooter.name} · ${s.shot_type ?? "?"}${s.is_goal ? ` · ${t.shotLegend.goal}` : ""} · ${t.period} ${s.period_type === "REG" ? s.period : s.period_type} · ${s.time_in_period}`}
              </title>
            </circle>
          );
        })}
      </svg>
      {placed.length === 0 && <p className="empty">{t.shotMapEmpty}</p>}
      <p className="legend">
        <span className="dot goal" /> {t.shotLegend.goal} <span className="dot" /> {t.shotLegend.shot}
      </p>
    </figure>
  );
}
