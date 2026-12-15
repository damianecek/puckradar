-- Every non-shootout game: goals in `shots` per team must equal that team's final score.
-- Returns the games that don't match (a passing test returns nothing).
with goals as (
    select game_id, team_id, count(*) as n
    from {{ ref('shots') }}
    where is_goal
    group by 1, 2
)

select g.game_id, g.home_score, coalesce(h.n, 0) as home_goals, g.away_score, coalesce(a.n, 0) as away_goals
from {{ ref('games') }} as g
left join goals as h on h.game_id = g.game_id and h.team_id = g.home_team_id
left join goals as a on a.game_id = g.game_id and a.team_id = g.away_team_id
where g.outcome <> 'SO'
  and (g.home_score <> coalesce(h.n, 0) or g.away_score <> coalesce(a.n, 0))
