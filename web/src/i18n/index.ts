import type { Lang } from "@/lib/urls";
import en, { type Dict } from "./en";
import sk from "./sk";

export type { Dict };
export const dict = (lang: Lang): Dict => (lang === "sk" ? sk : en);
