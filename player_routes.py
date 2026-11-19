"""NFL side of the app: players, NFL teams, games, player statistics,
and point-in-time player snapshots.

Every database operation is a hand-written SQL string run through
SQLAlchemy's text(). User input only ever reaches the database as a bound
parameter (:name). The few SQL fragments that change per request (ORDER BY
clauses and the "played for" column expression) are chosen from fixed
strings defined in this file, never built from user text.
"""

from flask import Blueprint, abort, g, render_template, request, redirect, url_for
from sqlalchemy import text
from sqlalchemy.exc import DataError, IntegrityError

# The name must stay "player": server.py opens a database connection only
# for the "fantasy" and "player" blueprints.
player_bp = Blueprint("player", __name__)


HEALTH_OPTIONS = ["Healthy", "Questionable", "Doubtful", "Out", "Injured Reserve"]
POSITION_OPTIONS = ["QB", "RB", "WR", "TE", "K", "DEF"]
MAX_WEEK = 18

# Fixed messages shown after a form submission. Redirects carry only the
# key, so nothing user-typed is ever echoed back through the URL.
NOTICES = {
    "player_added": "Player added.",
    "player_updated": "Player updated.",
    "stat_added": "Stat line recorded.",
    "stat_deleted": "Stat line deleted.",
    "invalid": "Some of the values you entered were invalid. Nothing was saved.",
    "duplicate_stat": "That player already has a stat line for this game.",
    "wrong_team": "That player is not on either team in this game.",
    "bad_team": "That NFL team does not exist.",
}


# ---------------------------------------------------------------- helpers


def get_connection():
    if g.get("conn") is None:
        abort(503)
    return g.conn


def int_arg(name, default, low=None, high=None):
    """Read an integer query parameter, falling back and clamping safely."""
    value = request.args.get(name, type=int)
    if value is None:
        return default
    if low is not None:
        value = max(low, value)
    if high is not None:
        value = min(high, value)
    return value


def week_range():
    """Return (week_from, week_to) from the query string, always ordered."""
    week_from = int_arg("week_from", 1, 1, MAX_WEEK)
    week_to = int_arg("week_to", MAX_WEEK, 1, MAX_WEEK)
    if week_from > week_to:
        week_from, week_to = week_to, week_from
    return week_from, week_to


def like_pattern(term):
    """Turn search text into an ILIKE pattern that matches it literally."""
    escaped = (
        term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    )
    return f"%{escaped}%"


def seasons(conn):
    """All seasons that have games, newest first."""
    rows = conn.execute(text("""
        SELECT DISTINCT season
        FROM game
        ORDER BY season DESC
    """)).scalars().all()
    return rows or [2026]


def all_teams(conn):
    return conn.execute(text("""
        SELECT team_id, team_name, conference, division
        FROM nfl_team
        ORDER BY team_name
    """)).mappings().all()


def distinct_values(conn, column):
    """Distinct non-null values of a fixed PLAYER column, for dropdowns."""
    queries = {
        "position": "SELECT DISTINCT position FROM player "
                    "WHERE position IS NOT NULL ORDER BY position",
        "health_status": "SELECT DISTINCT health_status FROM player "
                         "WHERE health_status IS NOT NULL ORDER BY health_status",
    }
    return conn.execute(text(queries[column])).scalars().all()


_stat_has_team_column = None


def stat_has_team_column(conn):
    """Whether PLAYER_STATISTICS has the team_id column from our Part 2 data.

    Our Part 2 data records the player's team on each stat line, so a game
    log stays correct after a trade. This reads the catalog once and caches
    the answer, so the app also works if that column is missing.
    """
    global _stat_has_team_column
    if _stat_has_team_column is None:
        _stat_has_team_column = conn.execute(text("""
            SELECT EXISTS (
                SELECT 1
                FROM information_schema.columns
                WHERE table_schema = current_schema()
                  AND table_name = 'player_statistics'
                  AND column_name = 'team_id'
            )
        """)).scalar_one()
    return _stat_has_team_column


def played_for(conn):
    """SQL expression for the team a player played for in a stat line.

    Returns one of two constant strings, never user input. Queries using it
    must alias PLAYER_STATISTICS as ps and PLAYER as p.
    """
    if stat_has_team_column(conn):
        return "COALESCE(ps.team_id, p.team_id)"
    return "p.team_id"


def notice_text():
    return NOTICES.get(request.args.get("notice", ""))


# ---------------------------------------------------------------- players


PLAYER_SORTS = {
    "points": ("Fantasy points in selected weeks", "range_points DESC"),
    "avg": ("Average points per game", "avg_points DESC NULLS LAST"),
    "yards": ("Total yards", "total_yards DESC"),
    "touchdowns": ("Total touchdowns", "total_touchdowns DESC"),
    "games": ("Games played", "games_played DESC"),
    "season_points": ("Season fantasy points", "p.current_fantasy_points DESC NULLS LAST"),
    "name": ("Name", "p.name ASC"),
    "position": ("Position", "p.position ASC"),
}


