import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { Schemas } from "@/lib/api";
import { SkaterTotalsTable } from "./TotalsTable";

const totals = (game_type: "regular" | "playoff"): Schemas["SkaterTotals"] => ({
  game_type, games: 30, goals: 10, assists: 14, points: 24, shots: 80, plus_minus: 5, avg_toi_seconds: 1085,
});

describe("SkaterTotalsTable", () => {
  it("renders no playoff heading with only regular-season totals", () => {
    const { container } = render(<SkaterTotalsTable totals={[totals("regular")]} lang="en" />);

    expect(container.textContent).toContain("Regular season");
    expect(container.textContent).not.toContain("Playoffs");
    expect(container.textContent).toContain("18:05");
  });

  it("renders both headings when there are playoff totals", () => {
    const { container } = render(<SkaterTotalsTable totals={[totals("regular"), totals("playoff")]} lang="sk" />);

    expect(container.textContent).toContain("Základná časť");
    expect(container.textContent).toContain("Play-off");
  });
});
