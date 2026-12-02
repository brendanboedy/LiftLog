# RD v0.6 updates (draft for the team)

Changes to make to LiftLog_RD_v0.5.docx to produce v0.6 (Increment 3, due Fri Dec 4, 2026).
Source: the code on main after PR #34 (merge commit 9b99a4e). Automated tests: 233 passing (191 at Increment 2). CI passes on Python 3.11 and 3.13.

Wording below is written to paste into the document. Text in [BRACKETS] is a note for us or a team decision, not document text.

---

## 0. Title block and notes

- Version line: "Version 0.6, Increment 3 (for team review)".
- Replace the "DRAFT NOTES FOR THE TEAM" block with notes for this version, then delete the block before submission. Suggested content:
  - v0.6 describes the code on main as of PR #34.
  - New in Increment 3: account deletion, next-set suggestions, personal records, rest timer, automated tests on every pull request.
  - Each use case has a Status row. "Built" means the feature is on main and covered by automated tests; "Planned" or "Not delivered" means it is not built.
  - Items highlighted in yellow still need a team decision.
- In "Inc." column notes: an asterisk still marks a requirement that is not built, with the increment it is planned for.

---

## 1. Overview (Section 1)

Replace the sentence "For users who are unsure where to start, LiftLog uses generative AI to suggest a workout based on information the user provides about themselves and their fitness level." with one of the two versions, depending on the decision in Section 8, item 1:

- If the AI generator is still planned: keep the sentence as is.
- If the AI generator is dropped or deferred: "For users who are unsure what to lift next, LiftLog suggests a weight and number of reps for each exercise based on their last workout. [Generative AI workout suggestions are planned for a later version.]"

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

[FR-37 is a rule-based feature and does not use the AI service. It is separate from FR-33 to FR-35, which stay as written in Section 2.6.]

### 2.5 History and progress: add FR-38

| ID | Requirement | Priority | Inc. |
|---|---|---|---|
| FR-38 | The system shall mark a set as a personal record when it has a heavier weight, or a higher estimated one-rep max, than every earlier set of the same exercise in the user's completed workouts. The estimated one-rep max is weight × (1 + reps / 30), or just the weight for a single rep. Records shall be marked next to the set in the active workout and in completed workouts, where a finished workout shows the records it had on its own date. The progress page shall show the user's current heaviest weight and best estimated one-rep max for the chosen exercise, with their dates. Decision: the first time a user does an exercise, and bodyweight sets (0 lb), are never marked. | Medium | 3 |

### 2.6 AI workout suggestions: FR-33, FR-34, FR-35

Pick the row that matches the team decision (Section 8, item 1).

- Still planned: leave the text as is and keep the asterisk. Change "3*" to "4*" (or "later") if it will not be built in Increment 3.
- Not delivered: change the Inc. column to "Not delivered" and add under the table: "Generative AI workout suggestions were not built in Increment 3. FR-37 gives users a suggestion for each exercise without an outside service."

[Do not rewrite FR-33 to describe FR-37. They are different features.]

### Design rationale: add a paragraph

"FR-37 uses a fixed rule and the user's own last workout instead of an AI service, so it works without an internet connection to an outside provider, costs nothing (NFR-17), and sends no user data anywhere (NFR-6). FR-38 compares each set only with the same user's earlier completed workouts, so no one else's data is used (NFR-2)."

---

## 3. Non-functional requirements (Section 3)

### NFR-13 (Performance): replace the Status text

"Status: the workout page and the history page do not run extra database queries for each past workout (#26, #28). The suggestions (FR-37) and records (FR-38) added in Increment 3 each run a fixed number of small queries per page, not one per past workout, and the query-count tests still pass. [Re-measure with 200 past workouts before submitting and put the new numbers here; the Increment 2 numbers were 18 queries for the workout page and 5 for the history page.]"

### NFR-16 (Maintainability): replace the text

"The repository README shall contain setup steps that let a team member run the system locally. Every change to the main branch shall come through a pull request linked to a GitHub issue, and the automated tests shall run on every pull request through GitHub Actions (Python 3.11 and 3.13). Status: met since PR #34."

### NFR-7 (Usability on a phone)

No text change. [Check the new rest timer bar and the suggestion box at 375 px wide before submission; I only checked them on a desktop browser.]

---

## 4. Use cases (Section 4)

### Use case table

