/** Whether a games-on-a-date page should exist and be indexed.
 * Empty dates outside the stored range are 404 (no endless empty pages); empty days inside the
 * season (off-days, today before ingest) stay reachable from the pager but aren't indexed. */
export function datePageStatus(
  data: { games: unknown[]; prev_date?: string | null; next_date?: string | null },
  date: string,
  today: string,
): "index" | "noindex" | "notfound" {
  if (data.games.length) return "index";
  if (!data.prev_date) return "notfound";
  if (!data.next_date && date > today) return "notfound";
  return "noindex";
}
