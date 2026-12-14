"""Archive blueprint initialization."""
from flask import Blueprint

archive_bp = Blueprint('archive', __name__, template_folder='../templates/archive')

from . import routes  # noqa: E402,F401
