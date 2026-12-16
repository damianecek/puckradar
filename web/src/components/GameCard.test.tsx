import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { summary } from "@/test/fixtures";
import GameCard from "./GameCard";

describe("GameCard", () => {
  it("shows a final score with OT and links to the game page", () => {
    const { container } = render(<GameCard game={summary()} lang="en" />);

    expect(container.textContent).toContain("4–3");
    expect(container.textContent).toContain("OT");
    expect(screen.getByRole("link").getAttribute("href")).toBe("/en/game/2026020500-bos-tor-2026-12-14");
  });

  it("shows a scheduled game's start time in a <time> element", () => {
    const game = summary({ state: "scheduled", home_score: null, away_score: null, outcome: null });
    const { container } = render(<GameCard game={game} lang="sk" />);

    const time = container.querySelector("time");
    expect(time?.getAttribute("dateTime")).toBe("2026-12-15T00:00:00Z");
    expect(container.textContent).not.toContain("–3");
    expect(screen.getByRole("link").getAttribute("href")).toBe("/sk/zapas/2026020500-bos-tor-2026-12-14");
  });
});
