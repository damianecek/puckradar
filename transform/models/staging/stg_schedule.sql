-- One row per scheduled game, from the newest schedule response containing it. A game appears
-- in several weekly responses, so dedupe per game, not per endpoint.
with games as (
    select
        (g ->> 'id')::bigint as game_id,
        (w ->> 'date')::date as game_date,
        g as payload,
        r.fetched_at,
        r.id
    from {{ source('raw', 'api_responses') }} as r
    cross join lateral jsonb_array_elements(r.payload -> 'gameWeek') as w
    cross join lateral jsonb_array_elements(w -> 'games') as g
    where r.endpoint like '/v1/schedule/%'
),

ranked as (
    select
        *,
        row_number() over (partition by game_id order by fetched_at desc, id desc) as rn
    from games
)

select game_id, game_date, payload
from ranked
where rn = 1
    and (payload ->> 'gameType')::int in (2, 3)
