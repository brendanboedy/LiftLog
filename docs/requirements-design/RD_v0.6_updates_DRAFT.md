# RD v0.6 updates (draft for the team)

Changes to make to LiftLog_RD_v0.5.docx to produce v0.6 (Increment 3, due Fri Dec 4, 2026).
Source: the code on main after PR #37 (commit 3a08fcb, AI workout suggestions) and PR #39 (commit f4e377e, CSV download of workout history). Automated tests: 294 passing (191 at Increment 2, 233 before PR #37, 277 before PR #39). CI passes on Python 3.11 and 3.13.

Wording below is written to paste into the document. Text in [BRACKETS] is a note for us or a team decision, not document text.

---

## 0. Title block and notes

- Version line: "Version 0.6, Increment 3 (for team review)".
- Replace the "DRAFT NOTES FOR THE TEAM" block with notes for this version, then delete the block before submission. Suggested content:
  - v0.6 describes the code on main as of PR #34.
  - New in Increment 3: account deletion, AI workout suggestions with a free local model, next-set suggestions, personal records, rest timer, automated tests on every pull request.
  - Each use case has a Status row. "Built" means the feature is on main and covered by automated tests. [All use cases are now built; delete this note about "Planned" if nothing is left planned.]
  - Items highlighted in yellow still need a team decision.
- In the "Inc." column, the asterisks are removed from FR-6 and FR-33 to FR-35. If nothing else is unbuilt, delete the sentence about asterisks in the requirements intro.

---

## 1. Overview (Section 1)

Replace the sentence "For users who are unsure where to start, LiftLog uses generative AI to suggest a workout based on information the user provides about themselves and their fitness level." with:

"For users who are unsure where to start, LiftLog uses a free language model that runs on the user's own computer to suggest a workout based on their goal and fitness level, which they can save as a routine. During a workout, LiftLog also suggests what weight and reps to try next for each exercise."

Add one sentence to the second paragraph after "...progress on each exercise over time.":

"LiftLog marks personal records, and shows a rest timer during a workout."

---

## 2. Functional requirements (Section 2)

### 2.1 User accounts: change FR-6

| ID | Requirement | Priority | Inc. |
|---|---|---|---|
| FR-6 | The system shall allow a user to permanently delete their account after re-entering their password. This also deletes all of the user's custom exercises, workout templates, sessions and set entries, and logs the user out. Decision: the password is asked for again so that someone who finds a logged-in browser cannot delete the account. | Low | 3 |

(Remove the asterisk from the Inc. column.)

### 2.4 Workout sessions: add FR-37 and FR-39

| ID | Requirement | Priority | Inc. |
|---|---|---|---|
| FR-37 | While a workout is in progress, the system shall suggest a weight and a number of reps for each exercise the user has done before, based on the user's most recent completed workout that included it, and shall show a short reason. The suggestion follows double progression: if every set at the heaviest weight reached the top of the rep range, it suggests adding weight and starting at the bottom of the range; if a set fell below the bottom of the range, it suggests the same weight and the bottom of the range; otherwise it suggests the same weight and one more rep. Lighter warm-up sets are ignored. Bodyweight exercises (0 lb) only get a rep suggestion. The rep range comes from the routine, or from the user's goal (FR-4) for an exercise added during the workout. Decision: the weight added is 2.5 lb for isolation exercises and dumbbell, kettlebell or band exercises, 10 lb for barbell and machine exercises for the legs and glutes, and 5 lb otherwise; users with the Advanced experience level get half of that (at least 2.5 lb); new weights are rounded to the nearest 2.5 lb. The suggestion is worked out from the user's own history each time and is not saved. | Medium | 3 |
| FR-39 | The system shall show a rest timer on the active workout page. It starts when a set is logged, counts up, and signals when a target time chosen by the user (1:00, 1:30, 2:00 or 3:00; 1:30 by default) is reached. The user can skip it. Decision: the timer runs in the browser only; nothing is stored on the server. | Low | 3 |

[FR-37 is a rule-based feature and does not use the language model. It is separate from FR-33 to FR-35 in Section 2.6.]

### 2.5 History and progress: add FR-38 and FR-40

