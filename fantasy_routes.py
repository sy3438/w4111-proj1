
from flask import Blueprint

fantasy_bp = Blueprint("fantasy", __name__)

@fantasy_bp.route("/rosters")
def rosters():
    return "<h1>Fantasy Rosters</h1>"
