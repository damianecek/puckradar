-- One row per scheduled NHL game. game_state is the NHL's as of the newest schedule response;
-- whether a game is final is decided by marts.games, not by this column.
select
    game_id,
    (payload ->> 'season')::int as season,
    case (payload ->> 'gameType')::int when 2 then 'regular' when 3 then 'playoff' end as game_type,
    game_date,
    (payload ->> 'startTimeUTC')::timestamptz as start_time_utc,
    (payload -> 'homeTeam' ->> 'id')::int as home_team_id,
    (payload -> 'awayTeam' ->> 'id')::int as away_team_id,
    payload -> 'venue' ->> 'default' as venue,
    payload ->> 'gameState' as game_state
from {{ ref('stg_schedule') }}
