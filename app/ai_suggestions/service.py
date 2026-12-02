"""Builds the request for the language model and checks what comes back (FR-33, FR-35, NFR-6, NFR-14).

The model is a free one running on the same machine (Ollama), so there is no
API key and no cost (NFR-17). Only the profile details listed in
PROFILE_FIELDS are sent, plus the list of predefined exercises. The username,
password and workout history are never sent (NFR-6).

Nothing the model says is trusted: every exercise must be one from the
library, and every number must be inside the same limits the forms use.
"""
import json
import socket
import urllib.error
import urllib.request

from flask import current_app

from app.extensions import db
from app.models import MAX_REPS, MAX_TARGET_SETS, Exercise

# (User attribute, label shown on the page and used in the prompt)
PROFILE_FIELDS = [
    ("goal_type", "Goal"),
    ("experience_level", "Experience level"),
    ("body_weight", "Body weight (lb)"),
    ("age", "Age"),
    ("gender", "Gender"),
]
REQUIRED_FIELDS = ("goal_type", "experience_level")

MIN_EXERCISES = 3
MAX_EXERCISES = 8

# The shape the model must answer in. Ollama enforces it while generating.
RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "exercises": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "exercise_id": {"type": "integer"},
                    "target_sets": {"type": "integer"},
                    "rep_min": {"type": "integer"},
                    "rep_max": {"type": "integer"},
                },
                "required": ["exercise_id", "target_sets", "rep_min", "rep_max"],
            },
        },
    },
    "required": ["exercises"],
}


class SuggestionError(Exception):
    """The model was unreachable, too slow, or gave an answer we can't use (FR-35)."""


def profile_details(user):
    """[(label, value)] for the profile details that are filled in. These are the only user details sent."""
    details = []
    for attribute, label in PROFILE_FIELDS:
        value = getattr(user, attribute)
        if value is not None and value != "":
            details.append((label, f"{value:g}" if isinstance(value, float) else value))
    return details


def missing_required(user):
    """Labels of the profile details the suggestion needs but the user hasn't filled in."""
    labels = dict(PROFILE_FIELDS)
    return [labels[a] for a in REQUIRED_FIELDS if not getattr(user, a)]


def library_exercises():
    """The predefined exercises the model may choose from (never anyone's custom exercises)."""
    return db.session.execute(
        db.select(Exercise)
        .where(Exercise.created_by.is_(None), Exercise.is_archived.is_(False))
        .order_by(Exercise.name)
    ).scalars().all()


def build_prompt(user, exercises):
    """The text sent to the model. Contains the profile details and the exercise list, nothing else about the user."""
    profile = "\n".join(f"- {label}: {value}" for label, value in profile_details(user))
    library = "\n".join(
        f"{e.id}: {e.name} ({e.muscle_group}, {e.equipment_type}, {e.difficulty})" for e in exercises
    )
    return (
        "You are a strength coach. Design one workout for this person.\n\n"
        f"About the person:\n{profile}\n\n"
        f"Choose between {MIN_EXERCISES} and {MAX_EXERCISES} exercises, only from this list "
        "(use the number before the colon as exercise_id):\n"
        f"{library}\n\n"
        "For each exercise give target_sets (1 to 6), rep_min and rep_max (rep_min must not be "
        "more than rep_max). Match the sets and reps to the person's goal and experience level. "
        "Answer only with JSON."
    )


def call_model(prompt):
    """Send the prompt to the local model and return its answer as a dict. Raises SuggestionError on any problem."""
    config = current_app.config
    body = json.dumps({
        "model": config["AI_MODEL"],
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "format": RESPONSE_SCHEMA,
        "options": {"temperature": 0.3},
    }).encode("utf-8")
    request = urllib.request.Request(
        config["AI_BASE_URL"].rstrip("/") + "/api/chat",
        data=body, headers={"Content-Type": "application/json"}, method="POST",
    )
    try:
        # The timeout is how long we wait for the model to answer (NFR-14).
        with urllib.request.urlopen(request, timeout=config["AI_TIMEOUT"]) as response:
            reply = json.load(response)
        return json.loads(reply["message"]["content"])
    except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError, OSError) as error:
        raise SuggestionError(f"model unreachable: {error}") from error
    except (ValueError, KeyError, TypeError) as error:
        raise SuggestionError(f"unusable answer: {error}") from error


def clean_plan(answer, exercises):
    """Keep only valid exercises from the model's answer, as [{"exercise_id", "target_sets", "rep_min", "rep_max"}].

    Drops anything that isn't a library exercise, repeats an exercise, or has
    numbers outside the limits. Raises SuggestionError if too little is left.
    """
    allowed = {e.id for e in exercises}
    plan, seen = [], set()
    items = answer.get("exercises") if isinstance(answer, dict) else None
    for item in items if isinstance(items, list) else []:
        try:
            exercise_id, sets = int(item["exercise_id"]), int(item["target_sets"])
            low, high = int(item["rep_min"]), int(item["rep_max"])
        except (KeyError, TypeError, ValueError):
            continue
        if (exercise_id not in allowed or exercise_id in seen
                or not 1 <= sets <= MAX_TARGET_SETS or not 1 <= low <= high <= MAX_REPS):
            continue
        seen.add(exercise_id)
        plan.append({"exercise_id": exercise_id, "target_sets": sets, "rep_min": low, "rep_max": high})
    if len(plan) < MIN_EXERCISES:
        raise SuggestionError("the model's answer had too few usable exercises")
    return plan[:MAX_EXERCISES]


def suggest_workout(user):
    """Ask the model for a workout for `user`. Returns a clean plan or raises SuggestionError."""
    exercises = library_exercises()
    return clean_plan(call_model(build_prompt(user, exercises)), exercises)
