import { describe, expect, it } from "vitest";
import type { Schemas } from "@/lib/api";
import { filterShots, toSvg } from "./shotmap";

const shot = (strength: string): Schemas["Shot"] => ({
  game_id: 1, event_id: 1, period: 1, period_type: "REG", time_in_period: "01:00", team_id: 6,
  shooter: { player_id: 1, name: "X", position: "C" }, shot_type: "wrist", shot_result: "on_net",
  is_goal: false, x_norm: 70, y_norm: 0, strength, empty_net: false,
});

describe("toSvg", () => {
  it("puts the attacking end (x=+100) on the right and +y at the top", () => {
    expect(toSvg(100, 0, 200)).toEqual({ cx: 200, cy: 42.5 });
    expect(toSvg(-100, 42.5, 200)).toEqual({ cx: 0, cy: 0 });
    expect(toSvg(0, -42.5, 200)).toEqual({ cx: 100, cy: 85 });
  });
});

describe("filterShots", () => {
  const shots = ["5v5", "4v4", "PP", "SH", "other"].map(shot);

  it("splits by strength; 'other' only under all", () => {
    expect(filterShots(shots, "all")).toHaveLength(5);
    expect(filterShots(shots, "even").map((s) => s.strength)).toEqual(["5v5", "4v4"]);
    expect(filterShots(shots, "pp")).toHaveLength(1);
    expect(filterShots(shots, "sh")).toHaveLength(1);
  });
});
