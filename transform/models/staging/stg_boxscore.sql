-- Newest boxscore response per game (raw is append-only; re-runs add copies).
with ranked as (
    select
        substring(endpoint from '^/v1/gamecenter/(\d+)/boxscore$')::bigint as game_id,
        payload,
        row_number() over (partition by endpoint order by fetched_at desc, id desc) as rn
    from {{ source('raw', 'api_responses') }}
    where endpoint like '/v1/gamecenter/%/boxscore'
)

select game_id, payload
from ranked
where rn = 1
