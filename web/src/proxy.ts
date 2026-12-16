import { NextResponse, type NextRequest } from "next/server";

/** "/" → "/sk" when the browser prefers Slovak over English, else "/en". */
export function proxy(request: NextRequest) {
  return NextResponse.redirect(new URL(`/${preferredLang(request.headers.get("accept-language"))}`, request.url));
}

export function preferredLang(acceptLanguage: string | null): "sk" | "en" {
  const ranked = (acceptLanguage ?? "")
    .split(",")
    .map((part, i) => {
      const [tag, ...params] = part.trim().toLowerCase().split(";");
      const q = Number(params.find((p) => p.trim().startsWith("q="))?.trim().slice(2) ?? 1);
      return { lang: tag.split("-")[0], q: Number.isNaN(q) ? 0 : q, i };
    })
    .filter((x) => x.lang === "sk" || x.lang === "en")
    .sort((a, b) => b.q - a.q || a.i - b.i);
  return ranked[0]?.lang === "sk" ? "sk" : "en";
}

export const config = { matcher: "/" };
