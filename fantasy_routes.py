
from flask import Blueprint, abort, g, render_template, request, redirect, url_for
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

fantasy_bp = Blueprint("fantasy", __name__)


def get_connection():
    if g.get("conn") is None:
        abort(503)
    return g.conn


@fantasy_bp.route("/leagues")
def leagues():
    conn = get_connection()

    rows = conn.execute(text("""
        SELECT league_id, league_name, season, scoring_type
        FROM fantasy_league
        ORDER BY league_id
    """)).mappings().all()

    return render_template(
        "fantasy_list.html",
        title="Fantasy Leagues",
        columns=["league_id", "league_name", "season", "scoring_type"],
        rows=rows
    )


@fantasy_bp.route("/managers")
def managers():
    conn = get_connection()

    rows = conn.execute(text("""
        SELECT manager_id, manager_name, email
        FROM fantasy_manager
        ORDER BY manager_id
    """)).mappings().all()

    return render_template(
        "fantasy_list.html",
        title="Fantasy Managers",
        columns=["manager_id", "manager_name", "email"],
        rows=rows
    )


@fantasy_bp.route("/rosters")
def rosters():
    conn = get_connection()

    rows = conn.execute(text("""
        SELECT r.roster_id, r.roster_name, r.team_name,
               m.manager_name, l.league_name
        FROM fantasy_roster r
        JOIN fantasy_manager m ON r.manager_id = m.manager_id
        JOIN fantasy_league l ON r.league_id = l.league_id
        ORDER BY r.roster_id
    """)).mappings().all()

    return render_template(
        "fantasy_list.html",
        title="Fantasy Rosters",
        columns=[
            "roster_id", "roster_name", "team_name",
            "manager_name", "league_name"
        ],
        rows=rows
    )



@fantasy_bp.route("/rosters/<int:roster_id>")
def roster_detail(roster_id):
    conn = get_connection()

    roster = conn.execute(text("""
        SELECT
            r.roster_id,
            r.roster_name,
            r.team_name,
            r.league_id,
            m.manager_name,
            l.league_name
        FROM fantasy_roster r
        JOIN fantasy_manager m
            ON r.manager_id = m.manager_id
        JOIN fantasy_league l
            ON r.league_id = l.league_id
        WHERE r.roster_id = :roster_id
    """), {"roster_id": roster_id}).mappings().first()

    if roster is None:
        abort(404)

    sort = request.args.get("sort", "name")
    position = request.args.get("position", "")

    sort_options = {
        "name": "p.name ASC",
        "position": "p.position ASC, p.name ASC",
        "points": "p.current_fantasy_points DESC NULLS LAST",
        "yards": "total_yards DESC",
        "touchdowns": "total_touchdowns DESC"
    }

    order_by = sort_options.get(sort, "p.name ASC")

    players = conn.execute(text(f"""
        SELECT
            p.player_id,
            p.name,
            p.position,
            p.health_status,
            p.current_fantasy_points,
            COALESCE(SUM(ps.yards), 0) AS total_yards,
            COALESCE(SUM(ps.touchdowns), 0) AS total_touchdowns
        FROM roster_player rp
        JOIN player p
            ON rp.player_id = p.player_id
        LEFT JOIN player_statistics ps
            ON p.player_id = ps.player_id
        WHERE rp.roster_id = :roster_id
          AND (:position = '' OR p.position = :position)
        GROUP BY
            p.player_id,
            p.name,
            p.position,
            p.health_status,
            p.current_fantasy_points
        ORDER BY {order_by}, p.name
    """), {
        "roster_id": roster_id,
        "position": position
    }).mappings().all()

    available_players = conn.execute(text("""
        SELECT p.player_id, p.name, p.position
        FROM player p
        WHERE NOT EXISTS (
            SELECT 1
            FROM roster_player rp
            WHERE rp.player_id = p.player_id
              AND rp.league_id = :league_id
        )
        ORDER BY p.name
    """), {
        "league_id": roster["league_id"]
    }).mappings().all()

    positions = conn.execute(text("""
        SELECT DISTINCT position
        FROM player
        ORDER BY position
    """)).scalars().all()

    return render_template(
        "roster_detail.html",
        roster=roster,
        players=players,
        available_players=available_players,
        positions=positions,
        selected_sort=sort,
        selected_position=position
    )