@player_bp.route("/players")
def players():
    """Search, filter, and sort NFL players with stats over a week range."""
    conn = get_connection()

    season_list = seasons(conn)
    season = int_arg("season", season_list[0])
    week_from, week_to = week_range()
    search = request.args.get("q", "").strip()[:100]
    position = request.args.get("position", "")
    team_id = int_arg("team_id", 0)
    health = request.args.get("health", "")
    sort = request.args.get("sort", "points")
    if sort not in PLAYER_SORTS:
        sort = "points"
    order_by = PLAYER_SORTS[sort][1]

    rows = conn.execute(text(f"""
        SELECT
            p.player_id,
            p.name,
            p.position,
            p.health_status,
            p.current_fantasy_points,
            t.team_id,
            t.team_name,
            COUNT(s.stat_id) AS games_played,
            COALESCE(SUM(s.yards), 0) AS total_yards,
            COALESCE(SUM(s.touchdowns), 0) AS total_touchdowns,
            ROUND(COALESCE(SUM(s.fantasy_points), 0)::numeric, 1) AS range_points,
            ROUND(AVG(s.fantasy_points)::numeric, 2) AS avg_points
        FROM player p
        JOIN nfl_team t
            ON t.team_id = p.team_id
        LEFT JOIN (
            SELECT ps.*
            FROM player_statistics ps
            JOIN game gm ON gm.game_id = ps.game_id
            WHERE gm.season = :season
              AND gm.week BETWEEN :week_from AND :week_to
        ) s
            ON s.player_id = p.player_id
        WHERE (:search = '' OR p.name ILIKE :pattern ESCAPE '\\')
          AND (:position = '' OR p.position = :position)
          AND (:team_id = 0 OR p.team_id = :team_id)
          AND (:health = '' OR p.health_status = :health)
        GROUP BY
            p.player_id, p.name, p.position, p.health_status,
            p.current_fantasy_points, t.team_id, t.team_name
        ORDER BY {order_by}, p.name
    """), {
        "season": season,
        "week_from": week_from,
        "week_to": week_to,
        "search": search,
        "pattern": like_pattern(search),
        "position": position,
        "team_id": team_id,
        "health": health,
    }).mappings().all()

    return render_template(
        "players.html",
        rows=rows,
        teams=all_teams(conn),
        positions=distinct_values(conn, "position"),
        health_values=distinct_values(conn, "health_status"),
        seasons=season_list,
        sorts=PLAYER_SORTS,
        position_options=POSITION_OPTIONS,
        health_options=HEALTH_OPTIONS,
        max_week=MAX_WEEK,
        notice=notice_text(),
        f={
            "q": search, "position": position, "team_id": team_id,
            "health": health, "season": season, "week_from": week_from,
            "week_to": week_to, "sort": sort,
        },
    )


@player_bp.route("/players/add", methods=["POST"])
def add_player():
    """Add a new NFL player to a team."""
    conn = get_connection()

    name = request.form.get("name", "").strip()
    position = request.form.get("position", "")
    health = request.form.get("health_status", "")
    try:
        team_id = int(request.form["team_id"])
        points = float(request.form.get("current_fantasy_points") or 0)
    except (KeyError, ValueError):
        return redirect(url_for("player.players", notice="invalid"))

    if (not name or len(name) > 100 or position not in POSITION_OPTIONS
            or health not in HEALTH_OPTIONS or not 0 <= points <= 1000):
        return redirect(url_for("player.players", notice="invalid"))

    try:
        # player_id has no sequence, so serialize ID generation.
        conn.execute(text("LOCK TABLE player IN EXCLUSIVE MODE"))
        player_id = conn.execute(text("""
            INSERT INTO player
                (player_id, name, position, health_status,
                 current_fantasy_points, team_id)
            VALUES (
                (SELECT COALESCE(MAX(player_id), 0) + 1 FROM player),
                :name, :position, :health, :points, :team_id
            )
            RETURNING player_id
        """), {
            "name": name, "position": position, "health": health,
            "points": points, "team_id": team_id,
        }).scalar_one()
        conn.commit()
    except IntegrityError:
        conn.rollback()
        return redirect(url_for("player.players", notice="bad_team"))
    except DataError:
        # For example a team ID too large for an INTEGER column.
        conn.rollback()
        return redirect(url_for("player.players", notice="invalid"))

    return redirect(url_for(
        "player.player_detail", player_id=player_id, notice="player_added"
    ))


def get_player(conn, player_id):
    player = conn.execute(text("""
        SELECT
            p.player_id, p.name, p.position, p.health_status,
            p.current_fantasy_points,
            t.team_id, t.team_name, t.conference, t.division
        FROM player p
        JOIN nfl_team t ON t.team_id = p.team_id
        WHERE p.player_id = :player_id
    """), {"player_id": player_id}).mappings().first()
    if player is None:
        abort(404)
    return player


