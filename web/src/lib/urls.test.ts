import { describe, expect, it } from "vitest";
import { countryUrl, dateUrl, gameUrl, homeUrl, isLang, parseDate, parseIdSlug, playerUrl, slugify } from "./urls";
import { countryByCode } from "./countries";

describe("slugify", () => {
  it("folds diacritics and punctuation to ascii dashes", () => {
    expect(slugify("Šimon Nemec")).toBe("simon-nemec");
    expect(slugify("Ryan O'Reilly")).toBe("ryan-o-reilly");
    expect(slugify("Jean-Gabriel Pageau")).toBe("jean-gabriel-pageau");
    expect(slugify("  Juraj  Slafkovský ")).toBe("juraj-slafkovsky");
  });
});

describe("urls", () => {
  it("builds canonical game, player, date, home and country urls", () => {
    const g = { game_id: 2025020456, game_date: "2026-12-14", home_abbrev: "TOR", away_abbrev: "BOS" };
    expect(gameUrl("sk", g)).toBe("/sk/zapas/2025020456-bos-tor-2026-12-14");
    expect(gameUrl("en", g)).toBe("/en/game/2025020456-bos-tor-2026-12-14");
    expect(playerUrl("en", { player_id: 8482110, name: "Šimon Nemec" })).toBe("/en/player/8482110-simon-nemec");
    expect(playerUrl("sk", { player_id: 8482110, name: "Šimon Nemec" })).toBe("/sk/hrac/8482110-simon-nemec");
    expect(dateUrl("sk", "2026-12-14")).toBe("/sk/zapasy/2026-12-14");
    expect(dateUrl("en", "2026-12-14")).toBe("/en/games/2026-12-14");
    expect(homeUrl("sk")).toBe("/sk");
    expect(countryUrl("sk", countryByCode("SVK")!)).toBe("/sk/slovaci-v-nhl");
    expect(countryUrl("en", countryByCode("SVK")!)).toBe("/en/slovaks-in-nhl");
  });

  it("accepts only sk and en", () => {
    expect(isLang("sk")).toBe(true);
    expect(isLang("cz")).toBe(false);
  });
});

describe("parsing", () => {
  it("reads only a positive leading id", () => {
    expect(parseIdSlug("abc")).toBeNull();
    expect(parseIdSlug("-5")).toBeNull();
    expect(parseIdSlug("0-x")).toBeNull();
    expect(parseIdSlug("8482110-whatever")).toBe(8482110);
    expect(parseIdSlug("8482110")).toBe(8482110);
  });

  it("accepts only real calendar dates", () => {
    expect(parseDate("2026-13-45")).toBeNull();
    expect(parseDate("2026-02-30")).toBeNull();
    expect(parseDate("2026-1-5")).toBeNull();
    expect(parseDate("2026-12-14")).toBe("2026-12-14");
  });
});