@fantasy_bp.route("/rosters/<int:roster_id>/add", methods=["POST"])
def add_roster_player(roster_id):
    conn = get_connection()

    roster = conn.execute(text("""
        SELECT league_id
        FROM fantasy_roster
        WHERE roster_id = :roster_id
    """), {"roster_id": roster_id}).mappings().first()

    if roster is None:
        abort(404)

    try:
        player_id = int(request.form["player_id"])
    except (KeyError, ValueError):
        abort(400)

    try:
        conn.execute(text("""
            INSERT INTO roster_player (roster_id, player_id, league_id)
            VALUES (:roster_id, :player_id, :league_id)
        """), {
            "roster_id": roster_id,
            "player_id": player_id,
            "league_id": roster["league_id"]
        })

        conn.commit()

    except IntegrityError:
        conn.rollback()
        abort(409, description="Player is unavailable for this roster.")

    return redirect(url_for("fantasy.roster_detail", roster_id=roster_id))


@fantasy_bp.route("/rosters/<int:roster_id>/remove", methods=["POST"])
def remove_roster_player(roster_id):
    conn = get_connection()

    try:
        player_id = int(request.form["player_id"])
    except (KeyError, ValueError):
        abort(400)

    conn.execute(text("""
        DELETE FROM roster_player
        WHERE roster_id = :roster_id
          AND player_id = :player_id
    """), {
        "roster_id": roster_id,
        "player_id": player_id
    })

    conn.commit()

    return redirect(url_for("fantasy.roster_detail", roster_id=roster_id))


@fantasy_bp.route("/rosters/create", methods=["GET", "POST"])
def create_roster():
    conn = get_connection()

    if request.method == "POST":
        roster_name = request.form.get("roster_name", "").strip()
        team_name = request.form.get("team_name", "").strip()

        try:
            manager_id = int(request.form["manager_id"])
            league_id = int(request.form["league_id"])
        except (KeyError, ValueError):
            abort(400)

        if not roster_name or not team_name:
            abort(400, description="Roster and team names are required.")

        try:
            # Prevent simultaneous requests from generating the same ID.
            conn.execute(text("""
                LOCK TABLE fantasy_roster IN EXCLUSIVE MODE
            """))

            conn.execute(text("""
                INSERT INTO fantasy_roster
                    (roster_id, roster_name, team_name,
                     created_on, manager_id, league_id)
                VALUES
                    (
                        (SELECT COALESCE(MAX(roster_id), 0) + 1
                         FROM fantasy_roster),
                        :roster_name,
                        :team_name,
                        CURRENT_DATE,
                        :manager_id,
                        :league_id
                    )
            """), {
                "roster_name": roster_name,
                "team_name": team_name,
                "manager_id": manager_id,
                "league_id": league_id
            })

            conn.commit()

        except IntegrityError:
            conn.rollback()
            abort(
                409,
                description="Could not create roster. Check manager and league selections."
            )

        return redirect(url_for("fantasy.rosters"))

    managers = conn.execute(text("""
        SELECT manager_id, manager_name
        FROM fantasy_manager
        ORDER BY manager_name
    """)).mappings().all()

    leagues = conn.execute(text("""
        SELECT league_id, league_name
        FROM fantasy_league
        ORDER BY league_name
    """)).mappings().all()

    return render_template(
        "create_roster.html",
        managers=managers,
        leagues=leagues
    )


