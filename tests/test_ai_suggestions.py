"""Tests for AI workout suggestions (FR-33, FR-34, FR-35, NFR-3, NFR-5, NFR-6, NFR-14, NFR-17).

The language model itself is never called: the routes, the prompt and the
checking of the answer run for real, and only service.call_model is replaced.
A small local web server stands in for OpenRouter to test call_model's own handling.
"""
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from app.ai_suggestions import service
from app.ai_suggestions.service import SuggestionError
from app.exercises.seed import seed_exercises
from app.extensions import db
from app.models import Exercise, User, WorkoutTemplate
from tests.test_workout_sessions import exercise_id, sign_up

PROFILE = {"goal_type": "Build muscle", "experience_level": "Intermediate",
           "body_weight": "180", "age": "25", "gender": "Female"}


@pytest.fixture(autouse=True)
def seeded(app):
    seed_exercises()


def set_profile(client, **changes):
    client.post("/profile/", data={**PROFILE, **changes})


def good_answer():
    return {"exercises": [
        {"exercise_id": exercise_id("Barbell Bench Press"), "target_sets": 3, "rep_min": 8, "rep_max": 12},
        {"exercise_id": exercise_id("Triceps Pushdown"), "target_sets": 3, "rep_min": 10, "rep_max": 15},
        {"exercise_id": exercise_id("Barbell Back Squat"), "target_sets": 4, "rep_min": 6, "rep_max": 8},
    ]}


@pytest.fixture
def model(monkeypatch):
    """Replace the model call. model.answer is what it returns, model.prompts records what it was sent."""
    class Fake:
        answer = None
        error = None
        prompts = []

    def fake_call(prompt):
        Fake.prompts.append(prompt)
        if Fake.error:
            raise Fake.error
        return Fake.answer

    Fake.answer, Fake.error, Fake.prompts = good_answer(), None, []
    monkeypatch.setattr(service, "call_model", fake_call)
    return Fake


def ask(client):
    return client.post("/suggest/")


def count_templates():
    return db.session.execute(db.select(db.func.count(WorkoutTemplate.id))).scalar()


# ---------- login required (NFR-3) ----------

def test_pages_need_login(client):
    for response in (client.get("/suggest/"), client.post("/suggest/"), client.post("/suggest/save")):
        assert response.status_code == 302
        assert "/auth/login" in response.headers["Location"]


# ---------- what is sent (NFR-6) ----------

def test_page_lists_the_details_that_will_be_sent(client, model):
    sign_up(client)
    set_profile(client)
    html = client.get("/suggest/").data.decode()
    for text in ("Build muscle", "Intermediate", "180", "25", "Female", "never are"):
        assert text in html


def test_unset_optional_details_are_not_listed(client, model):
    sign_up(client)
    set_profile(client, body_weight="", age="", gender="")
    html = client.get("/suggest/").data.decode()
    assert "Body weight" not in html and "Age" not in html and "Gender" not in html


def test_prompt_has_profile_and_library_but_no_account_details(client, model):
    sign_up(client, "olivia", "strongpass1")
    set_profile(client)
    client.post("/exercises/new", data={
        "name": "Secret Custom Lift", "muscle_group": "Biceps", "equipment_type": "Dumbbell",
        "movement_type": "Isolation", "difficulty": "Beginner", "instructions": ""})
    ask(client)
    prompt = model.prompts[0]
    assert "Build muscle" in prompt and "Barbell Bench Press" in prompt
    assert "olivia" not in prompt and "strongpass1" not in prompt
    assert "Secret Custom Lift" not in prompt


# ---------- requesting a suggestion (FR-33) ----------

def test_profile_needs_goal_and_experience(client, model):
    sign_up(client)
    html = client.get("/suggest/").data.decode()
    assert "goal and experience level" in html.lower()
    assert "Suggest a workout</button>" not in html
    ask(client)
    assert model.prompts == []


def test_suggestion_lists_library_exercises_with_sets_and_reps(client, model):
    sign_up(client)
    set_profile(client)
    html = ask(client).data.decode()
    assert "Barbell Bench Press" in html and "3 × 8-12 reps" in html
    assert "Barbell Back Squat" in html and "4 × 6-8 reps" in html
    assert "Save as routine" in html


def test_nothing_is_saved_until_the_user_saves(client, model):
    sign_up(client)
    set_profile(client)
    before = count_templates()
    ask(client)
    assert count_templates() == before


# ---------- checking the answer ----------

