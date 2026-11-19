INSERT INTO NFL_TEAM (team_id, team_name, conference, division)
VALUES
    (1, 'San Francisco 49ers', 'NFC', 'West'),
    (2, 'Kansas City Chiefs', 'AFC', 'West'),
    (3, 'Philadelphia Eagles', 'NFC', 'East'),
    (4, 'Buffalo Bills', 'AFC', 'East'),
    (5, 'Baltimore Ravens', 'AFC', 'North'),
    (6, 'Detroit Lions', 'NFC', 'North'),
    (7, 'Dallas Cowboys', 'NFC', 'East'),
    (8, 'Cincinnati Bengals', 'AFC', 'North'),
    (9, 'Green Bay Packers', 'NFC', 'North'),
    (10, 'Los Angeles Rams', 'NFC', 'West');

INSERT INTO PLAYER (
    player_id, name, position, health_status,
    current_fantasy_points, team_id
)
VALUES
    (1, 'Christian McCaffrey', 'RB', 'Healthy', 245.5, 1),
    (2, 'Patrick Mahomes', 'QB', 'Healthy', 290.2, 2),
    (3, 'Jalen Hurts', 'QB', 'Healthy', 310.8, 3),
    (4, 'Josh Allen', 'QB', 'Healthy', 325.6, 4),
    (5, 'Lamar Jackson', 'QB', 'Healthy', 315.4, 5),
    (6, 'Amon-Ra St. Brown', 'WR', 'Healthy', 230.7, 6),
    (7, 'CeeDee Lamb', 'WR', 'Healthy', 260.3, 7),
    (8, 'Joe Burrow', 'QB', 'Healthy', 280.5, 8),
    (9, 'Jordan Love', 'QB', 'Healthy', 255.2, 9),
    (10, 'Puka Nacua', 'WR', 'Healthy', 240.9, 10);

INSERT INTO FANTASY_MANAGER (manager_id, manager_name, email)
VALUES
    (1, 'Alex Johnson', 'alex.johnson@example.com'),
    (2, 'Jordan Smith', 'jordan.smith@example.com'),
    (3, 'Taylor Brown', 'taylor.brown@example.com'),
    (4, 'Chris Wilson', 'chris.wilson@example.com'),
    (5, 'Sam Davis', 'sam.davis@example.com'),
    (6, 'Ryan Miller', 'ryan.miller@example.com'),
    (7, 'Jamie Anderson', 'jamie.anderson@example.com'),
    (8, 'Morgan Thomas', 'morgan.thomas@example.com'),
    (9, 'Casey Martinez', 'casey.martinez@example.com'),
    (10, 'Drew Thompson', 'drew.thompson@example.com');

INSERT INTO FANTASY_LEAGUE (
    league_id, league_name, season, scoring_type
)
VALUES
    (1, 'Columbia Fantasy League', 2026, 'PPR'),
    (2, 'Sunday Football Crew', 2026, 'Standard'),
    (3, 'Fantasy Champions', 2026, 'Half-PPR'),
    (4, 'East Coast Football', 2026, 'PPR'),
    (5, 'Gridiron Legends', 2026, 'Standard'),
    (6, 'Weekend Warriors', 2026, 'Half-PPR'),
    (7, 'Fantasy Football Pros', 2026, 'PPR'),
    (8, 'The Draft Experts', 2026, 'Standard'),
    (9, 'Touchdown Kings', 2026, 'PPR'),
    (10, 'Monday Night League', 2026, 'Half-PPR');

INSERT INTO GAME (game_id, game_date, season, week, venue, home_team_id, away_team_id)
VALUES
    (1, '2026-09-13', 2026, 1, 'GEHA Field at Arrowhead Stadium', 2, 5),
    (2, '2026-09-13', 2026, 1, 'Lincoln Financial Field', 3, 7),
    (3, '2026-09-14', 2026, 1, 'Levi''s Stadium', 1, 10),
    (4, '2026-09-20', 2026, 2, 'Highmark Stadium', 4, 8),
    (5, '2026-09-20', 2026, 2, 'Ford Field', 6, 9),
    (6, '2026-09-27', 2026, 3, 'SoFi Stadium', 10, 2),
    (7, '2026-09-27', 2026, 3, 'AT&T Stadium', 7, 5),
    (8, '2026-10-04', 2026, 4, 'Lambeau Field', 9, 1),
    (9, '2026-10-04', 2026, 4, 'Paycor Stadium', 8, 3),
    (10, '2026-10-11', 2026, 5, 'M&T Bank Stadium', 5, 6),
    (11, '2026-10-11', 2026, 5, 'Highmark Stadium', 4, 2),
    (12, '2026-10-18', 2026, 6, 'Levi''s Stadium', 1, 7),
    (13, '2026-10-18', 2026, 6, 'Lincoln Financial Field', 3, 9);

