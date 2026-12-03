# Progress Report, Increment 3, Group 9 (draft)

Paste each section into "Progress Report Template.docx" (docs/templates). Keep the template's font, size, margins and spacing, and remove all italic instruction text.
Text in [BRACKETS] is a note for us or something only a team member can fill in. Facts below come from the repository on December 2, 2026 (main after PR #39).

---

## Team Members

| Name | FSU ID | GitHub ID |
|---|---|---|
| Olivia Anderson | ola23 | olivialanderson |
| Brendan Boedy | BSB23A | brendanboedy |
| Gabriel Valladares-Ruiz | gav22a | GabeValla |
| Jorge Fraile | jf23a | Jfraile05 |
| William Brandon | wmb22e | TheFunnyPastry |

---

## Project Title and Description

LiftLog is a free web application for people who lift weights. Users create an account, build reusable workout routines from a library of predefined and custom exercises, and log every set (weight and reps) as they train. LiftLog keeps the plan (the routine) separate from what was actually done (the workout), so past records never change when a plan is edited. Finished workouts form a private history, with charts of progress on each exercise. Users can also make a routine public so others can copy it, and ask a free language model running on their own computer to suggest a workout. The app is written in Python with Flask and uses SQLite by default (MySQL is the proposed target database).

---

## Accomplishments and overall project status during this increment

### What was added

1. **AI workout suggestion (FR-33 to FR-35, UC-18, UC-19).** A user with a goal and experience level on their profile can ask for a suggested workout. A free language model that runs on the same computer (Ollama, default llama3.2) builds it, so there is no API key and no cost. The page lists exactly which profile details are sent (never the username, password, history or custom exercises). The answer is checked: only predefined library exercises are kept, repeats and out-of-range numbers are dropped, and at least 3 valid exercises are needed. The user can save it as a private routine. If the model is off, slower than 30 seconds or gives a bad answer, the page says so and the rest of the app keeps working. 44 automated tests; also tried with a real model (7 to 15 seconds for a result).
2. **Delete account (FR-6, UC-5).** A user can permanently delete their account from the profile page after re-entering their password. It removes their workouts, sets, routines and custom exercises, and logs them out. Other users' data and the predefined exercises are untouched. 8 automated tests.
3. **Suggested next set (FR-37, UC-30).** While logging a workout, each exercise the user has done before shows a suggested weight and reps with a one-line reason, for example "Suggested: 137.5 lb × 8 reps. Every set at 135 lb reached 12 reps." It uses double progression from the user's own last workout, with the jump size set by the exercise type and the user's experience level, and the default rep range set by the user's goal. 21 automated tests.
4. **Personal records (FR-38).** A PR badge appears next to a set that beats the user's heaviest weight or best estimated one-rep max, in the active workout and in finished workouts (a finished workout keeps the records it had on its date). The progress page shows a Personal records card. 13 automated tests.
5. **Rest timer (FR-39).** A bar on the workout page starts after each logged set, counts up, and signals when a chosen target (1:00 to 3:00) is reached. It can be skipped and survives a page reload. It is browser JavaScript, so it was checked by hand, not by pytest.
6. **Download workout history (FR-40, UC-31).** A button on the history page downloads every set from the user's finished workouts as a CSV file that opens in Excel or Google Sheets, one row per set, oldest first. Only the user's own workouts are included, and typed text that a spreadsheet would run as a formula is written as plain text. 17 automated tests.
7. **Automated tests on every pull request (NFR-16).** A GitHub Actions workflow runs the full test suite on Python 3.11 and 3.13 for every pull request and push to main. Both jobs passed on PR #34, #35, #36 and #37.

### Where the project stands

- **Tests:** 294 automated tests in 18 files, all passing (191 at the end of Increment 2).
- **Requirements:** RD v0.6 has 40 functional requirements, and all 40 are built and tested or checked.
- **Use cases:** all 31 are built.
- **Compared with the proposal:** everything in the proposal is working: accounts, exercise library, routines, ready-made and public routines, workout logging, history, progress charts, and the AI workout suggestion. One change from the proposal: it uses a free local model instead of a paid Claude or OpenAI API.
- **Pull requests this increment:** #34 (account deletion, next-set suggestion, personal records, rest timer, CI), #35 (a requirement label fix), #37 (AI workout suggestion) and #39 (CSV download, closes issue #38).

---

## Challenges, changes in the plan and scope of the project and things that went wrong during this increment

### Challenges and how we handled them

- **Deleting an account on SQLite.** The default test and development database does not enforce foreign keys, so database-level "delete with the owner" rules do not run there. We delete the user's custom exercises in the code, in the right order, and test that nothing is left behind, so it behaves the same on SQLite and MySQL.
- **What counts as a personal record.** A simple "heaviest set ever" flags every set in a new user's first workout, and flags old workouts again whenever someone enters a backdated one. We decided that the first time an exercise is done is never flagged, that bodyweight sets are never flagged, and that a finished workout is compared only with workouts before it. Each rule has a test.
- **Suggestions without an outside service.** The next-set suggestion follows a fixed training rule, so it needs no model, no API key and costs nothing.
- **Not trusting the model's answer.** A language model can return exercises that do not exist or numbers that make no sense. The AI suggestion treats its answer like any other user input: library exercises only, no repeats, numbers inside the same limits as the forms, and a second check when saving, with tests for each case.
- **Waiting for a model.** A local model takes 7 to 15 seconds, so the page shows a working message, gives up after 30 seconds, and shows a clear message instead of an error. The tests use a fake model and a small local test server, so they never need Ollama installed.

### Changes to the plan and scope

- **AI workout suggestion uses a free local model, not a paid API.** The proposal named the Claude or OpenAI API. We chose a free open model run locally with Ollama so that no API key is needed, nothing costs money (NFR-17) and no profile detail leaves the user's computer (NFR-6). The trade-off: whoever uses the feature (or hosts the demo) must have Ollama installed with the model downloaded, and a small model gives valid but modest workouts. [Team: confirm this is how we want to describe the decision.]
- Four new requirements (FR-37, FR-38, FR-39, FR-40) and two new use cases (UC-30, UC-31) were added to the RD.

### Things that went wrong

- **A requirement was mislabelled.** The next-set suggestion was first labelled FR-33 in the code, but FR-33 in the RD is the AI generator. We found this while updating the RD, gave the feature its own ID (FR-37) and fixed the labels in PR #35.
- **A CI warning.** The first run of the new test workflow warned that two GitHub actions used a deprecated Node.js version. We updated both before merging.
- **No independent code review.** PR #34, #35, #37 and #39 were merged by the person who opened them, with no review recorded on GitHub. [Team: add any review that happened elsewhere, or say that this is a known gap.]
- **Not yet checked:** the new rest timer, PR badge, suggestion box and the Suggest a workout page at 375 px wide; the AI failure message with Ollama stopped, by hand (the tests cover it); query counts re-measured with 200 past workouts; account deletion tried by hand in a browser (it is covered by automated tests only).

---

## Team Member Contribution for this increment

[Only Jorge's and Olivia's work is visible on GitHub for this increment. Everyone else: write your own lines. Do not leave a deliverable blank if you worked on it.]

### Olivia Anderson
- Progress report: added the CSV download to the accomplishments, status, challenges and stakeholder sections. [Add anything else you write or edit.]
- Requirements and design document: v0.6 changes for FR-40 and the new use case UC-31 (Download Workout History). [Add anything else, e.g. turning the drafts into the final v0.6 .docx.]
- Implementation and testing document: v3.0 changes for tests/test_export.py, the test result (294 passed), the manual check of the download, the CSV safety review and PR #39. [Add anything else.]
- Source code (issue #38, PR #39):
  - CSV download of workout history (FR-40): `app/workout_sessions/export.py` (builds the file and makes typed text safe for spreadsheets), the `export_csv` route in `app/workout_sessions/routes.py`, the download button on `app/templates/workout_sessions/history.html`, and `tests/test_export.py` (17 tests).
  - Ran the full test suite on Windows before merging (294 passed).
- Video or presentation: [fill in]
- AI assistance: the FR-40 code, tests and these document changes were drafted with Claude (Anthropic); Olivia created the issue, applied and ran the tests, tried it, committed, opened and merged the PR. [Keep or reword for the team's disclosure.]

### Brendan Boedy
- Progress report: [fill in]
- Requirements and design document: [fill in]
- Implementation and testing document: [fill in]
- Source code: [fill in]
- Video or presentation: [fill in]

### Gabriel Valladares-Ruiz
- Progress report: [fill in]
- Requirements and design document: [fill in]
- Implementation and testing document: [fill in]
- Source code: [fill in]
- Video or presentation: [fill in]

### Jorge Fraile
- Progress report: [confirm which sections you wrote or edited]
- Requirements and design document: v0.6 changes for FR-6, FR-37, FR-38, FR-39, UC-5 and UC-30, NFR-13 and NFR-16 updates. [Confirm which parts you reviewed or wrote.]
- Implementation and testing document: v3.0 changes for the new tests, results, manual checks and pull request table. [Confirm which parts you reviewed or wrote.]
- Source code (PR #34, #35 and #37):
  - Account deletion: `app/profile/routes.py` (delete route), `DeleteAccountForm` in `app/profile/forms.py`, `app/templates/profile/delete.html`, link on the profile page, `tests/test_delete_account.py`.
  - Suggested next set: `app/workout_sessions/suggestions.py`, the suggestion box in `active.html`, `tests/test_suggestions.py`.
  - Personal records: `app/progress/records.py`, PR badges in the active and detail workout pages, the records card on the progress page, `tests/test_records.py`.
  - Rest timer: `app/static/js/rest-timer.js`, the timer bar in `active.html`, its styles in `style.css`.
  - AI workout suggestion (PR #37): `app/ai_suggestions/` (routes and the service that builds the request and checks the answer), `app/templates/ai_suggestions/suggest.html`, `app/static/js/suggest.js`, settings in `app/config.py`, README and `.env.example`, `tests/test_ai_suggestions.py`.
  - CI: `.github/workflows/tests.yml`.
  - README project layout notes, and the requirement label fix in PR #35.
- Video or presentation: [fill in]

### William Brandon
- Progress report: [fill in]
- Requirements and design document: [fill in]
- Implementation and testing document: [fill in]
- Source code: [fill in]
- Video or presentation: [fill in]

---

## Plans for the next increment

This is the third and final increment, so there is no next increment. Work that is not built and could follow: a better or larger model for the AI suggestion and a plan for hosting it, a kilogram and pound setting, database rules for positions and set numbers (NFR-11), testing against a real MySQL server, and hosting the app for the demonstration. [Edit to match what the team decides.]

---

## Stakeholder Communication

Subject: LiftLog update: a workout builder, smarter sets, and your data in your hands

Hello,

Here is where LiftLog stands. The app now covers the full cycle of strength training: build a routine, log every set, review your history, and watch your numbers climb. This release adds the tools we were most excited about.

**A workout builder.** Not sure where to start? Tell LiftLog your goal and experience level and it suggests a full workout, with sets and rep ranges, picked from our exercise library. Save it as a routine and edit it however you like. It runs on a free model on your own computer, so nothing about you is sent to an outside company and there is no cost. It also only shows exercises that really exist in our library, so you will not get a made-up lift.

**A suggested next set.** When you start an exercise you have done before, LiftLog suggests a weight and rep target based on your last session, with a one-line reason. Hit the top of your rep range on every set and it suggests adding weight. Come up short and it suggests holding the weight and building reps. It follows the double progression approach many coaches use.

**Personal records.** Beat your heaviest weight or your estimated one-rep max and the set gets a PR badge. Your progress page shows your current bests with dates.

**A rest timer.** After you log a set, a timer starts counting. Pick a target between one and three minutes and it tells you when you are ready for the next set.

**Your history, yours to keep.** One click on the history page downloads every set you have logged as a spreadsheet file, ready for Excel or Google Sheets.

**Account deletion.** You can delete your account and all your data at any time, after confirming your password.

We also added automatic testing, so every change is checked by a computer before it reaches the live app. Today 294 checks pass.

Two honest notes. First, the workout builder uses a small model that has to be installed on the computer running the app. Small models give sensible but modest workouts, and building the app around a free model means a bit of setup. We chose that over a paid service on purpose, and a larger model is a one-line change if we want better results. Second, while writing up this release we caught a feature filed under the wrong name in our own plan. It was a labeling mistake with no effect on how the app works, and we fixed it right away. Small slips like that are normal in software, and the point is to find them early.

Next, we are checking the new screens on small phones, since most people log sets standing in the gym, and confirming the app stays fast for users with hundreds of workouts.

Thank you for the feedback so far. It shaped every one of these features.

Best,
[Name]
LiftLog team

---

## Link to video

[Paste the Increment 3 YouTube link here. The Increment 2 video was https://youtu.be/2sHVNu1mmiI. The video should show the AI workout suggestion, account deletion, the suggested next set, personal records, the rest timer and the CSV download.]
