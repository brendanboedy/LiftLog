# LiftLog
A web application designed for the fitness community and those wishing to join. Get started by creating new workouts, tracking your progress, and having fun!

## Running LiftLog on your computer

LiftLog is a Python + Flask web app. Run these steps from the `LiftLog` folder. They work on Windows (PowerShell, e.g. the VS Code terminal)
and on Mac/Linux (Terminal); where a command differs, both versions are shown.

**You need:** Git and Python 3.11 or newer (`python --version` should print a version;
on Mac/Linux use `python3 --version`).

1. **Create a virtual environment** (a private folder for this project's packages), once:
   ```
   python -m venv venv
   ```
   (Mac/Linux: `python3 -m venv venv`)
2. **Turn it on** (every time you open a new terminal):
   ```
   venv\Scripts\Activate.ps1
   ```
   Success: the prompt starts with `(venv)`. If PowerShell says running scripts is disabled, run
   `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, answer `Y`, and try again.
   (Mac/Linux: `source venv/bin/activate`)
3. **Install the packages**, once (and again whenever `requirements.txt` changes):
   ```
   pip install -r requirements.txt
   ```
4. **Create your settings file**, once:
   ```
   copy .env.example .env
   ```
   (Mac/Linux: `cp .env.example .env`)
   Then open `.env` and replace `SECRET_KEY` with the output of
   `python -c "import secrets; print(secrets.token_hex(32))"`.
   `.env` is ignored by git, so never commit it.
5. **Create the database tables** (once, and again whenever someone adds a migration):
   ```
   flask --app run db upgrade
   ```
   Success: it ends with lines like `Running upgrade  -> xxxx, Create users table`.
6. **Start the app:**
   ```
   python run.py
   ```
   Before the first run (and whenever `app/exercises/seed_data.py` changes), load the
   predefined exercises:
   ```
   flask --app run seed-exercises
   ```
   Success: it prints `Predefined exercises: N added, N updated.` Running it again is safe.

   Then load the ready-made workout templates (and again whenever
   `app/workout_templates/seed_data.py` changes):
   ```
   flask --app run seed-templates
   ```
   Success: it prints `Predefined templates: N added, N updated.`

   Open http://127.0.0.1:5000 . You should see "Welcome to LiftLog".
   http://127.0.0.1:5000/health should show `{"database": "ok", "status": "ok"}`. Press `Ctrl+C` to stop.
   On a Mac, type `127.0.0.1` exactly as written, not `localhost`: macOS's AirPlay service uses port 5000 on `localhost` and answers "403 Forbidden". If you still get a 403, start the app on another port with `flask --app run run --port 5001` and open that port instead.
7. **Run the tests:**
   ```
   pytest
   ```
   Success: every test passes.

### AI workout suggestions (optional)

"Suggest a workout" (on the Routines page) asks a small, cheap language model on
[OpenRouter](https://openrouter.ai) to build a workout from your profile. It needs an OpenRouter key. Without
one the rest of LiftLog works as normal and the suggestion page says it couldn't make a suggestion.

1. Make an account at openrouter.ai and create an API key. A few dollars of credit is plenty: one suggestion
   costs a fraction of a cent.
2. Put the key in your `.env` file (never commit it, and never paste it into an issue or chat):
   ```
   OPENROUTER_API_KEY=your-key-here
   ```
3. Restart the app, then open **Routines > Suggest a workout**. Your profile needs a goal and an experience level.

Only the profile details listed on that page, plus the list of predefined exercises, are sent to OpenRouter.
The default model is `meta-llama/llama-3.1-8b-instruct`; set `AI_MODEL` in `.env` to use another one.
The tests never call the service.

### Database

By default the app uses a SQLite file (`instance/liftlog.db`), so nothing else needs installing.
The project plan is to use **MySQL**: install MySQL, create a database and user, then set
`DATABASE_URL` in `.env` (see the example in `.env.example`). No code changes are needed.

### Changing the database tables (migrations)

Tables are defined as Python classes in `app/models.py`. After you add or change a model:
```
flask --app run db migrate -m "Describe the change"
flask --app run db upgrade
```
The first command writes a new file in `migrations/versions/`. Read it, then commit it with your
code so teammates get the same change when they run `flask --app run db upgrade`.

## Project layout

```
app/
  __init__.py      builds the app (create_app)
  config.py        settings, read from .env
  extensions.py    database, login manager, password hashing, CSRF protection
  models.py        database tables (User, Exercise, workout templates, sessions and sets)
  main/            general pages (home, dashboard, /health)
  auth/            register, log in, log out
  profile/         profile details, changing your password, deleting your account
  exercises/       exercise library: browse, search, custom exercises, seed data
  workout_templates/  workout templates: create, add/reorder exercises, edit, delete
  workout_sessions/   workouts: start from a template, log sets, finish, history, suggested next set, rest timer
  ai_suggestions/  "Suggest a workout": asks a small model on OpenRouter for a workout and saves it as a routine
  progress/        progress chart for each exercise (heaviest weight and volume) and personal records
  templates/       HTML pages (base.html is the shared layout)
  static/          CSS, JavaScript and images
migrations/        database table changes (made by Flask-Migrate)
tests/             automated tests (run with pytest)
docs/              RD and IT documents, diagrams, demo video links and blank course templates
run.py             starts the app
```
Each new feature (login, exercises, workout templates, sessions...) gets its own folder in `app/`, like `app/main/`.
