# IT v3.0 updates (draft for the team)

Changes to make to LiftLog_IT_v2.1.docx to produce v3.0 (Increment 3, due Fri Dec 4, 2026).
Source: main after PR #37 (commit 3a08fcb, AI workout suggestions) and PR #39 (commit f4e377e, CSV download). The requirement IDs FR-37, FR-38, FR-39 and FR-40 are defined in RD_v0.6_updates_DRAFT.md.

Text in [BRACKETS] is a note for us, or something only a team member can fill in. Everything else is written to paste into the document.

Numbers below were measured on December 2, 2026 (see Section 3.4). Nothing here is estimated unless it says so.

---

## 0. Title block and notes

- Version line: "Version 3.0, Increment 3 (for team review)".
- Replace the "DRAFT NOTES FOR THE TEAM" block, then delete it before submission. Suggested content:
  - v3.0 describes the code and tests on main as of PR #39.
  - Yellow highlights are things only the team can fill in: who did each manual test, any reviews not visible on GitHub, and walkthrough meetings.
  - To refresh the test results, run pytest on main from the LiftLog folder and copy the last line into Section 3.4.

---

## 1. Programming Languages

Edit three rows:

| Language | Where it is used | Why we chose it |
|---|---|---|
| Python 3 | (add at the end of the "Where" cell:) ... and the rule-based suggestion and personal record code in app/workout_sessions/suggestions.py and app/progress/records.py, and the AI workout suggestion in app/ai_suggestions/. | (unchanged) |
| JavaScript | app/static/js/progress.js reads the progress numbers that the page embeds as JSON and draws the two progress charts with Chart.js. app/static/js/rest-timer.js runs the rest timer on the workout page. app/static/js/suggest.js shows the "working" message while the AI suggestion loads. | The only way to draw interactive charts, run a live timer and show a loading message in the browser. Without JavaScript the progress page still shows a table of the same numbers, the rest timer and loading message are not shown, and everything else works. |
| YAML | .github/workflows/tests.yml tells GitHub Actions how to run the tests. | The format GitHub Actions uses. |

---

## 2. Platforms, APIs, Databases, and other technologies

Edit these rows:

- **Flask 3.1:** add ai_suggestions to the blueprint list. [Optionally add: "The profile blueprint also handles account deletion."]
- **Flask-Migrate (Alembic):** add at the end: "Increment 3 added no database tables and no migration."
- **Flask-WTF / WTForms:** add "delete account" to the list of forms.
- **pytest:** replace with "Runs the 294 automated test cases in 18 files in tests/ (pytest.ini sets the test folder)."
- **VS Code, Windows PowerShell:** [Jorge developed the Increment 3 changes on macOS with Python 3.14.6; add this, or say "Windows and macOS".]
- **Planned:** delete the row "An LLM API (Claude API or OpenAI API) for workout suggestions (FR-33)". It is replaced by the Ollama row below.

Add two rows:

| Technology | What it does and where |
|---|---|
| Ollama and a language model (llama3.2) | Generates the AI workout suggestion (FR-33). Free and open, runs on the same computer as the app (http://localhost:11434), so no API key and no cost. The app calls it with Python's standard library (urllib), so no new package was added. Settings AI_MODEL and AI_BASE_URL in .env. Added in PR #37. |
| GitHub Actions | Runs the automated tests on every pull request and every push to main, on Python 3.11 and Python 3.13 (.github/workflows/tests.yml, using actions/checkout v7 and actions/setup-python v7). Added in PR #34. |

---

## 3. Execution-based functional testing

### 3.1 Approach

No change. [Optional addition: "The rest timer (FR-39) is JavaScript that runs in the browser, so it is checked by hand (Section 3.5) and not by pytest. The language model is never called in the tests: its answer is replaced by a fixed one, and a small local web server stands in for Ollama to test the real request, timeout and error handling."]

### 3.3 What the tests cover: add five rows to the table

| Test file (number of tests) | Requirements | What is checked |
|---|---|---|
| tests/test_delete_account.py (8) | FR-6, NFR-2, NFR-3 | The delete page needs a login and is linked from the profile page; a wrong or missing password keeps the account; a correct password deletes the account and logs the user out; the deleted username cannot log in; the user's workouts, sets, routines and custom exercises are all gone; another user's routines and the predefined exercises are untouched. |
| tests/test_suggestions.py (21 cases) | FR-37, NFR-2 | The rule: no history gives no suggestion, top of the range adds weight, one short set keeps the weight and adds a rep, a set below the range keeps the weight and aims for the bottom, warm-up sets are ignored, bodyweight only adds reps, new weights are multiples of 2.5 lb; 8 cases for the size of the weight jump by exercise type and experience level; on the workout page: the suggestion appears after a finished workout, an unfinished workout is not used, only the user's own history is used, and the goal sets the rep range for an exercise with no plan. |
| tests/test_export.py (17 cases) | FR-40, FR-13, NFR-2, NFR-3 | The download needs a login; the file is a CSV with today's date in its name, sent as a download; it starts with the Excel UTF-8 marker and the header row; an empty history gives only the header; one row per set, oldest workout first, with exercises and sets in order and weights written as on the pages (135, 22.5); an unfinished workout is left out; an archived exercise is still included; another user's workouts and notes are never included; 7 cases for text that looks like a formula; formula-like workout and set notes are written as plain text in the file; the history page shows the download button only when there are workouts. |
| tests/test_records.py (13) | FR-38, NFR-2 | The estimated one-rep max formula; the first workout flags nothing; a heavier weight and a higher estimated one-rep max each get a badge; equal or lower sets do not; a finished workout keeps the records it had on its date, including a workout entered later with an earlier date; several records in one workout; bodyweight sets are never flagged; a record shows on the active workout as it is logged; only the user's own history counts; the progress page shows the records card with dates. |

| tests/test_ai_suggestions.py (44 cases) | FR-33, FR-34, FR-35, FR-36, NFR-2, NFR-3, NFR-6, NFR-14, NFR-17 | Pages need a login; the page lists the profile details that will be sent and leaves out unset ones; the request contains the profile and the predefined exercises but never the username, password or custom exercise names; a profile without a goal or experience level gets no button and no request; a suggestion lists library exercises with sets and reps and saves nothing by itself; exercises that are not predefined, repeats and 7 kinds of bad numbers are dropped; unusable answers (empty, too few, wrong shape) and an unreachable model show the failure message while the rest of the app works; Save creates a private routine in order that can be started as a workout; tampered or invalid plans and another user's custom exercise are refused; another user never sees the saved routine; against a stand-in for Ollama: the request has the model name and format and no key, unusable replies and server errors raise, a slow model is given up on after the timeout, nothing listening raises; the default settings are local and keyless. |

Replace the line under the table ("Requirements not tested yet...") with:

"Every functional requirement has automated tests except FR-39 (rest timer), which is browser JavaScript and was checked by hand (Section 3.5). Known limitations: the timer starts when the number of logged sets goes up, so deleting a set and adding one in the same visit does not restart it; and the quality of the AI suggestion depends on the model, which the tests do not judge. They check only that the answer is safe to use."

### 3.4 Results: fill in the empty row and add rows

Replace the yellow row with:

| Date | Code tested | Result |
|---|---|---|
| December 2, 2026 | main after PR #33 (start of Increment 3 work) | 191 passed in 38.83s, run on macOS, Python 3.14.6. |
| December 2, 2026 | main after PR #34 | 233 passed in 47.37s, run on macOS, Python 3.14.6. |
| December 2, 2026 | main after PR #37 (commit 3a08fcb) | 277 passed in 60.07s, run on macOS, Python 3.14.6. |
| December 2, 2026 | feature/export-csv (main after PR #37 plus the CSV download, merged as PR #39) | 294 passed, 9 warnings in 106.19s, run by Olivia on Windows. [Olivia: add the Python version.] |
| December 2, 2026 | PR #34, #35, #36 and #37 on GitHub Actions | Both jobs (Python 3.11 and Python 3.13) passed for each run. |

[If anything else is merged before submission, run pytest again and add a row.]

### 3.5 Manual testing in the browser: add six rows

For each row, the "Result" column needs the name of the tester and the date. What was observed on December 2, 2026 is noted so you can compare.

| Flow | Steps | Result (tester, date) |
|---|---|---|
| Delete account | Create a test account with a routine and a finished workout. Open My profile, click Delete my account, enter a wrong password (check the error), then the right one. Check you are logged out, the message shows, and the old username cannot log in. | [fill in. Not checked by hand yet; covered by the automated tests only.] |
| Suggested next set | Finish a workout with 3 sets at the top of the rep range. Start the same routine again and read the box under the exercise. Then try an exercise you have never done. | [fill in. Observed December 2: after 3 sets of 12 at 135 lb on Goblet Squat (target 8 to 12), the next workout showed "Suggested: 137.5 lb × 8 reps" with the reason.] |
| Personal records | In a new workout, log a set heavier than your best. Check the PR badge, finish the workout and open it from History. Open Progress and pick the exercise. | [fill in. Observed December 2: a 140 lb set after a best of 135 showed a PR badge on the active workout.] [Still to check by hand: the badge in History details and the records card on Progress.] |
| Suggest a workout | Set a goal and experience level on the profile. Open Routines > Suggest a workout, read the details list, click Suggest a workout, then Save as routine and open it. Then stop Ollama and try again to see the failure message. Also try a profile with no goal. | [fill in. Observed December 2 with a real llama3.2 model: valid exercises with sets and reps came back in 15.2 seconds the first time and 6.8 seconds the second; saving opened a routine with the same exercises and the "Saved to your routines" message. Not checked by hand: the failure message with Ollama stopped (covered by automated tests only), the profile with no goal, and a phone-sized window.] |
| Download workout history | Finish two workouts with a few sets, one with a note starting with "=". Open History, click Download my workouts (CSV) and open the file in Excel. Check one row per set, oldest first, and that the note shows as text. Check a new account with no workouts has no button. | [Olivia: fill in tester and date after trying it in the browser.] |
| Rest timer | Log a set and watch the bar at the bottom. Change the target. Reload the page. Click Skip. Check it on a phone-sized window. | [fill in. Observed December 2 on a desktop window: the bar appeared after logging a set, counted up, kept counting after a reload, and Skip hid it. Not checked: phone-sized window, the target turning green, vibration.] |

---

## 4. Execution-based non-functional testing

Edit these rows of the table:

| Requirement | Change |
|---|---|
| NFR-2 Only your own data | Add to "How it was tested": "Increment 3: test_suggestion_uses_only_the_users_own_history and test_records_only_use_the_users_own_history check that suggestions and records never use another user's workouts; test_delete_leaves_other_users_and_shared_data_alone checks that deleting an account leaves other users' data alone; test_save_refuses_another_users_custom_exercise and test_save_goes_to_the_logged_in_user_only check the AI suggestion save step; test_other_users_workouts_are_never_included checks the CSV download contains only the user's own workouts." |
| NFR-3 Login required | Add: "The delete account page (test_delete_page_needs_login) and the three AI suggestion requests (test_pages_need_login) redirect to the login page, and so does the CSV download (test_download_needs_login)." |
| NFR-6 No private data to the AI | Replace "Not yet tested" with: "Automated: test_prompt_has_profile_and_library_but_no_account_details checks the text sent to the model contains the profile and the predefined exercises but not the username, password or a custom exercise name; test_page_lists_the_details_that_will_be_sent and test_unset_optional_details_are_not_listed check the user is told what is sent. The model runs on the user's own computer. Result: automated test (see Section 3.4)." |
| NFR-14 Loading and timeout | Replace "Not yet tested" with: "Automated: test_page_shows_a_loading_indicator_script checks the working message and its script are on the page; test_call_model_gives_up_after_the_timeout checks a slow model is given up on at the timeout and test_unreachable_model_shows_message_and_the_app_keeps_working checks the user then sees the failure message. The 30 second limit is the setting AI_TIMEOUT. Result: automated test." |
| NFR-17 Free to use | Replace "Not yet tested" with: "Inspection and automated: the model is Ollama with llama3.2, which is free and runs locally with no key (test_default_settings_use_a_local_model_with_no_key checks no AI key setting exists). Result: met." |
| NFR-7 Usable at 375 px wide | Add: "[Not checked yet for the Increment 3 additions: the suggestion box, PR badge and the rest timer bar on the workout page, and the delete account page. Render them at 375 px wide before submitting.]" |
| NFR-13 Page speed | Add: "The workout page now also looks up a suggestion for each exercise (FR-37) and the records (FR-38). These are a fixed number of small queries per exercise and one query for the history, not one per past workout; the two query-count tests still pass. [Not re-measured: run the 200 past workouts case again and record the new numbers.]" |
| NFR-16 README and pull requests | Replace "How it was tested" with: "Inspection of README.md, the GitHub history and the Actions tab." Replace "Result" with: "README setup steps exist. Features reach main through pull requests, and since PR #34 the automated tests also run on every pull request on GitHub Actions (Python 3.11 and 3.13); the runs for PR #34 and #35 passed." |

All other rows: no change. In the last row of the table ("NFR-6, NFR-9, NFR-14, NFR-15, NFR-17"), remove NFR-6, NFR-14 and NFR-17. NFR-15 (four browsers) is still not tested; [say so, or test it this week].

---

## 5. Non-execution-based testing

### 5.1 Code reviews through pull requests: add rows

| Pull request | Change | Review |
|---|---|---|
| #32, #33 | RD v0.5 and IT v2.1, then the Increment 2 video link (by Olivia) | Opened and merged by Olivia on November 9; no review recorded on GitHub. |
| #34 | Account deletion, next-set suggestions, personal records, rest timer, GitHub Actions tests (by Jorge Fraile) | Opened and merged by Jorge on December 2; no review recorded on GitHub. The tests ran on Python 3.11 and 3.13 before merging and passed. |
| #35 | Corrects a requirement label in comments (FR-33 to FR-37) (by Jorge Fraile) | Opened and merged by Jorge on December 2; no review recorded on GitHub. Tests passed. |

| #36 | Draft updates for the RD, IT and progress report (by Jorge Fraile) | Draft pull request for the team to read and comment on; not meant to be merged. |
| #37 | AI workout suggestions with a free local model (by Jorge Fraile) | Opened and merged by Jorge on December 2; no review recorded on GitHub. Tests passed on Python 3.11 and 3.13 before merging. |
| #39 | CSV download of workout history, closes issue #38 (by Olivia Anderson) | Opened and merged by Olivia on December 2; no review recorded on GitHub. 294 tests passed locally before merging. [Olivia: add whether the GitHub Actions run passed, and any review a teammate adds.] |

[Team: if anyone read #34 before it was merged, add it here. As written, it has no independent review, and a grader will see that on the PR page.]

### 5.3 Inspections with tools and AI assistance: add bullets

- "Continuous integration: since PR #34, GitHub Actions runs pytest on every pull request. Its first run reported a warning that actions/checkout v4 and actions/setup-python v5 use the deprecated Node.js 20; both were updated to v7 in the same pull request and the following run was clean."
- "Browser check of the Increment 3 pages: the suggestion, PR badge and rest timer were tried in a browser with a throwaway database on December 2, 2026 (see Section 3.5)."
- "Requirement labels: while writing RD v0.6, the next-set suggestion was found to be labelled FR-33 in the code, which is the AI generator in the RD. It was relabelled FR-37 in PR #35."
- "Spreadsheet safety review for the CSV download (FR-40): a CSV file is usually opened in Excel or Google Sheets, which run any cell that starts with =, +, - or @ as a formula ((CSV injection)). Every text value the user typed (workout and exercise names, notes) is checked and written with a leading apostrophe if it starts with one of these, and tests cover each case."
- "AI suggestion safety review: because a language model's answer cannot be trusted, the code treats it like any other user input. The answer is parsed, then every exercise must be a predefined library exercise and every number must be inside the form limits, and the save step checks the plan a second time. The tests try an answer with outside exercises, repeats, 7 kinds of bad numbers, wrong shapes and a tampered save form."
- The existing bullet "AI-written code: code written with Claude or Codex was read by Olivia..." covers Olivia's work. [Whether to add how the Increment 3 code was written and checked is the team's decision for the disclosure.]

### 5.4 Walkthroughs: add

"The Increment 3 demo video [add link] shows account deletion, the AI workout suggestion, the suggested next set, personal records and the rest timer. [Team: add any walkthrough meetings held during Increment 3, with date and who attended.]"

---

## 6. Open items

1. Fill the "tester, date" cells in 3.5. The delete account flow has not been tried by hand at all.
2. Check the new pieces at 375 px wide (NFR-7) and re-measure NFR-13.
3. Re-run pytest on the final main and update the numbers in 2 (pytest row) and 3.4 if they changed (currently 294 in 18 files).
4. Decide how the demo runs the AI suggestion (Ollama must be running where the demo runs) and which model to name in Section 2. 
5. Add the Increment 3 video link in 5.4.
6. Add any reviews or walkthroughs that happened outside GitHub. Without them, 5.1 shows #34 and #35 as merged by their author with no review.
