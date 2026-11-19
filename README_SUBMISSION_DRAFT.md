# COMS W4111 Project 1, Part 3: Fantasy Football Database

Draft of the separate README we upload to Gradescope. Fill in the bracketed
items, then save it as a plain README file for the upload.

## PostgreSQL account

[FILL IN: the PostgreSQL account that holds our Part 2 database]

## Web application URL

[FILL IN: the Cloud Run https URL]

## What we implemented from the Part 1 proposal

Everything in the User Interaction Plan is implemented.

- **Search for an NFL player by name** and see his team, position, health,
  statistics, and fantasy points: the Players page and each player's page.
- **Game-by-game data and trends:** each player's game log, the Games page,
  and a box score for every game.
- **Filter a player's game log to a range of weeks**, or to his last 2 to 5
  games within that range, with a season-to-date running total on each row.
- **Point-in-time snapshot of any player** for a chosen season and week. It
  shows the team he played for, his health that week, his stats in that game,
  and his cumulative fantasy points through that week. Team and health come
  from that week's stat line, so the snapshot stays accurate after a trade or
  a health change.
- **Build a fantasy roster** and see combined information for everyone on it,
  sorted by name, position, fantasy points, yards, or touchdowns.
- **Roster totals as of a chosen week:** saved roster snapshots show each
  player's yards, touchdowns, and fantasy points through the snapshot's week.
- **NFL teams and games:** every team with its players and schedule, and every
  game with both teams' players.

New features that were not in the proposal:

- Compare up to six players side by side over a week range, with a
  week-by-week fantasy points grid and the leader of each column marked.
- Top performers in each week, ranked within the week, with filters for
  position, team, and health that week.
- Record or delete a player's stat line for a game, add a new NFL player,
  and update a player's health or NFL team.
- Fantasy league and manager listings, roster rankings within a league,
  creating and deleting rosters, adding and removing roster players, and
  saving new roster snapshots.

[FILL IN if anything from the proposal is missing on the fantasy side.]

## Two pages with interesting database operations

### Player snapshot for a chosen week

The user picks a season and week from dropdowns on a player's page. The page
runs three queries with those values as bound parameters.

1. It joins that week's PLAYER_STATISTICS row to GAME and to NFL_TEAM twice,
   once for the team he played for and once for the opponent. Team and health
   come from the stat line, not from PLAYER, so the answer reflects that week.
2. If he has no game that week, it finds his most recent stat line before that
   week and shows his team and health then.
3. A CTE totals yards, touchdowns, and fantasy points through the chosen week
   for every player, including players with no games. It then ranks every
   player with RANK() overall and with RANK() OVER (PARTITION BY position).
   The page keeps only the chosen player's row and shows where he ranks.

This is interesting because it answers a historical question correctly even
after the current data changes. The rank also has to aggregate all players
before narrowing to one.

### Game box score and recording a stat line

The box score splits every stat line for a game into the away and home teams
using the team stored on each line, with team totals. Its form records a new
stat line. The player dropdown is filled by a query that lists only players on
the two teams who have no line for this game yet, using NOT EXISTS. The user
also enters yards, touchdowns, health from a dropdown, and fantasy points.

The insert is an INSERT ... SELECT that only produces a row when the player's
team is the home or away team of that game. Our Part 2 schema notes that a
CHECK constraint cannot enforce this rule, because it spans three tables. The
UNIQUE (player_id, game_id) constraint rejects a second line for the same
player and game, and the page shows a message instead of an error. The new
stat_id is MAX + 1, computed under LOCK TABLE so two users cannot get the same
ID. A new line shows up right away in the player's game log, his snapshots,
the team schedules, the weekly leaders, and the yard and touchdown totals on
fantasy roster pages.

## SQL injection

Every query is a SQL string run with SQLAlchemy text(), with no ORM. Every
user input reaches the database only as a bound parameter. Sort orders come
from fixed whitelists in the code, and numbers are parsed and range-checked
before use.

## AI tools

The NFL pages implement the features Victor and his teammate specified in our
Part 1 proposal, on the schema we designed in Part 2.

After writing extremely detailed descriptions, Victor used Claude Code (Opus
5.5) to help with writing code for player_routes.py, the NFL page templates,
the shared layout and stylesheet, the demo data in sql/demo_data.sql, and the
tests in tests/. He worked on each unit test and brainstormed them by hand.
Based on this, Claude tested every page against a local PostgreSQL copy of our
database, including malicious inputs, to check for SQL injection and crashes.
Victor committed and pushed the code and merged it.
