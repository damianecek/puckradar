-- Newest landing (bio) response per player.
with ranked as (
    select
        substring(endpoint from '^/v1/player/(\d+)/landing$')::bigint as player_id,
        payload,
        row_number() over (partition by endpoint order by fetched_at desc, id desc) as rn
    from {{ source('raw', 'api_responses') }}
    where endpoint like '/v1/player/%/landing'
)

select player_id, payload
from ranked
where rn = 1
