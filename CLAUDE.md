# Chasyn board: notes for Claude

Chase Nutting (artist name Chasyn, Denver DJ and multi-instrumentalist) runs his team from this repo.
These notes carry over everything we set up together in claude.ai, so a new session can pick up where we left off.

## How Chase likes to work

- No em dashes anywhere he reads them (replies, UI text, commit messages). Use commas, colons and periods.
- Targeted, surgical edits. Don't rewrite whole files or redesign things he didn't ask about.
- Do the work, test it, publish it, then tell him in plain words what changed. He's not a developer.
- Never paste or type API keys or passwords. He does those himself (Script Properties, consoles).
- He approves OAuth, billing and permission prompts himself.

## What's in the repo

- `index.html` (root): the TV calendar board. **Another chat owns this file. Do not edit it.**
- `todo/index.html`: the team dashboard "Chasyn Management", live at https://coloradochase.github.io/board/todo/
  One self-contained file (HTML, CSS, JS). Tabs: To-Do & Conversations, Music, Vlogs, Meetings, Cal/Map.
- `email-sync/Code.gs`: a mirror of the live Google Apps Script "Chasyn Email Sync". The live copy is the one that runs; keep this mirror in step.
- `firestore.rules`, `storage.rules`: mirrors of the published Firebase rules. They are also embedded as `var RULES = "..."` strings inside `publishRules()` and `publishStorageRules()` in Code.gs.
- `firebase-config.js`, `SETUP-TODO.md`: early setup notes.

## Publishing

- Site: commit and push to `main`. GitHub Pages updates in about a minute. Check with
  `curl -s "https://coloradochase.github.io/board/todo/?v=$RANDOM" | grep -c "<something new>"`.
- Apps Script (project id `1asl0_TRbAvK_AZA9zCUTLx7pJvY01yU3WDus_JGSbyGWmXb4RF1JrhMW`):
  there's no git bridge. Edits are made in the online editor (script.google.com), saved, then:
  - functions are run from the editor's function picker (pick by name, then Run; never click Debug),
  - changes that affect the web app (`doPost`) need Deploy > Manage deployments > edit > New version. The URL stays the same (`CAL_API` in todo/index.html).
  After editing, update `email-sync/Code.gs` here to match.
- Rules: change `firestore.rules` / `storage.rules`, copy the text into the matching `RULES` string in Code.gs, then run `publishRules()` or `publishStorageRules()` from the editor. Don't use the Firebase console Publish button (unreliable).

## Backend

- Firebase project `chasyn-board` (Blaze plan): Firestore + Google sign-in + Storage.
  Only accounts listed in Firestore `config/editors` can read or write (rules use `isEditor()`).
- Collections: tasks, emails, emailsMeta, emailsHidden, emailsPrefs, events, roadmap, meetings, songs, songFiles, vlogs, headerPhotos, config.
- Storage paths: `songs/{songId}/`, `vlogs/{vlogId}/` (thumbnails), `meetings/{meetId}/` (saved recordings), `photos/` (header reel, switched off with `REEL_ON = false`).
- Apps Script (runs as Chase):
  - `syncEmails` every 15 minutes: Gmail threads from the last 14 days, judged and titled by Gemini, written to `emails`. Cards are never deleted by the sync, only by the X on the board. One card per email chain (`threadKey`), out-of-office replies skipped.
  - Calendar sync (CHASYN and Life calendars) into `events`.
  - Meetings: audio uploads go to the Gemini Files API (kept 48 hours) through `doPost` actions meetStart / meetChunk / meetProcess. `processMeeting` writes summary, key points, action items, people, then the transcript in 15-minute parts. If Gemini is busy the meeting stays queued and the 15-minute trigger retries.
  - `MEET_MODELS` = gemini-3.5-flash, gemini-flash-latest, gemini-flash-lite-latest. Gemini key is Script Property `GEMINI_API_KEY` (free tier, "Chasyn Free" Google Cloud project). `TEAM` property: "Chase (artist), Becca (manager), Sam, Carson, Ryan".
  - One-off helpers you can run from the editor: backfill, tidyTitles, mergeDuplicates, meetingPeople, retryMeetingNow, fixMeetingPeople, addTeamMember.

## Team

PEOPLE in todo/index.html: Chase, Becca, Sam, Carson, Ryan. Colors (TEAM_COLOR): Chase #d9692b, Becca #b84f92, Sam #2f80c9, Carson #2e9a68, Ryan #7b5bd6.
Ryan's email is mapped in `EMAIL_NAME` so his own list shows first when he signs in. Ryan is the default vlog editor.

## Testing

There's no test suite. Before pushing UI changes, load the page in Playwright with Firebase mocked (a stub `firebase` compat object plus `window.__MOCK_USER__`) and screenshot the change on desktop and phone widths. Check the browser console for errors.