@player_bp.route("/players/<int:player_id>")
def player_detail(player_id):
    """Player profile with a filterable game log and fantasy memberships."""
    conn = get_connection()
    player = get_player(conn, player_id)

    season_list = seasons(conn)
    season = int_arg("season", season_list[0])
    week_from, week_to = week_range()
    last_n = int_arg("last_n", 0, 0, MAX_WEEK)
    pf = played_for(conn)

    # season_log computes season-to-date points over every game of the
    # season, so the running total stays right when the weeks are filtered.
    # in_range then keeps the selected weeks and numbers them newest first
    # so "last N games" can be applied inside that range.
    games = conn.execute(text(f"""
        WITH season_log AS (
            SELECT
                gm.game_id,
                gm.week,
                gm.game_date,
                gm.venue,
                CASE WHEN gm.home_team_id = {pf}
                     THEN 'Home' ELSE 'Away' END AS site,
                {pf} AS team_id,
                CASE WHEN gm.home_team_id = {pf}
                     THEN gm.away_team_id ELSE gm.home_team_id END AS opponent_id,
                ps.health,
                ps.yards,
                ps.touchdowns,
                ps.fantasy_points,
                SUM(ps.fantasy_points) OVER (
                    ORDER BY gm.week, gm.game_date, gm.game_id
                ) AS season_to_date
            FROM player_statistics ps
            JOIN player p ON p.player_id = ps.player_id
            JOIN game gm ON gm.game_id = ps.game_id
            WHERE ps.player_id = :player_id
              AND gm.season = :season
        ),
        in_range AS (
            SELECT
                sl.*,
                ROW_NUMBER() OVER (
                    ORDER BY sl.week DESC, sl.game_date DESC, sl.game_id DESC
                ) AS games_ago
            FROM season_log sl
            WHERE sl.week BETWEEN :week_from AND :week_to
        )
        SELECT
            r.game_id, r.week, r.game_date, r.venue, r.site,
            r.health, r.yards, r.touchdowns, r.fantasy_points,
            ROUND(r.season_to_date::numeric, 1) AS season_to_date,
            own.team_id AS team_id,
            own.team_name AS played_for,
            opp.team_id AS opponent_id,
            opp.team_name AS opponent
        FROM in_range r
        JOIN nfl_team own ON own.team_id = r.team_id
        JOIN nfl_team opp ON opp.team_id = r.opponent_id
        WHERE (:last_n = 0 OR r.games_ago <= :last_n)
        ORDER BY r.week, r.game_date, r.game_id
    """), {
        "player_id": player_id,
        "season": season,
        "week_from": week_from,
        "week_to": week_to,
        "last_n": last_n,
    }).mappings().all()

    totals = {
        "games": len(games),
        "yards": sum(row["yards"] or 0 for row in games),
        "touchdowns": sum(row["touchdowns"] or 0 for row in games),
        "points": round(sum(row["fantasy_points"] or 0 for row in games), 1),
    }
    totals["avg"] = round(totals["points"] / totals["games"], 2) if games else None

    rosters = conn.execute(text("""
        SELECT
            r.roster_id, r.roster_name, r.team_name,
            m.manager_name,
            l.league_name, l.season, l.scoring_type
        FROM roster_player rp
        JOIN fantasy_roster r ON r.roster_id = rp.roster_id
        JOIN fantasy_manager m ON m.manager_id = r.manager_id
        JOIN fantasy_league l ON l.league_id = rp.league_id
        WHERE rp.player_id = :player_id
        ORDER BY l.league_name
    """), {"player_id": player_id}).mappings().all()

    snapshots = conn.execute(text("""
        SELECT
            s.snapshot_id, s.season, s.week, s.captured_at,
            r.roster_id, r.team_name
        FROM snapshot_player sp
        JOIN roster_snapshot s ON s.snapshot_id = sp.snapshot_id
        JOIN fantasy_roster r ON r.roster_id = s.roster_id
        WHERE sp.player_id = :player_id
        ORDER BY s.season DESC, s.week DESC, s.snapshot_id DESC
    """), {"player_id": player_id}).mappings().all()

    return render_template(
        "player_detail.html",
        player=player,
        games=games,
        totals=totals,
        rosters=rosters,
        snapshots=snapshots,
        teams=all_teams(conn),
        seasons=season_list,
        health_options=HEALTH_OPTIONS,
        max_week=MAX_WEEK,
        notice=notice_text(),
        f={
            "season": season, "week_from": week_from,
            "week_to": week_to, "last_n": last_n,
        },
    )


@player_bp.route("/players/<int:player_id>/update", methods=["POST"])
def update_player(player_id):
    """Change a player's health status or NFL team (a trade)."""
    conn = get_connection()

    health = request.form.get("health_status", "")
    try:
        team_id = int(request.form["team_id"])
    except (KeyError, ValueError):
        return redirect(url_for(
            "player.player_detail", player_id=player_id, notice="invalid"
        ))
    if health not in HEALTH_OPTIONS:
        return redirect(url_for(
            "player.player_detail", player_id=player_id, notice="invalid"
        ))

    try:
        result = conn.execute(text("""
            UPDATE player
            SET health_status = :health,
                team_id = :team_id
            WHERE player_id = :player_id
        """), {"health": health, "team_id": team_id, "player_id": player_id})
        if result.rowcount == 0:
            conn.rollback()
            abort(404)
        conn.commit()
    except IntegrityError:
        conn.rollback()
        return redirect(url_for(
            "player.player_detail", player_id=player_id, notice="bad_team"
        ))
    except DataError:
        conn.rollback()
        return redirect(url_for(
            "player.player_detail", player_id=player_id, notice="invalid"
        ))

    return redirect(url_for(
        "player.player_detail", player_id=player_id, notice="player_updated"
    ))


