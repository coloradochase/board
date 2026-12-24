# Chasyn board: notes for Claude

Chase Nutting (artist name Chasyn, Denver DJ and multi-instrumentalist) runs his team from this repo.
These notes carry over everything we set up together in claude.ai, so a new session can pick up where we left off.

## How Chase likes to work

- No em dashes anywhere he reads them (replies, UI text, commit messages). Use commas, colons and periods.
- Targeted, surgical edits. Don't rewrite whole files or redesign things he didn't ask about.
- Do the work, test it, publish it, then tell him in plain words what changed. He's not a developer.
- Never hand him technical steps (running functions in the Apps Script editor, terminal commands, publishing rules). Do them yourself with clasp, gh and tools/. Only real sign-in or approval screens are his.
- Never paste or type API keys or passwords. He does those himself (Script Properties, consoles).
- He approves OAuth, billing and permission prompts himself.

## What's in the repo

- `index.html` (root): the TV calendar board. **Another chat owns this file. Do not edit it.**
- `todo/index.html`: the team dashboard "Chasyn Management", live at https://coloradochase.github.io/board/todo/
  One self-contained file (HTML, CSS, JS). Tabs: To-Do & Conversations, Music, Vlogs, Meetings, Cal/Map.
- `email-sync/Code.gs`, `email-sync/appsscript.json`: the Google Apps Script "Chasyn Email Sync", pushed with clasp (see Publishing).
- `firestore.rules`, `storage.rules`: mirrors of the published Firebase rules. They are also embedded as `var RULES = "..."` strings inside `publishRules()` and `publishStorageRules()` in Code.gs.
- `firebase-config.js`, `SETUP-TODO.md`: early setup notes.

## Publishing

- Site: commit and push to `main`. GitHub Pages updates in about a minute. Check with
  `curl -s "https://coloradochase.github.io/board/todo/?v=$RANDOM" | grep -c "<something new>"`.
- Apps Script (project id `1asl0_TRbAvK_AZA9zCUTLx7pJvY01yU3WDus_JGSbyGWmXb4RF1JrhMW`):
  linked with clasp (set up 2026-12-05). clasp lives at `~/.local/bin/clasp` (not on PATH, use the full path),
  signed in as chasynmusic@gmail.com. `.clasp.json` at the repo root points at `email-sync/`, so `email-sync/Code.gs`
  and `email-sync/appsscript.json` are the real source now, not just a mirror.
  - Before editing: `~/.local/bin/clasp pull` into a scratch folder and diff against `email-sync/`, in case Chase edited in the online editor.
  - Publish code: `~/.local/bin/clasp push` from the repo root, then commit.
  - Keep `appsscript.json` complete: it holds the `webapp` block plus the calendar and firebase scopes. Pushing a manifest without them breaks things.
  - Functions still run from the editor's function picker (pick by name, then Run; never click Debug).
  - Changes that affect the web app (`doPost`) need a new version of the existing deployment so the URL stays the same (`CAL_API` in todo/index.html).
    Use `clasp list-deployments` to find its id, then `clasp update-deployment <id>`, or Deploy > Manage deployments > edit > New version in the editor.
- Rules: change `firestore.rules`, copy the text into the matching `RULES` string in Code.gs (keep the mirror in step), clasp push, then publish
  them yourself with `python3 -I tools/publish_rules.py firestore.rules` (same calls as `publishRules()`, using clasp's Google sign-in; it prints the
  previous ruleset name for rollback). Check with an unauthenticated REST read. Don't use the Firebase console Publish button (unreliable).

## Backend

- Firebase project `chasyn-board` (Blaze plan): Firestore + Google sign-in + Storage.
  Only accounts listed in Firestore `config/editors` can sign in to the team, and each tab is limited further by `access/tabs` (rules use `can('tab')`).
