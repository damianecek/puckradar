import { describe, expect, it } from "vitest";
import { datePageStatus } from "./datePage";

const TODAY = "2026-12-16";
const page = (games: number, prev: string | null, next: string | null) => ({
  games: Array.from({ length: games }),
  prev_date: prev,
  next_date: next,
});

describe("datePageStatus", () => {
  it("indexes a date with games", () => {
    expect(datePageStatus(page(3, "2026-12-13", "2026-12-15"), "2026-12-14", TODAY)).toBe("index");
  });

  it("404s an empty date before the first stored game", () => {
    expect(datePageStatus(page(0, null, "2025-10-07"), "1900-01-01", TODAY)).toBe("notfound");
  });

  it("404s an empty future date past the stored games", () => {
    expect(datePageStatus(page(0, "2026-12-15", null), "2027-05-01", TODAY)).toBe("notfound");
  });

  it("keeps an empty day inside the season reachable but out of the index", () => {
    expect(datePageStatus(page(0, "2026-12-13", "2026-12-15"), "2026-12-14", TODAY)).toBe("noindex");
    expect(datePageStatus(page(0, "2026-12-15", null), TODAY, TODAY)).toBe("noindex");
  });
});
