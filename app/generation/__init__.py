"""Generation blueprint initialization."""
from flask import Blueprint

generation_bp = Blueprint('generation', __name__, template_folder='../templates/generation')

from . import routes  # noqa: E402,F401