- Collections: tasks, emails, emailsMeta, emailsHidden, emailsPrefs, events, roadmap, meetings, songs, songFiles, vlogs, headerPhotos, teamColors, config, payments, finance.
- Finances tab (private): `payments` and `finance/access` are readable only by Chase (owner email hard-coded in the rules and `FIN_OWNER`) plus the emails he adds in `finance/access.emails` (the Access button, owner only). Not tied to `config/editors`. The Access picker reads names and emails from `finance/people` ({Name: email}, owner-only read, no page writes): I write it from `config/editors` via the Firestore REST API with clasp's token when the team changes.
- Invoices (bottom of Finances): `invoices` (same access as Finances) and `finance/invoice` (Chase's billing details, only he can write). `invoiceParse` in doPost turns a note into fields (`parseInvoice`); the page does all the math in cents (`invTotals`). `invLayout` is the one layout behind both the preview (SVG) and the PDF (jsPDF, loaded on demand).
  When Chase (only him) creates an invoice, `findInvoiceInMail` searches his Gmail for the deal, reads the threads and up to 2 contract PDFs, and fills in the draft. The amount he types is kept; the code compares it with the agreed one and warns ("Check this first"). To test it, push a temporary .gs file with a function that logs `findInvoiceInMail(parseInvoice(note, ''), note)`, run it in the editor, then delete the file.
  "Push to Gmail" on an unpaid invoice (only Chase) posts the PDF to `invoiceDraft`, which makes a Gmail draft (scope gmail.compose). Nothing is ever sent from the script.
  Who it goes to: `invoiceRoute` finds the client's own sentence about where to send or who to copy, and puts every address in it in To or Cc (only addresses from that conversation; strangers and Chase's own lines are ignored).
  W-9: Chase adds the PDF himself in Chasyn's information (`w9Save`). It lives in `finance/w9`, which has no rule on purpose, so only the script can read it. Never put it in the repo (it has his tax ID). `invoices.w9: true` (the Attach W-9 checkbox) adds it to the draft.
