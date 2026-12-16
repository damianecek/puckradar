import { describe, expect, it } from "vitest";
import { savePct, startTime, toi } from "./format";

describe("format", () => {
  it("formats time on ice as m:ss", () => {
    expect(toi(1085)).toBe("18:05");
    expect(toi(59)).toBe("0:59");
  });

  it("formats save percentage NHL-style", () => {
    expect(savePct(0.9152)).toBe(".915");
    expect(savePct(1)).toBe("1.000");
    expect(savePct(null)).toBe("–");
  });

  it("formats start time in the language's fixed zone", () => {
    expect(startTime("2026-12-17T00:30:00Z", "en")).toBe("7:30 PM");
    expect(startTime("2026-12-17T00:30:00Z", "sk")).toBe("1:30");
  });
});
