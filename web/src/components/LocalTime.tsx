"use client";

import { useSyncExternalStore } from "react";
import { startTime, ZONES } from "@/lib/format";
import type { Lang } from "@/lib/urls";

const noop = () => () => {};
const browserZone = () => Intl.DateTimeFormat().resolvedOptions().timeZone;

/** A start time: rendered on the server in the language's fixed zone (Bratislava / New York),
 * then re-rendered after hydration in the visitor's own zone. */
export default function LocalTime({ iso, lang }: { iso: string; lang: Lang }) {
  const zone = useSyncExternalStore(noop, browserZone, () => ZONES[lang]);
  return <time dateTime={iso}>{startTime(iso, lang, zone)}</time>;
}