| ID | Requirement | Priority | Inc. |
|---|---|---|---|
| FR-38 | The system shall mark a set as a personal record when it has a heavier weight, or a higher estimated one-rep max, than every earlier set of the same exercise in the user's completed workouts. The estimated one-rep max is weight × (1 + reps / 30), or just the weight for a single rep. Records shall be marked next to the set in the active workout and in completed workouts, where a finished workout shows the records it had on its own date. The progress page shall show the user's current heaviest weight and best estimated one-rep max for the chosen exercise, with their dates. Decision: the first time a user does an exercise, and bodyweight sets (0 lb), are never marked. | Medium | 3 |
| FR-40 | The system shall let a user download every set from their completed workouts as a CSV file, oldest first, with one row per set: date, workout name, exercise, muscle group, set number, weight (lb), reps, set notes, duration, energy rating and workout notes. Only the user's own completed workouts shall be included. Decision: text the user typed that a spreadsheet would treat as a formula (starting with =, +, - or @) is written with a leading apostrophe so it opens as plain text. | Low | 3 |

### 2.6 AI workout suggestions: change FR-33, FR-34, FR-35 (now built)

| ID | Requirement | Priority | Inc. |
|---|---|---|---|
| FR-33 | The system shall allow a user to request a suggested workout generated by a language model, based on the user's goal type, experience level, body weight, age and gender. The user must have set a goal and an experience level; the other details are sent only if filled in. The suggestion shall list between 3 and 8 exercises from LiftLog's predefined exercise library, each with target sets and a rep range. Decision: the language model is a free one that runs on the same computer as the app (Ollama, default model llama3.2), so no API key or payment is needed. Anything in the model's answer that is not a predefined exercise, is a repeat, or has numbers outside the limits in FR-36 is discarded; if fewer than 3 valid exercises remain, the suggestion counts as failed (FR-35). Nothing is saved until the user chooses to (FR-34). | Medium | 3 |
| FR-34 | The system shall allow a user to save a suggested workout as one of their own workout templates, which is private and which they can then edit and start like any other template. The saved plan is checked again on the server before it is saved. | Medium | 3 |
| FR-35 | If the language model is unavailable, does not answer within 30 seconds, or returns an unusable response, the system shall tell the user that a suggestion could not be generated, and all other features shall continue to work. | Medium | 3 |

(Remove the asterisks and the [TEAM DECISION] note from FR-33.)

[FR-37 (next-set suggestion) is a separate, rule-based feature that does not use the language model.]

### Design rationale: add a paragraph

"FR-33 limits suggestions to predefined library exercises so that a saved suggestion (FR-34) links to real exercise records and its progress can be tracked like any other workout. The model runs on the user's own computer, so no profile detail leaves it. FR-37 uses a fixed rule and the user's own last workout, so it needs no model at all. FR-38 compares each set only with the same user's earlier completed workouts, so no one else's data is used (NFR-2). FR-40 gives users a copy of their own data in an open format; because the file is meant to be opened in a spreadsheet, text the user typed is written so it can never run as a formula there."

---

## 3. Non-functional requirements (Section 3)

### NFR-13 (Performance): replace the Status text

"Status: the workout page and the history page do not run extra database queries for each past workout (#26, #28). The suggestions (FR-37) and records (FR-38) added in Increment 3 each run a fixed number of small queries per page, not one per past workout, and the query-count tests still pass. [Re-measure with 200 past workouts before submitting and put the new numbers here; the Increment 2 numbers were 18 queries for the workout page and 5 for the history page.]"

### NFR-16 (Maintainability): replace the text

"The repository README shall contain setup steps that let a team member run the system locally. Every change to the main branch shall come through a pull request linked to a GitHub issue, and the automated tests shall run on every pull request through GitHub Actions (Python 3.11 and 3.13). Status: met since PR #34."

### NFR-6, NFR-14, NFR-17 (now met by the AI suggestion)

- NFR-6: add "Status: met. The page lists the exact details that will be sent before the user asks, and the request contains only those details and the list of predefined exercises, never the username, password, workout history or custom exercises. Because the model runs on the user's own computer, the details do not leave it." (Change "an outside AI service" in the section intro to "a language model".)
- NFR-14: add "Status: met. The page shows a working message while waiting and the request gives up after 30 seconds, then shows the FR-35 message."
- NFR-17: replace the [TEAM DECISION] with "Decision: the language model is a free open model run locally with Ollama, so no paid service is used."
- NFR-5: change "AI API keys" to say no key is needed for the current model; the sentence can stay for any future key.