@player_bp.route("/players/<int:player_id>/snapshot")
def player_snapshot(player_id):
    """A player as of one week: that week's game and season-to-date ranks."""
    conn = get_connection()
    player = get_player(conn, player_id)

    season_list = seasons(conn)
    season = int_arg("season", season_list[0])
    week = int_arg("week", 1, 1, MAX_WEEK)
    pf = played_for(conn)

    # The game the player appeared in that week, if any. Team and health
    # come from the stat line, so they reflect that week, not today.
    week_game = conn.execute(text(f"""
        SELECT
            gm.game_id, gm.game_date, gm.venue,
            CASE WHEN gm.home_team_id = {pf}
                 THEN 'Home' ELSE 'Away' END AS site,
            own.team_id AS team_id,
            own.team_name AS played_for,
            opp.team_id AS opponent_id,
            opp.team_name AS opponent,
            ps.health, ps.yards, ps.touchdowns, ps.fantasy_points
        FROM player_statistics ps
        JOIN player p ON p.player_id = ps.player_id
        JOIN game gm ON gm.game_id = ps.game_id
        JOIN nfl_team own ON own.team_id = {pf}
        JOIN nfl_team opp ON opp.team_id =
            CASE WHEN gm.home_team_id = {pf}
                 THEN gm.away_team_id ELSE gm.home_team_id END
        WHERE ps.player_id = :player_id
          AND gm.season = :season
          AND gm.week = :week
        ORDER BY gm.game_date
        LIMIT 1
    """), {"player_id": player_id, "season": season, "week": week}).mappings().first()

    # If he did not play that week, show his most recent status before it.
    last_seen = None
    if week_game is None:
        last_seen = conn.execute(text(f"""
            SELECT gm.week, ps.health, t.team_id, t.team_name
            FROM player_statistics ps
            JOIN player p ON p.player_id = ps.player_id
            JOIN game gm ON gm.game_id = ps.game_id
            JOIN nfl_team t ON t.team_id = {pf}
            WHERE ps.player_id = :player_id
              AND gm.season = :season
              AND gm.week < :week
            ORDER BY gm.week DESC, gm.game_date DESC
            LIMIT 1
        """), {"player_id": player_id, "season": season, "week": week}).mappings().first()

    # Season-to-date totals for every player through the chosen week,
    # ranked overall and within each position, then keep this player.
    standing = conn.execute(text("""
        WITH through_week AS (
            SELECT
                p.player_id,
                p.position,
                COUNT(ps.stat_id) AS games,
                COALESCE(SUM(ps.yards), 0) AS yards,
                COALESCE(SUM(ps.touchdowns), 0) AS touchdowns,
                COALESCE(SUM(ps.fantasy_points), 0) AS points
            FROM player p
            LEFT JOIN player_statistics ps
                ON ps.player_id = p.player_id
               AND ps.game_id IN (
                    SELECT game_id
                    FROM game
                    WHERE season = :season AND week <= :week
               )
            GROUP BY p.player_id, p.position
        ),
        ranked AS (
            SELECT
                tw.*,
                RANK() OVER (ORDER BY tw.points DESC) AS overall_rank,
                COUNT(*) OVER () AS player_count,
                RANK() OVER (
                    PARTITION BY tw.position ORDER BY tw.points DESC
                ) AS position_rank,
                COUNT(*) OVER (PARTITION BY tw.position) AS position_count
            FROM through_week tw
        )
        SELECT
            games, yards, touchdowns,
            ROUND(points::numeric, 1) AS points,
            CASE WHEN games > 0
                 THEN ROUND((points / games)::numeric, 2) END AS avg_points,
            overall_rank, player_count, position_rank, position_count
        FROM ranked
        WHERE player_id = :player_id
    """), {"player_id": player_id, "season": season, "week": week}).mappings().first()

    return render_template(
        "player_snapshot.html",
        player=player,
        week_game=week_game,
        last_seen=last_seen,
        standing=standing,
        seasons=season_list,
        season=season,
        week=week,
        max_week=MAX_WEEK,
    )


