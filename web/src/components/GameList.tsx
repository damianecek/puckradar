import Link from "next/link";
import type { Schemas } from "@/lib/api";
import { gameUrl, type Lang } from "@/lib/urls";
import { gameLink, scoreText } from "./GameCard";

/** Past games as one compact line each: "BOS 4–3 OT TOR". */
export default function GameList({ games, lang }: { games: Schemas["GameSummary"][]; lang: Lang }) {
  return (
    <ul className="game-list">
      {games.map((g) => (
        <li key={g.game_id}>
          <Link href={gameUrl(lang, gameLink(g))}>
            <abbr title={g.away.name}>{g.away.abbrev}</abbr> <strong>{scoreText(g) ?? "–"}</strong>{" "}
            <abbr title={g.home.name}>{g.home.abbrev}</abbr>
          </Link>
        </li>
      ))}
    </ul>
  );
}
