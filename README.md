# COMS W4111 Project 1: Fantasy Football Database

**Team Members:** Shuya Yanase (sy3438), Victor Robila (vr2546)  
**PostgreSQL Account:** sy3438  
**Database:** proj1part2  
**Deployed Application:** https://project1-web-408479631972.us-east1.run.app/

## Project Overview

Our Part 3 web application is a fantasy football database built using Python 3.14, Flask, PostgreSQL, and Google Cloud Run. The application is based on the course's Flask starter code and uses SQLAlchemy connections with explicit, parameterized SQL queries rather than an ORM.

The application allows users to explore NFL players, teams, games, and player statistics, as well as manage fantasy football rosters across multiple leagues. It also supports player comparisons, statistical filtering, roster rankings, and historical snapshots.

## Implemented Functionality

We implemented the functionality described in our original Part 1 proposal, along with several additional features.

### NFL Players, Teams, and Games

- Search for NFL players by name.
- Filter players by position, NFL team, and health status.
- Sort players by statistical performance, including fantasy points.
- View individual player profiles containing team information, position, health status, and fantasy points.
- View NFL teams and their associated players and schedules.
- Browse NFL games, including dates, venues, opponents, and game statistics.
- View game box scores showing player statistics and team totals.
- View player performance statistics such as yards, touchdowns, fantasy points, and average points per game.
- Compare up to six players over a selected range of weeks, including a week-by-week fantasy points comparison.

### Historical Player Statistics

- View individual player game logs.
- Filter game logs by season and a selected range of weeks, including the last two to five games within a range.
- View season-to-date cumulative statistics alongside game logs.
- Select a specific season and week to view a player's point-in-time snapshot.
- Display the player's team, opponent, health status, yards, touchdowns, and fantasy points for the selected week.
- Calculate cumulative statistics and fantasy points through the selected week.
- Display overall and position-based player rankings using cumulative statistics.
- Navigate between historical weeks to compare performance over time.

### Fantasy Leagues, Managers, and Rosters

- Browse fantasy leagues and fantasy managers.
- View fantasy rosters and their associated managers and leagues.
- Create and delete fantasy rosters.
- Add players to and remove players from fantasy rosters.
- Enforce roster membership constraints so that a player cannot belong to multiple rosters within the same league.
- View combined player statistics for a roster.
- Sort roster players by name, position, fantasy points, yards, or touchdowns.
- Filter roster players by position.
- View roster rankings based on total fantasy points.

### Historical Roster Snapshots

- Create snapshots that preserve a roster's player membership at the time of capture.
- View previously saved roster snapshots.
- Display the players included in each snapshot.
- Calculate cumulative player statistics and total fantasy points through a selected season and week.
- Preserve snapshot membership even when the active roster is subsequently modified.

### Additional Functionality

Beyond our original proposal, we implemented several additional features:

- Compare up to six players side by side, with a week-by-week fantasy points grid.
- View top performers for individual weeks, with filters for position, team, and health status.
- Add new NFL players and update player team or health information.
- Record and delete player statistics for individual games.
- View detailed game box scores and team totals.
- Create and delete fantasy rosters, manage roster membership, and view league rankings.
- Add demonstration data to make the application's features easier to explore.

We implemented the functionality described in our Part 1 User Interaction Plan. Historical statistics are limited to the games and player performances recorded in our database rather than a complete real-world NFL season.

## Two Interesting Database Operations

### 1. Player Point-in-Time Snapshot Page (`/players/<player_id>/snapshot`)

The Player Point-in-Time Snapshot page allows users to view an NFL player's historical performance for a specific season and week.

Users select a season and week from dropdown menus on the player's page. These selections are passed to Flask and used as bound parameters in SQL queries.

The page performs several interesting database operations:

1. **Historical player information:** The application joins `PLAYER_STATISTICS`, `GAME`, and `NFL_TEAM` to retrieve the player's statistics, team, opponent, and health status for the selected week. The team and health information come from the historical stat line rather than the player's current information, allowing the snapshot to reflect the player's situation at that time.

2. **Handling weeks without games:** If the player has no recorded game during the selected week, another query retrieves the most recent earlier stat line to determine the player's last recorded team and health status.

3. **Cumulative statistics and rankings:** A Common Table Expression (CTE) calculates cumulative yards, touchdowns, and fantasy points through the selected week. Window functions such as `RANK()` and `RANK() OVER (PARTITION BY position)` calculate the player's overall and position-specific rankings.

We find this operation interesting because it combines multiple table joins, historical filtering, aggregation, and window functions to reconstruct a player's performance at a particular point in the season. Calculating rankings also requires considering the statistics of other players before selecting the requested player's result.

### 2. Fantasy Roster and Historical Snapshot Pages (`/rosters/<roster_id>` and `/rosters/<roster_id>/snapshots`)

The Fantasy Roster page allows users to view and manage the players belonging to a fantasy roster.

Users can add or remove players through the interface, triggering SQL `INSERT` and `DELETE` operations on the `ROSTER_PLAYER` relationship table. The application also enforces constraints preventing a player from belonging to multiple rosters in the same fantasy league.

Users can sort and filter roster players by position, fantasy points, yards, and touchdowns. These selections affect SQL queries that use joins, filtering, aggregation, and ordering to produce the requested results.

The Historical Snapshots page allows users to select a season and week and create a saved snapshot of their roster.

When the user creates a snapshot, the application performs related database operations:

1. Inserts a new record into `ROSTER_SNAPSHOT` containing the selected season and week.
2. Copies the roster's current player memberships into `SNAPSHOT_PLAYER`.
3. Retrieves saved snapshots using SQL joins and aggregation to calculate each player's cumulative statistics and the roster's total fantasy points through the selected week.