@player_bp.route("/players/compare")
def compare_players():
    """Side-by-side totals and a week-by-week grid for chosen players."""
    conn = get_connection()

    season_list = seasons(conn)
    season = int_arg("season", season_list[0])
    week_from, week_to = week_range()
    # Keep at most six distinct IDs that fit in an INTEGER column.
    # Werkzeug already drops values that are not numbers.
    ids = request.args.getlist("player_id", type=int)
    chosen = list(dict.fromkeys(i for i in ids if 0 < i < 2**31))[:6]

    everyone = conn.execute(text("""
        SELECT p.player_id, p.name, p.position, t.team_name
        FROM player p
        JOIN nfl_team t ON t.team_id = p.team_id
        ORDER BY p.name
    """)).mappings().all()

    summary, weeks, grid, best = [], [], {}, {}
    if chosen:
        params = {
            "ids": chosen, "season": season,
            "week_from": week_from, "week_to": week_to,
        }
        summary = conn.execute(text("""
            SELECT
                p.player_id, p.name, p.position, t.team_name,
                COUNT(s.stat_id) AS games,
                COALESCE(SUM(s.yards), 0) AS yards,
                COALESCE(SUM(s.touchdowns), 0) AS touchdowns,
                ROUND(COALESCE(SUM(s.fantasy_points), 0)::numeric, 1) AS points,
                ROUND(AVG(s.fantasy_points)::numeric, 2) AS avg_points,
                ROUND(MAX(s.fantasy_points)::numeric, 1) AS best_game,
                ROUND(MIN(s.fantasy_points)::numeric, 1) AS worst_game
            FROM player p
            JOIN nfl_team t ON t.team_id = p.team_id
            LEFT JOIN (
                SELECT ps.*
                FROM player_statistics ps
                JOIN game gm ON gm.game_id = ps.game_id
                WHERE gm.season = :season
                  AND gm.week BETWEEN :week_from AND :week_to
            ) s ON s.player_id = p.player_id
            WHERE p.player_id = ANY(CAST(:ids AS INTEGER[]))
            GROUP BY p.player_id, p.name, p.position, t.team_name
            ORDER BY points DESC, p.name
        """), params).mappings().all()

        weekly = conn.execute(text("""
            SELECT
                ps.player_id,
                gm.week,
                ROUND(SUM(ps.fantasy_points)::numeric, 1) AS points
            FROM player_statistics ps
            JOIN game gm ON gm.game_id = ps.game_id
            WHERE ps.player_id = ANY(CAST(:ids AS INTEGER[]))
              AND gm.season = :season
              AND gm.week BETWEEN :week_from AND :week_to
            GROUP BY ps.player_id, gm.week
            ORDER BY gm.week
        """), params).mappings().all()

        for row in weekly:
            grid[(row["week"], row["player_id"])] = row["points"]
        weeks = sorted({row["week"] for row in weekly})

        # Highlight the leader in each column of the summary table.
        for metric in ("games", "yards", "touchdowns", "points",
                       "avg_points", "best_game"):
            values = [r[metric] for r in summary if r[metric] is not None]
            # Skip columns where everyone is tied; there is no leader.
            if len(set(values)) > 1:
                best[metric] = max(values)

    return render_template(
        "player_compare.html",
        everyone=everyone,
        chosen=chosen,
        summary=summary,
        weeks=weeks,
        grid=grid,
        best=best,
        seasons=season_list,
        max_week=MAX_WEEK,
        f={"season": season, "week_from": week_from, "week_to": week_to},
    )


# ---------------------------------------------------------------- teams


TEAM_SORTS = {
    "name": ("Team name", "t.team_name ASC"),
    "division": ("Conference and division", "t.conference, t.division, t.team_name"),
    "points": ("Fantasy points scored", "fantasy_points DESC"),
    "players": ("Number of players", "player_count DESC"),
}


@player_bp.route("/teams")
def teams():
    """All NFL teams with conference, division, and season totals."""
    conn = get_connection()

    season_list = seasons(conn)
    season = int_arg("season", season_list[0])
    conference = request.args.get("conference", "")
    division = request.args.get("division", "")
    sort = request.args.get("sort", "division")
    if sort not in TEAM_SORTS:
        sort = "division"
    pf = played_for(conn)

    rows = conn.execute(text(f"""
        SELECT
            t.team_id, t.team_name, t.conference, t.division,
            (SELECT COUNT(*)
             FROM player p
             WHERE p.team_id = t.team_id) AS player_count,
            (SELECT COUNT(*)
             FROM game gm
             WHERE gm.season = :season
               AND t.team_id IN (gm.home_team_id, gm.away_team_id)
            ) AS games_played,
            (SELECT ROUND(COALESCE(SUM(ps.fantasy_points), 0)::numeric, 1)
             FROM player_statistics ps
             JOIN player p ON p.player_id = ps.player_id
             JOIN game gm ON gm.game_id = ps.game_id
             WHERE {pf} = t.team_id
               AND gm.season = :season
            ) AS fantasy_points
        FROM nfl_team t
        WHERE (:conference = '' OR t.conference = :conference)
          AND (:division = '' OR t.division = :division)
        ORDER BY {TEAM_SORTS[sort][1]}, t.team_name
    """), {
        "season": season, "conference": conference, "division": division,
    }).mappings().all()

    conferences = conn.execute(text("""
        SELECT DISTINCT conference FROM nfl_team
        WHERE conference IS NOT NULL ORDER BY conference
    """)).scalars().all()
    divisions = conn.execute(text("""
        SELECT DISTINCT division FROM nfl_team
        WHERE division IS NOT NULL ORDER BY division
    """)).scalars().all()

    return render_template(
        "teams.html",
        rows=rows,
        conferences=conferences,
        divisions=divisions,
        seasons=season_list,
        sorts=TEAM_SORTS,
        f={"season": season, "conference": conference,
           "division": division, "sort": sort},
    )