- Invoices and Incoming are linked: a new invoice also makes `payments/inv_{invoiceId}` (pending). Paid or reopened on either one changes both (`invStatusOps`), editing the invoice updates the card's amount, name and due date, and deleting an unpaid invoice removes its card. A matching hand-typed Incoming card (same amount, shared name) is replaced so money isn't counted twice (`invTwin`). If Chase deletes the card, it isn't made again.
- Finances "To review": put bank charges (from a connector or a bank CSV) into `payReview` with `python3 -I tools/add_review.py charges.json` (format in the script). Chase checks or X's each one, then "Add as one payment" makes one Outgoing payment with an `items` list (expand arrow on the card). Plaid connector: Claude's directory only has "Plaid Developer Tools", which can't read personal transactions, so the bank link is built into the dashboard instead.
- Bank (Plaid, read-only): "Connect bank" button in Finances (owner only) runs Plaid Link through `doPost` actions plaidLink / plaidExchange / plaidSync / plaidRemove in Code.gs. Chase enters Script Properties PLAID_CLIENT_ID, PLAID_SECRET, PLAID_ENV (sandbox or production) himself. Bank access tokens and sync cursors live only in Script Property PLAID_ITEMS. Transactions sync into Firestore `bankTx` (owner-only read, script-only write) every 3 hours from `syncEmails`, and on Refresh. `finance/bank` lists linked banks and status.
- To find charges for Chase ("expenses from Orlando"): `python3 -I tools/bank_tx.py 2026-11-10 2026-11-20 [words]` (Plaid amounts: positive = money out), pick the matching ones, write charges.json, then `python3 -I tools/add_review.py charges.json`. The quick-add box posts `payParse` to `doPost`, which checks Finances access with the caller's ID token, then asks Gemini (`parsePayment`). If the AI fails the page makes a rough local guess; every entry is checked in a form before saving.
- Music share link: Chase's "Copy share link" on the Music tab gets a secret key (Script Property MUSIC_SHARE, `musicLink` / `musicLinkReset` in doPost, Chase only). `todo/?music=KEY` shows a read-only Music page with no sign-in (`SHARE` / `body.share-music` in todo/index.html); songs come from the public `musicShare` action, audio plays from the Storage download URLs. "New link" turns the old link off.
- Music Key and BPM: `songs.key` / `songs.bpm`, read in the browser on upload by `songKeyBpm` (FFT chroma with Temperley key shapes, onset autocorrelation for tempo) in todo/index.html. Typed values set `kbSet: true` and are never overwritten.
- Storage paths: `songs/{songId}/`, `vlogs/{vlogId}/` (thumbnails), `meetings/{meetId}/` (saved recordings), `photos/` (header reel, switched off with `REEL_ON = false`).
- Apps Script (runs as Chase):
  - `syncEmails` every 15 minutes: Gmail threads from the last 14 days, judged and titled by Gemini, written to `emails`. Cards are never deleted by the sync, only by the X on the board. One card per email chain (`threadKey`), out-of-office replies skipped.
  - Calendar sync (CHASYN and Life calendars) into `events`.
  - Meetings: audio uploads go to the Gemini Files API (kept 48 hours) through `doPost` actions meetStart / meetChunk / meetProcess. `processMeeting` writes summary, key points, action items, people, then the transcript in 15-minute parts. If Gemini is busy the meeting stays queued and the 15-minute trigger retries.
  - `MEET_MODELS` = gemini-3.5-flash, gemini-flash-latest, gemini-flash-lite-latest. Gemini key is Script Property `GEMINI_API_KEY` (free tier, "Chasyn Free" Google Cloud project). `TEAM` property: "Chase (artist), Becca (manager), Sam, Carson, Ryan".
  - One-off helpers you can run from the editor: backfill, tidyTitles, mergeDuplicates, meetingPeople, retryMeetingNow, fixMeetingPeople, addTeamMember.

## Design

- The Dec 2026 restyle ("Warm minimal": softer palette, rounder cards, sliding tab pill with a white ring, redder urgent rows, team color chips) is one labeled CSS block at the end of the `<style>` in todo/index.html, plus the tab-pill script at the end of the page. The design before it is git tag `design-original`.
- Preview UI changes locally with Firebase mocked before pushing, and let Chase approve them.

## Team

PEOPLE in todo/index.html: Chase, Becca, Sam, Carson, Ryan. Default colors (TEAM_COLOR): Chase #d9692b, Becca #b84f92, Sam #2f80c9, Carson #2e9a68, Ryan #7b5bd6.
Each person can click their own name to pick a color from COLOR_CHOICES (8 colors, only ones nobody else has). Picks are saved in Firestore `teamColors/{name}` and every element with `data-person="Name"` gets that color through `--pc`.
Tab access: Chase's gear button (Settings, owner only) picks who sees each tab. Firestore `access/tabs` holds {todo, mail, music, vlogs, meetings, calendar: [emails]}; Finances still uses `finance/access`. Rules use `can('tab')` (Chase always passes) in firestore.rules and storage.rules, and Code.gs checks `tabOK(email, tab)` for calendar, meetings and widget actions. Tabs someone can't open never load; people without To-Do get `body.no-todo` (tasks stay public for the TV board, so that part is hidden, not locked). Ryan currently has only Vlogs. Settings > Add member (name + Google email) posts `addMember` to `doPost` (Chase only): it adds the email to `config/editors`, the name to `finance/people` and the TEAM property. New members start with no tabs and aren't in PEOPLE (no task assigning or color picking until added there). Ryan is the default vlog editor.

## Testing

There's no test suite. Before pushing UI changes, load the page in Playwright with Firebase mocked (a stub `firebase` compat object plus `window.__MOCK_USER__`) and screenshot the change on desktop and phone widths. Check the browser console for errors.