### NFR-7 (Usability on a phone)

No text change. [Check the new rest timer bar and the suggestion box at 375 px wide before submission; I only checked them on a desktop browser.]

---

## 4. Use cases (Section 4)

### Use case table

- UC-4 relationships: no change (still "Extended by UC-5").
- UC-23 Requirements column: "FR-24, FR-25, FR-36, FR-38, FR-39".
- UC-27 Requirements column: "FR-30, FR-38".
- UC-29 Requirements column: "FR-32, FR-38".
- UC-18 and UC-19 rows: no change to the table (Requirements FR-33, FR-35, FR-34).
- Actors list: change "AI Service: the external generative AI service that produces workout suggestions (secondary actor)" to "AI Service: the language model running on the user's computer that produces workout suggestions (secondary actor)".
- Add a row:

| ID | Use case | Actor | Requirements | Relationships |
|---|---|---|---|---|
| UC-30 | See Suggested Next Set | User | FR-37 | Extends UC-23 |
| UC-31 | Download Workout History | User | FR-40 | Extends UC-26 |

- Intro paragraph under Figure 1: change "(unchanged since Increment 1)" in the figure caption to "(updated in Increment 3 with UC-30 and UC-31)" and add UC-30 and UC-31 to the .drawio file (see Section 6).

### UC-5: Delete Account (replace the description)

- Requirements: FR-6, NFR-2, NFR-3
- Preconditions: The user is logged in.
- Main flow:
  1. The user opens My profile and clicks Delete my account.
  2. The system explains that the account, workouts, routines and custom exercises will be deleted for good, and asks for the user's password.
  3. The user enters their password and clicks Delete my account.
  4. The system checks the password, deletes the user's workouts and sets, routines and custom exercises, then the account, and logs the user out.
  5. The system shows the home page with "Your account and all of its data were deleted."
- Alternative flows:
  - 3a. The password is wrong or empty: the system shows "That password is incorrect." (or asks for the password) and deletes nothing.
  - 3b. The user clicks Keep my account: nothing is deleted.
  - Not logged in: the system sends the visitor to the Log in page.
- Postconditions: The account and its data no longer exist, and the username can be registered again. Other users' data, and the predefined exercises and routines, are not affected.
- Status: Built (Increment 3)

### UC-23: Log Set (add to the main flow and postconditions)

- Add to step 1, after the "Last time" sentence: "If the user has done the exercise before, the system also shows a suggested weight and reps with a short reason (UC-30)."
- Add to step 4: "If the new set is a personal record, a PR badge appears next to its weight (FR-38). The rest timer starts at the bottom of the page and counts up to the target the user chose; the user can change the target or click Skip (FR-39)."
- Add an alternative flow: "4a. The browser does not support vibration or the page is in another tab: the timer still counts, and only the vibration signal is skipped."
- Status line: "Built (Increment 2). Suggestion, PR badge and rest timer added in Increment 3."

### UC-27: View Session Details (add to the main flow)

- Add step 4: "Sets that were a personal record on the date of the workout carry a PR badge. Later workouts do not remove it."

### UC-29: View Exercise Progress (add to the main flow)

- Add after step 4: "The system also shows a Personal records card with the heaviest weight and the best estimated one-rep max, each with its date."
- Alternative flow: "4b. The user has only bodyweight sets for the exercise: no records card is shown."

### UC-30: See Suggested Next Set (new)

- Actor: User
- Requirements: FR-37, NFR-2
- Preconditions: The user has a workout in progress (extends UC-23) and has finished at least one earlier workout that included the exercise.
- Main flow:
  1. The user opens the workout page.
  2. For each exercise with history, the system finds the user's most recent completed workout that included it and looks at the sets at the heaviest weight.
  3. The system works out a target: more weight if every one of those sets reached the top of the rep range, otherwise the same weight with one more rep (or the bottom of the range if a set fell short).
  4. The system shows "Suggested: <weight> lb × <reps> reps" and a one-line reason under the exercise.
- Alternative flows:
  - 2a. The exercise has no history: no suggestion is shown.
  - 2b. The previous workout was only bodyweight sets: the system suggests one more rep and no weight.
  - 3a. The exercise was added during the workout and has no plan: the rep range comes from the user's goal (Get stronger 3 to 6, Build muscle 8 to 12, Lose fat 10 to 15, Improve endurance 12 to 20, General fitness or no goal 8 to 12).
