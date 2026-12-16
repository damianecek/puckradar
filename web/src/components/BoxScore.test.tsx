import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { BOS, goalieLine, skaterLine } from "@/test/fixtures";
import BoxScore from "./BoxScore";

describe("BoxScore", () => {
  it("shows TOI, SV% and links each player", () => {
    const { container } = render(
      <BoxScore
        team={BOS}
        skaters={[skaterLine(), skaterLine({ player: { player_id: 2, name: "David Pastrňák", position: "R" } })]}
        goalies={[goalieLine()]}
        lang="en"
      />,
    );

    expect(container.textContent).toContain("18:05");
    expect(container.textContent).toContain(".915");
    expect(screen.getByRole("link", { name: "Šimon Nemec" }).getAttribute("href")).toBe("/en/player/8482110-simon-nemec");
    expect(screen.getByRole("link", { name: "Jaroslav Halák" }).getAttribute("href")).toBe(
      "/en/player/8471418-jaroslav-halak",
    );
  });
});
