import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { countryByCode } from "@/lib/countries";
import LastNight from "./LastNight";

describe("LastNight", () => {
  const svk = countryByCode("SVK")!;

  it("says nobody played, naming the date, in Slovak", () => {
    const { container } = render(<LastNight rows={[]} date="2026-12-14" country={svk} lang="sk" />);

    expect(container.textContent).toContain("Na poslednom hracom dni (14. 12. 2026) nehral žiadny hráč narodený na Slovensku.");
  });

  it("says nobody played, naming the date, in English", () => {
    const { container } = render(<LastNight rows={[]} date="2026-12-14" country={svk} lang="en" />);

    expect(container.textContent).toContain("No player born in Slovakia played on the last game day (Dec 14, 2026).");
  });
});
