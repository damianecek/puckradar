-- One row per player seen in any boxscore. Bio columns are null until ingest.players has
-- fetched the player's landing page, so joins from stats/shots never lose rows. Until then
-- full_name and position fall back to the player's newest boxscore entry.
with seen as (
    select
        (p ->> 'playerId')::bigint as player_id,
        p -> 'name' ->> 'default' as box_name,
        p ->> 'position' as box_position,
        row_number() over (
            partition by (p ->> 'playerId')::bigint
            order by (b.payload ->> 'gameDate')::date desc, b.game_id desc
        ) as rn
    from {{ ref('stg_boxscore') }} as b
    cross join lateral jsonb_each(b.payload -> 'playerByGameStats') as side (team, groups)
    cross join lateral jsonb_each(side.groups) as g (grp, players)
    cross join lateral jsonb_array_elements(g.players) as p
)

select
    seen.player_id,
    l.payload -> 'firstName' ->> 'default' as first_name,
    l.payload -> 'lastName' ->> 'default' as last_name,
    coalesce(
        (l.payload -> 'firstName' ->> 'default') || ' ' || (l.payload -> 'lastName' ->> 'default'),
        seen.box_name
    ) as full_name,
    coalesce(l.payload ->> 'position', seen.box_position) as position,
    l.payload ->> 'shootsCatches' as shoots_catches,
    (l.payload ->> 'birthDate')::date as birth_date,
    l.payload ->> 'birthCountry' as birth_country,
    l.payload ->> 'headshot' as headshot_url
from seen
left join {{ ref('stg_player_landing') }} as l on l.player_id = seen.player_id
where seen.rn = 1
