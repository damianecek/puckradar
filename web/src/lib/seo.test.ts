import { describe, expect, it } from "vitest";
import { pageMetadata } from "./seo";

describe("pageMetadata", () => {
  it("sets title, canonical and hreflang alternates", () => {
    const m = pageMetadata("sk", { title: "X", description: "Y", path: { sk: "/sk/a", en: "/en/b" } });

    expect(m.title).toBe("X | PuckRadar");
    expect(m.description).toBe("Y");
    expect(m.alternates?.canonical).toBe("/sk/a");
    expect(m.alternates?.languages).toEqual({ sk: "/sk/a", en: "/en/b", "x-default": "/en/b" });
  });
});
