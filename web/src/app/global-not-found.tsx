import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = { title: "404 | PuckRadar", robots: { index: false } };

export default function GlobalNotFound() {
  return (
    <html lang="en">
      <body>
        <main>
          <h1>Page not found / Stránka sa nenašla</h1>
          <p>
            <Link href="/sk">PuckRadar (SK)</Link> · <Link href="/en">PuckRadar (EN)</Link>
          </p>
        </main>
      </body>
    </html>
  );
}
