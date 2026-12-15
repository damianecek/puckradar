-- One row per team; abbrev and name come from the team's most recent game.
with appearances as (
    select
        (team -> 'id')::int as team_id,
        team ->> 'abbrev' as abbrev,
        concat_ws(' ', team -> 'placeName' ->> 'default', team -> 'commonName' ->> 'default') as name,
        (pbp.payload ->> 'gameDate')::date as game_date,
        pbp.game_id
    from {{ ref('stg_play_by_play') }} as pbp
    cross join lateral (values (pbp.payload -> 'homeTeam'), (pbp.payload -> 'awayTeam')) as t (team)
),

ranked as (
    select
        *,
        row_number() over (partition by team_id order by game_date desc, game_id desc) as rn
    from appearances
)

select team_id, abbrev, name
from ranked
where rn = 1