INSERT INTO PLAYER_STATISTICS (stat_id, yards, touchdowns, health, fantasy_points, player_id, game_id, team_id)
VALUES
    (1, 142, 2, 'Healthy', 28.7, 1, 3, 1),
    (2, 88, 0, 'Healthy', 13.1, 1, 8, 1),
    (3, 164, 1, 'Questionable', 24.9, 1, 12, 1),
    (4, 312, 3, 'Healthy', 27.5, 2, 1, 2),
    (5, 268, 1, 'Healthy', 17.7, 2, 6, 2),
    (6, 345, 2, 'Healthy', 25.8, 2, 11, 2),
    (7, 254, 2, 'Healthy', 24.2, 3, 2, 3),
    (8, 221, 1, 'Healthy', 19.6, 3, 9, 3),
    (9, 298, 3, 'Healthy', 31.4, 3, 13, 3),
    (10, 331, 3, 'Healthy', 30.2, 4, 4, 4),
    (11, 287, 2, 'Healthy', 26.9, 4, 11, 4),
    (12, 276, 2, 'Healthy', 26.4, 5, 1, 5),
    (13, 242, 1, 'Questionable', 18.3, 5, 7, 5),
    (14, 305, 3, 'Healthy', 32.1, 5, 10, 5),
    (15, 124, 1, 'Healthy', 25.4, 6, 5, 6),
    (16, 67, 0, 'Healthy', 12.7, 6, 10, 6),
    (17, 109, 1, 'Healthy', 22.9, 7, 2, 7),
    (18, 143, 2, 'Healthy', 33.3, 7, 7, 7),
    (19, 58, 0, 'Questionable', 10.8, 7, 12, 7),
    (20, 294, 2, 'Healthy', 24.8, 8, 4, 8),
    (21, 318, 2, 'Healthy', 26.7, 8, 9, 8),
    (22, 263, 2, 'Healthy', 22.5, 9, 5, 9),
    (23, 291, 3, 'Healthy', 28.6, 9, 8, 9),
    (24, 236, 1, 'Healthy', 16.4, 9, 13, 9),
    (25, 131, 1, 'Healthy', 26.1, 10, 3, 10),
    (26, 96, 1, 'Healthy', 21.6, 10, 6, 10);

INSERT INTO FANTASY_ROSTER (roster_id, roster_name, team_name, created_on, manager_id, league_id)
VALUES
    (1, 'Alex Main Roster', 'Morningside Mayhem', '2026-08-28', 1, 1),
    (2, 'Jordan Roster', 'Broadway Blitz', '2026-08-28', 2, 1),
    (3, 'Taylor Roster', 'Low Library Lions', '2026-08-29', 3, 1),
    (4, 'Chris Roster', 'Sunday Scaries', '2026-08-30', 4, 2),
    (5, 'Sam Roster', 'Fourth and Long', '2026-08-30', 5, 2),
    (6, 'Ryan Roster', 'Red Zone Raiders', '2026-09-01', 6, 3),
    (7, 'Jamie Roster', 'Hail Mary Heroes', '2026-09-01', 7, 3),
    (8, 'Morgan Roster', 'East River Enforcers', '2026-09-02', 8, 4),
    (9, 'Casey Roster', 'Gridiron Gurus', '2026-09-03', 9, 5),
    (10, 'Drew Roster', 'Weekend Legends', '2026-09-04', 10, 6);

INSERT INTO ROSTER_PLAYER (roster_id, player_id, league_id)
VALUES
    (1, 1, 1),
    (1, 2, 1),
    (1, 3, 1),
    (2, 4, 1),
    (2, 5, 1),
    (2, 6, 1),
    (3, 7, 1),
    (3, 8, 1),
    (3, 9, 1),
    (3, 10, 1),
    (4, 1, 2),
    (4, 3, 2),
    (4, 5, 2),
    (4, 7, 2),
    (5, 2, 2),
    (5, 4, 2),
    (5, 6, 2),
    (5, 8, 2),
    (6, 1, 3),
    (6, 2, 3),
    (6, 4, 3),
    (7, 3, 3),
    (7, 5, 3),
    (7, 9, 3),
    (8, 1, 4),
    (8, 2, 4),
    (8, 3, 4),
    (8, 4, 4),
    (8, 5, 4),
    (9, 1, 5),
    (9, 2, 5),
    (9, 3, 5),
    (10, 4, 6),
    (10, 7, 6),
    (10, 10, 6);

INSERT INTO ROSTER_SNAPSHOT (snapshot_id, captured_at, week, season, roster_id)
VALUES
    (1, '2026-10-06', 4, 2026, 1),
    (2, '2026-10-13', 5, 2026, 1),
    (3, '2026-10-20', 6, 2026, 1),
    (4, '2026-10-13', 5, 2026, 2),
    (5, '2026-10-20', 6, 2026, 2),
    (6, '2026-10-20', 6, 2026, 3),
    (7, '2026-10-20', 6, 2026, 4),
    (8, '2026-10-20', 6, 2026, 5),
    (9, '2026-10-20', 6, 2026, 6),
    (10, '2026-10-13', 5, 2026, 8),
    (11, '2026-10-20', 6, 2026, 8);

INSERT INTO SNAPSHOT_PLAYER (snapshot_id, player_id)
VALUES
    (1, 1),
    (1, 2),
    (1, 10),
    (2, 1),
    (2, 2),
    (2, 3),
    (3, 1),
    (3, 2),
    (3, 3),
    (4, 4),
    (4, 5),
    (4, 6),
    (5, 4),
    (5, 5),
    (5, 6),
    (6, 7),
    (6, 8),
    (6, 9),
    (6, 10),
    (7, 1),
    (7, 3),
    (7, 5),
    (7, 7),
    (8, 2),
    (8, 4),
    (8, 6),
    (8, 8),
    (9, 1),
    (9, 2),
    (9, 4),
    (10, 1),
    (10, 2),
    (10, 3),
    (10, 4),
    (11, 1),
    (11, 2),
    (11, 3),
    (11, 4),
    (11, 5);
