import type { Schemas } from "@/lib/api";

export const BOS: Schemas["TeamRef"] = {
  team_id: 6, abbrev: "BOS", name: "Boston Bruins", logo_url: "https://assets.nhle.com/logos/nhl/svg/BOS_light.svg",
};
export const TOR: Schemas["TeamRef"] = {
  team_id: 10, abbrev: "TOR", name: "Toronto Maple Leafs", logo_url: "https://assets.nhle.com/logos/nhl/svg/TOR_light.svg",
};

export function summary(over: Partial<Schemas["GameSummary"]> = {}): Schemas["GameSummary"] {
  return {
    game_id: 2026020500, game_date: "2026-12-14", start_time_utc: "2026-12-15T00:00:00Z", game_type: "regular",
    state: "final", home: TOR, away: BOS, home_score: 3, away_score: 4, outcome: "OT", venue: "Scotiabank Arena",
    ...over,
  };
}

export function skaterLine(over: Partial<Schemas["SkaterLine"]> = {}): Schemas["SkaterLine"] {
  return {
    player: { player_id: 8482110, name: "Šimon Nemec", position: "D" }, team_id: 6, goals: 1, assists: 1,
    points: 2, shots: 3, toi_seconds: 1085, plus_minus: 1, hits: 2, blocked_shots: 1, pim: 0, ...over,
  };
}

export function goalieLine(over: Partial<Schemas["GoalieLine"]> = {}): Schemas["GoalieLine"] {
  return {
    player: { player_id: 8471418, name: "Jaroslav Halák", position: "G" }, team_id: 6, shots_against: 33,
    saves: 30, goals_against: 3, toi_seconds: 3600, save_pct: 0.9152, decision: "W", ...over,
  };
}
