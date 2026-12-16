import { describe, expect, it } from "vitest";
import { preferredLang } from "./proxy";

describe("preferredLang", () => {
  it("picks the first of sk/en by preference, defaulting to en", () => {
    expect(preferredLang("sk-SK,sk;q=0.9,en;q=0.8")).toBe("sk");
    expect(preferredLang("cs,en;q=0.8,sk;q=0.5")).toBe("en");
    expect(preferredLang("en;q=0.5,sk;q=0.9")).toBe("sk");
    expect(preferredLang("de")).toBe("en");
    expect(preferredLang(null)).toBe("en");
  });
});
