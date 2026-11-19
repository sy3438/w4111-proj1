-- Optional extra demo data for Project 1 Part 3 (NFL side).
-- Adds two more players to each NFL team and their stat lines for every
-- existing game, so team pages and box scores show more than one player.
-- Run it once on top of the Part 2 data. It runs as one transaction: if any of
-- these player_id or stat_id values already exist, it fails and inserts nothing.
-- Every stat line is for a player on the home or away team of that game.
BEGIN;

INSERT INTO player (player_id, name, position, health_status, current_fantasy_points, team_id)
VALUES
    (11, 'George Kittle', 'TE', 'Healthy', 110.9, 1),
    (12, 'Brandon Aiyuk', 'WR', 'Healthy', 175.0, 1),
    (13, 'Travis Kelce', 'TE', 'Healthy', 154.6, 2),
    (14, 'Isiah Pacheco', 'RB', 'Healthy', 148.1, 2),
    (15, 'Saquon Barkley', 'RB', 'Healthy', 171.1, 3),
    (16, 'A.J. Brown', 'WR', 'Questionable', 91.8, 3),
    (17, 'James Cook', 'RB', 'Healthy', 94.6, 4),
    (18, 'Dalton Kincaid', 'TE', 'Doubtful', 30.5, 4),
    (19, 'Derrick Henry', 'RB', 'Healthy', 118.4, 5),
    (20, 'Zay Flowers', 'WR', 'Healthy', 156.2, 5),
    (21, 'Jahmyr Gibbs', 'RB', 'Healthy', 121.8, 6),
    (22, 'Sam LaPorta', 'TE', 'Out', 28.3, 6),
    (23, 'Jake Ferguson', 'TE', 'Healthy', 164.1, 7),
    (24, 'Rico Dowdle', 'RB', 'Healthy', 143.9, 7),
    (25, 'Ja''Marr Chase', 'WR', 'Healthy', 104.2, 8),
    (26, 'Tee Higgins', 'WR', 'Healthy', 99.7, 8),
    (27, 'Josh Jacobs', 'RB', 'Healthy', 84.6, 9),
    (28, 'Jayden Reed', 'WR', 'Healthy', 133.8, 9),
    (29, 'Kyren Williams', 'RB', 'Healthy', 66.6, 10),
    (30, 'Cooper Kupp', 'WR', 'Healthy', 50.4, 10);

INSERT INTO player_statistics (stat_id, yards, touchdowns, health, fantasy_points, player_id, game_id, team_id)
VALUES
    (27, 69, 1, 'Healthy', 21.9, 13, 1, 2),
    (28, 91, 0, 'Questionable', 13.1, 14, 1, 2),
    (29, 88, 0, 'Healthy', 11.8, 19, 1, 5),
    (30, 53, 0, 'Healthy', 10.3, 20, 1, 5),
    (31, 119, 2, 'Questionable', 27.9, 15, 2, 3),
    (32, 61, 0, 'Healthy', 15.1, 16, 2, 3),
    (33, 83, 2, 'Healthy', 25.3, 23, 2, 7),
    (34, 81, 1, 'Questionable', 16.1, 24, 2, 7),
    (35, 57, 1, 'Healthy', 15.7, 11, 3, 1),
    (36, 105, 0, 'Healthy', 17.5, 12, 3, 1),
    (37, 88, 0, 'Healthy', 13.8, 29, 3, 10),
    (38, 53, 0, 'Healthy', 8.3, 30, 3, 10),
    (39, 96, 0, 'Healthy', 13.6, 17, 4, 4),
    (40, 73, 0, 'Healthy', 13.3, 25, 4, 8),
    (41, 106, 1, 'Healthy', 20.6, 26, 4, 8),
    (42, 117, 0, 'Questionable', 15.7, 21, 5, 6),
    (43, 81, 0, 'Healthy', 10.1, 22, 5, 6),
    (44, 90, 0, 'Questionable', 10.0, 27, 5, 9),
    (45, 74, 2, 'Questionable', 23.4, 28, 5, 9),
    (46, 83, 2, 'Healthy', 24.3, 13, 6, 2),
    (47, 89, 1, 'Healthy', 19.9, 14, 6, 2),
    (48, 70, 0, 'Healthy', 10.0, 29, 6, 10),
    (49, 57, 0, 'Questionable', 9.7, 30, 6, 10),
    (50, 112, 1, 'Questionable', 22.2, 19, 7, 5),
    (51, 78, 1, 'Healthy', 20.8, 20, 7, 5),
    (52, 35, 1, 'Healthy', 16.5, 23, 7, 7),
    (53, 119, 1, 'Healthy', 21.9, 24, 7, 7),
    (54, 33, 0, 'Healthy', 10.3, 11, 8, 1),
    (55, 100, 0, 'Healthy', 18.0, 12, 8, 1),
    (56, 63, 0, 'Healthy', 7.3, 27, 8, 9),
    (57, 69, 1, 'Questionable', 14.9, 28, 8, 9),
    (58, 58, 1, 'Questionable', 14.8, 15, 9, 3),
    (59, 89, 1, 'Healthy', 23.9, 25, 9, 8),
    (60, 60, 0, 'Questionable', 15.0, 26, 9, 8),
    (61, 63, 0, 'Healthy', 8.3, 19, 10, 5),
    (62, 67, 2, 'Healthy', 24.7, 20, 10, 5),
    (63, 118, 2, 'Healthy', 27.8, 21, 10, 6),
    (64, 30, 0, 'Healthy', 9.0, 13, 11, 2),
    (65, 109, 1, 'Healthy', 19.9, 14, 11, 2),
    (66, 102, 1, 'Healthy', 20.2, 17, 11, 4),
    (67, 29, 0, 'Healthy', 10.9, 18, 11, 4),
    (68, 76, 0, 'Healthy', 13.6, 11, 12, 1),
    (69, 60, 2, 'Healthy', 27.0, 12, 12, 1),
    (70, 58, 1, 'Healthy', 16.8, 23, 12, 7),
    (71, 104, 0, 'Healthy', 13.4, 24, 12, 7),
    (72, 104, 1, 'Healthy', 18.4, 15, 13, 3),
    (73, 97, 0, 'Healthy', 17.7, 16, 13, 3),
    (74, 109, 0, 'Healthy', 12.9, 27, 13, 9),
    (75, 55, 0, 'Healthy', 9.5, 28, 13, 9);

COMMIT;
