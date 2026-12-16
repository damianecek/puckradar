import { describe, expect, it } from "vitest";
import { COUNTRIES, countryByCode, countryBySlug } from "./countries";

describe("countries", () => {
  it("has exactly the 14 countries with at least 5 players", () => {
    expect(COUNTRIES.map((c) => c.code).sort()).toEqual(
      ["AUT", "BLR", "CAN", "CHE", "CZE", "DEU", "DNK", "FIN", "LVA", "NOR", "RUS", "SVK", "SWE", "USA"],
    );
  });

  it("has unique slugs per language", () => {
    for (const lang of ["sk", "en"] as const) {
      const slugs = COUNTRIES.map((c) => c.slug[lang]);
      expect(new Set(slugs).size).toBe(slugs.length);
    }
  });

  it("looks up by slug only in its own language", () => {
    expect(countryBySlug("sk", "slovaci-v-nhl")?.code).toBe("SVK");
    expect(countryBySlug("en", "slovaks-in-nhl")?.code).toBe("SVK");
    expect(countryBySlug("sk", "slovaks-in-nhl")).toBeUndefined();
    expect(countryByCode("FIN")?.slug.en).toBe("finns-in-nhl");
    expect(countryByCode("XXX")).toBeUndefined();
  });
});
