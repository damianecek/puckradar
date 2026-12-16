-- The marts tables the API reads, with the real tables' columns and types (dbt builds the real ones).
create schema marts;

create table marts.teams (
    team_id integer,
    abbrev text,
    name text
);

create table marts.players (
    player_id bigint,
    first_name text,
    last_name text,
    full_name text,
    position text,
    shoots_catches text,
    birth_date date,
    birth_country text,
    headshot_url text
);

create table marts.games (
    game_id bigint,
    season integer,
    game_type text,
    game_date date,
    home_team_id integer,
    away_team_id integer,
    home_score integer,
    away_score integer,
    outcome text,
    venue text
);

create table marts.schedule (
    game_id bigint,
    season integer,
    game_type text,
    game_date date,
    start_time_utc timestamp with time zone,
    home_team_id integer,
    away_team_id integer,
    venue text,
    game_state text
);

create table marts.shots (
    game_id bigint,
    event_id integer,
    period integer,
    period_type text,
    time_in_period text,
    shooter_id bigint,
    team_id integer,
    goalie_id bigint,
    shot_result text,
    is_goal boolean,
    shot_type text,
    x integer,
    y integer,
    x_norm integer,
    y_norm integer,
    strength text,
    empty_net boolean
);

create table marts.skater_game_stats (
    game_id bigint,
    player_id bigint,
    team_id integer,
    position text,
    goals integer,
    assists integer,
    points integer,
    shots integer,
    toi_seconds integer,
    plus_minus integer,
    hits integer,
    blocked_shots integer,
    pim integer,
    pp_goals integer,
    faceoffs_won integer,
    faceoffs_taken integer,
    faceoff_win_pct numeric,
    shifts integer,
    giveaways integer,
    takeaways integer
);

create table marts.goalie_game_stats (
    game_id bigint,
    player_id bigint,
    team_id integer,
    saves integer,
    shots_against integer,
    goals_against integer,
    save_pct numeric,
    toi_seconds integer,
    starter boolean,
    decision text
);