- UC-4 relationships: no change (still "Extended by UC-5").
- UC-23 Requirements column: "FR-24, FR-25, FR-36, FR-38, FR-39".
- UC-27 Requirements column: "FR-30, FR-38".
- UC-29 Requirements column: "FR-32, FR-38".
- Add a row:

| ID | Use case | Actor | Requirements | Relationships |
|---|---|---|---|---|
| UC-30 | See Suggested Next Set | User | FR-37 | Extends UC-23 |

- Actors list: no change.
- Intro paragraph under Figure 1: change "(unchanged since Increment 1)" in the figure caption to "(updated in Increment 3 with UC-30)" and add UC-30 to the .drawio file (see Section 6).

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

[UC-18 and UC-19 (AI workout suggestion and save as template): Status stays "Planned" or becomes "Not delivered", matching Section 8, item 1.]

---

## 5. Class and sequence diagrams (Section 5)

- Intro text: change "Figure 2 shows every model class" sentence to also say: "Increment 3 added no database tables and no migration." The class diagram (Figure 2) and its caption need no change except "(Increment 3)" in the caption.
- 5.2 Differences from the ER model: no new rows. The last row's reason can stay: "User.age, User.gender: FR-4 and FR-33: optional details for AI workout suggestions; not in the ER model." Add a sentence under the table: "FR-37 uses only User.goal_type and User.experience_level; age and gender are still collected for the planned AI suggestions (FR-33)."
- 5.3 Form classes: add DeleteAccountForm (one field, password; used by the Delete Account page). Update forms_diagram.mmd and re-export the picture. Update the caption to "Increment 3".
- Optional, if the team wants a new sequence diagram for Increment 3: "Suggest next set (UC-30)". Steps: Browser asks the workout page; the route loads the session; `suggestions_for` asks the database for the last completed sets of each exercise; `suggest` applies the rule; the page is rendered with the suggestion. Add seq_suggest_next_set.mmd if we do it.
- Not classes: `app/workout_sessions/suggestions.py` and `app/progress/records.py` are modules of functions (plus one small record type, `Suggestion`), so they do not appear in the class diagram.

---

## 6. Operating environment (Section 6)

- 6.1 Server: add a bullet: "Automated tests run on GitHub Actions for every pull request and every push to main, on Python 3.11 and 3.13 (.github/workflows/tests.yml)."
- 6.3 Client: replace "JavaScript is used only to draw the progress charts; the same numbers are shown in a table without it." with: "JavaScript is used to draw the progress charts and to run the rest timer. Without it, the charts are replaced by a table of the same numbers and the rest timer is not shown; everything else works."
- 6.4 Other software: no change. (Keep "Planned: an external AI API" only if FR-33 stays planned.)

---

## 7. Assumptions and dependencies (Section 7)

### 7.1 Assumptions: add

- "Suggested weights assume pounds and plates that allow 2.5 lb steps (FR-37). A gym with other plate sizes will see suggestions rounded to the nearest 2.5 lb."
- "Estimated one-rep maximums are an estimate (Epley formula) and are most useful for sets of about 10 reps or fewer."

### 7.2 Dependencies: add rows

| Component | Used for |
|---|---|
| GitHub Actions (actions/checkout v7, actions/setup-python v7) | Running the automated tests on every pull request (NFR-16). |

(No new Python packages were added in Increment 3.)

---

## 8. Open items for the team

1. **What happens to FR-33 to FR-35 (generative AI workout generator) and UC-18, UC-19, NFR-6, NFR-14, NFR-17?** They are not built. Options: (a) say "Not delivered" in Increment 3 and move them to a later version; (b) build a small version before Dec 4 (needs an AI provider, an API key kept in .env, and a decision on cost). This decides the wording in Sections 1, 2.6 and 4.
2. **Known limitation of the rest timer** (put in the IT document or a "Known limitations" note): it starts when the number of logged sets goes up, so deleting a set and then adding one in the same visit will not restart it.
3. **Measure NFR-13 again** with 200 past workouts, and **check NFR-7** (375 px) for the new timer bar.
4. **Still open from v0.5, unchanged by this work:** NFR-11 (database uniqueness rules), MySQL testing, hosting for the demo.
5. **Course paperwork:** the v0.5 draft notes say AI use must be recorded in the team's disclosure. Whether and how to record it for v0.6 is the team's call; this draft does not add any AI note to the document text.
6. **Code comment fix:** the new suggestion code (app/workout_sessions/suggestions.py and its tests) refers to "FR-33" in comments and test docstrings. It should say FR-37. Same for FR-38 (records) and FR-39 (timer), which are not labelled in the code yet.
