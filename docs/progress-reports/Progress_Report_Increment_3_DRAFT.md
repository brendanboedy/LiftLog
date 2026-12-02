# Progress Report, Increment 3, Group 9 (draft)

Paste each section into "Progress Report Template.docx" (docs/templates). Keep the template's font, size, margins and spacing, and remove all italic instruction text.
Text in [BRACKETS] is a note for us or something only a team member can fill in. Facts below come from the repository on December 2, 2026 (main after PR #35).

---

## Team Members

| Name | FSU ID | GitHub ID |
|---|---|---|
| Olivia Anderson | [fill in] | olivialanderson |
| Brendan Boedy | [fill in] | brendanboedy |
| Gabriel Valladares-Ruiz | [fill in] | [fill in] |
| Jorge Fraile | [fill in] | Jfraile05 |
| William Brandon | [fill in] | [fill in] |

---

## Project Title and Description

LiftLog is a free web application for people who lift weights. Users create an account, build reusable workout routines from a library of predefined and custom exercises, and log every set (weight and reps) as they train. LiftLog keeps the plan (the routine) separate from what was actually done (the workout), so past records never change when a plan is edited. Finished workouts form a private history, with charts of progress on each exercise. Users can also make a routine public so others can copy it. The app is written in Python with Flask and uses SQLite by default (MySQL is the proposed target database).

---

## Accomplishments and overall project status during this increment

### What was added

1. **Delete account (FR-6, UC-5).** A user can permanently delete their account from the profile page after re-entering their password. It removes their workouts, sets, routines and custom exercises, and logs them out. Other users' data and the predefined exercises are untouched. 8 automated tests.
2. **Suggested next set (FR-37, UC-30).** While logging a workout, each exercise the user has done before shows a suggested weight and reps with a one-line reason, for example "Suggested: 137.5 lb × 8 reps. Every set at 135 lb reached 12 reps." It uses double progression from the user's own last workout, with the jump size set by the exercise type and the user's experience level, and the default rep range set by the user's goal. 21 automated tests.
3. **Personal records (FR-38).** A PR badge appears next to a set that beats the user's heaviest weight or best estimated one-rep max, in the active workout and in finished workouts (a finished workout keeps the records it had on its date). The progress page shows a Personal records card. 13 automated tests.
4. **Rest timer (FR-39).** A bar on the workout page starts after each logged set, counts up, and signals when a chosen target (1:00 to 3:00) is reached. It can be skipped and survives a page reload. It is browser JavaScript, so it was checked by hand, not by pytest.
5. **Automated tests on every pull request (NFR-16).** A GitHub Actions workflow runs the full test suite on Python 3.11 and 3.13 for every pull request and push to main. Both jobs passed on PR #34 and PR #35.

### Where the project stands

- **Tests:** 233 automated tests in 16 files, all passing (191 at the end of Increment 2).
- **Requirements:** RD v0.6 has 39 functional requirements. 36 are built and tested or checked. 3 are not built: FR-33, FR-34 and FR-35 (generating a workout with an AI service and saving it as a routine).
- **Use cases:** 28 of 30 are built. UC-18 and UC-19 (AI workout suggestion, save as routine) are not.
- **Compared with the proposal:** everything in the proposal except the AI-generated workout is working: accounts, exercise library, routines, ready-made and public routines, workout logging, history, and progress charts. [Update this paragraph to match the AI decision below.]
- **Pull requests this increment:** #34 (the five features above) and #35 (a requirement label fix).

---

## Challenges, changes in the plan and scope of the project and things that went wrong during this increment

### Challenges and how we handled them

- **Deleting an account on SQLite.** The default test and development database does not enforce foreign keys, so database-level "delete with the owner" rules do not run there. We delete the user's custom exercises in the code, in the right order, and test that nothing is left behind, so it behaves the same on SQLite and MySQL.
- **What counts as a personal record.** A simple "heaviest set ever" flags every set in a new user's first workout, and flags old workouts again whenever someone enters a backdated one. We decided that the first time an exercise is done is never flagged, that bodyweight sets are never flagged, and that a finished workout is compared only with workouts before it. Each rule has a test.
- **Suggestions without an outside service.** Instead of calling an AI service, the suggestion follows a fixed training rule, so it needs no API key, costs nothing, and sends no user data anywhere.

### Changes to the plan and scope

- **AI-generated workouts (FR-33 to FR-35) were not built in this increment.** [Team: state the real reason and the decision. Options: (a) deferred to a later version because the AI provider and cost (NFR-17) were never decided; (b) built after all before the deadline. Edit this and the sections above to match.] The next-set suggestion (FR-37) covers part of the need, helping users decide what to lift, without an outside service.
- Three new requirements (FR-37, FR-38, FR-39) and one new use case (UC-30) were added to the RD.

### Things that went wrong

- **A requirement was mislabelled.** The next-set suggestion was first labelled FR-33 in the code, but FR-33 in the RD is the AI generator. We found this while updating the RD, gave the feature its own ID (FR-37) and fixed the labels in PR #35.
- **A CI warning.** The first run of the new test workflow warned that two GitHub actions used a deprecated Node.js version. We updated both before merging.
- **No independent code review.** PR #34 and PR #35 were merged by the person who opened them, with no review recorded on GitHub. [Team: add any review that happened elsewhere, or say that this is a known gap.]
- **Not yet checked:** the new rest timer, PR badge and suggestion box at 375 px wide; query counts re-measured with 200 past workouts; account deletion tried by hand in a browser (it is covered by automated tests only).

---

## Team Member Contribution for this increment

[Only Jorge's work is visible on GitHub for this increment. Everyone else: write your own lines. Do not leave a deliverable blank if you worked on it.]

### Olivia Anderson
- Progress report: [fill in]
- Requirements and design document: [fill in]
- Implementation and testing document: [fill in]
- Source code: [fill in]
- Video or presentation: [fill in]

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
- Source code (PR #34 and #35):
  - Account deletion: `app/profile/routes.py` (delete route), `DeleteAccountForm` in `app/profile/forms.py`, `app/templates/profile/delete.html`, link on the profile page, `tests/test_delete_account.py`.
  - Suggested next set: `app/workout_sessions/suggestions.py`, the suggestion box in `active.html`, `tests/test_suggestions.py`.
  - Personal records: `app/progress/records.py`, PR badges in the active and detail workout pages, the records card on the progress page, `tests/test_records.py`.
  - Rest timer: `app/static/js/rest-timer.js`, the timer bar in `active.html`, its styles in `style.css`.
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

This is the third and final increment, so there is no next increment. Work that is not built and could follow: the AI-generated workout (FR-33 to FR-35) if the team decides to build it, a kilogram and pound setting, database rules for positions and set numbers (NFR-11), testing against a real MySQL server, and hosting the app for the demonstration. [Edit to match what the team decides.]

---

## Stakeholder Communication

Subject: LiftLog update: new tools for lifters, one planned feature still ahead

Hello,

Here is where LiftLog stands. The app now covers the full cycle of strength training: build a routine, log every set, review your history, and watch your numbers climb.

This release adds four things lifters asked for.

**A suggested next set.** When you start an exercise you have done before, LiftLog suggests a weight and rep target based on your last session, with a one-line reason. If you hit the top of your rep range on every set, it suggests adding weight. If you came up short, it suggests holding the weight and building reps. It follows the double progression approach many coaches use, with smaller jumps for isolation lifts and larger ones for big leg lifts.

**Personal records.** Beat your heaviest weight or your estimated one-rep max, and the set is marked with a PR badge. Your progress page also shows your current bests with their dates. Your first session with a lift is never marked, so you will not see a badge on everything.

**A rest timer.** After you log a set, a timer starts counting. Pick a target between one and three minutes and it tells you when you are ready for the next set.

**Account deletion.** You can delete your account and all your data at any time, after confirming your password. Your history is private to you, and now you control how long it exists.

We also set up automatic testing, so every change is checked by a computer before it reaches the live app. Today 233 checks pass.

Two honest notes. First, one planned feature, an AI tool that builds a whole workout for you, is not in this release. [Replace with the real reason and timing, for example: Choosing a provider and deciding who pays for it is a business decision we want to make carefully, so we held it back rather than rush it.] Second, while writing up this release we caught a feature filed under the wrong name in our own plan. It was a labeling mistake with no effect on how the app works, but we fixed it right away. Small slips like that are normal in software, and the point is to find them early.

Next, we are checking the new screens on small phones, since most people log sets standing in the gym, and confirming the app stays fast for users with hundreds of workouts.

Thank you for the feedback so far. It shaped every one of these features.

Best,
[Name]
LiftLog team

---

## Link to video

[Paste the Increment 3 YouTube link here. The Increment 2 video was https://youtu.be/2sHVNu1mmiI. The video should show account deletion, the suggested next set, personal records and the rest timer.]