def test_exercises_outside_the_library_are_dropped(client, model):
    sign_up(client)
    set_profile(client)
    client.post("/exercises/new", data={
        "name": "My Own Lift", "muscle_group": "Biceps", "equipment_type": "Dumbbell",
        "movement_type": "Isolation", "difficulty": "Beginner", "instructions": ""})
    custom = db.session.execute(db.select(Exercise.id).where(Exercise.name == "My Own Lift")).scalar_one()
    client.get("/suggest/")  # shows (and clears) the "Added My Own Lift" message
    model.answer["exercises"] += [
        {"exercise_id": custom, "target_sets": 3, "rep_min": 8, "rep_max": 12},
        {"exercise_id": 99999, "target_sets": 3, "rep_min": 8, "rep_max": 12},
    ]
    html = ask(client).data.decode()
    assert "My Own Lift" not in html and "Barbell Bench Press" in html


@pytest.mark.parametrize("bad", [
    {"target_sets": 0, "rep_min": 8, "rep_max": 12},
    {"target_sets": 21, "rep_min": 8, "rep_max": 12},
    {"target_sets": 3, "rep_min": 0, "rep_max": 12},
    {"target_sets": 3, "rep_min": 12, "rep_max": 8},
    {"target_sets": 3, "rep_min": 8, "rep_max": 101},
    {"target_sets": "lots", "rep_min": 8, "rep_max": 12},
    {"target_sets": 3, "rep_min": 8},
])
def test_items_with_bad_numbers_are_dropped(client, model, bad):
    sign_up(client)
    set_profile(client)
    model.answer["exercises"].append({"exercise_id": exercise_id("Deadlift"), **bad})
    html = ask(client).data.decode()
    assert "Deadlift" not in html and "Barbell Bench Press" in html


def test_repeated_exercise_is_listed_once(client, model):
    sign_up(client)
    set_profile(client)
    model.answer["exercises"].append(dict(model.answer["exercises"][0]))
    assert ask(client).data.decode().count("Barbell Bench Press") == 1


@pytest.mark.parametrize("answer", [
    {"exercises": []},
    {"exercises": [{"exercise_id": 1, "target_sets": 3, "rep_min": 8, "rep_max": 12}]},
    {"something": "else"},
    {"exercises": "not a list"},
    ["not", "a", "dict"],
])
def test_unusable_answer_shows_the_failure_message(client, model, answer):
    sign_up(client)
    set_profile(client)
    model.answer = answer
    response = ask(client)
    assert response.status_code == 200
    assert b"couldn&#39;t generate a suggestion" in response.data or b"couldn't generate a suggestion" in response.data
    assert b"Save as routine" not in response.data


def test_at_most_eight_exercises_are_kept(client, model):
    sign_up(client)
    set_profile(client)
    ids = db.session.execute(db.select(Exercise.id).where(Exercise.created_by.is_(None)).limit(12)).scalars().all()
    model.answer = {"exercises": [{"exercise_id": i, "target_sets": 3, "rep_min": 8, "rep_max": 12} for i in ids]}
    assert ask(client).data.decode().count("3 × 8-12 reps") == 8


# ---------- when the model is unavailable (FR-35, NFR-14) ----------

def test_unreachable_model_shows_message_and_the_app_keeps_working(client, model):
    sign_up(client)
    set_profile(client)
    model.error = SuggestionError("model unreachable")
    response = ask(client)
    assert response.status_code == 200
    html = response.data.decode()
    assert "Everything else in LiftLog still works" in html
    assert client.get("/dashboard").status_code == 200
    assert client.get("/templates/").status_code == 200


def test_page_shows_a_loading_indicator_script(client, model):
    sign_up(client)
    set_profile(client)
    html = client.get("/suggest/").data.decode()
    assert "js/suggest.js" in html and "up to 30 seconds" in html


# ---------- saving (FR-34) ----------

def save(client, plan):
    return client.post("/suggest/save", data={"plan": json.dumps(plan)})


def plan_from(model):
    return [{"exercise_id": e["exercise_id"], "target_sets": e["target_sets"],
             "rep_min": e["rep_min"], "rep_max": e["rep_max"]} for e in model.answer["exercises"]]