@fantasy_bp.route("/rosters/<int:roster_id>/delete", methods=["POST"])
def delete_roster(roster_id):
    conn = get_connection()

    try:
        # Prevent deletion if historical snapshots exist.
        snapshot = conn.execute(text("""
            SELECT 1
            FROM roster_snapshot
            WHERE roster_id = :roster_id
            LIMIT 1
        """), {"roster_id": roster_id}).first()

        if snapshot is not None:
            conn.rollback()
            abort(
                409,
                description="Cannot delete a roster with historical snapshots."
            )

        # Remove players from the roster first.
        conn.execute(text("""
            DELETE FROM roster_player
            WHERE roster_id = :roster_id
        """), {"roster_id": roster_id})

        # Delete the roster itself.
        result = conn.execute(text("""
            DELETE FROM fantasy_roster
            WHERE roster_id = :roster_id
        """), {"roster_id": roster_id})

        if result.rowcount == 0:
            conn.rollback()
            abort(404)

        conn.commit()

    except IntegrityError:
        conn.rollback()
        abort(409, description="Cannot delete this roster because it is referenced by other records.")

    return redirect(url_for("fantasy.rosters"))



@fantasy_bp.route("/rosters/rankings")
def roster_rankings():
    conn = get_connection()

    leagues = conn.execute(text("""
        SELECT league_id, league_name, season
        FROM fantasy_league
        ORDER BY league_name
    """)).mappings().all()

    league_id = request.args.get("league_id", type=int)
    if league_id is None and leagues:
        league_id = leagues[0]["league_id"]

    selected_league = next(
        (l for l in leagues if l["league_id"] == league_id),
        None
    )

    if selected_league is None:
        if league_id is not None:
            abort(404)
        rankings = []
    else:
        rankings = conn.execute(text("""
            SELECT
                r.roster_id,
                r.team_name,
                m.manager_name,
                COUNT(DISTINCT rp.player_id) AS player_count,
                ROUND(
                    COALESCE(SUM(p.current_fantasy_points), 0)::numeric,
                    2
                ) AS total_points
            FROM fantasy_roster r
            JOIN fantasy_manager m
                ON r.manager_id = m.manager_id
            LEFT JOIN roster_player rp
                ON r.roster_id = rp.roster_id
            LEFT JOIN player p
                ON rp.player_id = p.player_id
            WHERE r.league_id = :league_id
            GROUP BY r.roster_id, r.team_name, m.manager_name
            ORDER BY total_points DESC, r.team_name
        """), {"league_id": league_id}).mappings().all()

    return render_template(
        "roster_rankings.html",
        leagues=leagues,
        selected_league=selected_league,
        rankings=rankings
    )


@fantasy_bp.route("/rosters/<int:roster_id>/snapshots")
def roster_snapshots(roster_id):
    conn = get_connection()

    roster = conn.execute(text("""
        SELECT r.roster_id, r.team_name,
               l.league_name, l.season
        FROM fantasy_roster r
        JOIN fantasy_league l ON r.league_id = l.league_id
        WHERE r.roster_id = :roster_id
    """), {"roster_id": roster_id}).mappings().first()

    if roster is None:
        abort(404)

    snapshots = conn.execute(text("""
        SELECT
            s.snapshot_id,
            s.captured_at,
            s.season,
            s.week,
            COUNT(sp.player_id) AS player_count
        FROM roster_snapshot s
        LEFT JOIN snapshot_player sp
            ON s.snapshot_id = sp.snapshot_id
        WHERE s.roster_id = :roster_id
        GROUP BY s.snapshot_id, s.captured_at,
                 s.season, s.week
        ORDER BY s.season DESC, s.week DESC,
                 s.snapshot_id DESC
    """), {"roster_id": roster_id}).mappings().all()

    return render_template(
        "roster_snapshots.html",
        roster=roster,
        snapshots=snapshots
    )


