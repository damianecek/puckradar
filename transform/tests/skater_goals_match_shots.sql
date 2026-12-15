-- Every skater in every non-shootout game: boxscore goals must equal goals in `shots`.
-- Returns the (game, player) pairs that don't match.
with shot_goals as (
    select game_id, shooter_id as player_id, count(*) as n
    from {{ ref('shots') }}
    where is_goal
    group by 1, 2
)

select s.game_id, s.player_id, s.goals, coalesce(g.n, 0) as shot_goals
from {{ ref('skater_game_stats') }} as s
join {{ ref('games') }} as gm on gm.game_id = s.game_id
left join shot_goals as g on g.game_id = s.game_id and g.player_id = s.player_id
where gm.outcome <> 'SO'
  and s.goals <> coalesce(g.n, 0)