def test_save_makes_a_private_routine_with_the_exercises_in_order(client, model):
    sign_up(client)
    set_profile(client)
    response = save(client, plan_from(model))
    assert response.status_code == 302
    template = db.session.execute(db.select(WorkoutTemplate).where(WorkoutTemplate.user_id.is_not(None))).scalar_one()
    assert template.owner.username == "olivia"
    assert template.is_public is False
    assert template.name == "Suggested: Build muscle" and template.difficulty == "Intermediate"
    assert [i.exercise.name for i in template.items] == ["Barbell Bench Press", "Triceps Pushdown", "Barbell Back Squat"]
    assert [i.order_index for i in template.items] == [1, 2, 3]
    assert (template.items[2].target_sets, template.items[2].rep_range_min, template.items[2].rep_range_max) == (4, 6, 8)
    assert response.headers["Location"].endswith(f"/templates/{template.id}")


def test_saved_routine_can_be_started_as_a_workout(client, model):
    sign_up(client)
    set_profile(client)
    save(client, plan_from(model))
    template = db.session.execute(db.select(WorkoutTemplate).where(WorkoutTemplate.user_id.is_not(None))).scalar_one()
    response = client.post("/sessions/start", data={"template_id": template.id}, follow_redirects=True)
    assert b"Barbell Bench Press" in response.data


def test_full_flow_from_page_to_saved_routine(client, model):
    sign_up(client)
    set_profile(client)
    html = ask(client).data.decode()
    plan = json.loads(html.split('name="plan" value="')[1].split('"')[0].replace("&#34;", '"'))
    assert len(plan) == 3
    assert save(client, plan).status_code == 302
    assert count_templates() >= 1


@pytest.mark.parametrize("plan", [
    "not json",
    [],
    [{"exercise_id": 99999, "target_sets": 3, "rep_min": 8, "rep_max": 12}] * 3,
    [{"exercise_id": 1, "target_sets": 500, "rep_min": 8, "rep_max": 12}] * 3,
    {"a": "dict"},
    None,
])
def test_tampered_or_bad_plan_is_not_saved(client, model, plan):
    sign_up(client)
    set_profile(client)
    before = count_templates()
    data = {"plan": plan if isinstance(plan, str) else json.dumps(plan)}
    response = client.post("/suggest/save", data=data)
    assert response.status_code == 302 and "/suggest/" in response.headers["Location"]
    assert count_templates() == before


def test_save_refuses_another_users_custom_exercise(client, model):
    sign_up(client, "brendan")
    client.post("/exercises/new", data={
        "name": "Brendan Secret", "muscle_group": "Biceps", "equipment_type": "Dumbbell",
        "movement_type": "Isolation", "difficulty": "Beginner", "instructions": ""})
    secret = db.session.execute(db.select(Exercise.id).where(Exercise.name == "Brendan Secret")).scalar_one()
    client.post("/auth/logout")
    sign_up(client, "olivia")
    set_profile(client)
    plan = plan_from(model)[:2] + [{"exercise_id": secret, "target_sets": 3, "rep_min": 8, "rep_max": 12}]
    before = count_templates()
    save(client, plan)
    assert count_templates() == before


def test_save_goes_to_the_logged_in_user_only(client, model):
    sign_up(client, "olivia")
    set_profile(client)
    save(client, plan_from(model))
    client.post("/auth/logout")
    sign_up(client, "brendan")
    assert b"Suggested: Build muscle" not in client.get("/templates/").data


# ---------- call_model against a stand-in for OpenRouter (NFR-5, NFR-14, NFR-17) ----------

FAKE_KEY = "sk-or-v1-test-key-not-real"


@pytest.fixture
def openrouter(app):
    """A local web server that answers like OpenRouter. Set .state["reply"], ["delay"] or ["status"]."""
    state = {"reply": None, "delay": 0, "status": 200, "requests": []}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers["Content-Length"])
            raw = self.rfile.read(length)
            state["requests"].append({"path": self.path, "auth": self.headers.get("Authorization"),
                                      "raw": raw.decode(), "body": json.loads(raw)})
            time.sleep(state["delay"])
            body = json.dumps(state["reply"]).encode()
            self.send_response(state["status"])
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    app.config["AI_BASE_URL"] = f"http://127.0.0.1:{server.server_port}/api/v1"
    app.config["AI_API_KEY"] = FAKE_KEY
    app.config["AI_TIMEOUT"] = 1
    yield type("OpenRouter", (), {"state": state})
    server.shutdown()


def chat_reply(content):
    return {"choices": [{"message": {"role": "assistant", "content": content}}]}


