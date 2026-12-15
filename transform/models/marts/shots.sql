-- One row per shot attempt, shootouts excluded.
--
-- situationCode digits: away goalie in net (1/0), away skaters, home skaters, home goalie in net.
-- eventOwnerTeamId is the shooting team for all four types (checked on stored blocked shots too).
with attempts as (
    select
        p.*,
        (p.details ->> 'eventOwnerTeamId')::int as team_id,
        (p.details ->> 'eventOwnerTeamId')::int = p.home_team_id as is_home,
        substr(p.situation_code, 1, 1)::int as away_goalie,
        substr(p.situation_code, 2, 1)::int as away_skaters,
        substr(p.situation_code, 3, 1)::int as home_skaters,
        substr(p.situation_code, 4, 1)::int as home_goalie
    from {{ ref('stg_plays') }} as p
    where p.type_desc_key in ('goal', 'shot-on-goal', 'missed-shot', 'blocked-shot')
      and p.period_type <> 'SO'
),

oriented as (
    select
        *,
        case when is_home then home_skaters else away_skaters end as own_skaters,
        case when is_home then away_skaters else home_skaters end as opp_skaters,
        case when is_home then home_goalie else away_goalie end as own_goalie,
        case when is_home then away_goalie else home_goalie end as opp_goalie,
        -- the shooting team attacks toward +x when (home, home defends left) or (away, home defends right)
        -- unknown side: null (never guess; the not_null test on x_norm then fails loudly)
        case
            when home_team_defending_side is null then null
            when (is_home and home_team_defending_side = 'left')
              or (not is_home and home_team_defending_side = 'right') then 1
            else -1
        end as attack_sign
    from attempts
)

select
    game_id,
    event_id,
    period,
    period_type,
    time_in_period,
    coalesce(details ->> 'scoringPlayerId', details ->> 'shootingPlayerId')::bigint as shooter_id,
    team_id,
    (details ->> 'goalieInNetId')::bigint as goalie_id,
    case type_desc_key
        when 'goal' then 'goal'
        when 'shot-on-goal' then 'on_net'
        when 'missed-shot' then 'missed'
        when 'blocked-shot' then 'blocked'
    end as shot_result,
    type_desc_key = 'goal' as is_goal,
    details ->> 'shotType' as shot_type,
    (details ->> 'xCoord')::int as x,
    (details ->> 'yCoord')::int as y,
    attack_sign * (details ->> 'xCoord')::int as x_norm,
    attack_sign * (details ->> 'yCoord')::int as y_norm,
    case
        when situation_code in ('1010', '0101') then 'other'  -- penalty shot
        when own_skaters = opp_skaters and own_skaters between 3 and 5
             and own_goalie = 1 and opp_goalie = 1 then own_skaters || 'v' || opp_skaters
        when own_skaters > opp_skaters and own_skaters <= 5 then 'PP'
        when own_skaters < opp_skaters and opp_skaters <= 5 then 'SH'
        else 'other'
    end as strength,
    opp_goalie = 0 as empty_net
from oriented
