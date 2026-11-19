# COMS W4111 Project 1: Fantasy Football Database

**Team Members:** Shuya Yanase (sy3438), Victor Robila (vr2546)  
**PostgreSQL Account:** sy3438  
**Database:** proj1part2  
**Deployed Application:** https://project1-web-408479631972.us-east1.run.app/

## Project Overview

Our Part 3 web application is a fantasy football database built using Python 3.14.6, Flask, PostgreSQL, and Google Cloud Run. The application is based on the course's Flask starter code and uses SQLAlchemy connections with explicit, parameterized SQL queries rather than an ORM.

The application allows users to explore NFL players, teams, games, and player statistics, as well as manage fantasy football rosters across multiple leagues. It also supports player comparisons, statistical filtering, roster rankings, and historical snapshots.

## Implemented Functionality

We implemented the main functionality described in our original Part 1 proposal.

### NFL Players, Teams, and Games

- Search for NFL players by name.
- Filter players by position, NFL team, and health status.
- Sort players by statistical performance, including fantasy points.
- View individual player profiles containing team information, position, health status, and fantasy points.
- View NFL teams and their associated players.
- Browse NFL games, including dates, venues, opponents, and game statistics.
- View player performance statistics such as yards, touchdowns, fantasy points, and average points per game.
- Compare multiple players based on their statistics.

### Historical Player Statistics

- View individual player game logs.
- Filter game logs by season and a selected range of weeks.
- Select a specific season and week to view a player's point-in-time snapshot.
- Display the player's team, opponent, health status, yards, touchdowns, and fantasy points for the selected week.
- Calculate cumulative statistics and fantasy points through the selected week.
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

In addition to the main features from our proposal, we implemented an expanded player comparison interface, additional statistical sorting and filtering options, roster management operations, and sample data to demonstrate the application's functionality.

Our application covers the major functionality described in Part 1. Historical statistics are limited to the games and player performances recorded in our database rather than a complete real-world NFL season.

## Two Interesting Database Operations

### 1. Player Point-in-Time Snapshot Page (`/players/<player_id>/snapshot`)

The Player Point-in-Time Snapshot page allows users to view an NFL player's historical performance for a specific season and week.

Users select a season and week using dropdown menus and click the "View Snapshot" button. These inputs are passed to Flask, which executes parameterized SQL queries to retrieve the player's statistics for the selected week.

The queries join multiple tables, including `PLAYER`, `PLAYER_STATISTICS`, `GAME`, and `NFL_TEAM`, to display the player's team, opponent, health status, yards, touchdowns, and fantasy points for that week.

The application also uses SQL aggregate functions such as `SUM` and `COUNT` to calculate cumulative statistics through the selected week, including total yards, touchdowns, games played, and fantasy points.

We find this operation interesting because it combines multiple related tables, temporal filtering, and aggregation to reconstruct a player's performance at a particular point in the season.

### 2. Fantasy Roster and Historical Snapshot Pages (`/rosters/<roster_id>` and `/rosters/<roster_id>/snapshots`)

The Fantasy Roster page allows users to view and manage players belonging to a fantasy roster. Users can add or remove players through the interface, triggering SQL `INSERT` and `DELETE` operations on the `ROSTER_PLAYER` relationship table.

The page also allows users to sort and filter players based on position, fantasy points, yards, and touchdowns. These selections trigger SQL queries using filtering, joins, aggregation, and ordering.

From the Historical Snapshots page, users can select a season and week and click "Create Snapshot." This triggers a transaction that inserts a record into `ROSTER_SNAPSHOT` and copies the roster's current player memberships into `SNAPSHOT_PLAYER`.

Users can then view saved snapshots, where SQL joins and aggregate functions calculate cumulative player statistics and fantasy points through the selected week.

We find these operations interesting because they combine database constraints, multiple related tables, transactions, and aggregation to support both current roster management and preserved historical roster membership. Even when players are removed from an active roster, previously created snapshots retain their original player memberships.

## AI Tool Usage

We used generative AI tools, including ChatGPT, as development assistants throughout parts of the project.

AI assistance was used for the following tasks:

- **HTML and CSS:** Helping design and style the application's web pages, including navigation, forms, tables, and overall layout.
- **Flask routing:** Assisting with the implementation and organization of Flask routes, request handling, form submissions, and integration between the frontend and database.
- **SQL queries:** Helping construct, refine, and debug more complicated SQL queries involving multiple joins, aggregations, filtering, sorting, and historical statistics.
- **Database operations:** Assisting with implementing roster creation, player membership changes, and historical snapshot functionality.
- **Debugging and testing:** Helping identify errors, troubleshoot application behavior, review edge cases, and suggest ways to verify functionality.
- **Documentation:** Assisting with organizing and writing portions of the project documentation.

AI-generated suggestions and code were reviewed, adapted, and tested as part of our development process. We remained responsible for the application's implementation, database design, functionality, and compliance with the project requirements.

All database interactions use explicitly written SQL queries rather than ORM functionality.

## Getting Started

Follow the Project 1 Part 3 webpage to create your team's private GitHub repository. Then open [`docs/cloud-run-setup.html`](docs/cloud-run-setup.html) for the Console-only setup instructions.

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
| `tests/` | Unit tests and end-to-end tests |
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

The end-to-end tests in `tests/test_integration.py` require a PostgreSQL database where the user can create schemas, such as a local PostgreSQL instance.

Never run these tests against the class database server.

Set the environment variables `TEST_DB_USER`, `TEST_DB_PASSWORD`, `TEST_DB_HOST`, `TEST_DB_PORT`, and `TEST_DB_NAME`. Without these settings, the integration tests are skipped.

## Deployment

The application is deployed on Google Cloud Run and connects to the PostgreSQL database hosted on the course's database server.

**Live application:** https://project1-web-408479631972.us-east1.run.app/

The application uses Gunicorn for production deployment, with its startup configuration defined in `Procfile`.

## Note

This application is a public teaching demonstration and does not implement user authentication. It uses demonstration data and does not include database credentials or other private configuration files in the repository.
