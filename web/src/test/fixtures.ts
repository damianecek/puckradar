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