- Postconditions: None (nothing is saved). The weight and reps boxes still start with the last numbers entered, as in UC-23.
- Status: Built (Increment 3)

### UC-31: Download Workout History (new)

- Actor: User
- Requirements: FR-40, NFR-2, NFR-3
- Preconditions: The user is logged in and is on the Workout history page (extends UC-26) with at least one completed workout.
- Main flow:
  1. The user clicks "Download my workouts (CSV)".
  2. The system collects every set from the user's completed workouts, oldest workout first, with exercises in workout order and sets in set order.
  3. The system sends a file named liftlog-workouts-<today's date>.csv with a header row and one row per set.
  4. The browser saves the file, which the user can open in Excel or Google Sheets.
- Alternative flows:
  - 1a. The user has no completed workouts: the button is not shown.
  - 2a. A workout is still in progress: it is left out until it is finished.
  - 2b. An exercise used in a workout has since been archived: its sets are still included (FR-13).
  - 3a. A workout name or note starts with =, +, - or @: it is written with a leading apostrophe so a spreadsheet shows it as text and does not run it as a formula.
- Postconditions: None (nothing is changed in the database).
- Status: Built (Increment 3)

### UC-18: Get AI Workout Suggestion (replace the description)

- Actor: User, AI Service
- Requirements: FR-33, FR-35, NFR-6, NFR-14, NFR-3
- Preconditions: The user is logged in and has set a goal and an experience level on their profile.
- Main flow:
  1. The user opens Suggest a workout (linked from the Routines page).
  2. The system lists the profile details that will be sent (goal, experience level, and body weight, age and gender if filled in) and says the username, password and workout history are never sent.
  3. The user clicks Suggest a workout. The system shows that it is working (up to 30 seconds).
  4. The system sends only those details and the list of predefined exercises to the AI Service.
  5. The AI Service returns a suggested workout.
  6. The system keeps only valid exercises (in the library, no repeats, numbers inside the limits) and shows between 3 and 8 of them with target sets and rep ranges, with a Save as routine button and a Try again button.
- Alternative flows:
  - 1a. The profile has no goal or experience level: the system says to set them on the profile first and offers no button.
  - 5a. The AI Service is not running, gives no answer within 30 seconds, or its answer has fewer than 3 usable exercises: the system says "We couldn't generate a suggestion right now. Please try again in a moment. Everything else in LiftLog still works." Nothing is saved.
- Postconditions: A suggestion is shown (nothing is saved yet).
- Status: Built (Increment 3)

### UC-19: Save Suggestion as Template (replace the description)

- Actor: User
- Requirements: FR-34, FR-36, NFR-2
- Preconditions: The user is viewing an AI suggestion (extends UC-18).
- Main flow:
  1. The user clicks Save as routine.
  2. The system checks the plan again, then creates a private routine named "Suggested: <goal>", with the user's experience level as its difficulty, and the suggested exercises, sets and rep ranges in order.
  3. The system opens the new routine, which the user can edit and start like any other.
- Alternative flows:
  - 2a. The plan was changed or is no longer valid (for example an exercise that is not a predefined one, or numbers out of range): the system saves nothing and asks the user to get a new suggestion.
- Postconditions: The user has a new private routine.
- Status: Built (Increment 3)

---

## 5. Class and sequence diagrams (Section 5)

- Intro text: change "Figure 2 shows every model class" sentence to also say: "Increment 3 added no database tables and no migration." The class diagram (Figure 2) and its caption need no change except "(Increment 3)" in the caption.
- 5.2 Differences from the ER model: no new rows. The last row's reason can stay: "User.age, User.gender: FR-4 and FR-33: optional details for AI workout suggestions; not in the ER model." Add a sentence under the table: "FR-37 uses only User.goal_type and User.experience_level; age and gender are used by the AI workout suggestion (FR-33)."
- 5.3 Form classes: add DeleteAccountForm (one field, password; used by the Delete Account page). The AI suggestion pages use plain forms with only a CSRF token, so no other form class is added. Update forms_diagram.mmd and re-export the picture. Update the caption to "Increment 3".
- Optional, if the team wants a new sequence diagram for Increment 3: "Suggest next set (UC-30)". Steps: Browser asks the workout page; the route loads the session; `suggestions_for` asks the database for the last completed sets of each exercise; `suggest` applies the rule; the page is rendered with the suggestion. Add seq_suggest_next_set.mmd if we do it.
- Not classes: `app/workout_sessions/suggestions.py`, `app/progress/records.py` and `app/ai_suggestions/service.py` are modules of functions (plus one small record type, `Suggestion`, and one error class, `SuggestionError`), so they do not appear in the class diagram. The AI suggestion pages use only the existing WorkoutTemplate and WorkoutTemplateExercise classes.
- Optional sequence diagram for UC-18 and UC-19: Browser posts to /suggest/; the route calls `suggest_workout`; the service builds the prompt from the profile and the exercise list, calls the model, and `clean_plan` checks the answer; the page shows the plan; on Save, the plan is checked again and a WorkoutTemplate is created.

