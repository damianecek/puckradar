-- One row per play-by-play event, with the game context every event needs.
select
    pbp.game_id,
    (pbp.payload -> 'homeTeam' ->> 'id')::int as home_team_id,
    (pbp.payload -> 'awayTeam' ->> 'id')::int as away_team_id,
    (play ->> 'eventId')::int as event_id,
    play ->> 'typeDescKey' as type_desc_key,
    (play -> 'periodDescriptor' ->> 'number')::int as period,
    play -> 'periodDescriptor' ->> 'periodType' as period_type,
    play ->> 'timeInPeriod' as time_in_period,
    play ->> 'situationCode' as situation_code,
    play ->> 'homeTeamDefendingSide' as home_team_defending_side,
    play -> 'details' as details
from {{ ref('stg_play_by_play') }} as pbp
cross join lateral jsonb_array_elements(pbp.payload -> 'plays') as play
