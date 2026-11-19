# COMS W4111 Project 1: Fantasy Football Database

Our Part 3 web app, built on the course's Flask starter for **Python 3.14.6**
and **Google Cloud Run**. It uses SQLAlchemy connections and explicit,
parameterized SQL, not an ORM.

## Getting started

Follow the Project 1 Part 3 webpage to create your team's private
GitHub repository. Then open [`docs/cloud-run-setup.html`](docs/cloud-run-setup.html)
for the Console-only setup instructions. These continue from the Google Cloud
project, proxy key, and PostgreSQL account you already used for Part 2.

## Local development

1. Follow the assignment instructions to create a virtual environment.
2. Install dependencies from `requirements.txt` with `pip`.
3. Create a private `.env` file. Flask loads `.env` when you run `python server.py`.
4. Run the Cloud SQL Auth Proxy on the same computer as the local app.

> [!WARNING]
> Never commit `.env` or include it in your submission.

## What to commit

Commit and push the contents of this directory at the **root** of your team's
repository, including `.python-version`, `.gitignore`, and `.gcloudignore`.

Do **not** commit:

- the ZIP itself
- an enclosing directory
- `proxy-key.json`
- database passwords
- `.env` files
- local virtual environments

## Files

| Path                        | Description                                         |
| --------------------------- | --------------------------------------------------- |
| `server.py`                 | App setup, database connection, error pages         |
| `fantasy_routes.py`         | Leagues, managers, rosters, roster snapshots        |
| `player_routes.py`          | NFL players, teams, games, stats, player snapshots  |
| `templates/`                | Page templates; every page extends `base.html`      |
| `static/style.css`          | Shared stylesheet                                   |
| `sql/schema.sql`            | Our Part 2 schema                                   |
| `sql/insert_data.sql`       | Our Part 2 data                                     |
| `sql/demo_data.sql`         | Optional extra players and stat lines for the demo  |
| `sql/load_demo_data.py`     | Loads `demo_data.sql` using the settings in `.env`  |
| `tests/`                    | Unit tests and end-to-end tests                     |
| `requirements.txt`          | Python dependencies                                 |
| `Procfile`                  | Gunicorn startup command for Cloud Run              |
| `.python-version`           | Python runtime selection                            |
| `docs/cloud-run-setup.html` | Setup instructions                                  |

## Extra demo data

With the proxy running and `.env` filled in, run:

```
python sql/load_demo_data.py
```

It adds two more players to each NFL team and their stat lines for every
game. It runs as one transaction and inserts nothing if any of its IDs
already exist.

## Tests

```
python -m unittest discover -s tests
```

The end-to-end tests in `tests/test_integration.py` need a PostgreSQL you
can create schemas in, such as a local one. Never point them at the class
server. Set `TEST_DB_USER`, `TEST_DB_PASSWORD`, `TEST_DB_HOST`,
`TEST_DB_PORT`, and `TEST_DB_NAME`; without them those tests are skipped.

## Note

This is a public teaching example, not an authenticated application.
Use invented demonstration data and never commit credentials.