---

## 6. Operating environment (Section 6)

- 6.1 Server: add a bullet: "Automated tests run on GitHub Actions for every pull request and every push to main, on Python 3.11 and 3.13 (.github/workflows/tests.yml)."
- 6.3 Client: replace "JavaScript is used only to draw the progress charts; the same numbers are shown in a table without it." with: "JavaScript is used to draw the progress charts and to run the rest timer. Without it, the charts are replaced by a table of the same numbers and the rest timer is not shown; everything else works."
- 6.1 Server: add a bullet: "For the AI workout suggestion (optional): Ollama with a language model such as llama3.2, running on the same computer or another one set in AI_BASE_URL. Without it, every other feature works and the suggestion page reports that it could not make a suggestion."
- 6.4 Other software: replace "Planned: an external AI API for workout suggestions (FR-33)" with "Ollama (free, runs locally) and the llama3.2 language model, for AI workout suggestions (FR-33)."
- Hosting: [Update the demo hosting TEAM DECISION: the demo computer must have Ollama running for the AI suggestion to work.]

---

## 7. Assumptions and dependencies (Section 7)

### 7.1 Assumptions: add

- "Suggested weights assume pounds and plates that allow 2.5 lb steps (FR-37). A gym with other plate sizes will see suggestions rounded to the nearest 2.5 lb."
- "The AI workout suggestion assumes the user's computer (or the server) runs Ollama with a model that is installed. A small model gives valid but modest workouts, so every answer is checked and the user can edit the saved routine."
- Remove the assumption "A free tier or a small paid budget will be available for the AI API in Increment 3. [TEAM DECISION: NFR-17]".
- "Estimated one-rep maximums are an estimate (Epley formula) and are most useful for sets of about 10 reps or fewer."

### 7.2 Dependencies: add rows

| Component | Used for |
|---|---|
| GitHub Actions (actions/checkout v7, actions/setup-python v7) | Running the automated tests on every pull request (NFR-16). |
| Ollama and a language model (default llama3.2) | Generating the AI workout suggestion (FR-33). Free, runs on a local computer, no key. Replaces the planned Claude or OpenAI API row. |

(No new Python packages were added in Increment 3. The model is called with Python's standard library.)

---

## 8. Open items for the team

1. **Demo hosting and the model.** The AI suggestion needs Ollama running where the demo runs. Decide: demo from a team laptop with Ollama installed, or leave the feature out of a hosted demo (it then shows the "could not generate" message).
2. **Which model.** The default is llama3.2 (about 2 GB, answers in 7 to 15 seconds on one laptop). A larger model such as llama3 or glm4:9b may give better workouts but is slower; change AI_MODEL in .env. [Pick one and say which in the IT document.]
3. **Known limitation of the rest timer** (put in the IT document or a "Known limitations" note): it starts when the number of logged sets goes up, so deleting a set and then adding one in the same visit will not restart it.
4. **Measure NFR-13 again** with 200 past workouts, and **check NFR-7** (375 px) for the new timer bar and the suggestion pages.
5. **Still open from v0.5, unchanged by this work:** NFR-11 (database uniqueness rules), MySQL testing.
6. **Course paperwork:** the v0.5 draft notes say AI use must be recorded in the team's disclosure. Whether and how to record it for v0.6 is the team's call; this draft does not add any AI note to the document text. [FR-33 is also a feature that uses an AI model, which is separate from how the documents or code were written.]
7. **Done:** the next-set suggestion was relabelled from FR-33 to FR-37 in the code (PR #35).
