
from flask import Blueprint

player_bp = Blueprint("players", __name__)

@player_bp.route("/players")
def players():
    return "<h1>NFL Players</h1>"
