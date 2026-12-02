# IT v3.0 updates (draft for the team)

Changes to make to LiftLog_IT_v2.1.docx to produce v3.0 (Increment 3, due Fri Dec 4, 2026).
Source: main after PR #35 (merge commit c7c1392). The requirement IDs FR-37, FR-38 and FR-39 are defined in RD_v0.6_updates_DRAFT.md.

Text in [BRACKETS] is a note for us, or something only a team member can fill in. Everything else is written to paste into the document.

Numbers below were measured on December 2, 2026 (see Section 3.4). Nothing here is estimated unless it says so.

---

## 0. Title block and notes

- Version line: "Version 3.0, Increment 3 (for team review)".
- Replace the "DRAFT NOTES FOR THE TEAM" block, then delete it before submission. Suggested content:
  - v3.0 describes the code and tests on main as of PR #35.
  - Yellow highlights are things only the team can fill in: who did each manual test, any reviews not visible on GitHub, and walkthrough meetings.
  - To refresh the test results, run pytest on main from the LiftLog folder and copy the last line into Section 3.4.

---

## 1. Programming Languages

Edit three rows:

| Language | Where it is used | Why we chose it |
|---|---|---|
| Python 3 | (add at the end of the "Where" cell:) ... and the rule-based suggestion and personal record code in app/workout_sessions/suggestions.py and app/progress/records.py. | (unchanged) |
| JavaScript | app/static/js/progress.js reads the progress numbers that the page embeds as JSON and draws the two progress charts with Chart.js. app/static/js/rest-timer.js runs the rest timer on the workout page. | The only way to draw interactive charts and run a live timer in the browser. Without JavaScript the progress page still shows a table of the same numbers, the rest timer is not shown, and everything else works. |
| YAML | .github/workflows/tests.yml tells GitHub Actions how to run the tests. | The format GitHub Actions uses. |

---

## 2. Platforms, APIs, Databases, and other technologies

Edit these rows:

- **Flask 3.1:** no change to the blueprint list. [Optionally add: "The profile blueprint also handles account deletion."]
- **Flask-Migrate (Alembic):** add at the end: "Increment 3 added no database tables and no migration."
- **Flask-WTF / WTForms:** add "delete account" to the list of forms.
- **pytest:** replace with "Runs the 233 automated test cases in 16 files in tests/ (pytest.ini sets the test folder)."
- **VS Code, Windows PowerShell:** [Jorge developed the Increment 3 changes on macOS with Python 3.14.6; add this, or say "Windows and macOS".]
- **Planned:** keep "An LLM API (Claude API or OpenAI API) for workout suggestions (FR-33)" only if the team keeps the AI generator planned. Otherwise delete the row. See the RD draft, Section 8, item 1.

Add one row:

| Technology | What it does and where |
|---|---|
| GitHub Actions | Runs the automated tests on every pull request and every push to main, on Python 3.11 and Python 3.13 (.github/workflows/tests.yml, using actions/checkout v7 and actions/setup-python v7). Added in PR #34. |

---

## 3. Execution-based functional testing

### 3.1 Approach

No change. [Optional addition: "The rest timer (FR-39) is JavaScript that runs in the browser, so it is checked by hand (Section 3.5) and not by pytest."]

### 3.3 What the tests cover: add three rows to the table

| Test file (number of tests) | Requirements | What is checked |
|---|---|---|
| tests/test_delete_account.py (8) | FR-6, NFR-2, NFR-3 | The delete page needs a login and is linked from the profile page; a wrong or missing password keeps the account; a correct password deletes the account and logs the user out; the deleted username cannot log in; the user's workouts, sets, routines and custom exercises are all gone; another user's routines and the predefined exercises are untouched. |
| tests/test_suggestions.py (21 cases) | FR-37, NFR-2 | The rule: no history gives no suggestion, top of the range adds weight, one short set keeps the weight and adds a rep, a set below the range keeps the weight and aims for the bottom, warm-up sets are ignored, bodyweight only adds reps, new weights are multiples of 2.5 lb; 8 cases for the size of the weight jump by exercise type and experience level; on the workout page: the suggestion appears after a finished workout, an unfinished workout is not used, only the user's own history is used, and the goal sets the rep range for an exercise with no plan. |
| tests/test_records.py (13) | FR-38, NFR-2 | The estimated one-rep max formula; the first workout flags nothing; a heavier weight and a higher estimated one-rep max each get a badge; equal or lower sets do not; a finished workout keeps the records it had on its date, including a workout entered later with an earlier date; several records in one workout; bodyweight sets are never flagged; a record shows on the active workout as it is logged; only the user's own history counts; the progress page shows the records card with dates. |

Replace the line under the table ("Requirements not tested yet...") with:

"Requirements not tested yet: FR-33 to FR-35 (AI workout suggestions), which are not built. FR-39 (rest timer) has no automated test because it is browser JavaScript; it was checked by hand (Section 3.5). Known limitation of the timer: it starts when the number of logged sets goes up, so deleting a set and adding one in the same visit does not restart it."

[If the team drops the AI generator, say "not delivered in Increment 3" instead of "not built".]

### 3.4 Results: fill in the empty row and add rows

Replace the yellow row with:

| Date | Code tested | Result |
|---|---|---|
| December 2, 2026 | main after PR #33 (start of Increment 3 work) | 191 passed in 38.83s, run on macOS, Python 3.14.6. |
| December 2, 2026 | main after PR #34 | 233 passed in 47.37s, run on macOS, Python 3.14.6. |
| December 2, 2026 | PR #34 and PR #35 on GitHub Actions | Both jobs (Python 3.11 and Python 3.13) passed for each run. |

