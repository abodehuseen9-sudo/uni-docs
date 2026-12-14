"""Workflow blueprint initialization."""
from flask import Blueprint

workflow_bp = Blueprint('workflow', __name__, template_folder='../templates/workflow')

from . import routes  # noqa: E402,F401
