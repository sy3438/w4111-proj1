
from flask import Blueprint, abort, g, render_template
from sqlalchemy import text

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
        SELECT r.roster_id, r.roster_name, r.team_name,
               r.league_id, m.manager_name, l.league_name
        FROM fantasy_roster r
        JOIN fantasy_manager m ON r.manager_id = m.manager_id
        JOIN fantasy_league l ON r.league_id = l.league_id
        WHERE r.roster_id = :roster_id
    """), {"roster_id": roster_id}).mappings().first()

    if roster is None:
        abort(404)

    players = conn.execute(text("""
        SELECT p.player_id, p.name, p.position,
               p.health_status, p.current_fantasy_points
        FROM roster_player rp
        JOIN player p ON rp.player_id = p.player_id
        WHERE rp.roster_id = :roster_id
        ORDER BY p.name
    """), {"roster_id": roster_id}).mappings().all()

    return render_template(
        "roster_detail.html",
        roster=roster,
        players=players
    )

