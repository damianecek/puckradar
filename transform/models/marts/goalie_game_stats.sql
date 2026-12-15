-- One row per goalie who played in a game, from the boxscore (dressed backups with 00:00 TOI are
-- left out, so counting rows gives games played).
with sides as materialized (
    select
        b.game_id,
        side.team_id,
        b.payload -> 'playerByGameStats' -> side.key -> 'goalies' as goalies
    from {{ ref('stg_boxscore') }} as b
    cross join lateral (
        values ('homeTeam', (b.payload -> 'homeTeam' ->> 'id')::int),
               ('awayTeam', (b.payload -> 'awayTeam' ->> 'id')::int)
    ) as side (key, team_id)
)

select
    s.game_id,
    (g ->> 'playerId')::bigint as player_id,
    s.team_id,
    (g ->> 'saves')::int as saves,
    (g ->> 'shotsAgainst')::int as shots_against,
    (g ->> 'goalsAgainst')::int as goals_against,
    (g ->> 'savePctg')::numeric as save_pct,
    split_part(g ->> 'toi', ':', 1)::int * 60 + split_part(g ->> 'toi', ':', 2)::int as toi_seconds,
    (g ->> 'starter')::boolean as starter,
    g ->> 'decision' as decision
from sides as s
cross join lateral jsonb_array_elements(s.goalies) as g
where g ->> 'toi' <> '00:00'
