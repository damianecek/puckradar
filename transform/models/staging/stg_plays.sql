-- One row per play-by-play event, with the game context every event needs.
-- Game-level values are pulled out once per game (materialized CTE) before the plays are
-- unnested: reading them from the full payload per play decompresses the ~25 KB document
-- hundreds of times per game (5 minutes instead of seconds for two seasons).
with games as materialized (
    select
        game_id,
        (payload -> 'homeTeam' ->> 'id')::int as home_team_id,
        (payload -> 'awayTeam' ->> 'id')::int as away_team_id,
        payload -> 'plays' as plays
    from {{ ref('stg_play_by_play') }}
)

select
    g.game_id,
    g.home_team_id,
    g.away_team_id,
    (play ->> 'eventId')::int as event_id,
    play ->> 'typeDescKey' as type_desc_key,
    (play -> 'periodDescriptor' ->> 'number')::int as period,
    play -> 'periodDescriptor' ->> 'periodType' as period_type,
    play ->> 'timeInPeriod' as time_in_period,
    play ->> 'situationCode' as situation_code,
    play ->> 'homeTeamDefendingSide' as home_team_defending_side,
    play -> 'details' as details
from games as g
cross join lateral jsonb_array_elements(g.plays) as play
