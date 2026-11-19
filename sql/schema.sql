-- Our Part 2 schema, as loaded on the class PostgreSQL server.
-- PLAYER_STATISTICS.team_id records the team a player played for in that
-- game; our Part 2 insert_data.sql fills it in.

CREATE TABLE NFL_TEAM (
    team_id INTEGER,
    team_name VARCHAR(100),
    conference VARCHAR(20),
    division VARCHAR(20),
    PRIMARY KEY (team_id)
);

CREATE TABLE FANTASY_MANAGER (
    manager_id INTEGER,
    manager_name VARCHAR(100),
    email VARCHAR(100),
    PRIMARY KEY (manager_id)
);

CREATE TABLE FANTASY_LEAGUE (
    league_id INTEGER,
    league_name VARCHAR(100),
    season INTEGER,
    scoring_type VARCHAR(30),
    PRIMARY KEY (league_id)
);

CREATE TABLE PLAYER (
    player_id INTEGER,
    name VARCHAR(100),
    position VARCHAR(20),
    health_status VARCHAR(50),
    current_fantasy_points REAL,
    team_id INTEGER NOT NULL,
    PRIMARY KEY (player_id),
    FOREIGN KEY (team_id) REFERENCES NFL_TEAM(team_id)
);

CREATE TABLE GAME (
    game_id INTEGER,
    game_date DATE,
    season INTEGER,
    week INTEGER,
    venue VARCHAR(100),
    home_team_id INTEGER NOT NULL,
    away_team_id INTEGER NOT NULL,
    PRIMARY KEY (game_id),
    FOREIGN KEY (home_team_id) REFERENCES NFL_TEAM(team_id),
    FOREIGN KEY (away_team_id) REFERENCES NFL_TEAM(team_id),
    CHECK (home_team_id <> away_team_id)
);

CREATE TABLE PLAYER_STATISTICS (
    stat_id INTEGER,
    yards INTEGER,
    touchdowns INTEGER,
    health VARCHAR(50),
    fantasy_points REAL,
    player_id INTEGER NOT NULL,
    game_id INTEGER NOT NULL,
    team_id INTEGER,
    PRIMARY KEY (stat_id),
    FOREIGN KEY (player_id) REFERENCES PLAYER(player_id),
    FOREIGN KEY (game_id) REFERENCES GAME(game_id),
    FOREIGN KEY (team_id) REFERENCES NFL_TEAM(team_id),
    UNIQUE (player_id, game_id)
);

CREATE TABLE FANTASY_ROSTER (
    roster_id INTEGER,
    roster_name VARCHAR(100),
    team_name VARCHAR(100),
    created_on DATE,
    manager_id INTEGER NOT NULL,
    league_id INTEGER NOT NULL,
    PRIMARY KEY (roster_id),
    FOREIGN KEY (manager_id) REFERENCES FANTASY_MANAGER(manager_id),
    FOREIGN KEY (league_id) REFERENCES FANTASY_LEAGUE(league_id),
    UNIQUE (roster_id, league_id)
);

CREATE TABLE ROSTER_PLAYER (
    roster_id INTEGER,
    player_id INTEGER,
    league_id INTEGER NOT NULL,
    PRIMARY KEY (roster_id, player_id),
    FOREIGN KEY (roster_id, league_id) REFERENCES FANTASY_ROSTER(roster_id, league_id),
    FOREIGN KEY (player_id) REFERENCES PLAYER(player_id),
    UNIQUE (league_id, player_id)
);

CREATE TABLE ROSTER_SNAPSHOT (
    snapshot_id INTEGER,
    captured_at DATE,
    week INTEGER,
    season INTEGER,
    roster_id INTEGER NOT NULL,
    PRIMARY KEY (snapshot_id),
    FOREIGN KEY (roster_id) REFERENCES FANTASY_ROSTER(roster_id)
);

CREATE TABLE SNAPSHOT_PLAYER (
    snapshot_id INTEGER,
    player_id INTEGER,
    PRIMARY KEY (snapshot_id, player_id),
    FOREIGN KEY (snapshot_id) REFERENCES ROSTER_SNAPSHOT(snapshot_id),
    FOREIGN KEY (player_id) REFERENCES PLAYER(player_id)
);
