import type { components, paths } from "@/api/schema";

export type Schemas = components["schemas"];

type GetPaths = { [P in keyof paths]: paths[P] extends { get: unknown } ? P : never }[keyof paths];
type Op<P extends GetPaths> = paths[P]["get"];
type Ok<P extends GetPaths> = Op<P> extends { responses: { 200: { content: { "application/json": infer R } } } } ? R : never;
type PathParams<P extends GetPaths> = Op<P> extends { parameters: { path: infer X } } ? X : never;
type QueryParams<P extends GetPaths> = Op<P> extends { parameters: { query?: infer X } } ? X : never;

const API_URL = () => process.env.API_URL ?? "http://localhost:8000";

/** GET from the PuckRadar API, cached by Next for `revalidate` seconds. 404 → null; other errors throw. */
export async function apiGet<P extends GetPaths>(
  path: P,
  opts: { path?: PathParams<P>; query?: QueryParams<P>; revalidate: number },
): Promise<Ok<P> | null> {
  let url = path as string;
  for (const [k, v] of Object.entries((opts.path ?? {}) as Record<string, unknown>)) {
    url = url.replace(`{${k}}`, encodeURIComponent(String(v)));
  }
  const qs = new URLSearchParams();
  for (const [k, v] of Object.entries((opts.query ?? {}) as Record<string, unknown>)) {
    if (v != null) qs.set(k, String(v));
  }
  const full = `${API_URL()}${url}${qs.size ? `?${qs}` : ""}`;
  const res = await fetch(full, { next: { revalidate: opts.revalidate } });
  if (res.status === 404) return null;
  if (!res.ok) throw new Error(`API ${res.status} for ${url}`);
  return (await res.json()) as Ok<P>;
}
