-- Every game must have skater and goalie rows for both teams. Guards against the stats marts
-- silently coming out empty (which would make the "goals match" tests pass vacuously).
select g.game_id
from {{ ref('games') }} as g
where (select count(distinct team_id) from {{ ref('skater_game_stats') }} as s where s.game_id = g.game_id) <> 2
   or (select count(distinct team_id) from {{ ref('goalie_game_stats') }} as s where s.game_id = g.game_id) <> 2