These operations preserve the membership of a roster at the time the snapshot is created, even if the active roster is modified afterward.

We find these pages interesting because they combine database constraints, relationship tables, transactions, and aggregate queries to support both active roster management and historical roster comparisons.

## SQL Injection Prevention

Our application uses explicitly written SQL queries executed through SQLAlchemy's `text()` function rather than ORM functionality.

User-provided values are passed through bound parameters instead of being directly concatenated into SQL query strings. Sorting options are selected from predefined allowed values, and numeric inputs are validated before being used.

These practices help prevent SQL injection vulnerabilities while allowing the application to support dynamic filtering, sorting, and database updates.

## AI Tool Usage

We used generative AI tools, including **ChatGPT and Claude Code (Opus 5.5)**, to assist with developing and testing portions of our application.

### ChatGPT

ChatGPT was used to assist with the fantasy football roster functionality and general application development, including:

- **Flask routing:** Implementing and organizing routes for fantasy leagues, managers, rosters, rankings, and historical snapshots.
- **SQL queries:** Constructing, refining, and debugging queries involving joins, aggregation, filtering, sorting, and historical statistics.
- **Database operations:** Implementing roster creation, roster membership updates, and snapshot functionality.
- **HTML and CSS:** Assisting with the application's web pages, navigation, forms, tables, and styling.
- **Debugging and testing:** Troubleshooting errors, reviewing edge cases, and verifying application behavior.
- **Documentation:** Organizing and writing portions of the README and other project documentation.

### Claude Code (Opus 5.5)

Victor used Claude Code after preparing detailed descriptions of the functionality he wanted to implement.

Claude Code assisted with:

- Writing portions of `player_routes.py`, including NFL player, team, game, and statistical functionality.
- Implementing NFL-related HTML templates and the shared application layout and stylesheet.
- Creating additional demonstration data in `sql/demo_data.sql`.
- Writing and testing code in the `tests/` directory.
- Testing the application against a local PostgreSQL copy of the database, including unusual and potentially malicious inputs to check for SQL injection vulnerabilities and application errors.

Victor also manually brainstormed and worked through unit tests, reviewed the implementation, and committed and merged his changes into the shared repository.

### Review and Responsibility

AI-generated suggestions and code were reviewed, adapted, and tested as part of our development process. Both team members remained responsible for the application's implementation, database design, functionality, and compliance with the project requirements.

All database interactions use explicitly written SQL queries rather than ORM functionality.

## Getting Started

Follow the Project 1 Part 3 webpage to create your team's private GitHub repository. Then open [`docs/cloud-run-setup.html`](docs/cloud-run-setup.html) for the Google Cloud Run setup instructions.

These instructions continue from the Google Cloud project, proxy key, and PostgreSQL account used for Part 2.

## Local Development

1. Follow the assignment instructions to create a Python virtual environment.
2. Install dependencies from `requirements.txt` using `pip`.
3. Create a private `.env` file containing the PostgreSQL connection settings. Flask loads `.env` when running `python server.py`.
4. Run the Cloud SQL Auth Proxy on the same computer as the local application.
5. Start the application with:

```bash
python server.py
```

6. Open http://127.0.0.1:8111/ in a browser.

**Warning:** Never commit `.env` or include it in the submission.

## What to Commit

Commit and push the contents of this directory at the root of the team's repository, including `.python-version`, `.gitignore`, and `.gcloudignore`.

Do not commit:

- The ZIP or submission archive itself
- An unnecessary enclosing directory
- `proxy-key.json`
- Database passwords
- `.env` files
- Local virtual environments

## Project Files

| Path | Description |
|---|---|
| `server.py` | Flask application setup, database connection, and error handling |
| `fantasy_routes.py` | Leagues, managers, rosters, rankings, and roster snapshots |
| `player_routes.py` | NFL players, teams, games, statistics, and player snapshots |
| `templates/` | HTML page templates |
| `static/style.css` | Shared application stylesheet |
| `sql/schema.sql` | Part 2 database schema |
| `sql/insert_data.sql` | Part 2 sample data |
| `sql/demo_data.sql` | Additional players and statistics for the demonstration |
| `sql/load_demo_data.py` | Loads additional demonstration data using `.env` settings |
| `tests/` | Unit tests and integration tests |
| `requirements.txt` | Python dependencies |
| `Procfile` | Gunicorn startup command for Cloud Run |
| `.python-version` | Python runtime selection |
| `docs/cloud-run-setup.html` | Google Cloud Run setup instructions |

## Extra Demo Data

With the Cloud SQL Auth Proxy running and `.env` configured, execute:

```bash
python sql/load_demo_data.py
```

This adds two more players to each NFL team and their statistics for every game.

The script runs as a single transaction and inserts nothing if any of its IDs already exist.

## Tests

Run the test suite using:

```bash
python -m unittest discover -s tests
```

The integration tests in `tests/test_integration.py` require a PostgreSQL database where the user can create schemas, such as a local PostgreSQL instance.

**Never run these tests against the class database server.**

Set the environment variables `TEST_DB_USER`, `TEST_DB_PASSWORD`, `TEST_DB_HOST`, `TEST_DB_PORT`, and `TEST_DB_NAME`. Without these settings, the integration tests are skipped.

## Deployment

The application is deployed on Google Cloud Run and connects to the PostgreSQL database hosted on the course's database server.

**Live application:** https://project1-web-408479631972.us-east1.run.app/

The application uses Gunicorn for production deployment, with its startup configuration defined in `Procfile`.

## Note

This application is a public teaching demonstration and does not implement user authentication. It uses demonstration data and does not include database credentials or other private configuration files in the repository.