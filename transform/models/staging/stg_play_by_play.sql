-- Newest play-by-play response per game (raw is append-only; re-runs add copies).
with ranked as (
    select
        substring(endpoint from '^/v1/gamecenter/(\d+)/play-by-play$')::bigint as game_id,
        payload,
        row_number() over (partition by endpoint order by fetched_at desc, id desc) as rn
    from {{ source('raw', 'api_responses') }}
    where endpoint like '/v1/gamecenter/%/play-by-play'
)

select game_id, payload
from ranked
where rn = 1
    -- NHL games only (2 regular, 3 playoff). Raw also holds e.g. the 2026 Olympics (9); those
    -- stay in raw for later international work and are kept out of NHL stats.
    and (payload ->> 'gameType')::int in (2, 3)
