import type { MetadataRoute } from "next";
import { SITE_URL } from "@/lib/seo";

// Read SITE_URL at request time; prerendered at build it would bake in the build machine's value.
export const dynamic = "force-dynamic";

export default function robots(): MetadataRoute.Robots {
  return { rules: { userAgent: "*", allow: "/" }, sitemap: `${SITE_URL()}/sitemap.xml` };
}
