import Link from "next/link";
import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { dict } from "@/i18n";
import { COUNTRIES } from "@/lib/countries";
import { countryUrl, homeUrl, isLang } from "@/lib/urls";
import { SITE_URL } from "@/lib/seo";
import "../globals.css";

export const metadata: Metadata = { metadataBase: new URL(SITE_URL()) };

export default async function LangLayout({ children, params }: LayoutProps<"/[lang]">) {
  const { lang } = await params;
  if (!isLang(lang)) notFound();
  const t = dict(lang);
  return (
    <html lang={lang}>
      <body>
        <header className="site-header">
          <Link href={homeUrl(lang)} className="brand">
            {t.site}
          </Link>
          <nav className="langs" aria-label="Language">
            <Link href="/sk" hrefLang="sk" aria-current={lang === "sk" ? "true" : undefined}>
              SK
            </Link>
            <Link href="/en" hrefLang="en" aria-current={lang === "en" ? "true" : undefined}>
              EN
            </Link>
          </nav>
        </header>
        <main>{children}</main>
        <footer className="site-footer">
          <h2>{t.countries}</h2>
          <ul className="country-links">
            {COUNTRIES.map((c) => (
              <li key={c.code}>
                <Link href={countryUrl(lang, c)}>{c.heading[lang]}</Link>
              </li>
            ))}
          </ul>
        </footer>
      </body>
    </html>
  );
}