@fantasy_bp.route(
    "/rosters/<int:roster_id>/snapshots/create",
    methods=["POST"]
)
def create_roster_snapshot(roster_id):
    conn = get_connection()

    try:
        season = int(request.form["season"])
        week = int(request.form["week"])
    except (KeyError, ValueError):
        abort(400, description="Invalid season or week.")

    if season < 1900 or season > 2100 or not 1 <= week <= 18:
        abort(400, description="Invalid season or week.")

    try:
        # Lock the roster to prevent simultaneous snapshot creation.
        conn.execute(text("""
            SELECT roster_id
            FROM fantasy_roster
            WHERE roster_id = :roster_id
            FOR UPDATE
        """), {"roster_id": roster_id})

        roster = conn.execute(text("""
            SELECT roster_id
            FROM fantasy_roster
            WHERE roster_id = :roster_id
        """), {"roster_id": roster_id}).first()

        if roster is None:
            conn.rollback()
            abort(404)

        # Serialize ID generation because snapshot_id
        # has no automatic sequence in our schema.
        conn.execute(text("""
            LOCK TABLE roster_snapshot IN EXCLUSIVE MODE
        """))

        snapshot_id = conn.execute(text("""
            INSERT INTO roster_snapshot
                (snapshot_id, captured_at, week, season, roster_id)
            VALUES (
                (SELECT COALESCE(MAX(snapshot_id), 0) + 1
                 FROM roster_snapshot),
                CURRENT_DATE, :week, :season, :roster_id
            )
            RETURNING snapshot_id
        """), {
            "week": week,
            "season": season,
            "roster_id": roster_id
        }).scalar_one()

        # Copy current players into the historical snapshot.
        conn.execute(text("""
            INSERT INTO snapshot_player (snapshot_id, player_id)
            SELECT :snapshot_id, player_id
            FROM roster_player
            WHERE roster_id = :roster_id
        """), {
            "snapshot_id": snapshot_id,
            "roster_id": roster_id
        })

        conn.commit()

    except IntegrityError:
        conn.rollback()
        abort(409, description="Could not create snapshot.")

    return redirect(url_for(
        "fantasy.roster_snapshots",
        roster_id=roster_id
    ))


@fantasy_bp.route("/snapshots/<int:snapshot_id>")
def snapshot_detail(snapshot_id):
    conn = get_connection()

    snapshot = conn.execute(text("""
        SELECT
            s.snapshot_id,
            s.captured_at,
            s.season,
            s.week,
            s.roster_id,
            r.team_name,
            l.league_name
        FROM roster_snapshot s
        JOIN fantasy_roster r ON s.roster_id = r.roster_id
        JOIN fantasy_league l ON r.league_id = l.league_id
        WHERE s.snapshot_id = :snapshot_id
    """), {"snapshot_id": snapshot_id}).mappings().first()

    if snapshot is None:
        abort(404)

    players = conn.execute(text("""
        SELECT
            p.player_id,
            p.name,
            p.position,
            COALESCE(SUM(
                CASE
                    WHEN g.season = :season AND g.week <= :week
                    THEN ps.yards ELSE 0
                END
            ), 0) AS total_yards,
            COALESCE(SUM(
                CASE
                    WHEN g.season = :season AND g.week <= :week
                    THEN ps.touchdowns ELSE 0
                END
            ), 0) AS total_touchdowns,
            ROUND(COALESCE(SUM(
                CASE
                    WHEN g.season = :season AND g.week <= :week
                    THEN ps.fantasy_points ELSE 0
                END
            ), 0)::numeric, 2) AS total_points
        FROM snapshot_player sp
        JOIN player p ON sp.player_id = p.player_id
        LEFT JOIN player_statistics ps
            ON p.player_id = ps.player_id
        LEFT JOIN game g ON ps.game_id = g.game_id
        WHERE sp.snapshot_id = :snapshot_id
        GROUP BY p.player_id, p.name, p.position
        ORDER BY total_points DESC, p.name
    """), {
        "snapshot_id": snapshot_id,
        "season": snapshot["season"],
        "week": snapshot["week"]
    }).mappings().all()

    total_points = sum(
        float(player["total_points"]) for player in players
    )

    return render_template(
        "snapshot_detail.html",
        snapshot=snapshot,
        players=players,
        total_points=round(total_points, 2)
    )