[Run pytest once more on the final main before submission and replace the second row if the number changed. PR #35 only changed comments and one docstring.]

### 3.5 Manual testing in the browser: add four rows

For each row, the "Result" column needs the name of the tester and the date. What was observed on December 2, 2026 is noted so you can compare.

| Flow | Steps | Result (tester, date) |
|---|---|---|
| Delete account | Create a test account with a routine and a finished workout. Open My profile, click Delete my account, enter a wrong password (check the error), then the right one. Check you are logged out, the message shows, and the old username cannot log in. | [fill in. Not checked by hand yet; covered by the automated tests only.] |
| Suggested next set | Finish a workout with 3 sets at the top of the rep range. Start the same routine again and read the box under the exercise. Then try an exercise you have never done. | [fill in. Observed December 2: after 3 sets of 12 at 135 lb on Goblet Squat (target 8 to 12), the next workout showed "Suggested: 137.5 lb × 8 reps" with the reason.] |
| Personal records | In a new workout, log a set heavier than your best. Check the PR badge, finish the workout and open it from History. Open Progress and pick the exercise. | [fill in. Observed December 2: a 140 lb set after a best of 135 showed a PR badge on the active workout.] [Still to check by hand: the badge in History details and the records card on Progress.] |
| Rest timer | Log a set and watch the bar at the bottom. Change the target. Reload the page. Click Skip. Check it on a phone-sized window. | [fill in. Observed December 2 on a desktop window: the bar appeared after logging a set, counted up, kept counting after a reload, and Skip hid it. Not checked: phone-sized window, the target turning green, vibration.] |

---

## 4. Execution-based non-functional testing

Edit these rows of the table:

| Requirement | Change |
|---|---|
| NFR-2 Only your own data | Add to "How it was tested": "Increment 3: test_suggestion_uses_only_the_users_own_history and test_records_only_use_the_users_own_history check that suggestions and records never use another user's workouts; test_delete_leaves_other_users_and_shared_data_alone checks that deleting an account leaves other users' data alone." |
| NFR-3 Login required | Add: "The delete account page (test_delete_page_needs_login) redirects to the login page." |
| NFR-7 Usable at 375 px wide | Add: "[Not checked yet for the Increment 3 additions: the suggestion box, PR badge and the rest timer bar on the workout page, and the delete account page. Render them at 375 px wide before submitting.]" |
| NFR-13 Page speed | Add: "The workout page now also looks up a suggestion for each exercise (FR-37) and the records (FR-38). These are a fixed number of small queries per exercise and one query for the history, not one per past workout; the two query-count tests still pass. [Not re-measured: run the 200 past workouts case again and record the new numbers.]" |
| NFR-16 README and pull requests | Replace "How it was tested" with: "Inspection of README.md, the GitHub history and the Actions tab." Replace "Result" with: "README setup steps exist. Features reach main through pull requests, and since PR #34 the automated tests also run on every pull request on GitHub Actions (Python 3.11 and 3.13); the runs for PR #34 and #35 passed." |

All other rows: no change. NFR-6, NFR-14 and NFR-17 stay "Not yet tested" while the AI generator is not built. NFR-15 (four browsers) is still not tested; [say so, or test it this week].

---

## 5. Non-execution-based testing

### 5.1 Code reviews through pull requests: add rows

| Pull request | Change | Review |
|---|---|---|
| #32, #33 | RD v0.5 and IT v2.1, then the Increment 2 video link (by Olivia) | Opened and merged by Olivia on November 9; no review recorded on GitHub. |
| #34 | Account deletion, next-set suggestions, personal records, rest timer, GitHub Actions tests (by Jorge Fraile) | Opened and merged by Jorge on December 2; no review recorded on GitHub. The tests ran on Python 3.11 and 3.13 before merging and passed. |
| #35 | Corrects a requirement label in comments (FR-33 to FR-37) (by Jorge Fraile) | Opened and merged by Jorge on December 2; no review recorded on GitHub. Tests passed. |

[Team: if anyone read #34 before it was merged, add it here. As written, it has no independent review, and a grader will see that on the PR page.]

### 5.3 Inspections with tools and AI assistance: add bullets

- "Continuous integration: since PR #34, GitHub Actions runs pytest on every pull request. Its first run reported a warning that actions/checkout v4 and actions/setup-python v5 use the deprecated Node.js 20; both were updated to v7 in the same pull request and the following run was clean."
- "Browser check of the Increment 3 pages: the suggestion, PR badge and rest timer were tried in a browser with a throwaway database on December 2, 2026 (see Section 3.5)."
- "Requirement labels: while writing RD v0.6, the next-set suggestion was found to be labelled FR-33 in the code, which is the AI generator in the RD. It was relabelled FR-37 in PR #35."
- The existing bullet "AI-written code: code written with Claude or Codex was read by Olivia..." covers Olivia's work. [Whether to add how the Increment 3 code was written and checked is the team's decision for the disclosure.]

### 5.4 Walkthroughs: add

"The Increment 3 demo video [add link] shows account deletion, the suggested next set, personal records and the rest timer. [Team: add any walkthrough meetings held during Increment 3, with date and who attended.]"

---

## 6. Open items

1. Fill the "tester, date" cells in 3.5. The delete account flow has not been tried by hand at all.
2. Check the new pieces at 375 px wide (NFR-7) and re-measure NFR-13.
3. Re-run pytest on the final main and update the numbers in 2 (pytest row) and 3.4 if they changed (currently 233 in 16 files).
4. Decide the AI generator (FR-33 to FR-35); it changes the "Planned" row in Section 2 and the wording under 3.3.
5. Add the Increment 3 video link in 5.4.
6. Add any reviews or walkthroughs that happened outside GitHub. Without them, 5.1 shows #34 and #35 as merged by their author with no review.