@player_bp.route("/teams/<int:team_id>")
def team_detail(team_id):
    """One NFL team: its players and its schedule with fantasy output."""
    conn = get_connection()

    team = conn.execute(text("""
        SELECT team_id, team_name, conference, division
        FROM nfl_team
        WHERE team_id = :team_id
    """), {"team_id": team_id}).mappings().first()
    if team is None:
        abort(404)

    season_list = seasons(conn)
    season = int_arg("season", season_list[0])
    pf = played_for(conn)

    roster = conn.execute(text("""
        SELECT
            p.player_id, p.name, p.position, p.health_status,
            p.current_fantasy_points,
            COUNT(s.stat_id) AS games,
            ROUND(COALESCE(SUM(s.fantasy_points), 0)::numeric, 1) AS season_points
        FROM player p
        LEFT JOIN (
            SELECT ps.*
            FROM player_statistics ps
            JOIN game gm ON gm.game_id = ps.game_id
            WHERE gm.season = :season
        ) s ON s.player_id = p.player_id
        WHERE p.team_id = :team_id
        GROUP BY p.player_id, p.name, p.position, p.health_status,
                 p.current_fantasy_points
        ORDER BY season_points DESC, p.name
    """), {"team_id": team_id, "season": season}).mappings().all()

    # For each game, total fantasy points by this team's players and by
    # the opponent's players in that same game.
    schedule = conn.execute(text(f"""
        SELECT
            gm.game_id, gm.week, gm.game_date, gm.venue,
            CASE WHEN gm.home_team_id = :team_id
                 THEN 'Home' ELSE 'Away' END AS site,
            opp.team_id AS opponent_id,
            opp.team_name AS opponent,
            (SELECT ROUND(COALESCE(SUM(ps.fantasy_points), 0)::numeric, 1)
             FROM player_statistics ps
             JOIN player p ON p.player_id = ps.player_id
             WHERE ps.game_id = gm.game_id
               AND {pf} = :team_id) AS team_points,
            (SELECT ROUND(COALESCE(SUM(ps.fantasy_points), 0)::numeric, 1)
             FROM player_statistics ps
             JOIN player p ON p.player_id = ps.player_id
             WHERE ps.game_id = gm.game_id
               AND {pf} = opp.team_id) AS opponent_points
        FROM game gm
        JOIN nfl_team opp ON opp.team_id =
            CASE WHEN gm.home_team_id = :team_id
                 THEN gm.away_team_id ELSE gm.home_team_id END
        WHERE :team_id IN (gm.home_team_id, gm.away_team_id)
          AND gm.season = :season
        ORDER BY gm.week, gm.game_date, gm.game_id
    """), {"team_id": team_id, "season": season}).mappings().all()

    division_rivals = conn.execute(text("""
        SELECT team_id, team_name
        FROM nfl_team
        WHERE conference = :conference
          AND division = :division
          AND team_id <> :team_id
        ORDER BY team_name
    """), {
        "conference": team["conference"],
        "division": team["division"],
        "team_id": team_id,
    }).mappings().all()

    return render_template(
        "team_detail.html",
        team=team,
        roster=roster,
        schedule=schedule,
        division_rivals=division_rivals,
        seasons=season_list,
        season=season,
    )


# ---------------------------------------------------------------- games


@player_bp.route("/games")
def games():
    """Games filtered by season, week, and team, with each top performer."""
    conn = get_connection()

    season_list = seasons(conn)
    season = int_arg("season", season_list[0])
    week = int_arg("week", 0, 0, MAX_WEEK)
    team_id = int_arg("team_id", 0)

    rows = conn.execute(text("""
        SELECT
            gm.game_id, gm.game_date, gm.week, gm.venue,
            home.team_id AS home_id, home.team_name AS home_team,
            away.team_id AS away_id, away.team_name AS away_team,
            (SELECT COUNT(*)
             FROM player_statistics ps
             WHERE ps.game_id = gm.game_id) AS stat_lines,
            top.player_id AS top_player_id,
            top.name AS top_player,
            top.fantasy_points AS top_points
        FROM game gm
        JOIN nfl_team home ON home.team_id = gm.home_team_id
        JOIN nfl_team away ON away.team_id = gm.away_team_id
        LEFT JOIN LATERAL (
            SELECT p.player_id, p.name, ps.fantasy_points
            FROM player_statistics ps
            JOIN player p ON p.player_id = ps.player_id
            WHERE ps.game_id = gm.game_id
            ORDER BY ps.fantasy_points DESC NULLS LAST, p.name
            LIMIT 1
        ) top ON TRUE
        WHERE gm.season = :season
          AND (:week = 0 OR gm.week = :week)
          AND (:team_id = 0 OR :team_id IN (gm.home_team_id, gm.away_team_id))
        ORDER BY gm.week, gm.game_date, gm.game_id
    """), {"season": season, "week": week, "team_id": team_id}).mappings().all()

    return render_template(
        "games.html",
        rows=rows,
        teams=all_teams(conn),
        seasons=season_list,
        max_week=MAX_WEEK,
        f={"season": season, "week": week, "team_id": team_id},
    )


