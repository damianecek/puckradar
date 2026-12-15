-- One row per skater per game, from the boxscore. Faceoffs come from play-by-play events.
with sides as materialized (
    select
        b.game_id,
        side.team_id,
        b.payload -> 'playerByGameStats' -> side.key as groups
    from {{ ref('stg_boxscore') }} as b
    cross join lateral (
        values ('homeTeam', (b.payload -> 'homeTeam' ->> 'id')::int),
               ('awayTeam', (b.payload -> 'awayTeam' ->> 'id')::int)
    ) as side (key, team_id)
),

skaters as (
    select s.game_id, s.team_id, p
    from sides as s
    cross join lateral jsonb_array_elements((s.groups -> 'forwards') || (s.groups -> 'defense')) as p
),

faceoffs as (
    select game_id, player_id, sum(won) as won, count(*) as taken
    from (
        select game_id, (details ->> 'winningPlayerId')::bigint as player_id, 1 as won
        from {{ ref('stg_plays') }} where type_desc_key = 'faceoff'
        union all
        select game_id, (details ->> 'losingPlayerId')::bigint, 0
        from {{ ref('stg_plays') }} where type_desc_key = 'faceoff'
    ) as f
    group by 1, 2
)

select
    k.game_id,
    (k.p ->> 'playerId')::bigint as player_id,
    k.team_id,
    k.p ->> 'position' as position,
    (k.p ->> 'goals')::int as goals,
    (k.p ->> 'assists')::int as assists,
    (k.p ->> 'points')::int as points,
    (k.p ->> 'sog')::int as shots,
    split_part(k.p ->> 'toi', ':', 1)::int * 60 + split_part(k.p ->> 'toi', ':', 2)::int as toi_seconds,
    (k.p ->> 'plusMinus')::int as plus_minus,
    (k.p ->> 'hits')::int as hits,
    (k.p ->> 'blockedShots')::int as blocked_shots,
    (k.p ->> 'pim')::int as pim,
    (k.p ->> 'powerPlayGoals')::int as pp_goals,
    coalesce(f.won, 0)::int as faceoffs_won,
    coalesce(f.taken, 0)::int as faceoffs_taken,
    f.won::numeric / nullif(f.taken, 0) as faceoff_win_pct,
    (k.p ->> 'shifts')::int as shifts,
    (k.p ->> 'giveaways')::int as giveaways,
    (k.p ->> 'takeaways')::int as takeaways
from skaters as k
left join faceoffs as f
    on f.game_id = k.game_id and f.player_id = (k.p ->> 'playerId')::bigint
