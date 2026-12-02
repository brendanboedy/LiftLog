"""The "ai_suggestions" blueprint: ask a language model for a workout and save it as a routine (FR-33, FR-34, FR-35)."""
from flask import Blueprint

# Every page here starts with /suggest, e.g. /suggest/
bp = Blueprint("ai_suggestions", __name__, url_prefix="/suggest")

from app.ai_suggestions import routes  # noqa: E402,F401