@player_bp.route("/games/<int:game_id>")
def game_detail(game_id):
    """Box score for one game, plus a form to record a stat line."""
    conn = get_connection()

    game = conn.execute(text("""
        SELECT
            gm.game_id, gm.game_date, gm.season, gm.week, gm.venue,
            home.team_id AS home_id, home.team_name AS home_team,
            away.team_id AS away_id, away.team_name AS away_team
        FROM game gm
        JOIN nfl_team home ON home.team_id = gm.home_team_id
        JOIN nfl_team away ON away.team_id = gm.away_team_id
        WHERE gm.game_id = :game_id
    """), {"game_id": game_id}).mappings().first()
    if game is None:
        abort(404)

    pf = played_for(conn)

    lines = conn.execute(text(f"""
        SELECT
            ps.stat_id, ps.yards, ps.touchdowns, ps.health, ps.fantasy_points,
            p.player_id, p.name, p.position,
            {pf} AS team_id
        FROM player_statistics ps
        JOIN player p ON p.player_id = ps.player_id
        WHERE ps.game_id = :game_id
        ORDER BY ps.fantasy_points DESC NULLS LAST, p.name
    """), {"game_id": game_id}).mappings().all()

    sides = []
    for side_id, side_name, label in (
        (game["away_id"], game["away_team"], "Away"),
        (game["home_id"], game["home_team"], "Home"),
    ):
        side_lines = [row for row in lines if row["team_id"] == side_id]
        sides.append({
            "team_id": side_id,
            "team_name": side_name,
            "label": label,
            "lines": side_lines,
            "yards": sum(row["yards"] or 0 for row in side_lines),
            "touchdowns": sum(row["touchdowns"] or 0 for row in side_lines),
            "points": round(sum(row["fantasy_points"] or 0 for row in side_lines), 1),
        })

    # Players who could still get a stat line: on one of the two teams
    # and not yet recorded for this game.
    eligible = conn.execute(text("""
        SELECT p.player_id, p.name, p.position, t.team_name
        FROM player p
        JOIN nfl_team t ON t.team_id = p.team_id
        JOIN game gm ON gm.game_id = :game_id
        WHERE p.team_id IN (gm.home_team_id, gm.away_team_id)
          AND NOT EXISTS (
              SELECT 1
              FROM player_statistics ps
              WHERE ps.game_id = gm.game_id
                AND ps.player_id = p.player_id
          )
        ORDER BY t.team_name, p.name
    """), {"game_id": game_id}).mappings().all()

    return render_template(
        "game_detail.html",
        game=game,
        sides=sides,
        eligible=eligible,
        health_options=HEALTH_OPTIONS,
        notice=notice_text(),
    )


@player_bp.route("/games/<int:game_id>/stats/add", methods=["POST"])
def add_stat_line(game_id):
    """Record a player's statistics for a game.

    Our schema notes a rule SQL constraints cannot check: a player can only
    have stats for a game his team played in. The INSERT ... SELECT below
    enforces it by inserting a row only when the player's team is the home
    or away team of the game. UNIQUE (player_id, game_id) in the schema
    rejects a second line for the same player and game.
    """
    conn = get_connection()

    def back(notice):
        return redirect(url_for(
            "player.game_detail", game_id=game_id, notice=notice
        ))

    health = request.form.get("health", "")
    try:
        player_id = int(request.form["player_id"])
        yards = int(request.form["yards"])
        touchdowns = int(request.form["touchdowns"])
        points = round(float(request.form["fantasy_points"]), 1)
    except (KeyError, ValueError):
        return back("invalid")

    if (health not in HEALTH_OPTIONS or not -100 <= yards <= 1000
            or not 0 <= touchdowns <= 20 or not -20 <= points <= 100):
        return back("invalid")

    # Record the team he played for when our schema has that column.
    has_team = stat_has_team_column(conn)
    team_column = ", team_id" if has_team else ""
    team_value = ", p.team_id" if has_team else ""

    try:
        # stat_id has no sequence, so serialize ID generation.
        conn.execute(text("LOCK TABLE player_statistics IN EXCLUSIVE MODE"))
        stat_id = conn.execute(text(f"""
            INSERT INTO player_statistics
                (stat_id, yards, touchdowns, health, fantasy_points,
                 player_id, game_id{team_column})
            SELECT
                (SELECT COALESCE(MAX(stat_id), 0) + 1 FROM player_statistics),
                :yards, :touchdowns, :health, :points,
                p.player_id, gm.game_id{team_value}
            FROM player p
            JOIN game gm ON gm.game_id = :game_id
            WHERE p.player_id = :player_id
              AND p.team_id IN (gm.home_team_id, gm.away_team_id)
            RETURNING stat_id
        """), {
            "yards": yards, "touchdowns": touchdowns, "health": health,
            "points": points, "player_id": player_id, "game_id": game_id,
        }).scalar()

        if stat_id is None:
            conn.rollback()
            return back("wrong_team")
        conn.commit()
    except IntegrityError:
        conn.rollback()
        return back("duplicate_stat")
    except DataError:
        conn.rollback()
        return back("invalid")

    return back("stat_added")


