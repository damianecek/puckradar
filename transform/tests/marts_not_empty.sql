-- Guard against every other test passing vacuously because the marts came out empty
-- (e.g. a filter in staging that suddenly matches nothing). Returns a row per empty mart.
select 'games' as mart where not exists (select 1 from {{ ref('games') }})
union all select 'shots' where not exists (select 1 from {{ ref('shots') }})
union all select 'skater_game_stats' where not exists (select 1 from {{ ref('skater_game_stats') }})
union all select 'goalie_game_stats' where not exists (select 1 from {{ ref('goalie_game_stats') }})
union all select 'players' where not exists (select 1 from {{ ref('players') }})
union all select 'teams' where not exists (select 1 from {{ ref('teams') }})