def test_call_model_sends_prompt_model_schema_and_key_in_the_header(app, openrouter):
    openrouter.state["reply"] = chat_reply(json.dumps(good_answer()))
    with app.app_context():
        assert service.call_model("hello") == good_answer()
    request = openrouter.state["requests"][0]
    assert request["path"] == "/api/v1/chat/completions"
    assert request["auth"] == "Bearer " + FAKE_KEY
    body = request["body"]
    assert body["model"] == app.config["AI_MODEL"]
    assert body["messages"] == [{"role": "user", "content": "hello"}]
    assert body["response_format"]["type"] == "json_schema"
    assert body["response_format"]["json_schema"]["schema"] == service.RESPONSE_SCHEMA
    assert body["response_format"]["json_schema"]["strict"] is True


def test_key_is_never_put_in_the_request_body(app, openrouter, client):
    openrouter.state["reply"] = chat_reply(json.dumps(good_answer()))
    sign_up(client)
    set_profile(client)
    client.post("/suggest/")
    assert openrouter.state["requests"], "the model was not called"
    assert all(FAKE_KEY not in r["raw"] for r in openrouter.state["requests"])


def test_key_never_appears_on_the_suggestion_pages(app, openrouter, client):
    openrouter.state["reply"] = chat_reply(json.dumps(good_answer()))
    sign_up(client)
    set_profile(client)
    for response in (client.get("/suggest/"), client.post("/suggest/")):
        assert FAKE_KEY not in response.data.decode()


@pytest.mark.parametrize("reply", [
    chat_reply("this is not json"),
    chat_reply(None),
    {"choices": []},
    {"no": "choices"},
    {"choices": [{"no": "message"}]},
    "just a string",
])
def test_call_model_unusable_replies_raise(app, openrouter, reply):
    openrouter.state["reply"] = reply
    with app.app_context(), pytest.raises(SuggestionError):
        service.call_model("hello")


@pytest.mark.parametrize("status", [401, 402, 429, 500])
def test_call_model_http_errors_raise_without_leaking_the_key(app, openrouter, status):
    openrouter.state["status"] = status
    openrouter.state["reply"] = {"error": {"message": "nope"}}
    with app.app_context(), pytest.raises(SuggestionError) as caught:
        service.call_model("hello")
    assert FAKE_KEY not in str(caught.value)


def test_call_model_gives_up_after_the_timeout(app, openrouter):
    openrouter.state["delay"] = 2
    openrouter.state["reply"] = chat_reply(json.dumps(good_answer()))
    app.config["AI_TIMEOUT"] = 0.3
    started = time.monotonic()
    with app.app_context(), pytest.raises(SuggestionError):
        service.call_model("hello")
    assert time.monotonic() - started < 1.5


def test_call_model_nothing_listening_raises(app):
    app.config["AI_BASE_URL"] = "http://127.0.0.1:1/api/v1"
    app.config["AI_API_KEY"] = FAKE_KEY
    with app.app_context(), pytest.raises(SuggestionError):
        service.call_model("hello")


def test_no_key_means_no_request_and_the_failure_message(app, openrouter, client):
    app.config["AI_API_KEY"] = None
    openrouter.state["reply"] = chat_reply(json.dumps(good_answer()))
    with app.app_context(), pytest.raises(SuggestionError):
        service.call_model("hello")
    sign_up(client)
    set_profile(client)
    html = client.post("/suggest/").data.decode()
    assert "generate a suggestion" in html
    assert openrouter.state["requests"] == []


def test_default_settings_use_a_small_cheap_model_and_no_key_in_tests(app):
    from app.config import Config
    assert Config.AI_BASE_URL == "https://openrouter.ai/api/v1"
    assert Config.AI_MODEL == "meta-llama/llama-3.1-8b-instruct"
    assert Config.AI_TIMEOUT == 30
    # The test settings never carry a key and never point at the real service.
    assert app.config["AI_API_KEY"] is None
    assert "openrouter.ai" not in app.config["AI_BASE_URL"]


def test_the_key_is_not_in_the_repository_files():
    import pathlib
    import re
    root = pathlib.Path(__file__).resolve().parent.parent
    looks_like_a_key = re.compile(r"sk-or-v1-[0-9a-f]{32,}")
    for path in list(root.glob("app/**/*.py")) + list(root.glob("tests/*.py")) + [root / "README.md", root / ".env.example"]:
        assert not looks_like_a_key.search(path.read_text(encoding="utf-8")), f"a real-looking key is in {path.name}"