@player_bp.route("/games/<int:game_id>/stats/<int:stat_id>/delete", methods=["POST"])
def delete_stat_line(game_id, stat_id):
    conn = get_connection()

    conn.execute(text("""
        DELETE FROM player_statistics
        WHERE stat_id = :stat_id
          AND game_id = :game_id
    """), {"stat_id": stat_id, "game_id": game_id})
    conn.commit()

    return redirect(url_for(
        "player.game_detail", game_id=game_id, notice="stat_deleted"
    ))


# ---------------------------------------------------------------- stats


STAT_SORTS = {
    "points": ("Fantasy points", "r.fantasy_points DESC NULLS LAST"),
    "yards": ("Yards", "r.yards DESC NULLS LAST"),
    "touchdowns": ("Touchdowns", "r.touchdowns DESC NULLS LAST"),
    "week": ("Week", "r.week ASC, r.fantasy_points DESC NULLS LAST"),
    "name": ("Player name", "r.name ASC, r.week ASC"),
}


@player_bp.route("/stats")
def stats():
    """Browse individual game performances, or the top performers per week."""
    conn = get_connection()

    season_list = seasons(conn)
    season = int_arg("season", season_list[0])
    week_from, week_to = week_range()
    position = request.args.get("position", "")
    team_id = int_arg("team_id", 0)
    health = request.args.get("health", "")
    min_points = int_arg("min_points", 0, 0, 100)
    mode = request.args.get("mode", "lines")
    if mode not in ("lines", "weekly_top"):
        mode = "lines"
    top_n = int_arg("top_n", 3, 1, 10)
    sort = request.args.get("sort", "points")
    if sort not in STAT_SORTS:
        sort = "points"
    pf = played_for(conn)

    # week_rank ranks each line within its week among the lines that match
    # the filters, so weekly_top with a QB filter means the best QBs each week.
    if mode == "weekly_top":
        order_by = "r.week ASC, r.week_rank ASC, r.name ASC"
    else:
        order_by = STAT_SORTS[sort][1]

    rows = conn.execute(text(f"""
        WITH lines AS (
            SELECT
                ps.stat_id, ps.yards, ps.touchdowns, ps.health,
                ps.fantasy_points,
                p.player_id, p.name, p.position,
                gm.game_id, gm.week, gm.game_date,
                {pf} AS team_id,
                CASE WHEN gm.home_team_id = {pf}
                     THEN 'Home' ELSE 'Away' END AS site,
                CASE WHEN gm.home_team_id = {pf}
                     THEN gm.away_team_id ELSE gm.home_team_id END AS opponent_id,
                RANK() OVER (
                    PARTITION BY gm.week
                    ORDER BY ps.fantasy_points DESC NULLS LAST
                ) AS week_rank
            FROM player_statistics ps
            JOIN player p ON p.player_id = ps.player_id
            JOIN game gm ON gm.game_id = ps.game_id
            WHERE gm.season = :season
              AND gm.week BETWEEN :week_from AND :week_to
              AND (:position = '' OR p.position = :position)
              AND (:health = '' OR ps.health = :health)
              AND (:team_id = 0 OR {pf} = :team_id)
        )
        SELECT
            r.*,
            own.team_name AS played_for,
            opp.team_name AS opponent
        FROM lines r
        JOIN nfl_team own ON own.team_id = r.team_id
        JOIN nfl_team opp ON opp.team_id = r.opponent_id
        WHERE COALESCE(r.fantasy_points, 0) >= :min_points
          AND (:mode <> 'weekly_top' OR r.week_rank <= :top_n)
        ORDER BY {order_by}
    """), {
        "season": season, "week_from": week_from, "week_to": week_to,
        "position": position, "health": health, "team_id": team_id,
        "min_points": min_points, "mode": mode, "top_n": top_n,
    }).mappings().all()

    health_values = conn.execute(text("""
        SELECT DISTINCT health FROM player_statistics
        WHERE health IS NOT NULL ORDER BY health
    """)).scalars().all()

    return render_template(
        "stats.html",
        rows=rows,
        teams=all_teams(conn),
        positions=distinct_values(conn, "position"),
        health_values=health_values,
        seasons=season_list,
        sorts=STAT_SORTS,
        max_week=MAX_WEEK,
        f={
            "season": season, "week_from": week_from, "week_to": week_to,
            "position": position, "team_id": team_id, "health": health,
            "min_points": min_points, "mode": mode, "top_n": top_n,
            "sort": sort,
        },
    )
