import type { NextConfig } from "next";

// Slovak URLs are rewrites onto the English-named routes; the other language's segment
// redirects permanently to the canonical one, so each page has exactly one URL.
const SEGMENTS = [
  { sk: "zapasy", en: "games" },
  { sk: "zapas", en: "game" },
  { sk: "hrac", en: "player" },
];

const nextConfig: NextConfig = {
  // Classic ISR (per-page `revalidate`), not Cache Components: a page must be able to answer
  // 404 or 308 before anything is streamed, or search engines get soft 404s.
  output: "standalone", // for the Docker image
  experimental: { globalNotFound: true },
  async rewrites() {
    return SEGMENTS.map((s) => ({ source: `/sk/${s.sk}/:rest`, destination: `/sk/${s.en}/:rest` }));
  },
  async redirects() {
    return SEGMENTS.flatMap((s) => [
      { source: `/sk/${s.en}/:rest`, destination: `/sk/${s.sk}/:rest`, permanent: true },
      { source: `/en/${s.sk}/:rest`, destination: `/en/${s.en}/:rest`, permanent: true },
    ]);
  },
};

export default nextConfig;
