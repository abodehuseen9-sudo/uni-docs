"""Documents blueprint initialization."""
from flask import Blueprint

documents_bp = Blueprint('documents', __name__, template_folder='../templates/documents')

from . import routes  # noqa: E402,F401
