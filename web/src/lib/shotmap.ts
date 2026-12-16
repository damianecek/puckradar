import { scaleLinear } from "d3-scale";
import type { Schemas } from "@/lib/api";

export type StrengthFilter = "all" | "even" | "pp" | "sh";
export const STRENGTH_FILTERS: StrengthFilter[] = ["all", "even", "pp", "sh"];

const STRENGTHS: Record<Exclude<StrengthFilter, "all">, string[]> = {
  even: ["5v5", "4v4", "3v3"],
  pp: ["PP"],
  sh: ["SH"],
};

export function filterShots(shots: Schemas["Shot"][], f: StrengthFilter): Schemas["Shot"][] {
  return f === "all" ? shots : shots.filter((s) => STRENGTHS[f].includes(s.strength));
}

/** NHL rink: 200 × 85 ft, origin at center ice. */
export const RINK = { length: 200, width: 85 } as const;

export const heightFor = (width: number) => (width * RINK.width) / RINK.length;

/** Rink feet → SVG pixels. Normalized shots attack +x, drawn on the right; +y is up. */
export function toSvg(x: number, y: number, width: number): { cx: number; cy: number } {
  const h = heightFor(width);
  const sx = scaleLinear().domain([-100, 100]).range([0, width]);
  const sy = scaleLinear().domain([-42.5, 42.5]).range([h, 0]);
  return { cx: sx(x), cy: sy(y) };
}
