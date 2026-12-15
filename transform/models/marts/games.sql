-- One row per stored game. Scores are final and include the shootout-winner goal.
select
    game_id,
    (payload ->> 'season')::int as season,
    case (payload ->> 'gameType')::int when 2 then 'regular' when 3 then 'playoff' end as game_type,
    (payload ->> 'gameDate')::date as game_date,
    (payload -> 'homeTeam' ->> 'id')::int as home_team_id,
    (payload -> 'awayTeam' ->> 'id')::int as away_team_id,
    (payload -> 'homeTeam' ->> 'score')::int as home_score,
    (payload -> 'awayTeam' ->> 'score')::int as away_score,
    payload -> 'gameOutcome' ->> 'lastPeriodType' as outcome,
    payload -> 'venue' ->> 'default' as venue
from {{ ref('stg_play_by_play') }}
