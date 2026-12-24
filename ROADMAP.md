<!-- ants-roadmap-format: 1 -->
<!-- Generated from the Ants Terminal roadmap store. Edit it with roadmap_log; hand edits are discarded by the next write. -->
<!-- ants-roadmap-id-high-water: MUSI=442 -->

# Album Builder — Roadmap

Working roadmap for the Album Builder app. Tracks completed phases, in-flight findings, and upcoming work.

- **Specs:** `docs/specs/` (one per feature)
- **Plans:** `docs/plans/` (one per phase)
- **Status markers:** 📋 pending · 🚧 in progress · ✅ done

---

## Later — after 1.0

Ideas and larger work that no version below needs. Each moves into a named version block when it is scheduled.

Ideas not yet filed as items (carried from the old Future / deferred list):
- Group-by-artist tabs (Spec 00 roadmap)
- Tap-along LRC editor for manual alignment correction
- Multi-project (multiple Tracks/ folders open at once)
- Album cover compositing
- Bulk pre-alignment scheduler
- Recursive subfolder scanning under Tracks/
- WCAG 2.2 §4.1.3 live screen-reader announcement when a Spec 13 usage count changes (see Spec 13 § Out of scope (v1); check the current PyQt6 QAccessible binding first).
- Improve lyric alignment quality: instrumental intros/outros, repeated choruses, non-English lyrics, drifting word timings. Measure against a hand-aligned reference set; enhance AlignmentService, do not rewrite it.
- SQLite-backed library and analytics, once history outgrows per-album JSON (hundreds of approved albums, cross-album queries). Needs a Spec 10 amendment or a new spec.

- 📋 [MUSI-0356] **Music player — standalone experience & popular-app feature parity (v2 epic; sequenced AFTER Distribution).**
  (User request 2026-07-25: "copy as many features as you can from Spotify / WinAmp / any popular music player.") Continues the shipped "Fully-featured music player mode" epic (Phases A-G) toward a player that stands on its own. **Locked direction (2026-07-25, refined):** stay **one program** (not two executables), but treat the **two tabs as separate "apps"** — each a self-sufficient surface with **its own library browser**. The song library stays a **single shared source of truth** (the existing `Library` + `LibraryWatcher`): songs added from either tab update that shared library and **both tabs' library views refresh live**. So each tab shows "its own" library, but over one dataset. The Player tab thus browses and starts songs in place, never needing the curation tab. **Reuse-before-rewrite** on `Player` / `PlaybackController` / `PlayQueue` / `PlaylistStore` / `Library` / `UsageIndex`; every phase is spec-first + `/cold-eyes`. *Already shipped, not re-listed here:* play queue, shuffle/repeat, saved playlists, MPRIS media-key + lock-screen integration, tray, synced lyrics, ReplayGain volume levelling, cover art, full transport, cross-album usage indicator. **Planned phases (rough value-first order):**
  - **Phase MP-1 — Session continuity & resume.** Persist + restore the last active tab, the last-played track (extend the existing paused-at-zero restore), and **playback position** (the `last_position_seconds` v2 item already earmarked in Spec 06 / the overview) so playback resumes exactly where it stopped; also last volume, shuffle/repeat state, and window size/position. (Spotify and WinAmp both resume on launch.)
  - **Phase MP-2 — Player-tab as its own app (own library view over shared data).** Give the Player tab **its own `LibraryPane`** bound to the **same** `Library` + `LibraryWatcher` the curation tab uses — so both tabs show "their own" library over one shared dataset, and songs added from either side update the shared library and refresh **both** views live. Add an **"Add music" on-ramp** (drag-and-drop files/folders onto either tab, or a folder/file picker) that writes into the shared library. From the Player's own library: double-click / Enter to play, "play from here", and enqueue — listening never requires the curation tab. Delivers the locked "two apps, shared library" direction and removes the "where's my library?" confusion. (Folds in the drag-and-drop "Add music" suggestion, 2026-07-25.)
  - **Phase MP-3 — Library browsing power.** Incremental search/filter box (with a `/` or Ctrl+L keyboard-focus shortcut — folds in the instant-search suggestion, 2026-07-25), multi-column sort (title / artist / album / duration / date-added / play-count), jump-to-letter, and optional group-by-artist/album (folds in the deferred "Group-by-artist tabs" bullet). (Spotify search; WinAmp / foobar2000 media library.)
  - **Phase MP-4 — Personalization & history.** Favourites / star ratings, recently-played list, play counts, most-played, last-played timestamps — building on `UsageIndex`. Feeds smart playlists later. (Spotify "Liked Songs"; WinAmp ratings.)
  - **Phase MP-5 — Smart / auto playlists (optional).** Rules-based playlists ("top rated", "recently added", "never played") on top of the Phase D playlists + Phase MP-4 metadata. (foobar2000 / MusicBee autoplaylists.)
  - **Phase MP-6 — Mini / compact player.** A small always-on-top compact window or bar for background listening. (WinAmp mini-mode; Spotify miniplayer.)
  - **Phase MP-7 — Audiophile engine (BIG — blocked on retiring `QMediaPlayer`).** Graphic equalizer + presets, gapless playback, crossfade, ReplayGain pre-amp, and optional visualizer/spectrum. All of these require replacing QtMultimedia's `QMediaPlayer` with a raw `QAudioSink` / GStreamer / miniaudio pipeline (per the 2026-07-18 Phase F audio-effects spike) — its own multi-phase, higher-risk sub-epic. (WinAmp EQ + visualizer; audiophile players' gapless/crossfade.)
  - **Phase MP-8 — Extras (survey; pick as desired).** Sleep timer, playback speed / pitch, A-B repeat, "play next" / queue history, drag-and-drop files or folders to enqueue (distinct from the library-add drop in MP-2), expanded global keyboard shortcuts, context-menu "go to album / artist", and optional Last.fm scrobbling. **Out of scope (carry-forward from the A-G epic):** streaming / Spotify integration, CD ripping, bulk tag editing, Discord presence.
  Decisions (2026-09-28, with the user): Phase MP-2 (Player tab's
  own library) moves up and is next, ahead of MP-1, on the user's ask:
  "The player still doesn't have a library of its own (should replicate
  the Album Builder tab)." MP-2 also switches the now-playing detail
  order to Title / Artist / Album, the common order. Languages
  (MUSI-0368) follow MP-2.
  Progress (2026-09-28), Phase MP-2: SHIPPED except the "Add music"
  on-ramp. Spec 18 amended (review-contract loops 6-7, 8 findings fixed,
  accepted at the cap) and built: LibraryPane(player_mode=True) is the
  Player tab's left column over the shared LibraryWatcher; activation
  plays from here; curation-only columns hidden; card order Title /
  Artist / Album. TC-18-25..32. The Add-music drop/picker is deferred to
  its own item: it writes into Tracks/, which needs its own decision.
  Follow-up owed (2026-09-28): promised the Hub website session
  (ants-projects-hub-website) new Player-tab screenshots once MP-2 ships
  in a release. After the next release: shoot with the demo library
  (~/.cache/album-builder-demo), put PNGs in
  /mnt/Emulators/aph-handoff/album-builder/ with a one-line description
  each, and message that session. It already has the page corrections.
  Follow-up done (2026-09-28): v0.9.0 released; Player-tab screenshots
  (English + Arabic, demo library) put in
  /mnt/Emulators/aph-handoff/album-builder/ and the Hub website session
  messaged (mailbox id 145).
  Decided (owner, 2026-11-04): cut 1.0.0 first, then start Phase MP-1
  (session continuity) ahead of Flatpak and OBS.
  Phase MP-1 spec: docs/specs/26-session-continuity.md, accepted
  2026-11-04 after two cold review loops (the cap): 15 findings fixed,
  none deferred. The second loop's 6 fixes were read by no reviewer, so
  the build is their check. Loop log:
  docs/reviews/26-session-continuity-loop-log.md.
  Decided (owner, 2026-11-04) for MP-1: the restored song waits
  paused at its saved spot (never auto-plays), and the play queue is
  restored too, not only the song. Next: build Spec 26. In the same
  commit amend Specs 00, 06 and 10 (Spec 26 §11) and optionally
  Spec 15's "Default tab on launch" line. INV-8 needs a run by hand
  with AB_INTEGRATION_AUDIO=1; INV-15 (maximised) needs a check by
  hand on KDE and on Windows (ssh wintest).
  Progress (2026-11-05), Phase MP-1: BUILT to Spec 26
  (docs/specs/26-session-continuity.md). The song resumes paused at its
  spot; queue, shuffle, repeat, last tab and maximised window restore.
  TC-26-01..16 locked. TC-26-08 run by hand with AB_INTEGRATION_AUDIO=1
  on 2026-11-05: all three routes (Play, PlayPause, row button) pass.
  Still owed before release: INV-15 by hand on KDE and on Windows (ssh
  wintest), un-maximising back to the saved size. Specs 00, 06, 10, 15
  and 21 amended in the same commit (Spec 21 was missing from Spec 26
  §11's list).
  Progress (2026-11-05), MP-1 INV-15: checked on KDE (private
  kwin_wayland --virtual session) and on Windows 10 (ssh wintest). KDE
  found a bug: the maximised size was saved as the normal one, so
  un-maximising after a relaunch stayed full screen. Fixed in e07ddc6.
  Both now pass. Nothing is owed before the release that carries MP-1.
  MP-1 shipped in 1.1.0 (2026-11-13).
  Progress (2026-11-05), Phase MP-3: search and click-to-sort already
  existed (Spec 01). Added Ctrl+F to focus the current tab's search box
  (TC-01-25; Ctrl+F rather than the bullet's "/ or Ctrl+L", being the
  usual find key, and free). Still open in MP-3: date-added sort,
  jump-to-letter, group-by-artist/album. Play-count sort waits on MP-4's
  play counts.
  MP-3 check (2026-11-05): jump-to-letter already works. With the
  library table focused, typing a letter moves to the first title
  starting with it (Qt type-ahead; probed offscreen on the demo library:
  "s" -> Slow Tide, "w" -> Walking Home Late).
  Decided (owner, 2026-11-18): (a) no sort by date added. Linux has
  no real "added" date, only the file's last-change time, which a tag
  edit resets. (b) Group by artist or album waits for MP-4 (favourites,
  play counts); browsing is then designed as one piece.
  Decided (owner, 2026-11-18) for Phase MP-4: (a) a favourite heart,
  not star ratings; (b) play counts, last-played times and hearts live
  in the app's own file, never in the song files' tags, so renaming or
  moving a song file loses them; (c) a song counts as played once half
  of it, or 4 minutes, has played (Last.fm's rule); (d) the Player tab
  offers three ready-made lists: Favourites, Recently played, Most
  played. Checked 2026-11-18: no play count, favourite or rating exists
  in src/ yet; state.json keeps only last_played_track_path. Next:
  write the MP-4 spec (new saved data, so likely the review-contract
  gate).
  2026-11-18: MP-4 spec docs/specs/29-play-history.md passed the
  review-contract gate at its 2-loop cap (11 verified findings, all
  fixed, 1 dismissed; calm cap). Status accepted; ready to build. Loop
  log: docs/reviews/29-play-history-loop-log.md. No deferred tail.
  2026-11-18: Phase MP-4 BUILT to docs/specs/29-play-history.md
  (status implemented): hearts, play counts, and the Favourites /
  Recently played / Most played rows in the Playlists tab. Specs 00,
  06, 10, 11, 17, 18 amended. MP-3's play-count sort is delivered by
  the Player tab's Plays column. MP-3 (held by the owner until MP-4
  shipped) is next.
  Decided (owner, 2026-11-20) for MP-3: group by artist or album
  as a side list that filters the songs (foobar2000 style), not
  fold-out headings, which would rebuild the table as a tree.
  2026-11-20: Phase MP-3 BUILT. A Group drop-down beside the search
  box (No grouping / By artist / By album) shows the side list in
  both tabs; the search narrows within the pick. Spec 01 amended,
  TC-01-26..28. The choice is not saved between launches. MP-3 is
  complete. Next: Phase MP-5 (smart playlists) or MP-6 (mini
  player), the owner's pick.
  Decided (owner, 2026-11-20): build all of MP-5 and MP-6, order the
  author's call: MP-6 first, then the full rule-based MP-5, with
  "Never played" and "Recently added" as ready-made examples in it.
  MP-6 choices: swap (the mini player replaces the full window), shows
  cover, title, artist, Back/Play/Next, progress, volume and heart;
  on top by default with a pin to turn it off; closing in mini mode
  reopens as mini in the same spot. Spec: docs/specs/30-mini-player.md
  (accepted 2026-11-20; no review-contract run, judged cheap to redo).
  MP-6 built 2026-11-20 to docs/specs/30-mini-player.md (TC-30-01..12
  pass). Owed before release: on-top and position checked by hand on the
  real KDE Wayland desktop and on Windows; the new glyphs by eye. The
  KWin scripts were run once in a private kwin_wayland --virtual
  session: move, keep-above on/off and the position read all worked.
  Next: the full rule-based MP-5.
  MP-5 spec: docs/specs/31-smart-playlists.md, accepted 2026-11-20 after
  review-contract (2 loops, cap; 15 verified findings, all fixed; calm
  cap). Loop log: docs/reviews/31-smart-playlists-loop-log.md. MP-5 built 2026-12-03; Spec 31 status implemented.
  Pre-1.3.0 checks, 2026-12-22: MUSI-0411/0412 (mini player width and theme) fixed
  in 0aa6ebf. Windows 10 (ssh wintest, main build run 51141050816):
  mini player on top, pin off/on, close in mini and relaunch at the
  same spot all pass; Spec 29/30 glyphs render. Linux offscreen: Spec
  31 editor fits in en/de/ar/he; "New smart" fits at 1280 px. Still
  owed: on-top and position by hand on the real KDE Wayland desktop.
  2026-12-23, owner asked for the mini player check to be automated:
  real clicks, drags and keys in a private kwin_wayland 6.8.4 session,
  41 checks, all pass (on top, pin on/off, controls, move, resize,
  swap both ways, close and relaunch at the same spot, and recovery
  from a copy of Perch 2.0.2's resize). Nothing owed for MP-6.
  **Layman:** Give the player tab the everyday features people expect from Spotify or WinAmp, such as resuming where you left off and favourites.
  Kind: implement.

- 🚫 [MUSI-0369] **Native-speaker check of the seven translation catalogs.**
  The af/ar/he/es/fr/de/pt catalogs in src/album_builder/translations/
  were machine-drafted (Spec 25 §Out of scope; README says so). A
  native speaker per language should read them in the running app.
  TC-25-03/04 keep the files complete; they cannot judge wording.
  Progress (2026-09-28): second AI proofread by two other sessions
  (es/fr/de/pt; ar/he/af). 36 of 39 suggestions applied after checking
  each against its call site; 3 rejected (New, System default, Track).
  Commit 8a90021. Native-speaker review still owed.
  2026-11-05, owner: no native speakers available, so use other AIs, as
  Groundwork and demoreel did. Plan: a small script (port of
  /mnt/Emulators/claude-scratch/demoreel-gemini/pogem.py with
  Groundwork's per-language RULES and RTL-mark handling) writes one
  prompt per language as "N | English | draft" with a context note per
  line, and applies a reply only if every code, line and {placeholder}
  checks out. Gemini (High/Pro) via Claude in Chrome; DeepSeek as a
  second opinion. Claude judges each suggestion against its call site;
  register and term choices go to the owner. One commit per language;
  the item stays open, since an AI pass improves a draft but never
  confirms it. Runs after MUSI-0398..0404, so their new strings are
  checked too.
  2026-11-05, owner: wait for claude-config's shared ~/.claude
  translation tool (free models, back-translation, escalation) rather
  than run the remaining DeepSeek/Gemini passes by hand. Answers on
  this project's format and checks sent to claude-config (msg 1558).
  2026-11-11: es/fr/pt/af/ar/he checked with the shared
  ~/.claude/tools/translate-review (free models, back-translation).
  Each doubt judged against its call site. Applied 4: es Used-column
  screen-reader name says "count" (6af7237); pt toast name
  Notificação, not Aviso (b82d2f1); af "Now playing" Speel tans, not
  the command Speel nou (07d20e4); ar Used header no longer reads as
  "User" (a46d0b1). fr and he: no change. Rejected: rewordings, and
  Hebrew levelling fixes (the proposed text was ungrammatical; each
  catalog names levelling consistently, with the menu entry spelling
  out volume levelling). The optional Gemini/DeepSeek second opinion
  (chrome.txt) was not run. Scratch moved to
  /mnt/Emulators/.claude/Scratchpad/Album_Builder/album-gemini/;
  pogem.py is now under Scratchpad/demoreel/demoreel-gemini/.
  Native-speaker check still owed.
  2026-11-13, owner: Afrikaans "gelykmaking" stays as the word for
  levelling. The Arabic suggestions for "Levelling reference" and
  "symlink folder" are not applied; they wait for the native speaker.
  2026-11-20, owner: closed; the app is not held up for a
  native-speaker check. Instead README "Languages" and the new
  CONTRIBUTING.md ask native speakers to report wording fixes as
  GitHub issues; the website gets the same ask. An email contact may
  be added once the owner sets one up.
  **Layman:** Have a fluent speaker of each language check the app's wording.
  Kind: doc.
  Source: in-session-2026-09-28.

- ✅ [MUSI-0389] **The app can update itself to the newest release.**
  Covers both shipped builds: the Linux AppImage and the Windows
  zip. Open questions for the design: check on start or only on
  request; ask before installing or install silently; how the
  download is verified before it replaces the running copy; what
  happens when the check is offline. The AppImage has an existing
  update mechanism (embedded update information plus zsync) worth
  weighing against a custom check of the GitHub releases page.
  The launcher that runs a live checkout must not self-update.
  Decided (owner, 2026-11-04): check on start at most once a day;
  always ask before installing; the AppImage uses its built-in zsync
  update information. Offline and verification answers are still open
  for the spec.
  Decided (owner, 2026-11-18):
  (1) Offline: the daily check fails quietly and tries
  again next day; only a "Check for updates" you start yourself says it
  could not reach GitHub. (2) Verifying a download before it replaces
  the running copy: each release publishes a checksum
  file signed with a project key; the app carries the public key and
  refuses a download whose signature or checksum does not match. Also
  settled by Spec 27: a copy installed from the openSUSE package never
  updates itself; zypper does that. Next: write the spec.
  Decided (owner, 2026-11-18, while specifying):
  (3) The release workflow signs automatically with a key held as a
  GitHub Actions secret; uploading the secret waits for the owner's
  go-ahead. (4) The AppImage downloads the whole new file and checks
  its signature; the release also publishes zsync data so outside
  AppImage updater tools can do small updates (replaces the
  2026-11-04 "uses zsync" answer: in-app zsync needs a second
  bundled program). (5) A "Check for updates automatically" switch,
  on by default. (6) The offer has three buttons: Install now,
  Remind me tomorrow, Skip this version.
  Spec: docs/specs/28-self-update.md.
  Spec 28 reviewed (review-contract, 2026-11-18): 2 loops of 2,
  capped calm; 20 findings verified, 18 fixed, Status accepted. Two
  design questions wait for the owner, written in Spec 28 §14 with
  recommendations: (1) a Windows copy with no albums folder set
  keeps Albums/ and state.json in its working directory, so §4.6's
  "install folder holds only the app" check can refuse it -
  recommended: the swap replaces only AlbumBuilder.exe and
  _internal\ and the check goes; (2) a copy that misses the
  key-rotation release can never verify a later one - recommended:
  SHA256SUMS.sig may carry one line per key. Loop log:
  docs/reviews/28-self-update-loop-log.md. Commits 66002a2, e6f67e5.
  Decided (owner, 2026-11-18, after the review): (7) SHA256SUMS.sig
  may carry one signature line per key. (8) Windows gets an
  installer first (MUSI-0406); a Windows update downloads and
  quietly runs the signed installer. The zip stays as a portable
  version that does not update itself. Both written into Spec 28;
  its §14 questions are closed. Blocked by MUSI-0406 for the Windows
  half only; the Linux half can be built now.
  Decided (owner, 2026-11-18, question round): (9) Next: apply
  Spec 28 §11's amendments, then build the Linux half. (10) Signing
  key: the claude-config session backs up all keys; generate the key
  and hand the private half to claude-config for backup before
  uploading it as RELEASE_SIGNING_KEY.
  Progress (2026-11-18): Linux half BUILT (commits 6fdc5fa, cf7a1a7;
  build fix 0699c64). Specs 00/10/23/27 amended (eefdebe). Local
  AppImage build: update info embedded, .zsync written, bundled Python
  reaches GitHub over HTTPS via certifi. Real check against GitHub:
  running 1.1.0 -> newest; running 1.0.0 -> not ready (v1.1.0 is not
  signed). Remaining: (a) generate the key, back it up through the
  claude-config session (msg 2222/2223, no reply yet), add it to
  TRUSTED_KEYS, gh secret set RELEASE_SIGNING_KEY; until then
  release-sign.yml fails at Sign and nothing is offered. (b) The first
  signed release proves the end-to-end row of Spec 28 §10. (c) The
  Windows half waits for MUSI-0406.
  Key done (2026-11-18): generated to
  ~/.config/album-builder-release/signing.key (600, dir 700; the
  working copy, kept); public half in TRUSTED_KEYS (f45f667, key id
  43f74035ce2eab1a); RELEASE_SIGNING_KEY secret set on GitHub. A
  dummy SHA256SUMS signed with it verifies against TRUSTED_KEYS.
  Backup: path sent to claude-config, which adds it to
  ~/.claude/key-backup/make-backup.sh and runs it when the owner is at
  the machine (passphrase pop-up); confirmation pending. Remaining: the
  next tagged release is the first signed one and proves Spec 28 §10's
  end-to-end row; the Windows half waits for MUSI-0406.
  Backup confirmed (2026-11-18, claude-config): the release key is in
  ~/.claude/key-backup/keys.tar.gpg (claude-config commit 10da997);
  make-backup.sh decrypted it byte-identical. A replaced key needs the
  backup re-run: message claude-config.
  2026-11-18: v1.2.0 shipped the Linux updater and is the first signed
  release (SHA256SUMS.sig verified locally against TRUSTED_KEYS; its
  first tag-triggered signing run failed and was fixed in 372e0b0, then
  signed by a manual run). v1.1.0 has no updater, so Spec 28 §10's end
  to end row is proven only when a v1.2.0 AppImage updates itself to the
  next release.
  Windows half built 2026-11-18 with the installer (MUSI-0406,
  09339c0): TC-28-08 locked; the quiet update mode checked on the
  Windows test machine with a same-version test build. Owed at the
  next release: README's "Updates" section gains Windows and the
  Windows download section gains the installer; then Spec 28 §10's
  end-to-end row on both halves (a v1.2.0 AppImage, and a copy
  installed from the next release's installer updating to the one
  after, since v1.2.0 has no installer).
  2026-12-23: the published 1.2.0 AppImage updated itself to 1.3.0 in a
  private session: daily check, offer, download with the listed SHA-256,
  replace, Restart now. Still owed (Spec 28 §10): an installed Windows
  copy and an MSI copy, which first exist in 1.3.0, so they are proven by
  the next release.
  2026-12-23: Spec 28 §10's end-to-end row is proven on all kinds, from
  1.3.0 to the published 1.3.1. AppImage: updated itself, and the new file
  has the SHA-256 the signed list names. Windows installer copy: updated
  itself, reopened as 1.3.1, kept its settings and removed the downloaded
  installer. MSI copy: offered the download page, no Install now, and
  downloaded nothing.
  **Layman:** The app tells you when a newer version is out and can install it for you, so you never have to download it by hand.
  Kind: feature.
  Source: user-request-2026-10-10.
  Lanes: services, ui, packaging.
  Blocked-by: MUSI-0406.

- 💭 [MUSI-0391] **Report PDFs with Chinese, Japanese or Korean lyrics embed a font some printers reject.**
  Measured 2026-10-15: text no named report font covers falls back per
  glyph to a system font. For CJK that is Noto Sans CJK (CFF OpenType),
  which WeasyPrint 70 embeds in a form poppler reports as "Embedded font
  file may be invalid". WeasyPrint's full_fonts=True did not help with
  Cantarell, and with Noto Sans CJK it ran past two minutes without
  finishing. Options if it matters: bundle a TrueType CJK font, or accept
  it. Spec 09 Fonts names this case.
  **Layman:** If a song's lyrics are in Chinese, Japanese or Korean, the printed report may show those characters in the wrong font on some printers.
  Kind: fix.
  Source: in-session-2026-10-15 MUSI-0390 review.

- 📋 [MUSI-0394] **Store listings: Flatpak/Flathub (Dist-4) and openSUSE OBS packages (Dist-5).**
  Split from MUSI-0355 when the owner chose to cut 1.0.0 first
  (2026-11-04). Phase detail stays in MUSI-0355's body. Each phase
  needs its own spec. Each ends in a publish under the owner's
  accounts, so the owner does or approves that step.
  Order: Dist-4 (Flatpak/Flathub), then Dist-5 (OBS, reusing the
  OBS project the "finbreak" session set up).
  Decided (owner, 2026-11-18): Dist-4 (Flathub) is paused. The app ID
  question waits with it; io.github.milnet01.AlbumBuilder stays the
  working id (no domain check needed). Found while researching Dist-4: Flathub's
  generative-AI policy (in force 2026-09-09) bars AI tools from opening
  or writing submission PRs and replies, penalty up to a permanent ban
  (quoted in Ants_Terminal/packaging/flatpak/FLATHUB.md). finbreak's
  submission was declined for being AI-assisted (finbreak ROADMAP,
  Discourse topic 12873). Album Builder's code is largely AI-written, so
  a listing is unlikely and a try risks the owner's Flathub standing for
  other apps. A self-hosted .flatpak bundle adds little over the
  AppImage. Measured for whoever resumes it: KDE runtime 6.11 ships
  Pango, Cairo, GDK-PixBuf, HarfBuzz, fontconfig and Qt's FFmpeg and
  GStreamer media plugins; com.riverbankcomputing.PyQt.BaseApp//6.11
  ships PyQt6 with QtMultimedia on Python 3.13. Dist-5 (OBS) is not
  affected by this and can go ahead.
  Dist-5 spec: docs/specs/27-obs-packages.md, accepted 2026-11-05 with
  no review gate (cheap to redo; nothing publishes before the owner
  approves). Tumbleweed only for now: Leap 16.0's weasyprint 65.1 and
  platformdirs 4.3.8 are below requirements.txt's floors.
  Progress (2026-11-05), Dist-5: BUILT to Spec 27. pyproject.toml now
  makes a complete wheel; packaging/obs/ holds the RPM recipe, metainfo,
  obs-setup.sh, obs-submit.sh and rpm-smoke.sh (new CI job "rpm"). The
  package installs and runs on a clean Tumbleweed container.
  First OBS publish (owner's go-ahead, 2026-11-18): obs-setup.sh
  created home:milnet:album-builder; obs-submit.sh 1.1.0 committed
  revision 1; the Tumbleweed x86_64 build succeeded
  (album-builder-1.1.0-1.1.noarch.rpm). Dist-5 is done; Dist-4 stays
  paused.
  **Layman:** List the app on Flathub and in openSUSE's package system, so people can install it from their app store.
  Kind: package.
  Source: user-decision-2026-11-04.
  Lanes: packaging.

- ✅ [MUSI-0395] **Two real-audio player tests fail on a pytest-qt check, not on the player.**
  With AB_INTEGRATION_AUDIO=1, tests/services/test_player.py::test_missing_source_emits_error
  and ::test_set_source_clears_error_state fail with "waitUntil() callback
  must return None, True or False, returned []". Seen 2026-11-05 on main at
  b4c0e4d (code untouched) as well as with Spec 26. The callback returns a
  list; wrapping it in bool() is the likely fix. CI skips these tests, so
  nothing else caught it.
  Fixed 2026-11-05: both callbacks wrapped in bool().
  test_set_source_clears_error_state then passed;
  test_missing_source_emits_error exposed a real double-error bug, fixed
  as MUSI-0397.
  **Layman:** Two of the by-hand audio tests break before they test anything, so they no longer check what they were written for.
  Kind: test.
  Source: found-2026-11-05-building-spec-26.

- ✅ [MUSI-0396] **Under heavy machine load, a lyrics-alignment test errors on a stray worker signal.**
  Seen 2026-11-05 under load: an ERROR at setup of
  test_cancel_for_unknown_path_is_noop, "TypeError: () missing 1 required
  positional argument: '_path'". Cause: earlier tests in
  test_alignment_service.py ended with their FakeWorker still alive. The
  service and worker reference each other through the signal lambdas, so
  the cycle collector freed them later; it clears the lambdas' `_path`
  defaults, and a queued `finished` delivered after that raised the error
  in the next test. On 2026-11-05 a scratch script reproduced it 20 of 20
  times (worker done, collect, then deliver) and 0 of 20 when delivery
  comes first.
  Fix, test-only: an autouse fixture waits for every FakeWorker and
  delivers its queued signals at teardown, failing the test that leaves a
  worker running. The app keeps one AlignmentService for its lifetime.
  **Layman:** When the computer is very busy, one lyrics test reports an error that has nothing to do with the code it tests.
  Kind: investigate.
  Source: found-2026-11-05-building-spec-26.

- ✅ [MUSI-0397] **A missing track file showed two error pop-ups, and the first did not name the file.**
  Qt fires errorOccurred ("Could not open file", no path) and then
  InvalidMedia for a missing file; Player emitted an error for each. Now
  _on_error names the path (Spec 06 §Errors' "Track file not found:
  <path>") and the InvalidMedia branch stays quiet when the source is
  already in ERROR. Unit test: test_missing_file_reports_once_with_path.
  **Layman:** Pressing play on a track whose file is gone now shows one message, "Track file not found", with the file's location.
  Kind: fix.
  Source: found-2026-11-05-fixing-MUSI-0395.

- ✅ [MUSI-0406] **A Windows installer for Album Builder.**
  Owner, 2026-11-18: build an installer before Windows self-update
  (MUSI-0389); Windows updates then download and quietly run the
  signed installer. The zip stays as a portable download that does
  not update itself. Amends Spec 24, whose deliverable is a portable
  unzip-and-run folder with no installer.
  Spec 28 binds to: the asset name
  AlbumBuilder-<V>-windows-x64-setup.exe; an install-kind.txt reading
  "installer" beside AlbumBuilder.exe (the zip has none); a quiet
  mode that asks nothing, closes the running app, installs, and
  starts the new version.
  For the design: per-user install (no admin prompt, under
  %LOCALAPPDATA%\Programs); Inno Setup is the usual free tool; where
  albums go when no albums_folder is set (app.py
  _resolve_project_root falls back to the working directory, which a
  Start menu shortcut would make the install folder); uninstall keeps
  the user's albums and settings. The unsigned installer still shows
  SmartScreen's unknown-publisher warning (code signing deferred by
  Spec 24).
  Decided (owner, 2026-11-18): with no albums_folder set, albums
  go in Music\Album Builder. The installer is Windows-only; Linux
  keeps the AppImage. Per-user install stays the design default
  (the owner did not pick between per-user and all-users).
  For the Windows half of Spec 28 (2026-11-18): updater.py's
  _UPDATING_KINDS gains WINDOWS; release-sign.yml's wait list gains
  the setup.exe. --version imports cryptography and certifi, so a
  bundle missing either fails CI, but nothing checks that certifi's
  cacert.pem data file is bundled; a missing one makes every daily
  check fail silently. Check it in the Windows --selftest or by hand.
  Progress (2026-11-18): BUILT. Spec 24 amended (§4.7, INV-24-12..14,
  TC-24-05/06); Spec 28's Windows half built with it (TC-28-08).
  packaging/windows/album-builder.iss, compiled by build-windows.ps1
  stage 8 with Inno Setup 7.1.1 (pinned by version and SHA-256).
  Per-user, %LOCALAPPDATA%\Programs\Album Builder; installs
  install-kind.txt; quiet update mode /SILENT /SUPPRESSMSGBOXES
  /NORESTART /UPDATE /WAITPID=<pid>. Installed copies with no
  albums_folder use Music\Album Builder; the zip is unchanged.
  windows.yml installs, runs and uninstalls it on the runner and
  uploads it; release-sign.yml waits for it. --selftest now checks
  certifi's CA file. Still owed: a test build on the Windows test
  machine (install, Start menu launch, albums folder, uninstall).
  The README's Windows and Updates sections change in the release
  that ships the installer.
  Checked on the Windows test machine (2026-11-18, test build from
  windows.yml run 44326364386): silent install to
  %LOCALAPPDATA%\Programs\Album Builder with install-kind.txt, Start
  menu entry and uninstall entry; launched from the Start menu, it
  kept albums in Music\Album Builder and wrote nothing into its
  install folder. The quiet update mode waited while the app ran,
  left its files alone, installed once the app closed, and started
  it again. Uninstall removed the program, shortcut and uninstall
  entry, and kept settings and Music\Album Builder. Test leftovers
  removed. The README sections and the real update to the next
  release are MUSI-0389's.
  **Layman:** Windows users install Album Builder like any other program, with a Start menu entry and an uninstaller, and updates install themselves.
  Kind: package.
  Source: user-request-2026-11-18.
  Lanes: packaging.

- ✅ [MUSI-0407] **A Windows MSI installer beside the EXE installer and the portable zip.**
  Decided (owner, 2026-11-18): keep the EXE installer and the
  portable zip, and add an MSI. The MSI installs for everyone on the
  PC (asks for the administrator password once). A copy installed
  from the MSI tells the user when a new version is out and links to
  the download page; it never installs an update itself. Build it
  before MP-4 (MUSI-0356), so the next release ships all three
  Windows downloads. Build tool: WiX Toolset 7; the build accepts its
  OSMF licence (owner's choice; the fee applies only from US$10,000
  a year of revenue-generating use, and Album Builder earns nothing).
  Amends Spec 24 (§4.8) and Spec 28 (a third install kind).
  Built 2026-11-18 (294a13a specs, ddc7bbe code). Windows build run
  44332140796 green, including its MSI install/run/uninstall step.
  Checked on the Windows test machine: installs for all users (exit
  0, marker msi, all-users Start menu and Installed-apps entries);
  as a normal user the self-test's PDF render passes from Program
  Files and the app opens from the Start menu, albums folder in
  Music\Album Builder; uninstall removes the program and keeps the
  settings. Owed at the next release: README's Windows download
  section gains the MSI (beside MUSI-0389's installer and Updates
  lines).
  **Layman:** Windows users get a third download: an MSI installer, the kind IT departments use, which installs Album Builder for everyone on the PC.
  Kind: package.
  Source: user-request-2026-11-18.
  Lanes: packaging, services, ui.

- ✅ [MUSI-0408] **A playlists.json that is not valid UTF-8 crashes launch.**
  persistence/playlist_io.py::load_playlists runs raw_bytes.decode("utf-8")
  before json.loads. PlaylistStore.__init__ catches (json.JSONDecodeError,
  UnreadableSchemaError, SchemaTooNewError, OSError), which does not
  include UnicodeDecodeError, so it escapes and launch fails. Reproduced
  2026-11-18: a playlists.json starting with bytes FF FE, then
  PlaylistStore(root) -> UnicodeDecodeError. Spec 17 §Persistence & schema
  promises start-empty + .corrupt.bak for a corrupt file. Fix: treat
  UnicodeDecodeError as unreadable (decode inside load_playlists and raise
  UnreadableSchemaError, or add it to the tuple), with a regression test.
  Spec 29's PlayHistory must not copy the narrow tuple.
  Done 2026-11-18: load_playlists raises UnreadableSchemaError on non-UTF-8
  bytes; TC-17-09 and TC-17-26 amended and tested.
  **Layman:** If the saved playlists file gets garbled, the app refuses to start instead of starting with no playlists and keeping the bad file aside.
  Kind: review-fix.
  Source: review-contract-2026-11-18 (Spec 29 loop 2).

- ✅ [MUSI-0409] **Saved playlists are not written on quit, so an edit just before closing can be lost.**
  Read 2026-11-18: MainWindow.closeEvent flushes AlbumStore, state
  and (since Spec 29) PlayHistory, but nothing calls
  PlaylistStore.flush(); its DebouncedWriter waits 250 ms, and its
  timer never fires once the app has quit. Unverified by a run.
  Fix: flush it in closeEvent beside PlayHistory.flush(), with a
  test that edits a playlist and closes at once.
  Fixed 2026-11-18: closeEvent now calls PlaylistStore.flush()
  in its own try, after PlayHistory.flush(). TC-17-31
  (tests/ui/test_TC_17_31_close_flushes_playlists.py) failed
  before the fix (playlists.json held no playlists) and passes
  after. Spec 17 amended.
  **Layman:** A change to a saved playlist made in the last quarter-second before you close the app may not be kept.
  Kind: fix.
  Source: found-while-building-spec-29-2026-11-18.

- ✅ [MUSI-0410] **A playlists.json written by a newer app is moved aside and overwritten on the first save.**
  PlaylistStore.__init__ treats SchemaTooNewError like a corrupt file:
  load_failed is set, so the first save renames playlists.json to
  .corrupt.bak and writes the older schema in its place. PlayHistory and
  SmartPlaylistStore instead set read_only and never write a newer file.
  Spec 17's startup-degradation row says the file is not overwritten.
  Fix: a read_only branch, as the other two stores have, and a toast.
  Found by the Spec 31 readability read, 2026-12-03 (lead, checked by
  reading services/playlist_store.py).
  **Layman:** If you open your saved playlists with an older copy of the app after using a newer one, the older app can replace them with an empty list (the newer file is kept as a backup copy).
  Kind: fix.
  Source: readability-read-2026-12-03.

- ✅ [MUSI-0411] **Mini player squeezes its title, buttons and progress bar below about 560 px.**
  Measured 2026-12-22 offscreen on the demo library: at 360 and 420 px
  (the floor and the default) the title column is 15 px wide, Next is
  clipped and the progress bar is a dot; at 560 px it lays out. Fixed
  widths alone sum to about 430 px. Spec 30 §10 says it fits at 360 px.
  Blocks 1.3.0. Choice: raise the floor and default, or two rows.
  Evidence: Scratchpad/Album_Builder/shots/sheet-mini2.png.
  Fixed 2026-12-22 in 0aa6ebf: floor and default 560 px (owner's
  choice), TC-30-13.
  Release note (1.3.0): no CHANGELOG entry; no released version had this
  fault.
  **Layman:** At its normal size the mini player cuts the song title to two letters and clips the Back/Play/Next buttons.
  Kind: fix.
  Source: in-session-2026-12-22 pre-release check.

- ✅ [MUSI-0412] **Mini player ignores the app's theme.**
  It is a top-level window with no parent, so MainWindow.setStyleSheet
  never reaches it, and _apply_theme does not restyle it. Blocks 1.3.0.
  Fixed 2026-12-22 in 0aa6ebf: _apply_theme styles the mini player too,
  TC-30-14.
  Release note (1.3.0): no CHANGELOG entry; no released version had this
  fault.
  **Layman:** The mini player shows in the plain system colours instead of the app's chosen theme.
  Kind: fix.
  Source: in-session-2026-12-22 pre-release check.

- 📋 [MUSI-0413] **Hear the join between songs, and set the gap between them.**
  Album sequencing tools have it: Sonoris DDP Creator "Adjust and
  playback transitions between tracks with pre-roll." Gap saved per
  album and listed in the report and M3U. Not gapless/crossfade (MP-7).
  **Layman:** Play the last seconds of one song straight into the start of the next, and choose how much silence sits between them.
  Kind: feature.
  Source: user-request-2026-12-22 similar-apps survey.

- 📋 [MUSI-0414] **Loudness report: flag a song much louder or quieter than the rest.**
  Measure only (EBU R128 / peak), reusing the ReplayGain reader in
  services/replaygain.py. Sonoris: "Loudness and peak measurement ...
  according to the ITU-R BS.1770-2 / EBU R128." Shown in the album
  view and the report.
  2026-12-23: the app has no loudness meter. Options: numpy (a new
  dependency in every build) or plain Python (slow). Time both first.
  **Layman:** Shows how loud each song is so one that stands out can be fixed before the album is shared.
  Kind: feature.
  Source: user-request-2026-12-22 similar-apps survey.

- ✅ [MUSI-0415] **Release check before approval: cover size, audio format, missing lyrics, loudness.**
  Bandcamp wants art "at least 1400x1400px" and lossless 16-bit 44.1 kHz
  audio; DistroKid square art (not verified, page 403). Warnings, never
  blocks. Pairs with the loudness report.
  Resolved (2026-12-24): notes in the approve dialog on cover, audio
  format and lyrics (Spec 09 TC-09-34). Loudness is left to MUSI-0414.
  **Layman:** Before you approve an album, the app warns about anything a shop like Bandcamp would refuse.
  Kind: feature.
  Source: user-request-2026-12-22 similar-apps survey.

- ✅ [MUSI-0416] **CD and vinyl length limits, with vinyl sides.**
  HOFA CD-Burn & DDP: "The predefined maximum length of the vinyl
  record is checked automatically." The target counter already counts
  songs; this adds time. Sides show in the report.
  2026-12-24: built on branch lyric-timing-editor, not released: total
  length, CD fit, and the most even vinyl split (Spec 05 TC-05-17).
  Not built: choosing where side B starts, and sides in the report; both
  need something new saved in the album file.
  Decided 2026-12-24 (user): no choosing of sides, and no sides in the
  report. The suggested split is enough.
  Resolved (2026-12-24): merged to main for the release after 1.4.0.
  **Layman:** Warns when the album is too long for a CD, or a vinyl side is too long, and lets you split songs into side A and side B.
  Kind: feature.
  Source: user-request-2026-12-22 similar-apps survey.

- ✅ [MUSI-0417] **Lyric timing editor: tap to time a line, shift all lines.**
  LRC editors (subtitletools.com): "set timestamp of current line",
  "Shift timing of every lyric". Writes the .lrc through lrc_io.
  2026-12-24: built on branch lyric-timing-editor (Spec 07 TC-07-21 to
  TC-07-24). It merges to main after 1.4.0 is decided, or sooner if the
  user wants it in 1.4.0.
  Resolved (2026-12-24): merged to main for the release after 1.4.0.
  **Layman:** Fix the automatic lyric timing by hand: tap a key as each line starts, or move every line earlier or later at once.
  Kind: feature.
  Source: user-request-2026-12-22 similar-apps survey.

- 📋 [MUSI-0418] **Album credits and release codes in the report.**
  Bandcamp credits fields; Sonoris "Add and edit ISRC, MCN and CD Text."
  Stored in the album file, never in the song files' tags.
  **Layman:** Add songwriters, performers, producers and release codes (ISRC, barcode) to an album, and print them in its report.
  Kind: feature.
  Source: user-request-2026-12-22 similar-apps survey.

- ✅ [MUSI-0419] **Export a CUE sheet with the album.**
  Sonoris: "Cue Sheet (cue) support." Beside the M3U. DDP images are
  out of scope (large).
  Done 2026-12-23. playlist.cue beside playlist.m3u8, refreshed with it;
  Spec 08 TC-08-20 to TC-08-22. mpv reads a real sheet with the right
  titles, start times and length. Not tried in a CD-burning program.
  **Layman:** Approval also writes a CUE sheet, the track list a CD burner or pressing plant reads.
  Kind: feature.
  Source: user-request-2026-12-22 similar-apps survey.

- ✅ [MUSI-0420] **Stop after this song.**
  Clementine: "Stop playback after current track". Distinct from the
  sleep timer in MP-8. Small.
  Done 2026-12-23. Playback menu tick; Spec 15 TC-15-36 and TC-15-37.
  Checked with the real player: stops with the next song loaded, Play
  carries on, and repeat one stops at the start of the same song.
  **Layman:** One click lets the current song finish and then stops playback.
  Kind: feature.
  Source: user-request-2026-12-22 similar-apps survey.

- 📋 [MUSI-0421] **Full-screen now-playing view with big cover and lyrics.**
  Elisa "Party Mode, which puts your music's album art front and
  center"; MusicBee Theater Mode (not verified).
  **Layman:** A full-screen view with the cover art and lyrics large enough to read across a room.
  Kind: feature.
  Source: user-request-2026-12-22 similar-apps survey.

- ✅ [MUSI-0422] **Import and export playlists as M3U, XSPF and PLS.**
  Clementine: "import and export M3U, XSPF, PLS, ASX and WPL." Saved
  playlists only; songs outside the library are listed, not copied.
  Done 2026-12-23. File menu; Spec 17 Playlist files, TC-17-32 to
  TC-17-37. mpv plays the exported M3U8 and PLS, VLC opens the XSPF.
  Entries outside the library are named in a message and left out.
  **Layman:** Bring playlists in from other music players, and send yours out to them.
  Kind: feature.
  Source: user-request-2026-12-22 similar-apps survey.

- ✅ [MUSI-0423] **Copy an album or playlist to a USB stick or phone.**
  Clementine: "Copy music to your iPod, MTP or mass-storage USB
  player." Copies only; never changes Tracks/. Plain folder first; MTP
  later if wanted.
  Shipped 2026-12-24 on main (merge cc8bd84). Copies to a plain folder; phones over MTP are not covered.
  Spec 08 TC-08-23 to TC-08-26.
  **Layman:** Copy the songs of an album or playlist to a USB stick or phone folder to take them with you.
  Kind: feature.
  Source: user-request-2026-12-22 similar-apps survey.

- 💭 [MUSI-0424] **Fetch missing lyrics from LRCLIB, when you ask.**
  Strawberry/Clementine use LRCLIB, "a free and open lyrics database."
  Sends title, artist and length to lrclib.net, so opt-in and off by
  default. Saves to the song's .lrc.
  **Layman:** When a song has no lyrics, the app can look them up on a free online lyrics site, only if you turn it on.
  Kind: feature.
  Source: user-request-2026-12-22 similar-apps survey.

- 💭 [MUSI-0425] **Favourites come up more often in shuffle.**
  Quod Libet: "Weighted (by rating) random playback". Uses hearts
  (owner chose hearts over stars, 2026-11-18).
  **Layman:** An optional shuffle that plays your hearted songs more often than the rest.
  Kind: feature.
  Source: user-request-2026-12-22 similar-apps survey.

- 💭 [MUSI-0426] **Bookmarks inside a song.**
  Quod Libet: "Add / edit bookmarks within files". Stored in the app's
  own file.
  **Layman:** Mark a spot in a song, such as a mix problem, and jump back to it later.
  Kind: feature.
  Source: user-request-2026-12-22 similar-apps survey.

- 💭 [MUSI-0427] **Waveform progress bar.**
  WACUP's Waveform Seeker (source not confirmed). Needs a decode pass
  per song; cache it.
  **Layman:** A progress bar drawn as the song's sound shape, so quiet and loud parts can be seen and clicked.
  Kind: feature.
  Source: user-request-2026-12-22 similar-apps survey.

- ✅ [MUSI-0428] **Most icon buttons show as empty boxes in the Linux AppImage.**
  Seen 2026-12-23 in the published 1.2.0 and 1.3.0 AppImages, run in a
  private KWin session; the same source run from the checkout shows the
  icons. Likely cause, not yet proven: AppRun points FONTCONFIG_FILE at a
  config listing only the bundled fonts folder, which holds DejaVu Sans
  alone, so Qt finds no font with these symbols. Fix idea: also list the
  system font folders, or bundle a symbol font. Check: the report PDF
  still embeds a font printers accept (MUSI-0390).
  Fixed 2026-12-23: DejaVu Sans, the only bundled font, lacks 13 of the
  icons. The AppImage now also bundles Symbola, and the build stops when
  an icon has no bundled font. Seen in a private KWin: boxes in 1.3.0,
  pictures in the same app with the font added; the report PDF embeds
  only DejaVu Sans.
  **Layman:** In the downloaded Linux app, the Back, Next, Shuffle, Repeat, Mute and Mini player buttons show an empty box instead of their picture.
  Kind: fix.
  Source: in-session-2026-12-23.

- ✅ [MUSI-0429] **Build and start the AppImage before a release is tagged.**
  1.3.0 was public for about 20 minutes without its AppImage: Qt
  Multimedia had come to need libva, and only the tag's own build runs
  the clean-container start. Run appimage.yml by hand on main without a
  tag (it publishes nothing) before cut-release tags, for example as a
  todo in .claude/bump.json. windows.yml can be run the same way.
  Done 2026-12-23: a todo in .claude/bump.json, so every release does
  it.
  **Layman:** Test the Linux download before publishing, so a release never goes out without it.
  Kind: chore.
  Source: in-session-2026-12-23.

- ✅ [MUSI-0430] **Chinese, Japanese, Korean and Thai text shows as empty boxes in the Linux AppImage.**
  Seen 2026-12-23 with the published 1.3.1 AppImage's own Python, fonts and
  font config, offscreen: Qt labels and WeasyPrint PDFs both draw boxes for
  Chinese, Japanese, Korean and Thai. Hindi, Bengali and Tamil show boxes in
  Qt labels (Hindi also in the PDF). Russian, Arabic and Hebrew are fine.
  Cause: AppRun's fonts.conf lists only the bundled folder (DejaVu Sans,
  Symbola). Proven by config change alone: adding the system and user font
  folders draws them with the computer's Noto fonts. Fix notes from the same
  test: skip bitmap fonts, or Thai can pick an old bitmap font; button icons
  turn into colour emoji unless Symbola still wins; a script the computer has
  no font for stays boxes. Check before shipping: poppler reports "Embedded
  font file may be invalid" on the PDF with system fonts (see MUSI-0390,
  printers), and the report's main font changes to the computer's Noto Sans.
  Done 2026-12-23, checked on a fresh local AppImage build: Chinese,
  Japanese, Korean, Thai and Hindi draw in Qt labels and the PDF, the
  icons keep their look, and the report keeps DejaVu Sans. Poppler still
  reports the Chinese font as possibly invalid; poppler and Ghostscript
  both draw it, though Ghostscript draws its bold as regular.
  **Layman:** In the downloaded Linux app, song titles and lyrics in Chinese, Japanese, Korean, Thai and similar scripts show as empty boxes, on screen and in the album report.
  Kind: fix.
  Source: session-2026-12-23 AppImage font check.

- ✅ [MUSI-0431] **Bundle HarfBuzz-Subset in the AppImage, so reports with Chinese, Japanese or Korean text are quick.**
  Measured 2026-12-23 on openSUSE with its variable Noto Sans CJK: a small
  PDF with regular and bold Chinese takes about 14 s in the AppImage and
  2 s from source. Approving renders two PDFs on the window's thread.
  Cause: ubuntu:22.04 has no libharfbuzz-subset, so WeasyPrint falls back
  to fontTools. WeasyPrint also warns that a future version will require
  the library. Likely fix: build a pinned HarfBuzz in the container and
  bundle both libraries from it (Spec 23 section 4.2).
  Done 2026-12-23. The build compiles a pinned HarfBuzz 15.2.0 and
  bundles both libraries. A small Chinese PDF on a real build: 6.0 s of
  processor time, was 17.7 s with the published 1.3.1; same as from source.
  **Layman:** In the downloaded Linux app, approving an album with Chinese, Japanese or Korean titles can freeze the window for about half a minute.
  Kind: perf.
  Source: session-2026-12-23 MUSI-0430 check.

- ✅ [MUSI-0432] **The AppImage loads Python packages from the user's home folder over its own.**
  Seen 2026-12-23: a script run on the AppImage's own Python imported
  fontTools from ~/.local/lib/python3.13/site-packages. AppRun does not
  set PYTHONNOUSERSITE. Likely fix: export PYTHONNOUSERSITE=1 in AppRun
  (Spec 23 section 4.3).
  Done 2026-12-23. AppRun starts Python isolated (-I), which also shuts
  out PYTHONPATH and the current folder. Files loaded from ~/.local by the
  running app: 219 in 1.3.1, 0 in the new build. Lyric timing alone adds
  that folder back, last, so WhisperX still loads (tested with the real one).
  **Layman:** The downloaded Linux app can pick up unrelated Python add-ons installed on the computer, which could make it misbehave.
  Kind: fix.
  Source: session-2026-12-23 MUSI-0430 check.

- ✅ [MUSI-0433] **Release 1.4.0.**
  Waiting-on: user (publish 1.4.0 now?, 2026-12-23).
  Recommended: yes, once the report security fix is on main and GitHub
  CI is green. It has new features
  (stop after this song, CUE sheet, playlist files) and the AppImage fixes MUSI-0430 to
  MUSI-0432, so 1.4.0 rather than 1.3.2. Run cut-release.
  Resolved (2026-12-24): v1.4.0 published on GitHub after the user's yes
  (2026-12-24), with all seven files, and sent to openSUSE's build service.
  **Layman:** Publish the finished changes so people can download them.
  Kind: release.
  Source: in-session-2026-12-23.

- ✅ [MUSI-0434] **Song text in reports is shown as text, never as markup.**
  Autoescape was off because the template ends in .j2, so MUSI-0112 and
  the 2026-07-25 "Verified clean" note were wrong. In 1.3.1 too. Fixed on
  branch copy-to-folder; its tests are queued. Must be in 1.4.0.
  Shipped 2026-12-24 on main (merge cc8bd84). Spec 09 TC-09-33. Not in a
  release yet.
  **Layman:** A song with crafted tags could put a private file from your computer in the PDF you share. This closes that.
  Kind: security.
  Source: review-2026-12-23 three lanes.
  Priority: 1.

- ✅ [MUSI-0435] **A full or missing drive, a broken settings file or an odd song file no longer closes the app or loses data.**
  Thirteen findings, proven or to be proven by their tests. Fixed on
  branch copy-to-folder; its tests are queued.
  Shipped 2026-12-24 on main (merge cc8bd84). Specs 01, 06, 10, 20, 26
  and 28.
  **Layman:** The app tells you when it cannot save, keeps your changes and tries again.
  Kind: review-fix.
  Source: review-2026-12-23 three lanes.
  Priority: 1.

- ✅ [MUSI-0436] **A failed Windows update part-way through can leave no working app.**
  Read from the code on 2026-12-23, not yet proven.
  album-builder.iss deletes _internal before it copies. Cancel is already
  turned off there. Rename the folder aside and delete it only after the
  copy succeeds. Prove it on wintest with a forced failure.
  Shipped 2026-12-24 on main. Setup sets the old libraries and program aside
  and puts them back on failure. Proven on Windows with a stand-in bundle:
  after a forced failure the old script left no _internal, the new one the
  whole old version. Spec 24 INV-24-16.
  The real app's update was not run; the next release does that.
  **Layman:** If an update breaks off half-way on Windows, the old version should still open.
  Kind: review-fix.
  Source: review-2026-12-23 three lanes.
  Priority: 2.

- ✅ [MUSI-0437] **Two album folders with the same id: the copy silently replaces the original.**
  Read from the code on 2026-12-23, not yet proven.
  album_store.rescan keeps the last folder it finds for an id. Keep the
  first, and name the second in a message.
  Shipped 2026-12-24 on main (merge cc8bd84). The shorter folder name wins and the
  other is named at start. Spec 10 TC-10-31.
  **Layman:** Copying an album folder as a backup must not make the app save into the backup.
  Kind: review-fix.
  Source: review-2026-12-23 three lanes.
  Priority: 2.

- 🚫 [MUSI-0438] **Quitting while lyrics are being timed leaves that work running.**
  Read from the code on 2026-12-23, not yet proven.
  closeEvent stops every other worker but not AlignmentService. A plain
  wait would hang the quit, as model.transcribe cannot be interrupted.
  Refuted 2026-12-24. With a stub WhisperX stuck in a step, the old code
  exits normally in 3 s, both alone and owned by a closed window. A real
  WhisperX run was not tried.
  **Layman:** Quitting during lyric timing should close the app cleanly.
  Kind: review-fix.
  Source: review-2026-12-23 three lanes.
  Priority: 3.

- ✅ [MUSI-0439] **Starting with the albums drive unplugged shows no window, or makes a second empty library.**
  Read from the code on 2026-12-23, not yet proven.
  AlbumStore.__init__ creates a configured albums_folder with its parents.
  Offer retry, choose another folder, or quit.
  Shipped 2026-12-24 on main (merge cc8bd84). A box offers try again, start with an empty
  folder, or quit. Spec 10 TC-10-32.
  **Layman:** With the drive unplugged, the app should say so and wait for it.
  Kind: review-fix.
  Source: review-2026-12-23 three lanes.
  Priority: 3.

- ✅ [MUSI-0440] **An album that cannot be loaded disappears without a word.**
  Read from the code on 2026-12-23, not yet proven.
  rescan only logs it. A healthy album is hidden too when load_album
  cannot save a small repair.
  Shipped 2026-12-24 on main (merge cc8bd84). Spec 10 TC-10-31.
  **Layman:** The app should name an album it could not open instead of hiding it.
  Kind: review-fix.
  Source: review-2026-12-23 three lanes.
  Priority: 3.

- ✅ [MUSI-0441] **Small mini-player faults: pane widths reset, and a failed temporary folder blocks leaving it.**
  Read from the code on 2026-12-23, not yet proven.
  _save_state_now saves the sizes of a splitter never shown;
  window_placement._run_script calls mkdtemp outside its try.
  Shipped 2026-12-24 on main (merge cc8bd84). Spec 30 TC-30-17 and
  TC-30-18.
  **Layman:** Two rare mini-player annoyances.
  Kind: review-fix.
  Source: review-2026-12-23 three lanes.
  Priority: 4.

- ✅ [MUSI-0442] **Check whether a damaged song can stop the music folder from loading.**
  LibraryWatcher catches OSError only. Does mutagen raise anything but
  MutagenError on damaged files? Try truncated files of each format.
  Shipped 2026-12-24 on main (merge cc8bd84). Real: 13 of 7000 damaged copies of short test
  songs raised IndexError, KeyError, ValueError or a bare OSError.
  None after the fix. Spec 01 TC-01-30.
  **Layman:** One damaged song should never hide the rest.
  Kind: investigate.
  Source: review-2026-12-23 three lanes.
  Priority: 4.

## DeepSeek review fixes (2026-11-05)

Findings from seven outside reviews, each checked against the code. Ledger:
docs/reviews/close-findings-2026-11-05.md.

- ✅ [MUSI-0398] **Saving data: a damaged state file no longer stops the app starting; persistence tidy-ups.**
  Group SD in the ledger: SD1, SD2, SD3, SD6, SD7, SD16.
  Done 2026-11-05, commit 841d79c. Ledger group SD.
  **Layman:** If a settings file gets damaged, the app starts with defaults instead of crashing every launch.
  Kind: review-fix.
  Source: deepseek-review-2026-11-05.

- ✅ [MUSI-0399] **Albums: renaming to a name ending in a date no longer closes the app; approval tidy-ups.**
  Group AP in the ledger: the rename crash, AP1.1-1.4, 1.6, 2.6, 3.4-3.6, SC-A7.
  Done 2026-11-05, commit 25fed80. Ledger group AP.
  **Layman:** Typing an album name that ends in a date now shows a message instead of closing the app.
  Kind: review-fix.
  Source: deepseek-review-2026-11-05.

- ✅ [MUSI-0400] **Library: songs moved or deleted while the app is open no longer close it; home-folder changes no longer trigger a rescan.**
  Group LB in the ledger: LB1b, LB4a, LB2a (Spec 01 fix), LB1a.
  Done 2026-11-05, commit 5fd0029. Ledger group LB.
  **Layman:** Moving songs around in your music folder while the app is open is now safe, and unrelated files in your home folder no longer make the app re-read every song.
  Kind: review-fix.
  Source: deepseek-review-2026-11-05.

- ✅ [MUSI-0401] **Playback: Play starts the queue when nothing was loaded; playback tidy-ups.**
  Group PB in the ledger: PB4 (Spec 15 amendment), PB1, PB3, PB5, PB13-15, PB17.
  Done 2026-11-05, commit fdc2eff. Ledger group PB; Spec 15 TC-15-35.
  **Layman:** After adding songs to an empty queue, pressing Play now plays them.
  Kind: review-fix.
  Source: deepseek-review-2026-11-05.

- ✅ [MUSI-0402] **Playlists and desktop: hand-edited playlist files are checked; tray and media-control tidy-ups.**
  Group PL in the ledger: PL9/10/26, PL1, PL2, PL5, PL7, PL13, PL23, PL28. PL38 (Windows tray click) needs a Windows check.
  Done 2026-11-05, commit 07852cc. Ledger group PL; PL38 split to
  MUSI-0405.
  **Layman:** A damaged playlists file is backed up and reported instead of loading nonsense.
  Kind: review-fix.
  Source: deepseek-review-2026-11-05.

- ✅ [MUSI-0403] **Screens: deleting the current album shows another one; arrow buttons stay unclipped after a click; UI tidy-ups.**
  Group SC in the ledger: SC-A1, SC-A4, SC-A3 (needs an owner decision on Spec 11 TC-11-06/07), SC1.2-1.4, 3.5, 4.1, 4.4, 4.5, B2, D5, E6.
  Done 2026-11-05, commits d4eee81 and 63a4847 (row strips, owner chose
  to build them). Ledger group SC.
  **Layman:** Deleting the album you are on now switches to another album cleanly, and small arrow buttons no longer get clipped after you click them.
  Kind: review-fix.
  Source: deepseek-review-2026-11-05.

- ✅ [MUSI-0404] **Lyrics: timing matches your lyric words to the words heard; one alignment at a time.**
  Group LY in the ledger: LY-A1 and LY-B4 (Spec 07 amendments), A3, A4, A6, A8, A10.
  2026-11-05 part 1 done (fe70554): domain/lyric_timing.py (heard_words,
  line_start_times, NothingHeard) +
  tests/domain/test_TC_07_18_lyric_timing.py, green, NOT yet wired.
  Remaining, in order: (1) AlignmentWorker._do_alignment: replace
  _segments_to_lyrics with heard_words + line_start_times; NothingHeard
  -> failed.emit(tr(plain message)) so no READY with all lines at 0:00
  (A3); del the models + gc.collect() after use (owner: free RAM after
  each song); rewrite the _segments_to_lyrics tests in
  tests/services/test_alignment_worker.py (they pin the old index
  pairing). (2) B4: AlignmentService runs one worker at a time; later
  requests wait in a FIFO with a new AlignmentStatus QUEUED shown as
  "waiting..." (ASCII in code); status_label gets a case _ fallback and
  its test builds params from list(AlignmentStatus) (A10). (3) A4:
  LyricsTracker.set_lyrics seeds from player.position(), not 0.0. (4)
  A6: interruption check before write_lrc, and ignore signals from a
  cancelled worker. (5) A8: lrc_io backup via os.replace, not
  shutil.move. (6) Amend Spec 07: pipeline text (word matching), new
  TC-07-18/19 (written into the tests already) and TC-07-20 (queue),
  status list. New UI strings need all seven catalogs.
  2026-11-05 done: worker times lines with lyric_timing, nothing heard -> failed,
  models freed after each song; one-at-a-time FIFO queue with QUEUED
  "waiting..." (also shown when switching to a waiting song, via
  AlignmentService.live_status); tracker seeds from player.position();
  cancel race closed in worker and service; .lrc.bak via os.replace;
  Spec 07 amended (TC-07-18/19/20). Ledger LY rows filled.
  **Layman:** Lyric lines now light up at the right moment even when the singing does not split the way your lines do, and aligning several songs no longer uses huge amounts of memory.
  Kind: review-fix.
  Source: deepseek-review-2026-11-05.

- ✅ [MUSI-0405] **Check that a left-click on the tray icon hides the window on Windows.**
  Spec 20 hides the window on a tray left-click only when it is "visible and active" (tray.py _toggle_window, isActiveWindow()). On Windows a click in the notification area usually takes focus from the app first, so the window may never count as active and never hide. TC-20-13 mocks isActiveWindow, so the suite cannot show this. Check on the Windows test machine (ssh wintest), then on KDE. Not fixed blind: the obvious fix (ignore activity) changes Spec 20's rule.
  2026-11-05, Windows confirmed, run with nobody at the PC: the
  windows.yml build of fe2dba5 on Windows 10, with real mouse clicks
  (SendInput) from a scheduled task on the signed-in desktop. The
  icon sat in the hidden-icons pop-up, the Windows default for a new
  program. Before each click the app was the foreground window. After
  each of three icon clicks it was visible and in front; it never
  hid. The click reaches the app: after the ^ arrow click Explorer
  held the foreground, and the icon click brought the app back. Not
  tested: an icon pinned to the taskbar. Still open: KDE, and the
  owner's choice of fix against Spec 20's rule.
  2026-11-05, owner chose the fix: remember focus. If the window
  was active just before the tray click took focus away, the click
  hides it; if it was behind other windows, the click brings it to
  front. Spec 20's rule and TC-20-13 are amended to match. KDE check
  still owed.
  2026-11-05: fix built (tray.py _was_just_active, RECENT_FOCUS_S = 2 s;
  Spec 20 and TC-20-13 amended; regression test proven red first). Still
  owed: a re-run of the unattended Windows tray test on a new windows.yml
  build, and the KDE check.
  2026-11-05, Windows passes: windows.yml run 42070626928 (29d7d5f),
  same unattended method. App in front, then icon click: hidden (twice).
  Click while hidden: shown and in front (twice). Notepad in front for
  3 s, then icon click: app shown in front, not hidden. This run the
  icon sat on the taskbar, so the hidden-icons ^ path was not exercised.
  Still owed: the KDE check.
  2026-11-05, KDE passes (owner chose a scripted run): live checkout at
  3335061 on Plasma Wayland, real clicks from a uinput virtual mouse,
  window state read from KWin. App in front, then icon click: hidden
  (twice). Click while hidden: shown and active (twice). KCalc in front
  for 5 s, then icon click: app shown and active, not hidden. Both
  platforms pass; item closed.
  **Layman:** Clicking the tray icon now hides the window when it was in front, and brings it forward when it was behind (checked on Windows and on the KDE desktop).
  Kind: investigate.
  Source: deepseek-review-2026-11-05 (PL38).

## 1.0.0 — Every sign of success proven

1.0 ships when S1-S7 in docs/discovery.md each have a passing check
(docs/standards/versioning-overrides.md).

- ✅ [MUSI-0372] **S1 check: time opening and searching a 1,000-song library.**
  Serves S1 (docs/discovery.md). Generate a 1,000-song demo library
  (extend ~/.cache/album-builder-demo/make_demo.sh), then measure time to
  a loaded library and search response while typing. Record the numbers
  here; turn them into a regression test if cheap.
  Measured 2026-10-15: S1 passes. Library: 1,000 invented MP3s
  (775 MB, 200 s each, 30% with lyrics, 20% with cover art), built by
  ~/.cache/album-builder-demo/make_big.py; timed by time_big.py beside
  it, which mirrors app.run() offscreen up to window.show(). Four runs,
  cold page cache (posix_fadvise DONTNEED) and warm alternated: start to
  window shown 2.40-3.09 s with 1,000 rows (library scan 1.68-2.35 s of
  that); typing a search one key at a time, slowest keystroke 36 ms
  (5-36 ms across "harbour" 79 rows, a two-word query, "zzz"). Machine
  was NOT quiet: another session's ut-bake held ~8.5 of 12 cores (load
  average ~20), so these are upper bounds. No regression test: a
  wall-clock assertion would be flaky under exactly this kind of load
  (see MUSI-0385); rerun time_big.py instead.
  **Layman:** Proves the app stays quick with a big music folder.
  Kind: test.
  Source: check-queue-2026-09-28.

- ✅ [MUSI-0374] **S3 check: measure lyric timing against the half-second bar.**
  Serves S3 (docs/discovery.md). On a few aligned songs, compare each
  LRC line time against a hand-marked start time; report how many lines
  fall within 0.5 s. Needs WhisperX installed.
  Plan agreed with the owner 2026-10-15 (in progress): no real songs
  and no hand-marking. Instead, a spoken test track with exactly known
  line start times. WhisperX 3.8.6 + CPU torch 2.8.0 + piper-tts 1.8.0
  are installed in a SEPARATE venv,
  /mnt/Games/Scripts/Linux/album-builder-s3/venv (3.1 GB), so the
  project .venv and local-CI stay untouched; models download to
  ~/.cache/huggingface on first use. Next: build ~10 short lines with
  piper (needs a voice model download), place them at known offsets
  with 1.5-3 s gaps over a quiet tone bed, detect each clip's speech
  onset for ground truth, run AlignmentWorker._do_alignment from this
  repo's src/ inside that venv, compare each LRC time to ground truth,
  count lines within 0.5 s. Why it is a real test:
  alignment_worker._segments_to_lyrics pairs WhisperX *transcription
  segments* with lyric lines by index, not line by line, so a segment
  that merges two lines shifts every later line. Speech is easier than
  singing, so a pass is an optimistic bound; say so.
  Result (2026-10-15): S3 met on speech. A piper voice
  (en_US-lessac-medium) spoke 10 invented lines over a quiet tone bed;
  ground truth is each clip's placement plus its speech onset (10 ms RMS
  frames, cross-checked against ffmpeg silencedetect: the two agree
  within 0.05 s). AlignmentWorker._do_alignment from this repo's src/,
  model medium.en (the app default), run in the separate venv.
  - Gaps 1.5-3 s: 10/10 lines within 0.5 s; worst error 0.047 s.
  - Gaps 0.3 s: 10/10 lines within 0.5 s; worst error 0.078 s.
  Both runs gave exactly 10 segments for 10 lines, so the index pairing
  in _segments_to_lyrics was never stressed. Limits: speech, not
  singing, so this is an optimistic bound; each line is a full sentence,
  which likely helps segmentation. A sung song whose lines WhisperX
  merges into one segment would still shift every later line. The
  script and outputs are in /mnt/Games/Scripts/Linux/album-builder-s3
  (s3_check.py; work/result-medium.en*.json); not part of the repo.
  **Layman:** Checks that lyrics light up within half a second of being sung.
  Kind: test.
  Source: check-queue-2026-09-28.

- ✅ [MUSI-0375] **S4 check: approved playlist plays in order in VLC and the default player.**
  Serves S4 (docs/discovery.md). Approve a demo album, open its .m3u in
  VLC and in the desktop's default player, confirm every track plays in
  the set order. Manual check; note the players and versions used.
  Checked 2026-10-15. A 12-song album was approved with the current
  code, its songs picked in a shuffled order (0240, 0374, 0256, ...) so
  file-name order would not pass by accident
  (~/.cache/album-builder-demo/approve_s4.py). Its playlist.m3u8 was
  played headless, 1 s per song: VLC 3.0.24 (cvlc, dummy audio) and
  mpv 0.41.0 each opened all 12 in exactly the album order (diffed
  against the approve output). The desktop's default for M3U here is
  Celluloid 0.30, a front end to mpv; its window was not opened, so
  the default player is proven through its engine, not its own
  playlist handling. Windows' default player not tested.
  **Layman:** Checks the finished playlist really plays, in order, in common players.
  Kind: test.
  Source: check-queue-2026-09-28.

- ✅ [MUSI-0376] **S5 check: approval report prints on A4 in every language.**
  Serves S5 (docs/discovery.md). Approve a demo album in each of the
  eight languages; print or print-preview the PDF on A4 and confirm
  nothing is cut off, with right-to-left layout for Arabic and Hebrew.
  Checked 2026-10-15 by print preview (no paper). The demo album
  "Green Hours" rendered in all 8 languages, full and artist view, by
  ~/.cache/album-builder-demo/render_langs.py: all 16 PDFs are A4
  (pdfinfo 595.276 x 841.89 pts), 2 pages full / 1 page artist. Every
  page viewed as rendered by Ghostscript: nothing cut off; Arabic and
  Hebrew mirror right-to-left (cover on the right, durations on the
  left). Found and fixed MUSI-0390 on the way (broken embedded font);
  after it, pdffonts reports no invalid font in any of the 16. Not
  tested: a real printer, and lyrics in scripts the report fonts lack
  (MUSI-0391).
  **Layman:** Checks the printed report looks right in every language, Arabic and Hebrew included.
  Kind: test.
  Source: check-queue-2026-09-28.

- ✅ [MUSI-0378] **S6 check: a fresh machine runs the download and builds an album.**
  Serves S6 (docs/discovery.md). On a clean Linux machine (glibc 2.35+)
  and a clean 64-bit Windows 10+ machine, run the release download, make
  an album from a few songs, approve it. CI already proves --version and
  --selftest; this proves the whole job. Needed for 1.0
  (docs/standards/versioning-overrides.md).
  Checked 2026-10-15 against the published v0.9.6 downloads.
  Linux: AlbumBuilder-0.9.6-x86_64.AppImage in a fresh
  ubuntu:22.04@sha256:0d779ea9... podman container (the build's
  BASE_IMAGE) with only libgl1 libegl1 libxkbcommon0 libdbus-1-3
  libpulse0 libasound2 libxrandr2. --version 0.9.6, --selftest ok; the
  bundled code (bundled python + AppRun's environment) built and
  approved a 3-song album from the made-up demo songs: numbered links,
  playlist.m3u8, .approved, full + artist HTML and PDF; the GUI started
  offscreen and stayed up. Without libxrandr2 the media plugin
  (libffmpegmediaplugin.so) does not load, so playback is off; every
  X11/Wayland desktop ships it, so recorded, not filed. Scripts:
  /mnt/Games/Scripts/Linux/album-builder-s6/ (run_s6.sh, approve_s6.py).
  Windows: the 0.9.6 zip on the Windows 10 test PC (ssh wintest; it had
  no album-builder settings, so near-clean, not brand new). --version
  0.9.6, --selftest ok (prints a harmless "Fontconfig error: Cannot load
  default config file"). In the GUI, driven by clicks and keys: library
  of 10 demo songs loaded, a song played (clock ran 0:01 -> 1:44), New
  album -> 3 songs picked -> Approve. Result: playlist.m3u8 in the
  picked order, .approved, full + artist HTML and PDF (A4, Segoe UI and
  Cascadia Code embedded cleanly); no numbered links, the logged
  "symlinks unavailable; playlist-only export" path (Spec 22/24).
  Test PC cleaned afterwards. Found on the way: MUSI-0392.
  **Layman:** Proves the Linux and Windows downloads work on a clean computer with nothing else installed.
  Kind: test.
  Source: review-contract-2026-09-28 versioning-overrides loop 1.

- ✅ [MUSI-0355] **Distribution & cross-platform packaging (downloadable, runnable builds).**
  (User request 2026-07-25.) Turn Album Builder from a source-only, Linux-only checkout into downloadable "one file, install and run" builds on Linux and Windows, plus store/repo presence. **Supersedes the "Windows port (cross-platform packaging)" bullet above** (folded in). Spec-first (Spec 22 implemented 2026-07-28 - Phase Dist-1 shipped) + `/cold-eyes` like every phase. Locked decisions (2026-07-25, resequenced 2026-07-28): sequence **Groundwork -> AppImage -> Windows -> Flatpak/Flathub -> OBS**; the heavy WhisperX/torch dependency stays an optional `pip` extra and is kept **out** of the bundles (keeps downloads to a few hundred MB, not GB). Phases:
  - ✅ **Phase Dist-1 — Portability groundwork (code). SHIPPED 2026-07-28.** Windows-safe export per Spec 22: made the numbered-symlink step in `services/export.py` conditional on filesystem support (`_supports_symlinks` probe) and, where symlinks are unavailable, emit **`playlist.m3u8` only** (WinAmp-style remembered paths - no hardlink/copy/consent-dialog, superseding Spec 08's deferred copy fallback); drift checks (`is_export_fresh`, `album_store._symlink_count_matches`) expect zero symlinks there; resolved the config dir via **`platformdirs`** (keeps `settings.py` Qt-free; preserves the relative-`XDG_CONFIG_HOME` guard); swapped the `xdg-open` folder-open for `QDesktopServices.openUrl`. Zero behavior change on Linux. Tests TC-22-01..07 (`tests/services/test_TC_22_distribution.py`, +13); Spec 08 + settings suites pass unmodified. Commits `4c20c44` (code) + `961ee4d` / `0981b84` (cross-spec doc amendments + cold-eyes gate). Prerequisite for AppImage, Windows, and Flatpak - now unblocked.
  - ✅ **Phase Dist-2 — AppImage (Linux single-file). SHIPPED 2026-07-28 - the project's first downloadable, runnable file.** [`AlbumBuilder-0.6.1-x86_64.AppImage`](https://github.com/milnet01/album-builder/releases/tag/v0.6.1) (~121 MB) is attached to the v0.6.1 GitHub Release, built by `appimage.yml` on the tag (build + extracted-bundle checks + a clean-`ubuntu:22.04` run of `--version`/`--selftest` + appimagelint, all green) and verified to launch + render on a clean system. Delivered: `packaging/build-appimage.sh` (containerised build, shellcheck-clean), `.github/workflows/appimage.yml` (tag + dispatch triggers, uploads to the Release), `app.py` `--version`/`--selftest` flags, `tests/test_TC_23_appimage.py` (TC-23-01/02/03), README Download section. Commits `d5fe75e` (code) + `5ce8fa8` (spec reconcile) + `702f885` (doc sync). Pinned build tooling (`ubuntu:22.04@sha256:` [deliberate glibc-floor hold-back, documented], `python-appimage` `python3.13.14` [== CI's tested interpreter], `appimagetool` `1.9.1` [latest stable]) - all pins corrected against live releases and **validated by a green manual dry-run (run `30361141983`, 2026-07-28): build + extracted-bundle checks + a clean-`ubuntu:22.04`-container run of `--version`/`--selftest` + appimagelint all pass** (upload skipped - no tag). The downloadable file is produced by cutting a `v*` tag. **Follow-up:** bump CI + the AppImage bundle to Python 3.14 (latest stable) once the suite is re-run on 3.14 - a dependency-currency sweep item. A self-contained `AlbumBuilder-<version>-x86_64.AppImage` that runs on most distros with no install. **Spec 23 refines the original approach** (cold-eyes-converged, loops 1-5): bundles the Python runtime + PyQt6 (Qt libs + platform + **FFmpeg** multimedia backend - the 6.11 wheel ships FFmpeg, *not* GStreamer, so no GStreamer plugins are bundled) + WeasyPrint's native stack (Pango / PangoFT2 / HarfBuzz / HarfBuzz-subset / fontconfig / gobject - WeasyPrint 69 drops **Cairo / GDK-PixBuf**); built via **`python-appimage`** (the `linuxdeploy`-or-python-appimage fork resolved to python-appimage; `linuxdeploy-plugin-python` is unmaintained) **inside a digest-pinned `ubuntu:22.04` container** (so a local build == the CI release; sets the glibc floor for broad reach). WhisperX/torch stays an optional `pip` extra, out of the bundle. One local script (`packaging/build-appimage.sh`) is the single source of truth; `appimage.yml` runs it on a `v*` tag + manual dispatch and attaches to the GitHub Release. The **simplest** "one downloadable Linux file" — no store account or review gate — so it ships first.
  - ✅ **Phase Dist-3 — Windows bundle. Verified 2026-10-15 on a near-clean Windows 10 PC (MUSI-0378); code-signing still deferred.** PyInstaller `.exe` bundling WeasyPrint's native libraries; audio uses the built-in Windows backend (no GStreamer); attached to GitHub Releases. **Spec 24 accepted + implemented 2026-07-28** (cold-eyes converged loops 1-4 + an implementation fold-back). Refinements over the original bullet: **one-folder zip, not one-file** (reliability for the fragile native stack); WeasyPrint's GTK/Pango DLLs **sourced from MSYS2 on a `windows-latest` runner** - PyInstaller can't cross-compile, so there is **no local reproducibility** (unlike the AppImage container), and CI `--version`/`--selftest` + a **manual Windows run** verify it; a **point-of-use HTML-only fallback** in `render_report` if the PDF engine can't load or a report won't render (Spec 24 §4.3b), with `scan_reports_dir` keeping a lone `.html` as a complete single-file report. Landed: `render_report`/`scan_reports_dir` code + `tests/services/test_TC_24_windows_bundle.py` (TC-24-01/02/03, full suite green) + `packaging/build-windows.ps1` + `packaging/album-builder.spec` + runtime hook + `.github/workflows/windows.yml`. The downloadable zip is produced by cutting a `v*` tag. Note: unsigned builds trip Windows SmartScreen until code-signing is arranged (deferred).
  - **Phase Dist-4 — Flatpak + Flathub.** Flatpak manifest bundling PyQt6 + WeasyPrint's Pango/Cairo/GDK-PixBuf runtime + GStreamer; an **AppStream metainfo** file (`packaging/` ships only a `.desktop` template today) + screenshots for the store; a single-file `.flatpak` bundle attached to GitHub Releases; and the Flathub submission PR. The **app-store** route for Linux (sandboxed, auto-updating via Flathub) — complements the AppImage single file with a discoverable, managed store listing.
  - **Phase Dist-5 — openSUSE Build Service (OBS).** Native RPM + DEB packages across distros via OBS for package-manager installs (zypper / apt) — distinct from the single-file AppImage/Flatpak. Integrate with the OBS project a companion session ("finbreak") already set up for the user rather than starting from scratch.
  Serves S6 (docs/discovery.md): the downloads run and build an album on
  a fresh machine with nothing else installed. Tagged 2026-09-28.
  Checked 2026-11-04: every sign of success S1-S7 has a passing
  check on a shipped roadmap item (MUSI-0372..0378), which is the 1.0 bar
  in docs/standards/versioning-overrides.md. Dist-4 (Flatpak/Flathub) and
  Dist-5 (OBS) serve no sign; each needs its own spec and ends in a
  publish under the owner's accounts.
  Decided (owner, 2026-11-04): cut 1.0.0 now; Dist-4 (Flatpak/Flathub)
  and Dist-5 (OBS) move to "Later, after 1.0" as their own item.
  Closed 2026-11-04: Dist-1..3 shipped; Dist-4 and Dist-5 moved to
  MUSI-0394.
  **Layman:** Make the app a simple download you install and run on Linux or Windows, with app-store listings.
  Kind: implement.

- ✅ [MUSI-0357] **Polish & hardening (usability / performance / security).**
  (Suggestion sweep 2026-07-25; sequenced flexibly - small, high-value items surfaced while reviewing the app.)
  - **Usability - first-run onboarding.** A clear "point me at your music folder" welcome on first launch instead of an empty window.
  - **Usability - undo for destructive actions.** Undo (or confirm-with-restore) for deleting an album or removing tracks (verify the current safety net first).
  - **Performance - library-scan tag cache.** Cache parsed ID3 tags keyed by path + modified-time so restarts don't re-read every file's tags; a big win for large `Tracks/` libraries (verify current startup-scan behavior first).
  - **Performance - cover-art thumbnail cache.** Cache decoded/resized cover images instead of re-decoding them per use.
  - **Security - HTML report output escaping.** **Wrong, see MUSI-0434 (2026-12-23); the 2026-07-25 check read:** `services/report.py:221` sets `autoescape=select_autoescape(["html", "xml"])` and no `| safe` / `Markup(` bypass exists, so track metadata + lyrics render inert in the shared report. No hardening needed. (Kept here as the audit-trail entry.)
  - **Docs - spec-vs-source drift sweep.** The 2026-07-25 `/audit` `contract_doc_drift` rule flagged 103 spec identifiers absent from source. Most are false positives (external-lib internals like `HUGGINGFACE_HUB_CACHE`/`torch.hub...`, forward/v2 refs like `last_position_seconds`, illustrative examples, hyphen-vs-underscore theme tokens, and citation-format misses such as `album_store.py:approve` which *does* exist). A small genuine subset is real drift worth fixing in a targeted sweep - confirmed examples: `Album.set_track_paths` (Spec 08; no such method exists) and the known Spec 06 `QSettings` -> `settings.json` wording. Filter the FPs, fix the real ones. (Best done via `/cold-eyes`, which verifies doc-vs-code.)
  Progress (2026-09-25), docs drift sweep: doc_symbols over
  docs/specs\nleft 115 names unresolved. All but a handful are Qt,
  Python,\nmutagen or tag-frame names this project does not define.
  Real\ndrift fixed: Spec 06's `QSettings` (it is
  settings.json\naudio.volume), and Spec 08's `Album.set_track_paths`,
  which does not\nexist - a hand-edited duplicate path loads unchanged,
  and the spec\nnow says so. The ambiguous and not_checked rows were not
  reviewed.\nThe other sub-items of this bullet stay open.
  Decisions (2026-09-25, with the user): work order is undo for
  deleted\nalbums first, then first-run onboarding. Undo: deleting
  already moves\nthe album to Albums/.trash (services/album_store.py
  TRASH_DIRNAME), and\nno UI restores it - that button is the gap.
  Library-scan tag cache:\nSKIPPED for now. A warm scan of 36 MP3s took
  about 0.25 s (1.7 s cold\nwas disk wake-up). It is worth it only for
  libraries of thousands.\nfrom_path opens ID3 twice per file, a cheap
  trim for later.
  Progress (2026-09-28), undo for deleted albums: SHIPPED. File >
  Restore Deleted Album lists Albums/.trash newest first and moves the
  pick back (AlbumStore.trashed/restore; Spec 02 §restore,
  TC-02-22..26). Undo for removing a track is not built. Next sub-item: first-run onboarding.
  Progress (2026-09-28), first-run onboarding: SHIPPED. There was no
  in-app way to set the music folder at all (settings.json by hand).
  Added File > Choose Music Folder... (saves tracks_folder, rescans live
  via LibraryWatcher.set_folder) and an empty-library welcome with a
  button, in both library panes. Spec 01 section Choosing the music
  folder, TC-01-21..23. Still open in this bullet: library-scan tag cache
  (skipped by decision), cover-art thumbnail cache.
  Serves S1 (docs/discovery.md): a 1,000-song library opens within a few
  seconds and search keeps up. Tagged 2026-09-28.
  Owner decision 2026-10-15: work this list one part at a time, after
  MUSI-0374, starting with undo for deleting an album or removing
  tracks. Check the existing safety net first (AlbumStore's .trash)
  before building anything.
  Owner decision 2026-11-04, undo for removing a track: build
  "undo last removal". Edit > Undo and Ctrl+Z put the song back at
  its old place in the order. Not full undo/redo, not a confirm box.
  Safety net today (checked 2026-11-04): none. Album.deselect drops
  the path; re-selecting appends it last, so the order slot is lost.
  Spec: an amendment to Spec 04 (new behaviour + TCs), not a new spec,
  so no automatic review-contract (global rule 14, 2026-10-31).
  Progress (2026-11-04), undo for removing a track: SHIPPED. Edit >
  Undo Remove Song and Ctrl+Z put the last removed song back at its
  old position (Album.restore_track; MainWindow._on_undo_remove).
  Spec 04 section Undo the last removal, TC-04-21..25. Still open in
  this bullet: cover-art thumbnail cache (tag cache skipped by
  decision).
  Cover-art thumbnail cache checked 2026-11-04: covers are decoded in one
  place, the now-playing card (`now_playing_card.py` `_set_cover`), once
  per track change; the library shows no thumbnails. One decode + scale
  of a 1400x1400 JPEG (1.7 MB, noise, the slow case) took 23 ms median,
  41 ms max, at load average 15-22. Refute: rerun the timing on an idle
  machine with a real cover.
  Decided (owner, 2026-11-04): cover-art thumbnail cache dropped; there
  is no repeated decode to save. Nothing in this bullet is left open.
  Closed 2026-11-04: every sub-item shipped, verified clean, or dropped
  by decision.
  **Layman:** Small improvements: a friendlier first launch, undo for deletions, faster startup, and fixing documents that no longer match the app.
  Kind: implement.

- ✅ [MUSI-0380] **--selftest should also prove a real atomic save works.**
  Serves S6. The release workflows run --version and --selftest, and
  neither saves anything, so the Windows save crash shipped unnoticed.
  Add an atomic_write_text round-trip in a temp dir to _selftest. This
  amends Spec 23 INV-23-2 and Spec 24's selftest contract, so the spec
  change owes a review-contract gate first.
  Shipped 2026-10-15. Spec 23 gained INV-23-11 + TC-23-04 and Spec 24
  INV-24-11 (docs/specs/23-appimage.md, docs/specs/24-windows-bundle.md);
  review-contract loops 6-7 on Spec 23, calm cap. _selftest now saves
  and reads back a file through atomic_write_text before the render.
  TC-23-04 fails the probe with MUSI-0379's AttributeError: red on the
  old _selftest (returned 0), green after. Gate: 987 passed.
  **Layman:** Make the automatic release check save a file, so a crash like the Windows one is caught before release.
  Kind: test.
  Source: windows-check-2026-09-28.

- ✅ [MUSI-0385] **Row play/pause tests flake under heavy machine load.**
  tests/ui/test_TC_06_17_18_19_row_play_pause.py:
  test_active_playing_row_click_pauses_without_reload timed out in
  qtbot.waitUntil (3000 ms) and test_active_paused_row_click_resumes_
  without_reload saw STOPPED after pause(). Seen once in ./local-CI.sh
  on 2026-10-08 at load average ~12-13; the file passed twice alone and
  the full gate passed on rerun. Both wait on the real QtMultimedia
  backend's state change. Find why the backend can stop rather than
  pause under load before widening any timeout.
  Located 2026-10-15 (locate-defect). Every test track is a copy of
  silent_1s.mp3 (tests/conftest.py tagged_track); the player reports
  1.071 s. Throwaway sweep, pausing N ms after _on_preview_play on an idle
  machine: <1000 ms gives PLAYING -> PAUSED; >=~1000 ms gives
  PLAYING -> STOPPED -> PAUSED (the clip ended by itself first). Idle, the
  final PAUSED still lands within 50 ms. So under load the clip can end
  mid-test and the pause lands on a stopped player. Not yet caught:
  a run that ENDS on STOPPED (needs heavy load). Freezing the main
  thread with time.sleep did NOT reproduce it - playback stalls too.
  Fix direction (proposed, user not yet asked to approve): give these two tests a clip long enough that
  it cannot end mid-test (e.g. 30 s silence); do NOT just widen
  timeouts. Confirm by asserting no STOPPED between play and pause.
  Fixed 2026-10-15 (fix direction approved by the user that day). The two
  tests now sit in TestRowPlayPauseOnLongClip, whose tracks_dir uses
  tests/fixtures/silent_30s.mp3. Every other test keeps the 1 s clip.
  Both tests now record state_changed and assert no STOPPED between
  PLAYING and the pause. TC-06-17 now waits for real PLAYING instead of
  forcing the state. Red run: throwaway copies with a real 1100 ms
  qtbot.wait before the pause. On the 1 s clip both failed. TC-06-18
  failed on the new check (states PLAYING, STOPPED, PAUSED). TC-06-17
  failed one step earlier: the ended clip made the second click reload.
  On the 30 s clip both passed. ./local-CI.sh green.
  **Layman:** Two automatic checks of the play/pause button sometimes fail when the computer is very busy, even though the app is fine.
  Kind: test.
  Source: in-session-2026-10-08.

- ✅ [MUSI-0388] **The test suite froze once on GitHub inside the player's stop() at window close.**
  GitHub CI run 38038388285 (commit a2d72e7, 2026-10-10) hung at
  ~86-93% of the suite (tests/ui/test_main_window.py or
  test_now_playing_pane.py by collection order) until the 15-minute job
  limit. The 120 s faulthandler dump: main thread in Player.stop
  (services/player.py, self._player.stop()) <- MainWindow.closeEvent <-
  pytest-qt _close_widgets, during teardown; the only other thread had
  no Python frame. The rerun of the same commit passed (986 passed, 12
  skipped), as did the previous commit's run, so it is intermittent.
  Same shape as the FFmpeg/GIL deadlock of MUSI-0174, but the
  conftest native message handler that fixed that one was in place, so
  a different path reaches it; and like MUSI-0367 it fires in closeEvent.
  Related: MUSI-0385. Log saved at
  ~/.cache/album-builder/gh-run-hang.log. Find what the other thread
  waits on before changing any timeout.
  Located (2026-10-10): not the MUSI-0174 GIL deadlock. PyQt6 drops the
  GIL during an ordinary Qt call (a Python thread kept running through
  QThread.msleep), so the main thread does not hold it inside
  QMediaPlayer.stop(). The other thread's "no Python frame" is a Qt
  thread with a Python thread state, not proof it waits on the GIL.
  The wait is in native code that faulthandler cannot show. Next: catch
  a native stack - a test-session watchdog that calls
  prctl(PR_SET_PTRACER_ANY) and runs eu-stack/gdb on the pytest process
  when one test passes ~60 s (ptrace_scope is 1 here and on CI). Lead
  only: the CI runner has no audio server.
  Resolved (2026-10-10): the 2026-10-10 "not the GIL deadlock" note
  above was wrong. The new test hang watchdog (tests/_hang_watchdog.py)
  caught 10 hangs in 120 loop runs of test_main_window.py +
  test_now_playing_pane.py under load, every one with the same native
  stack: the main thread holds the GIL inside QMediaPlayer.stop() and
  waits on Qt's connection mutex (QObject::disconnect); a Qt worker
  thread holds that mutex in ~QObject and waits on the GIL in
  sipQAudioOutput::disconnectNotify, PyQt's per-instance check for a
  Python override. sip caches "no override" after the first check
  (pyqt6-sip 13.13 sip_core.c, *pymc = 1), so Player now runs that check
  once on the main thread at construction (connect + disconnect a no-op
  on the audio output's volumeChanged). After: 0 hangs in 180 runs under
  the same load; the before/after 60-run pair ran side by side. A
  production close could hit the same path, so this fixes the app too.
  **Layman:** The automatic checks on GitHub froze once while closing the app's test window; a rerun passed, so the cause is still to be found.
  Kind: investigate.
  Source: in-session-2026-10-10 CI run 38038388285.
  Lanes: tests, services.

- ✅ [MUSI-0390] **The report PDF embeds a broken font where Cantarell is installed, so it can print wrong.**
  Found running the S5 check. report.html.j2's font stack puts "Cantarell"
  before "Noto Sans"; on openSUSE that resolves to the variable font
  /usr/share/fonts/truetype/Cantarell-VF.otf (CFF). WeasyPrint 70 embeds a
  subset of it that poppler reports as "Syntax Error: Embedded font file
  may be invalid" on every page, and Ghostscript (used by Linux print
  filters) draws a substitute: the bold title prints regular, and the
  "·" separators and "#" glyph go missing. Noto Sans and DejaVu Sans
  (TrueType) embed cleanly. Affects source installs on machines with
  Cantarell; the AppImage's own fontconfig lists only DejaVuSans.ttf.
  Fix: drop Cantarell from the report stack (Spec 09 Fonts + a new TC).
  Shipped 2026-10-15. Spec 09 Fonts + TC-09-31, gated by review-contract
  (docs/reviews/C-20261015-spec09-fonts.md, 2 loops, cap). The report
  stack drops Cantarell and ends in "DejaVu Sans" before system-ui.
  TC-09-31 renders a Latin/Arabic/Hebrew report and runs pdffonts: red
  before the template change (the "may be invalid" line), green after;
  its control case forces Cantarell first and must see the line.
  **Layman:** On computers with the Cantarell font, the report PDF carried a damaged copy of it, so some printers would show the wrong font and drop symbols.
  Kind: fix.
  Source: in-session-2026-10-15 MUSI-0376 check.

- ✅ [MUSI-0392] **On a 1280-pixel screen the library's pick column starts scrolled out of sight.**
  Seen 2026-10-15 on the Windows test PC (1280x1024, v0.9.6): the
  library pane shows only the play, Title and Artist columns; the
  check-mark (pick) column is last and off-screen, so building an album
  needs a sideways scroll first. Enter on a title cell plays the song
  rather than picking it. Consider putting the pick column first or
  pinning it.
  Shipped 2026-11-04: the pick column is now second, right after play
  (Spec 04 TC-04-26). Enter on a title cell still plays, as Spec 06
  says.
  **Layman:** On a smaller screen, the tick column you use to add songs to an album is hidden off to the right until you scroll sideways.
  Kind: ux.
  Source: in-session-2026-10-15 MUSI-0378 Windows check.

- ✅ [MUSI-0393] **The printed report goes on a white background.**
  Owner decision 2026-11-04: the PDF and printouts use a white
  background; the on-screen report view stays dark. Today it prints
  dark on purpose (Spec 09). Needs a Spec 09 amendment.
  Shipped 2026-11-04: the template's print block switches to light
  colours; Spec 09 §Track listing amended, TC-09-32 added.
  **Layman:** Printing the album report uses white paper colours, saving ink; the on-screen view stays dark.
  Kind: enhancement.
  Source: user-request-2026-11-04.

## 0.9.4 — Add music

- ✅ [MUSI-0371] **"Add music" on-ramp: drop or pick files to add to the library.**
  Deferred out of MUSI-0356 Phase MP-2 (Spec 18 §Out of scope). It
  writes into the user's Tracks/ folder, which the project treats as
  untouchable without explicit confirmation, so it needs its own
  design decision (copy vs link, confirmation, name clashes) and spec.
  Decided (user, 2026-09-28): drag-and-drop COPIES files into Tracks/.
  Originals stay untouched; no links, no per-drop prompt.
  Decided (user, 2026-10-08): a same-named file is kept as "Name (2).ext"
  and the user is told which ones; drag onto the window or an "Add
  music..." menu item with a file chooser; a dropped folder copies every
  song inside it and its subfolders, flat into the music folder; other
  files are ignored. No spec: the 2026-09-28 "and spec" is withdrawn.
  Resolved (2026-10-08): services/add_music.py copies via a hidden .part
  name then renames; AddMusicWorker runs it off the ui thread.
  MainWindow accepts drops and has File > Add Music...; renamed or
  failed copies get a message box, a plain success a toast. Tests:
  tests/services/test_add_music.py, tests/ui/test_add_music_ui.py.
  Not yet run by hand on Windows.
  Verified on Windows 10 (2026-10-08, CI run 37783713439 zip of
  66341e6, ssh wintest, demo songs): File > Add Music... copied a new
  song (toast "Songs added: 1") and kept a same-named one as
  "02 - Slow Tide (2).mp3" with the message box; the owner dragged a
  file onto the window by hand and it was kept as "new-song (2).mp3".
  Machine cleaned afterwards.
  **Layman:** Let people add songs by dragging them onto the app, once we decide how it should treat the music folder.
  Kind: feature.
  Source: in-session-2026-09-28.

- ✅ [MUSI-0382] **On Windows the main tabs are white with nearly invisible labels.**
  Seen on the Windows test machine with v0.9.3 (English and Arabic): the
  main QTabWidget draws native white tabs with pale text and a white frame
  round the pane, while Linux shows them themed. The theme QSS in
  ui/theme.py likely has no QTabBar::tab / QTabWidget::pane rules, so the
  Windows style shows through. Verify on the test machine after the fix
  (Linux cannot show it).
  Resolved (2026-09-28): commit ad0e29e adds QTabWidget::pane and
  QTabBar::tab rules from each palette. Verified on the Windows test
  machine in English and Arabic, using a workflow_dispatch build of main
  (artifact step added in the same session). Ships with the next
  release.
  **Layman:** On Windows the "Album Builder" and "Player" tab names are almost unreadable; they should match the dark theme.
  Kind: fix.
  Source: windows-check-2026-09-28.

- ✅ [MUSI-0383] **Move the Glyphs constants out of ui/theme.py so services never import ui.**
  docs/design.md: services never import ui. The one breach is
  services/alignment_status.py importing Glyphs from ui/theme.py (kept
  there so Spec 11's glyphs have one home). Move Glyphs to a module both
  layers may use, keep ui.theme re-exporting it so ui imports do not
  change, and delete the exception from docs/design.md. The owner chose
  the fix over a standing exception (2026-09-28).
  Scope widened (2026-09-28, review of docs/design.md): a second
  services->ui import, services/mpris.py Raise() does a function-level
  import of bring_to_front from ui/window_util.py. A line-anchored grep
  misses imports inside functions; search with leading whitespace
  allowed.
  Resolved (2026-10-08): Glyphs moved to src/album_builder/glyphs.py
  (ui.theme re-exports it). MprisService now takes a raise_window
  function from main_window.py instead of importing ui. Locked by
  tests/test_layer_imports.py, which parses every module so imports
  inside functions count. design.md's breach sentence deleted.
  **Layman:** Tidy-up so the app's background code no longer borrows icons from the screen code.
  Kind: refactor.
  Source: design-2026-09-28.

- ✅ [MUSI-0384] **settings.json and state.json mishandle a file from a newer app: settings read it silently, state resets it to defaults.**
  persistence/settings.py stamps SETTINGS_SCHEMA_VERSION on save but
  _read_settings_dict only json.loads it: no migrate_forward, no refusal
  of a newer version (albums, state and playlists do use
  persistence/schema.py). Found by both review lanes on docs/design.md.
  Wire settings through the runner before any settings v2.
  Scope widened (2026-10-08, owner's decision): app state too.
  persistence/state_io.py load_state catches SchemaTooNewError with
  the corrupt-file errors and overwrites a newer state.json with
  defaults. Keep the newer file instead, as albums do.
  Resolved (2026-10-08): settings now read through migrate_forward
  (a file with no schema_version reads as v1); a newer settings.json
  reads as defaults. A newer state.json loads defaults without the
  rewrite. persistence/schema.py written_by_newer() guards save_state
  and _write_settings, so no later save overwrites a newer file.
  Spec 10 TC-10-13 amended, TC-10-27 added; locked by
  tests/persistence/test_TC_10_27_newer_file_kept.py.
  **Layman:** An older copy of the app could quietly misread or overwrite settings saved by a newer one.
  Kind: fix.
  Source: review-contract-2026-09-28 design.md loop 1.

## 0.9.5 — Linux download is back

- ✅ [MUSI-0387] **The 0.9.4 AppImage build failed: the pinned Python base file was replaced upstream.**
  AppImage run 37793945948 (tag v0.9.4) stopped at stage 2 with wget
  exit 8: niess/python-appimage's python3.13 tag had replaced
  python3.13.15-...AppImage with python3.13.16. Same failure as v0.8.0.
  0.9.4 shipped with the Windows zip only. Owner's decisions
  (2026-10-08): release 0.9.5 with the fix rather than attach a locally
  built AppImage to 0.9.4; the build follows the 3.13 tag's current
  patch instead of pinning one, and logs which it used.
  Resolved (2026-10-08): build-appimage.sh looks up the python3.13
  tag's current cp313 manylinux2014 asset (highest patch) through the
  GitHub API, with the workflow's token, and logs it; PYTHON_APPIMAGE_ASSET
  still forces an exact one. Local container build took 3.13.16 and
  the AppImage passed --version and --selftest. Locked by
  tests/test_TC_23_appimage.py (no patch-pinned asset).
  **Layman:** The Linux download was missing from 0.9.4; this brings it back and stops the same break happening again.
  Kind: fix.
  Source: release-0.9.4-2026-10-08.

## 0.9.6 — Duplicate checker

- ✅ [MUSI-0386] **Duplicate checker: find songs in the music folder that are the same song twice.**
  Asked for alongside Add music (MUSI-0371): years of shared MP3s
  leave libraries with hundreds of duplicates. Owner decided (2026-10-10): show
  two lists, exact copies (identical files) and likely copies (same
  title + artist). List only: the app never removes song files, so
  discovery S7 stands unchanged.
  Done (2026-10-10): File > Find Duplicates... lists exact copies
  (size, then SHA-256) and likely copies (title + artist, case and
  spacing ignored) in a read-only window; nothing is deleted. No spec
  (spec-format.md section 1: two parts, nothing binds to it, owner
  settled the design). Tests: tests/services/test_duplicates.py,
  tests/ui/test_duplicates_ui.py.
  **Layman:** Shows you songs you have more than once, so you can tidy up a library that grew from shared copies.
  Kind: feature.
  Source: user-request-2026-10-08.

## 0.9.3 — Window fits smaller screens

- ✅ [MUSI-0381] **The main window is wider than a 1280-pixel screen, hiding the menu and tabs.**
  Seen on the Windows test machine (1280x1024, work area 1280x984) with
  v0.9.2 in Arabic: the window came up 1451 px wide. WindowState defaults
  to 1400x900 at (100, 80), MainWindow.__init__ resizes to it without
  clamping to the screen, and the panes' minimum widths sum past 1280
  (library table setMinimumWidth(450), the transport bar's fixed-width
  buttons and 120 px volume slider, the 280 px cover). So clamping alone
  cannot fit it: the layout minimum must shrink too. Serves S6. Evidence:
  screenshot from the test run (not committed; the demo library only).
  Resolved (2026-09-28): window minimum width 1457 -> 1173 (en) / 1179
  (ar) by library table min 450 -> 300, volume slider 120 -> 90, and
  glyph-style 28 px playlist arrows (which took the right column from
  about 406 to 302). MainWindow places the saved geometry through
  window_util.fit_to_screen. Tests in
  tests/ui/test_window_fits_small_screen.py (its own contract); a
  planted 450 made the width test fail at 1323. 3 full gate runs green
  (942). Shipping as v0.9.3; recheck on the Windows test machine.
  **Layman:** On smaller screens the window spills off the right edge, so the File menu and tabs can't be reached.
  Kind: fix.
  Source: windows-check-2026-09-28.

## 0.9.2 — Windows crash fix

- ✅ [MUSI-0379] **Windows app crashed on its first save (os.O_DIRECTORY missing).**
  Found running the v0.9.1 Windows zip on the test machine: the post-rename
  directory fsync in persistence/atomic_io.py used os.O_DIRECTORY, which
  Windows lacks; the AttributeError escaped a Qt slot and aborted the app
  (0xC0000409 in Qt6Core.dll) on the first state save. Likely every Windows
  build since 0.8.0. Serves S6. Fix + TC-24-04 land with this item.
  Resolved (2026-09-28): commit 9948d89, shipping as v0.9.2. _fsync_dir
  skips where os.O_DIRECTORY is absent. TC-24-04 red before, green
  after. Confirm on the Windows test machine once the v0.9.2 zip is
  built.
  **Layman:** The Windows download closed itself right after starting; fixed so it saves normally.
  Kind: fix.
  Source: windows-check-2026-09-28.

## ✅ 0.9.1 — Better translations, and a smoother shutdown (2026-09-28)

- ✅ [MUSI-0367] **The test suite hung once in the pre-push gate and did not reproduce.**
  2026-09-25: the pre-push gate's pytest (dbus-run-session, offscreen,\nin a ~/.cache/pre-push/tmp.* worktree) sat 10+ minutes in a futex wait\nat about 1.8% CPU. The stack was lost: the push output was piped to\n`tail -1`. Three reruns of the same command passed in 13-24 s.\nAnother project's pre-push gate was running at the same time. It\nmatches the class of the FFmpeg-backend teardown deadlock noted in\npyproject.toml. An earlier push that day was also rejected once, with\nno visible reason. faulthandler_timeout = 120 is now set in\npyproject.toml. The next hang prints every thread's stack - read that\nbefore guessing.
  Reproduced (2026-09-28 15:31, pre-push gate for 42e4dbc, machine load
  average ~19): the 120 s stack dump fired at ~84% of the suite. The
  main thread was blocked in MprisService._send (mpris.py,
  self._bus.send(msg)) <- _emit_properties_changed <- _on_state_changed
  <- Player._on_playback_state <- Player.stop <- MainWindow.closeEvent
  <- pytest-qt _close_widgets, during a test's teardown. The other
  thread had no Python frame (likely Qt's D-Bus thread). So
  QDBusConnection.send on the private dbus-run-session bus blocked for
  10+ minutes. Oddity: the dumped pytestqt frames came from
  /mnt/Games/Scripts/Linux/Music_Production/.venv, not this venv;
  unexplained so far. Full log:
  ~/.cache/album-builder-ci/hang-2026-09-28.log. Leads: skip MPRIS emits
  once closeEvent starts (unregister before player.stop), or give the
  test session no MPRIS bus unless AB_INTEGRATION_DBUS is set.
  Resolved (2026-09-28): closeEvent now unregisters MPRIS before
  Player.stop(), so the STOPPED announcement hits the available=False
  guard and shutdown never waits on a bus send. New TC-20-17
  (tests/ui/test_TC_20_17_close_sends_nothing.py) was red before the fix
  (1 message sent) and green after; 4 full gate runs green. The hang
  could not be reproduced on demand, so the fix rests on the captured
  stack. Reopen if a hang recurs anywhere else. The Music_Production
  pytestqt path in the dump is still unexplained.
  **Layman:** Once, the automatic checks that run before each upload froze instead of finishing; we added a watchdog so the next freeze explains itself.
  Kind: investigate.
  Source: in-session-2026-09-25 pre-push hang.
  Lanes: tests.

- ✅ [MUSI-0370] **The WhisperX-missing toast stays English in every language.**
  alignment_worker emits "WhisperX not installed. Install via: ..."
  and MainWindow._looks_like_whisperx_missing matches its English words
  to decide whether to show the install dialog, so the string was left
  untranslated. Fix: signal the missing runtime as a state, not as text,
  then translate the message.
  Resolved (2026-09-28): AlignmentWorker emits runtime_missing,
  AlignmentService forwards it with the path, and MainWindow shows the
  install dialog from that signal only (_looks_like_whisperx_missing
  deleted). The failed message is now tr() and added to all seven
  catalogs. TC-07-17: 3 tests, red before, green after; 3 full gate runs
  green (937 passed).
  **Layman:** One rare error message still shows in English; fix how it is detected so it can be translated.
  Kind: fix.
  Source: in-session-2026-09-28.

- ✅ [MUSI-0373] **S2 check: exported numbering and playlist order match the app's order.**
  Serves S2 (docs/discovery.md). Find the Spec 08 tests that cover
  export order; if any gap remains (numbered symlink names and M3U lines
  both equal the album order after a reorder), add a test.
  Resolved (2026-09-28): TC_08_13 checked link names only. New test
  test_TC_08_13_reorder_links_and_playlist_follow_album_order proves
  each numbered link resolves to the album's Nth track and the playlist
  lists tracks in album order (identical titles, so names cannot hide a
  wrong order). Proven red with a planted reversed-playlist bug.
  **Layman:** Proves the approved album comes out in exactly the order you set.
  Kind: test.
  Source: check-queue-2026-09-28.

- ✅ [MUSI-0377] **S7 check: nothing ever writes to the music folder.**
  Serves S7 (docs/discovery.md). Confirm tests prove that approve,
  reopen, delete, restore and alignment leave the Tracks folder
  byte-identical (e.g. snapshot hashes before and after). Add one where a
  path is uncovered. MUSI-0371 will add a deliberate copy-in path; its
  test belongs there.
  Resolved (2026-09-28): new TC-01-24 (Spec 01),
  tests/services/test_TC_01_24_source_files_untouched.py. Approve,
  unapprove, re-export, rename, delete, restore and lyrics alignment
  leave song files byte-identical with the same mtime; only
  .lrc/.lrc.bak sidecars are added (Spec 00 Data integrity). Owner chose
  songs-only scope; S7 reworded. Proven red with a planted mtime touch.
  **Layman:** Proves the app never renames, moves, changes or deletes your songs.
  Kind: test.
  Source: check-queue-2026-09-28.

## ✅ 0.9.0 — More languages, Player-tab library, music folder (2026-09-28)

- ✅ [MUSI-0368] **Multiple languages, including right-to-left ones.**
  User request 2026-09-28: "The app also need to be in multiple
  languages please. Including RTL languages." Touches every UI string,
  the menus, the reports (Jinja templates), dates and numbers, and the
  whole layout (RTL mirrors it). Spec-worthy under spec-format §1 (three
  or more subsystems). Open question for the user: which languages.
  Decisions (2026-09-28, with the user): first languages are
  Afrikaans, Arabic, Hebrew, Spanish, French, German and Portuguese,
  with English kept. Sequenced AFTER the player library (MUSI-0356
  MP-2) so its new strings are translated once.
  Resolved (2026-09-28): Spec 25 written, gated (review-contract, 2
  loops, 12 findings fixed, accepted at the cap) and implemented.
  i18n.py + translations/<code>.json for af, ar, he, es, fr, de, pt;
  View > Language (restart to apply); RTL mirroring with the transport
  pinned LTR; report translated with lang/dir and a localised date.
  TC-25-01..12. Checked by eye: Arabic Player tab and a Hebrew report
  PDF render correctly. Catalogs are machine-drafted (README says so).
  **Layman:** Let people use the app in their own language, including Arabic and Hebrew, which read right to left.
  Kind: feature.
  Source: user-request-2026-09-28.

- ✅ [MUSI-0354] **Fully-featured music player mode (library-wide playback engine).**
  (User request 2026-06-17; started 2026-06-17.) Expand Album Builder beyond curation into a general-purpose player: play the whole library (not just an album preview), with a persistent play queue, shuffle/repeat, gapless playback, saved playlists, and a full transport. **Reuse-before-rewrite:** build on the existing `Player` (QMediaPlayer wrapper), `LyricsTracker`, `TransportBar`, and `Library` services rather than a parallel pipeline. Large multi-phase epic; each phase is spec-first (author the spec + run `/cold-eyes` to clean before implementation, per spec discipline).

  **Locked decisions (2026-06-17):**
  - **Player surface = a separate tab in `MainWindow`** (user choice 2026-06-17), not a detachable window or a mode toggle. Curation view becomes tab 1; player becomes tab 2. Resolves the Phase E "tab vs detachable window" open question.
  - **Shuffle = "shuffled deck"** (user choice 2026-06-17): one random permutation walked by next/prev; every track plays once before any repeat; previous() reliably returns the prior track. Not "always random".
  - **RNG is injectable** into the queue domain object for deterministic tests (mirrors the `_now()` monkeypatch convention).

  **Research-driven feature set (2026-06-17 web survey of foobar2000 / MusicBee / Lollypop / DeaDBeeF / AIMP + Qt6 Multimedia docs; sources logged in the Phase A plan).** Tiered for this PyQt6 Linux-first app:
  - *Core playback:* play queue, shuffle (deck), repeat off/one/all, next/prev, play/pause/stop, seek/scrubber, volume+mute, auto-advance on track-end.
  - *Library/navigation:* library-wide playback ("play all" / "play from here" / enqueue), browse + search (Library already has sort/search/find).
  - *Playlists:* saved, named, reorderable; M3U import/export (export already exists, Spec 08).
  - *Now-playing surface:* cover art, title/artist/album, seek bar, transport, shuffle/repeat, volume, synced lyrics (reuse `LyricsPanel`), upcoming-queue view.
  - *Linux desktop integration (the "fully-featured" differentiators on KDE Plasma):* **MPRIS2 D-Bus** (media controls in the Plasma tray / lock screen, and hardware media-key support comes for free via MPRIS2), system-tray icon with controls. New phase — see Phase G below.
  - *Audio enhancement (hard / deferred):* ReplayGain / volume normalization, equalizer, crossfade — Phase F. **Qt6 note:** `QMediaGaplessPlaybackControl` was Qt5-only and is **gone in Qt6**; gapless requires a dual-`QMediaPlayer` pre-roll workaround, and there is no native EQ in QtMultimedia. Both confirmed against Qt 6.11 docs.
  - *Out of scope (now):* visualizer/FFT spectrum, Discord presence, Spotify/streaming, CD ripping, bulk tag editing.

  Phases:
  - ✅ **Phase A — Playback queue (domain).** An ordered, mutable queue decoupled from `Album`; shuffle (shuffled-deck) + repeat-off/one/all modes; next/prev semantics. Pure-Python domain object (frozen track refs in a mutable index-based deck), no Qt. **Done 2026-06-17:** Spec 14 authored + cold-eyes clean (5 loops, 2 reviewers/loop, self-signed-off) and added to the Spec 00 index; implemented in `domain/play_queue.py` with all 33 TC contracts (`tests/domain/test_play_queue.py`). Full suite 631 passed / 0 failed, ruff clean, no teardown hang. Cold-eyes fixed: repeat-ONE/manual table contradiction, remove play-order-vs-natural-index ambiguity, reshuffle swap-slot pin, deck-representation invariant, plus full edge-case->TC parity.
  - ✅ **Phase B — Library-wide playback wiring (services + ui).** Play/enqueue any track from `LibraryPane` ("play all", "play from here"); queue survives track changes. Extend `Player` to advance through the queue on track-end (it currently plays one preview source). **Done 2026-06-30:** Spec 15 authored + 5-loop cold-eyes (2 CRITICAL -> 0, accepted at the loop cap) + added to the Spec 00 index. The full Spec 15 contract now lands: the Phase A domain amendment (`current_play_order_index` / `jump_to_play_order_index` on `PlayQueue`, TC-15-02a/b), the `PlaybackController` service (TC-15-01..19/31/33/34, driven by a faithful FakePlayer double - no audio backend / teardown hang), and the UI layer - `LibraryPane` right-click context menu + view-order-aware payloads (TC-15-20..23), the `QueuePane` Up Next widget with pulled highlight + plain-text rows (TC-15-25/26/32), and the `MainWindow` two-tab restructure (Album Builder | Player) routing preview + library actions + Up Next double-click through the single controller, with now-playing / lyrics / last-played riding `current_changed` and the play-glyph still on `Player.state_changed` (TC-15-24/27..30). Full suite 674 passed / 12 skipped, ruff clean, no teardown hang. **Next: Phase C** (transport enrichment - shuffle/repeat/next/prev/scrubber surfaced in `TransportBar`, gapless spike).
  - ✅ **Phase C — Transport enrichment (ui).** Shuffle, repeat, next/prev surfaced in `TransportBar` (the seek/scrubber already shipped in Phase 3A / Spec 06, so Phase C does not re-add it); gapless transition needed a spike — QtMultimedia/QMediaPlayer gapless is historically limited. **Done 2026-07-01:** Spec 16 authored + 5-loop cold-eyes (2 reviewers/loop, cold each pass; 0 CRITICAL throughout; accepted at the loop cap) + added to the Spec 00 index. Implementation is UI-only (the Phase A/B controller already exposed every command): 5 new `theme.Glyphs` (`SKIP_PREV/NEXT`, `SHUFFLE`, `REPEAT_ALL/ONE`) + a `:checked` QSS rule; `TransportBar` gains a `PlaybackController` ref and four buttons — prev/next (`controller.previous`/`next`), a checkable shuffle toggle (`set_shuffle`), and a 3-state repeat cycle OFF->ALL->ONE via an explicit map (`set_repeat`), all seeded from controller state at construction; `NowPlayingPane`/`MainWindow` thread the controller through. Player-level controls (play/pause/mute/volume/seek) stay on `Player` unchanged. TC-16-01..13 in `tests/ui/test_transport_bar.py`; a doc-vs-code precision fix folded back into Spec 15 (empty-queue `next()` issues a benign `Player.stop()`, not "player untouched"). **Gapless: investigated, deferred** — Qt6 removed `QMediaGaplessPlaybackControl`; a dual-`QMediaPlayer` pre-roll would fight the Spec 15 single-playback-path invariant, so the build is deferred to a dedicated spec sequenced with Phase F (audio effects). Full suite 687 passed / 12 skipped, ruff clean, no teardown hang. **Next: Phase D** (saved playlists - persistence). ✅ done 2026-07-03 (see Phase D below).
  - ✅ **Phase D — Saved playlists (persistence + ui).** Named, reorderable playlists persisted through the atomic-write layer, plus playlist CRUD UI. **Done 2026-07-03:** Spec 17 authored + 7-loop cold-eyes (accepted at the loop cap) + added to the Spec 00 index. Landed in two commits: (1) the domain `Playlist` + persistence `playlist_io` (atomic save + raise-not-reset load with an own `isinstance` guard + relative->absolute heal; TC-17-01..10, commit `98f122c`); (2) this pass — the `PlaylistStore` service (CRUD + `changed` + `DebouncedWriter` keyed `"playlists"` + startup-degradation `load_failed`/`.corrupt.bak`; TC-17-11..16/26), the `PlaylistsPane` (playlists + tracks lists, inline rename, keyboard Up/Down reorder with selection-follows-track, missing-track "(missing)" markers, button gating; TC-17-17/18/27/28/30), the `LibraryPane` "Add to playlist" submenu (TC-17-19), and the `MainWindow` wiring — Player tab now stacks `PlaylistsPane` above the live `QueuePane`; New/Rename/Delete/Play/Add-from-library handlers; play resolves via `Library.find` and no-ops (toast) on an empty/all-missing playlist; queue/playlist independence (TC-17-20..25/29). Full suite 721 passed / 12 skipped, ruff clean, no teardown hang. A pending-debounce-timer leak in the new main-window tests (fired against a torn-down writer in a later test) was fixed with a teardown flush. **Next: Phase E** (dedicated player-mode surface).
  - ✅ **Phase E — Dedicated player-mode surface (ui).** A **separate tab** in `MainWindow` (locked decision above) hosting the now-playing surface: transport + scrubber + synced lyrics + upcoming-queue view. Reuse `NowPlayingPane` / `LyricsPanel`. Folds in the deferred "Player mode (listening UI)" bullet above. **Done 2026-07-18:** Spec 18 (authored + 5-loop cold-eyes clean 2026-07-04) implemented in full. Landed: the four broadcast signals (`Player.volume_changed`/`muted_changed` with the INV-18-1 apply-before-emit guard; `PlaybackController.shuffle_changed`/`repeat_changed`); `TransportBar`'s four reactive subscriptions (imperative mute/repeat self-patches removed); the extracted `NowPlayingCard` (transparent id-scoped frame) with `NowPlayingPane` refactored onto it; the new `PlayerPane` (card + transport left, lyrics over an Up Next/Playlists `QTabWidget` right); and the `MainWindow` two-surface fan-out (`_set_track_all` / `_set_lyrics_all` / `_set_lyrics_status_all`, both lyrics panels themed on live switch). Cross-spec amendments folded into Specs 15/16/00; TC-15-33 test renamed/annotated as superseded by TC-18-04. New tests TC-18-01..24 (`tests/services/test_player.py`, `test_playback_controller.py`, `tests/ui/test_TC_18_player_pane.py`). Full suite **781 passed / 12 skipped**, ruff clean, local-CI green; verified end-to-end (headless launch: Player tab = PlayerPane, two coherent surfaces, live theme switch fans to both). **Next: Phase F (research) or Phase G (MPRIS2).**
  - **Phase F (research) — Equalizer / audio effects + ReplayGain.** QtMultimedia has no native EQ and Qt6 dropped gapless control; would need an audio-filter graph or a different audio backend. Spike + gauge demand before committing. **Spike done 2026-07-18** (`docs/research/2026-07-18-phase-f-audio-effects-spike.md`, sources verified against Qt 6.11 docs): (1) **EQ** stays deferred - QtMultimedia provides no audio DSP ("external dependencies are needed"), so an EQ means retiring `QMediaPlayer` for a raw-sample `QAudioSink` pipeline or a GStreamer/miniaudio backend; disproportionate for a curation-first app. (2) **Gapless/crossfade** stays deferred - `QMediaGaplessPlaybackControl` is Qt5-only; the dual-`QMediaPlayer` pre-roll fights the Spec 15 single-path invariant (own spec needed). (3) **ReplayGain volume-normalization is the one feasible/cheap piece** - it is tag-driven output scaling, not DSP: `domain/track.py` already reads ID3 via mutagen, so reading `REPLAYGAIN_*` / `R128_*` tags is free, and applying a `10**(dB/20)` factor to `QAudioOutput.setVolume` needs no new dependency and no pipeline change (tag *writing*/scanning stays out of scope - that's `rsgain`'s job). Recommendation: promote ReplayGain to its own small spec-first feature **iff there is user demand for loudness leveling**; EQ + gapless remain parked with the memo as rationale. **ReplayGain done 2026-07-18** (user requested it as a toggleable setting): Spec 21 authored + cold-eyes clean (3 loops - caught the restored-track-never-levelled gap, the qFatal-on-toggle risk, and a false "no change to Spec 18" before any code) + implemented in full. Landed: a `replaygain` settings block (`enabled`/`mode`), two read-only `Track` gain fields parsed from ID3 `TXXX` at scan time, a `Player` composite-volume refactor (user volume decoupled from the output level; an internal ReplayGain factor scales `QAudioOutput`, clamped, emitting no `volume_changed`), a pure `gain_factor` + `ReplayGainService` (caches the current track so the controller-bypassing restored last-played track is levelled too), and a **Playback -> Volume Levelling** menu (checkable toggle + Album/Track reference, guarded persistence mirroring `_apply_theme`). TC-21-01..09; EQ + gapless remain parked.
  - ✅ **Phase G — MPRIS2 / desktop integration (Linux).** D-Bus MPRIS2 interface so the player appears in the KDE Plasma media controller (tray + lock screen) and responds to hardware media keys; system-tray icon. New phase surfaced by the 2026-06-17 research; spec-first like the rest. **Spec 20 authored + cold-eyes clean (7 loops, 2026-07-18).** Design: zero new dependencies (PyQt6 ships `QtDBus` + `QSystemTrayIcon`); two `QDBusAbstractAdaptor`s (root + Player) on one host object driven by the existing `Player`/`PlaybackController`, with full transport + Seek/Volume/Position + bidirectional Shuffle/LoopStatus (reusing the Spec 18 broadcast signals), temp-file `mpris:artUrl` cover art, and a control-surface tray (close still quits). The cold-eyes loop caught a **fatal PyQt6 gotcha before any code**: returning a `QDBusArgument` from a `pyqtProperty('QVariantMap')` getter SIGABRTs on client read (confirmed against a live session bus) — the spec now mandates a plain dict with per-value typed carriers (int64 length, `as` artist, object-path trackid), verified conformant via `dbus-send`. Locked decisions (2026-07-18): full MPRIS2 scope; tray = control surface only; cover art via temp-file artUrl. **Done 2026-07-18:** implemented in full — `services/mpris.py` (two adaptors + `MprisService` + pure mapping helpers), `ui/tray.py`, `ui/window_util.py` (shared `bring_to_front`), one additive `Player.seeked` signal, wired into `MainWindow` with `closeEvent` teardown; TC-20-01..16 + an opt-in `AB_INTEGRATION_DBUS` live-bus wire-signature test (re-verified over a real session bus that the Metadata read is non-crashing and `x`/`o`/`as`-conformant); full suite green (804 passed).
  Sequencing: A->B->C deliver a usable player; D/E/F/G are follow-on. Each phase gets its own spec + TC contracts before any code lands.
  Closed (2026-09-25, user decision): Phases A-E and G shipped,
  and\nPhase F's ReplayGain half shipped as Spec 21. The equalizer,
  gapless\nand crossfade half moved to MUSI-0356 Phase MP-7, where it is
  tracked.
  **Layman:** Turn the app into a full music player that can play your whole library, not just preview an album.
  Kind: implement.

## ✅ 0.8.1 — Linux download back, display fixes (2026-09-25)

- ✅ [MUSI-0364] **Library Title column collapses to zero width at normal window sizes.**
  `ui/library_pane.py` sets Title to `QHeaderView.ResizeMode.Stretch` and
  the other columns to fixed Interactive widths that add up to about
  610 px. Below that table width the stretch section gets no space.
  Seen in a 1280x800 demoreel shot: header shows only the sort
  indicator where Title should be. Present before 2026-09-25 (same
  image from commit 9d32630).
  Resolved (2026-09-25): Title has a 220 px default width and Composer
  is the stretch column. Pinned by TC-01-20; checked in a 1280x800 shot.
  **Layman:** In the song list, the Title column disappears unless the window is very wide, so you can't see song names.
  Kind: fix.
  Source: in-session-2026-09-25 demo screenshot.
  Lanes: ui.

- ✅ [MUSI-0365] **Album-order rows draw their text twice, under and beside the row widget.**
  Each QListWidgetItem carries the full row text (kept for tests and
  screen readers) and the default delegate paints it. The
  `_OrderRowWidget` on top has a transparent background and is offset
  by the play button, so both texts show. Likely fix: a delegate that
  paints selection but no text, keeping `item.text()` for
  accessibility. Present before 2026-09-25.
  Resolved (2026-09-25): the order list's delegate paints selection but
  no text; item.text() is kept. Pinned by TC-05-16.
  **Layman:** Each track in the album-order list shows its number and name twice, overlapping.
  Kind: fix.
  Source: in-session-2026-09-25 demo screenshot.
  Lanes: ui.

- ✅ [MUSI-0366] **Album-order preview-play button shows no glyph.**
  `QPushButton#RowPlay` is fixed at 24x24, but the base `QPushButton`
  rule in `ui/theme.py` gives 12 px padding each side, which leaves no
  room for the glyph. Likely fix: `padding: 0` on `#RowPlay`.
  Present before 2026-09-25.
  Resolved (2026-09-25): a `glyphButton` property gives padding 0 to
  the row play, track-count -/+ and toast close buttons. The toast
  close also needed padding 0 in its own ID rule (measured). Pinned by
  TC-06-27, which fails for all four without the theme change.
  **Layman:** The small play button next to each track in the album-order list is blank.
  Kind: fix.
  Source: in-session-2026-09-25 demo screenshot.
  Lanes: ui.

## ✅ 0.8.0 — More music file types

- ✅ [MUSI-0361] **Drag visual feedback in the album-order pane was specified but never built.**
  Spec 05 described this under a Status: Implemented heading and the
  gate found no implementation: no opacity handling, no drop-indicator
  styling, no stylesheet rule in `ui/album_order_pane.py` or
  `ui/theme.py`. The pane relies on Qt's unstyled `InternalMove`
  rendering.

  The spec now states the gap rather than asserting the feature, and
  TC-05-07 covers the functional half only - a clause asserting the
  visuals would be unfalsifiable while nothing renders them.

  The target, if built: grabbed row at 50% opacity, a 2 px
  `accent-primary-1` line at the drop position, other rows shifting to
  make room. Deciding whether it is wanted is the open question; the
  values are already pinned so there is no contract left to invent.
  Resolved (2026-09-25, user chose to build it): the grabbed row dims
  to\n50% for the drag, and a 2 px line in the theme accent marks the
  drop\npoint. Pinned by TC-05-14 and TC-05-15. The line position
  matched\nQt's own drop decision at every one of 355 positions. Rows
  shifting\nto make room was not built; Spec 05 records that.
  **Layman:** Dragging a track to reorder it uses Qt's plain default look - the spec described a nicer effect (the row you grab going half-transparent, a coloured line showing where it will land) that was never actually built.
  Kind: ux.
  Source: review-contract-2026-09-21 spec-05 gate L-20260921-05.
  Lanes: ui.

## ✅ Themes — five built-in themes + live switcher (Spec 19, 2026-07-04)

User request 2026-07-04 ("add additional themes"). The app was dark-only
(`Palette.dark_colourful()` hardcoded); Spec 19 adds a Light theme plus three dark
variants and a live in-app picker.

**Spec-first:** Spec 19 authored + `/cold-eyes` clean (4 loops, 2-3 reviewers/loop —
caught the Spec 11 amendment gaps, a persistence→ui layer inversion, wrong
`accent_warm`/`text_tertiary` WCAG thresholds, and a `write_ui`-in-a-slot qFatal crash
risk, all before code).

**Shipped:**
- `ui/theme.py` — four new `Palette` factories (`light`, `dark_ocean`, `dark_ember`,
  `dark_slate`), each WCAG 2.2 AA (verified by the TC-19-04 contrast test); a `THEMES`
  ordered registry + `palette_for(id)` with degrade-to-`dark-colourful` fallback.
- `persistence/settings.py` — `ALLOWED_THEMES` expanded to the five ids (literal, kept
  Qt/ui-free; TC-19-05 asserts sync with `THEMES`).
- `ui/lyrics_panel.py` + `ui/library_pane.py` — `set_palette()` refresh for the two
  imperative-styled widgets (per-line lyric colours; usage-badge fill).
- `ui/main_window.py` — a menu bar (File / **View → Theme** radio group / Help), a single
  `_apply_theme(id, persist=)` path shared by startup + live switch (re-applies the
  stylesheet, refreshes the imperative widgets, checks the menu, persists `ui.theme`
  with an `OSError` guard so a failed write can't qFatal the app). The hardcoded
  dark-colourful stylesheet is gone; startup applies the persisted theme.
- **Tests:** 35 new (`test_TC_19_themes.py` registry/contrast; `test_TC_19_theme_switch.py`
  menu/apply/startup/idempotence/wrappers/crash-safety). Full suite **756 passed / 12
  skipped**, ruff clean, local-CI green. Verified end-to-end (headless launch: menu
  present, live switch recolours).
- **Cross-spec amendments:** Spec 10 (`ui.theme` now accepts five ids), Spec 11
  (retired "dark-only in v1" / "Light theme out of scope"), Spec 00 index (rows 18 + 19).
- **Known limitation (documented):** `dark-colourful`'s de-emphasized `text_tertiary`
  is ~3.5:1 (below AA) — a pre-existing value, grandfathered; retuning the established
  palette is out of scope here (the four new themes are fully AA).

---

## Audio format support - widen the library scan (Spec 01 amendment) - 2026-08-24

The library scan accepted seven extensions (.mp3, .mpeg, .m4a, .flac, .ogg,
.opus, .wav). This widens it to the mainstream formats a normal music folder
also contains. Tag reading is unchanged - mutagen sniffs by content, so the
extension set was the only gate.

- ✅ [MUSI-0358] **Widen SUPPORTED_EXTENSIONS to include .aac, .aiff, .aif, .oga and .wma.**
  Spec 01 pins the accepted set in prose and in TC-01-01, so this is a
  contract amendment rather than a code-only change; Spec 08's symlink
  extension rule and Spec 20's advisory MPRIS MIME list cite the same
  list and move with it.

  Verified before speccing, with real files generated by ffmpeg and read
  back through the installed stack:
    .aac  - decodes (codec aac); mutagen reads duration but CANNOT carry
            tags at all (AACError: doesn't support tags), so every .aac
            track falls back to the file-stem title per Spec 08 Errors.
            Included deliberately with that limitation documented.
    .aiff - decodes (pcm_s16be); ID3 works once a tag block is added.
    .aif  - same format as .aiff, second extension in common use.
    .oga  - decodes (vorbis); tags read natively.
    .wma  - decodes (wmav2); tags read natively via ASF.

  Sibling .lrc lyrics are unaffected: lrc_io keys off the audio path's
  stem, not its container.
  Resolved (2026-08-24): SUPPORTED_EXTENSIONS widened to twelve in
  domain/library.py; services/mpris.py's advisory MIME list gained
  audio/aac, audio/x-aiff and audio/x-ms-wma. services/export.py needed no
  change - _ext_for_symlink already passes every suffix through except the
  .mpeg -> .mp3 rewrite.

  Tests: test_library_scan_accepts_every_supported_extension (pins the
  literal twelve, so shrinking the set fails),
  test_library_scan_suffix_match_is_case_insensitive, and
  test_library_scan_includes_tagless_aac against a new committed
  tests/fixtures/silent_1s.aac (512 B, genuinely tagless). Both new
  extension tests were confirmed to FAIL with the widening reverted.

  Gate: review-contract, 2 loops, 4 cold lanes, 11 verified findings fixed.
  Cap reached and it was a VIOLENT cap - 5 of loop 2's 6 findings landed on
  text the run itself had written - so the document was routed to
  implementation rather than a third cold read.

  Caveat the gate established: nine of the twelve extensions read no tags
  at all, because from_path routes every field through mutagen.id3.ID3().
  Five of those nine already shipped. Filed as MUSI-0359; the untagged-file
  zero-duration defect is MUSI-0360. Neither is fixed by this item.

  local-CI green: 847 passed, 13 skipped.
  **Layman:** The app now finds more kinds of music files in your Tracks folder, not just the seven it knew before.
  Kind: feature.
  Source: user-request-2026-08-24.
  Lanes: domain, docs, tests.

- ✅ [MUSI-0359] **Track.from_path reads tags only via ID3, so 9 of 12 supported formats show no metadata.**
  Surfaced by the review-contract gate on MUSI-0358 and verified by running
  the shipped code against tagged files generated by ffmpeg.

  `domain/track.py::from_path` obtains `duration` from the generic
  `mutagen.File(path)` reader but every other field from
  `mutagen.id3.ID3(path)` - `_text`, `_comment_text`, `_lyrics_text`,
  `_first_apic_image` and `_read_replaygain` are all ID3-keyed. A container
  with no ID3 block therefore returns nothing to read.

  Measured: of the twelve extensions the scan accepts, only `.mp3` and
  `.mpeg` yield tags. `.flac`, `.ogg`, `.oga` and `.opus` (Vorbis comments),
  `.m4a` (MP4 atoms), `.wma` (ASF), and `.wav`, `.aiff`, `.aif` (ID3 chunk,
  readable but not read) all take the TC-01-05 placeholder path. Four of
  those shipped long before the format amendment, so this is pre-existing
  rather than introduced by it.

  `.aac` is the one genuine exception and is not covered by this item: ADTS
  has no tag block at all.

  Fix is a per-container key mapping onto the same `Track` fields. Spec 01
  Section Inputs and TC-01-04 would need to move with it, and Spec 08's
  symlink-title rule plus the report and MPRIS metadata all bind to the
  result.
  Resolved (2026-09-21): Track.from_path now prefers ID3 and otherwise
  reads the container's native text tags through a per-container name
  map - Vorbis comments, MP4 atoms, ASF attributes. .wav and .aiff route
  to the ID3 reader via mutagen.File, which reaches the ID3 chunk that
  ID3(path) does not. Reproduced first against ffmpeg-tagged files of
  every affected format, all showing 'Unknown artist'; all now read
  title, artist, album_artist, album, composer. Cover art and ReplayGain
  deliberately did not move - they need per-container decoding rather
  than a name, and are MUSI-0362 and MUSI-0363. Spec 01's per-format
  table and prose amended in the same commit; TC-01-17 added.
  **Layman:** FLAC, M4A, OGG, Opus, WAV and WMA files show "Unknown artist" even when they are fully tagged - the app only reads tags from MP3s.
  Kind: fix.
  Source: review-contract-2026-08-24 spec-01 gate.
  Lanes: domain.

- ✅ [MUSI-0360] **Untagged files report duration_seconds 0.0 because a mutagen FileType with no tags is falsy.**
  Surfaced by the review-contract gate on MUSI-0358 while verifying a
  separate claim; confirmed by running it.

  `domain/track.py::from_path` computes:

        duration = float(mf.info.length) if mf and mf.info else 0.0

  `mf` is a mutagen `FileType`, which is dict-like over its tags. A file
  carrying ZERO tags is therefore falsy, the guard short-circuits, and the
  correct `mf.info.length` is discarded in favour of 0.0.

  Measured on 2-second files: `.wav` and `.aiff` written without tags both
  reported `bool(mf) == False`, `len(mf) == 0` and `info.length == 2.0`,
  and `Track.from_path` returned `duration_seconds == 0.0`. This is not
  format-specific - an untagged `.mp3` hits it too.

  Blast radius: `#EXTINF` in exported M3U playlists (Spec 08 Outputs, which
  specifies integer seconds), duration display in the library pane, and
  SortKey.DURATION ordering.

  The guard should test `mf is not None`, not `mf`. One line, but it needs a
  regression test that pins an untagged file's duration.
  Resolved (2026-09-21): fixed alongside MUSI-0359, whose fix touched
  the same expression. Root cause found by running it: a mutagen
  FileType is dict-like, so bool() counts TAGS - `if mf and mf.info` was
  therefore False for any file carrying no tags, and the duration was
  discarded however long the stream was. Now tests `mf is not None and
  mf.info is not None`. A tagless .wav that reported 0.00 reports 1.00.
  TC-01-18 added and locks the truthiness trap by name.
  **Layman:** A music file with no tags shows a length of zero, which also makes exported playlists claim every such track is 0 seconds long.
  Kind: fix.
  Source: review-contract-2026-08-24 spec-01 gate.
  Lanes: domain.

- ✅ [MUSI-0362] **Cover art is read only from ID3 APIC, so non-MP3 containers show no artwork.**
  MUSI-0359 mapped the text fields per container and deliberately
  stopped there. Cover art needs per-container decoding rather than a
  key name: FLAC exposes `pictures`, Vorbis and Opus a base64
  `METADATA_BLOCK_PICTURE`, MP4 a `covr` atom, ASF `WM/Picture`.

  `_first_apic_image` remains ID3-only. The report and the MPRIS
  `mpris:artUrl` both bind to the result.
  Resolved (2026-09-25): `_container_cover` reads FLAC picture blocks,
  Ogg/Opus `metadata_block_picture`, MP4 `covr` and ASF `WM/Picture`.
  Pinned by TC-01-19. FLAC and M4A were also checked against
  ffmpeg-attached covers; no tool here writes WM/Picture, so WMA is
  checked against the published layout only.
  **Layman:** Album artwork embedded in a FLAC, M4A or WMA file is ignored - only MP3 artwork shows up in the report.
  Kind: fix.
  Source: in-session-2026-09-21 MUSI-0359 fix.
  Lanes: domain.

- ✅ [MUSI-0363] **ReplayGain is read only from ID3 TXXX, so non-MP3 containers play at unadjusted level.**
  Same split as MUSI-0362: the text fields moved per container, this did
  not. Vorbis comments carry `replaygain_track_gain` and
  `replaygain_album_gain` as ordinary tags; MP4 and ASF use their own
  conventions.

  `_read_replaygain` remains ID3-TXXX-only. Spec 21 owns the
  behaviour that binds to it.
  Resolved (2026-09-25): `_container_replaygain` reads the same two
  names from Vorbis comments, ASF attributes and MP4 freeform atoms,
  case-insensitively. Pinned by TC-21-10. RVA2 stays out of scope.
  **Layman:** Volume levelling tags written into FLAC or Ogg files are ignored, so those tracks can play louder or quieter than the rest of the album.
  Kind: fix.
  Source: in-session-2026-09-21 MUSI-0359 fix.
  Lanes: domain.

## ✅ v0.6.1 — WhisperX UX + artist-view report + post-feature debt sweep (2026-05-18)

Maintenance release rolling up the seven commits after the v0.6.0 ship plus a `/debt-sweep` follow-up. No new feature spec; the changes are in-scope to existing specs (07, 09, 10) with amendments folded in.

**Shipped (commit chain v0.6.0..HEAD, oldest → newest):**

- `34091f1` **fix(ui): suppress align-now download dialog when WhisperX models are cached.** First-run download dialog (Spec 07 §Alignment job) was firing on every Align-now click. `whisperx_models_cached(model_size)` introduced in `services/alignment_service.py` probes the two upstream caches (HuggingFace Hub for the faster-whisper transcription model + torch hub for the wav2vec2 alignment model) and suppresses the dialog when both are present. Best-effort: non-English audio may still trigger a smaller language-specific download silently (`whisperx_models_cached` docstring documents the partial-false-positive trade-off).
- `d00c83b` **fix(ui): correct WhisperX cache path; show version in title bar (v0.6.1).** Earlier code looked under `~/.cache/album-builder/whisper-models/` for the cache, which never existed — WhisperX downloads to upstream library defaults instead. Fixed by anchoring on `~/.cache/huggingface/hub/` + `~/.cache/torch/hub/checkpoints/` (each honours its upstream env-var overrides). Title bar now reads `Album Builder v<version>` (TC-01-equivalent test in `test_main_window_title_includes_version`).
- `0007bf4` **chore(docs): tidy CLAUDE.md — restructure inherited-rules section.** Pulled inherited-rules into its own section instead of inlining per-rule references, so the file scans more cleanly without altering any rule semantics.
- `46364ae` **feat(report): generate artist-view PDF variant alongside full report.** New `artist_view: bool` kwarg threaded through `render_html` / `render_report` / `_filename_for`. Approve now writes four files per date stem: `{name} - {date}.{html,pdf}` (full report) + `{name} - {date} - artist.{html,pdf}` (stripped-down variant for sharing — omits cover image, approve-status row, and per-track section block; track listing + footer remain). The two variants share a single template render; only the `artist_view` flag changes between calls.
- `0e172a9` **fix(ui): catch unexpected exceptions in MainWindow._on_approve.** Outer `except Exception` catch-all so PyQt6 doesn't escalate uncaught slot exceptions to qFatal and abort the process. Surfaces via `logger.exception` + `traceback.print_exc` + a toast (type name) + `QMessageBox.critical` (full type + message + "see terminal/journal").
- `f933346` **test(ui): TC-06-19 transport-play -> library-row glyph integration.** End-to-end coverage of the transport-bar play/pause toggle flipping the per-row glyph in the library pane (previously each leg was tested in isolation).
- `d7e871c` **test(audit): /test-audit 2026-05-18 sweep — 18 actionable fixes.** First full /test-audit pass on the repo. 140 raw findings -> 24 actionable -> 18 closed inline; 6 deferred with documented rationale (see "Test Audit 2026-05-18" subsection below).

**Debt-sweep follow-up (post-v0.6.1, this work):**

- **Trivial doc fixes (commit `c5e1760`):** `CLAUDE.md` referenced `/mnt/Storage/CLAUDE.md` (retired 2026-05-08); rewritten to `/mnt/Games/CLAUDE.md`. `.gitignore` adds `.directory` so KDE Dolphin metadata stops appearing as untracked.
- **Spec amendments:** **Spec 07** §Persistence + §Errors rewritten so Whisper cache locations describe upstream library defaults + standard env-var overrides (`HF_HUB_CACHE`, `HUGGINGFACE_HUB_CACHE`, `XDG_CACHE_HOME`, `TORCH_HOME`) rather than baking in the literal `~/.cache/...` paths — keeps the spec correct if HuggingFace / torch change their default cache scheme or the user overrides via env. **Spec 09** §File naming, §Outputs grow to document the artist-view variant (filename suffix ` - artist`, template stripping rules); new TC-09-27 (filename suffix), TC-09-28 (template stripping), TC-09-29 (approve writes 4 files), TC-09-30 (artist-pair recovery independent of full pair). **Spec 10** §Atomic pair gains a "two pairs per date stem" subsection + amended pseudo-code that iterates `("", " - artist")`; new TC-10-25 (independent recovery) and TC-10-26 (date-stem extraction from artist-only-on-disk state).
- **Fix — `atomic_pair.py` artist-variant half-pair gap.** Before this fix the load-time scan enumerated only the full-variant filenames; a Phase-2 mid-crash on the artist pair left a stale half-pair that subsequent scans wouldn't repair, and worse, the existing branch logic could be tripped into deleting the wrong pair. `scan_reports_dir` now loops `for variant in ("", " - artist"):` per date stem, processing each pair independently. Five new tests (TC-10-25 forward + reverse + clean, TC-10-26 half-pair + complete) prove the independence; existing 7 atomic-pair tests still pass.
- **Test coverage:** new `test_TC_09_27..30` cover the artist-view variant. New `test_on_approve_catches_unexpected_exception` exercises the `0e172a9` catch-all branch (mocks `_store.approve` to raise `RuntimeError`; asserts toast + critical dialog + button re-enabled). `test_album_store.py::test_approve_then_unapprove_round_trip` glob tightened from `any(*.pdf)` / `any(*.html)` to an exact-4-file count check (catches a regression that drops one variant).

**Test count:** 549 → 562 passing (+13: 5 atomic-pair + 4 artist-view render + 1 catch-all + 3 from earlier in the cycle). Ruff clean. No new third-party deps. ROADMAP fully `✅`-flipped — every status marker closed (except the standing `🔭 Methodology gaps` and `🔭 Future / deferred` queues, which track ongoing-practice + future-work items by design).

**TC additions:** TC-09-27..30 (artist-view filename suffix, template stripping, four-file approve, independent atomic-pair recovery); TC-10-25..26 (atomic-pair two-variant enumeration + date-stem extraction).

**Convergence trace:** seven feature/fix commits landed 2026-05-18; post-feature `/debt-sweep` produced 8 findings (2 trivial fixed inline, 6 behavioural closed in this entry); spec amendments cold-eyed against actual implementation before tests written; RED-GREEN cycle on atomic-pair fix (5 tests fail with old code, pass with new); no `/audit` or `/indie-review` re-run since the diff is scoped + spec-anchored (atomic-pair branch is the only correctness change and it is contract-tested at the variant boundary).

### 📝 Cold-eyes 2026-05-18

Docs reviewed: 22 (CLAUDE.md, README.md, ROADMAP.md, 14 specs, 5 historical plans). Loops to clean: 1. Findings fixed inline: 70+ (mix of HIGH/MEDIUM/LOW; severities flattened — every verified finding gets fixed). 8 reviewer lanes ran in parallel against doc files + cited code; per-lane outputs verified against current `src/` before edit.

- ✅ [MUSI-0001] **MEDIUM — Add `# Spec: TC-NN-MM` markers to test files lacking them.**
  `tests/ui/test_theme.py` (TC-11-01/02/04), `tests/services/test_player.py` (TC-06-03, TC-06-06), `tests/test_main_window.py` / `tests/test_app.py` (TC-12-06 single-instance). Code-side debt; tracked here so future audits can cross-reference. Surfaced by Lane E + Lane G. **Resolved (2026-06-10, `87c8f2e`):** markers added — `test_theme.py` (TC-11-01/02/04), `test_player.py` (TC-06-06) plus a new TC-06-03 seek-granularity integration test, `test_app.py` single-instance tests (TC-12-06). (No `tests/test_main_window.py` exists; single-instance lives only in `test_app.py`.)
  Kind: implement.

- ✅ [MUSI-0002] **MEDIUM — Spec 02 §Errors `Crash mid-rename` self-heal not implemented.**
  Spec promises a "folder slug wins + reverse-derive `name`" self-heal; `services/album_store.py:rescan` + `persistence/album_io.load_album` do not implement reverse-derivation (in-JSON `name` always wins). Two reasonable fixes: (a) implement the spec'd self-heal in `load_album`, or (b) amend Spec 02 to "the in-JSON `name` wins; the slug is informational" (safer default). Surfaced by Lane C. **Resolved (2026-06-10, `87c8f2e`):** chose (a) — implemented the spec'd self-heal in `load_album` (folder slug wins, reverse-derive `name`). Unique-slug ` (N)` suffix stripped before compare + derive so no false-heal / no reload loop. Spec 02 gains TC-02-21 + three tests.
  Kind: implement.

- ✅ [MUSI-0003] **MEDIUM — Installer hardening (Spec 12 TC-12-07/08).**
  Auto-wipe `.venv/` on failed `pip install` + wiki-link troubleshooting surface are aspirational; current installer relies on `set -euo pipefail` only. Spec amended to mark TC-12-07/08 as deferred; the implementation is queued here. **Resolved (2026-06-10, `87c8f2e`):** `install.sh` wraps the venv-build block in an `ERR` trap that wipes the partial `.venv/` and exits non-zero; the requirements cache is written only on success so TC-12-08 resumability holds. Spec 12 flips TC-12-07/08 to implemented; `shellcheck` clean. (The wiki-link troubleshooting surface remains aspirational — out of scope for this fix.)
  Kind: implement.

- ✅ [MUSI-0004] **LOW — Spec 09 `_filename_for` vs `report_filenames_for` artist_view kwarg.**
  `report.py` exposes a public `report_filenames_for(album, today)` that does not accept `artist_view`. A caller wanting the artist-variant filename must reach for the private `_filename_for`. Either elevate the kwarg to the public helper or pin "private-only for the variant" explicitly. Surfaced by Lane F. **Resolved (2026-06-10, `87c8f2e`):** elevated the kwarg — `report_filenames_for(album, today, *, artist_view=False)` now exposes the artist-variant filename publicly; callers no longer reach for private `_filename_for`.
  Kind: implement.

---

## ✅ v0.6.0 — Phase 5: Track Usage Indicator (2026-05-01)

Cross-album popularity badge in the library pane. Implements **Spec 13 in full** (TC-13-01..32; 47 new tests). Spec went through 4 cold-eyes review rounds (~30 → ~20 → 3 → 0 actionable findings) before this implementation; plan went through writing-plans + a 21-task TDD execution loop.

**Architecture (in-memory derived; no persistence, no Spec 10 amendment):**

- New `UsageIndex` service (`services/usage_index.py`) — Qt-aware `QObject` with a `changed` `pyqtSignal()`. Auto-subscribes to `AlbumStore.album_added` / `album_removed`; rebuild walks `store.list()` filtered to `AlbumStatus.APPROVED` and populates `dict[Path, tuple[UUID, ...]]`. Try/except wrapper preserves prior index on failure (TC-13-08a/b). `count_for(path, *, exclude=None)` and `album_ids_for(path, *, exclude=None)` are the query API; `exclude=` carries self-exclusion for the current approved album.
- `TrackTableModel` extensions:
  - New `_used` column appended to `COLUMNS` (rightmost, after the `✓` toggle).
  - New `set_usage_index(usage_index)` setter; new `_current_album_id` field.
  - `set_album_state` extended with `current_album_id` kwarg (default `None` preserves existing call-site behaviour); existing `beginResetModel` envelope carries the new exclusion target without a separate `dataChanged`.
  - `data()` `_used` branch: explicit early-return for every role (`DisplayRole`, `UserRole` sort, `AccessibleTextRole` singular/plural per WCAG 2.2 §1.3.1, `ToolTipRole`, `ACCENT_ROLE` returns None, every other role returns None — TC-13-28). The `getattr(track, "_used")` post-branch fallthrough that would crash on roles like `DecorationRole` is bypassed by construction.
  - `headerData` extended with `AccessibleTextRole` branch (`_used` → "Cross-album reuse count", others → display string for non-regression).
- `LibraryPane` extensions:
  - `set_usage_index(usage_index)` injects + connects `changed` → `_on_usage_changed`.
  - `_on_usage_changed`: empty-table guard; column-scoped `dataChanged` over Used col; `proxy.invalidate()` if the active sort column is Used (TC-13-26, 31).
  - `set_current_album` propagates `album.id` into `set_album_state(current_album_id=...)` (TC-13-24).
  - New `UsageBadgeDelegate` paints a filled `accent_primary_1` rounded-rectangle pill with white count text; column-scoped via `setItemDelegateForColumn` at construction; column width 40 px; resize mode `Interactive` (matches `_play`/`_toggle` pattern).
- `MainWindow` integration:
  - Constructs `UsageIndex(store, parent=self)` after `AlbumStore` rescan, seeds with explicit `rebuild()`, injects via `library_pane.set_usage_index(...)`.
  - `_on_approve` and `_on_reopen` push `usage_index.rebuild()` between the success guard and the existing pane-refresh chain (Spec 13 §Behavior rules: rebuild before pane refresh so Used column paints once with correct counts). Outer try/except for resilience (TC-13-08(b)).

**Tooltip rendering** (lazy lookup at hover-show time):
- Album names looked up from `AlbumStore.get(album_id).name` — rename reflects on next hover (TC-13-20).
- `store.get()` returning `None` (race with `album_removed` cascade) silently skipped (TC-13-29). Empty resulting list → `None` (Qt suppresses).
- Names sorted case-insensitively (`str.casefold`); per-line bullets via `Glyphs.MIDDOT`; 2-space indent.
- HTML-like names escaped via `html.escape(name, quote=False)` so `<b>Loud</b>` renders as literal text (TC-13-30).
- For `count == 0`: `ToolTipRole` returns `None` (suppresses tooltip, TC-13-27).

**Self-exclusion semantics:**
- Current album is approved + only on current → count = 0 (TC-13-16).
- Current approved + 2 others → count = 2 (others, current excluded — TC-13-22).
- Current is draft → no exclusion (TC-13-23).
- Switching current album propagates new id; existing `set_album_state` reset envelope repaints Used column (TC-13-24).

**A11y:**
- WCAG 2.2 §1.3.1 (singular/plural) — `AccessibleTextRole` covered.
- WCAG 2.2 §1.4.3 (contrast AA) — `accent_primary_1` (#6e3df0) on white measures ~5.6:1; TC-13-32 guards against future palette tweaks regressing.
- WCAG 2.2 §2.4.6 (header accessible name) — "Cross-album reuse count" surfaced via `headerData`.
- WCAG 2.2 §4.1.3 (status-message announcement on count change) — explicitly **deferred** to roadmap (`QAccessibleEvent` / `QAccessible.updateAccessibility` PyQt6 binding gap documented at v0.4.0 L7-H2).

**Test count:** 502 → 549 passing (+47 across `tests/services/test_TC_13_usage_index.py`, `tests/ui/test_TC_13_library_pane_usage_column.py`, `tests/ui/test_TC_13_usage_badge_delegate.py`, `tests/ui/test_TC_13_palette_contrast.py`, `tests/test_main_window_usage.py`). Ruff clean. No new third-party deps.

**Out of scope (per Spec 13 §Out of scope, parked on roadmap):**
- SQLite-backed catalogue substrate.
- Album-order pane (middle) badge.
- Filter shortcut "hide tracks already on approved albums."
- Drafts-as-contributors.
- Approval-date metadata in tooltip.
- Animated count transitions.
- `AlbumStore.album_approved` / `album_reopened` signals.
- WCAG 2.2 §4.1.3 status-message announcement.
- Performance benchmark TC.

**Convergence trace:** Spec written 2026-05-01 (`ef2bbbb`); Round 2 fix-pass (`783935f`); Round 3 architectural refinement (`24e86c9`); Round 4 nit cleanup (`f3b1763`); Round 4 sibling-edit fix (`154fbfa`); plan written (`e1d57df`); 21-task TDD execution loop landed `d5b6610` through `6a1f766`.

---

## ✅ v0.5.3 — Deferred-items sweep: timer-GC + TOCTOU doc (2026-05-01)

Closed the two surviving `📋` markers in `ROADMAP.md` after the v0.5.2 ship — the only remaining non-`✅` items in the document. Both were Phase-3B Tier-3 deferrals from the v0.4.0 indie-review:

- **L3-M4 — `DebouncedWriter._timers` unbounded growth.** `persistence/debounce.py:_fire` now pops + `deleteLater()`s the QTimer alongside the existing `_pending.pop`; `cancel()` adds the symmetric `deleteLater()` so the QObject child list stays clean. The dict bounds itself to active-burst keys regardless of key cardinality (one QTimer ctor per quiet window per key — vanishing cost below the 250 ms idle floor). Two regression tests added (`test_fire_garbage_collects_timer_entry`, `test_flush_all_garbage_collects_timer_entries`).
- **L7-M1 — Stale-segment recovery TOCTOU (accepted as v1).** `acquire_single_instance_lock` docstring (`app.py:117-141`) now spells out the v1-acceptance rationale: trigger requires two human double-clicks within one OS scheduler tick, realistic blast radius is a transient second window (not data loss — atomic writes serialise via `os.replace` regardless of which instance issues them), and the promotion path is `fcntl.flock` on `$XDG_RUNTIME_DIR` if a daemon/autostart/kiosk deployment ever lands. No code change — the deferral status was always "document as v1 acceptance," and that's what shipped.

**Test count:** 500 → 502 passing (+2 TC L3-M4 contracts). Ruff clean. No `/audit` run — total diff is ~30 LOC of code + ~22 LOC of tests across two files; the regression coverage is local and deterministic.

**ROADMAP state after this sweep:** every status marker in the document is `✅`. Next outstanding work is the `🔭 Future / deferred` queue (7 product features), which requires Phase 5 brainstorm-first treatment.

---

## ✅ v0.5.2 — UX fix-pass: lyrics-pane fill + row-button play/pause toggle (2026-04-30)

User-reported UX gaps spotted on the v0.5.1 build:

1. **Lyrics pane was small.** `LyricsPanel` called `setFixedHeight(150)` and `NowPlayingPane` finished its `QVBoxLayout` with `addStretch(1)` after the panel — together those two pinned the lyrics block to ~150 px and let empty space accumulate underneath. On a tall window the lyrics area looked stranded in the upper third of the right pane.
2. **Per-row ▶ button was load-only.** Clicking the row's preview-play button on the *currently-playing* row reloaded the source from scratch (set_source + play), instead of toggling pause as the transport bar's main play/pause button does. The transport's play/pause button worked correctly — only the per-row button lacked the toggle.

**Spec amendments (signed off via 2-pass cold-eyes review, 7 → 0 findings):**

- **Spec 06 §user-visible-behavior** — per-row preview-play button is now a **load-or-toggle** control with explicit four-state glyph mapping (`PLAYING`-on-active-source → `Glyphs.PAUSE`; PAUSED / STOPPED / ERROR / non-active → `Glyphs.PLAY`). Adds an ERROR-state same-row-click bullet (re-runs `set_source` + `play()`) and an Errors-table row for "active source's file removed between load and a same-row click."
- **Spec 06 test contract** — TC-06-15 amended to flag that it supersedes the v0.4.0 signal-only assertion in `test_library_pane_emits_preview_play_request`; new TC-06-17 (active+playing → pause without reload), TC-06-18 (active+paused → resume), TC-06-19 (per-row glyph mapping with library-pane vs album-order-pane a11y bifurcation + dataChanged-row-range observable for the perf claim).
- **Spec 07 §Lyrics panel** — panel now **fills the available right-pane height** below now-playing metadata, with a 150 px minimum (the pre-amendment fixed value) enforced via `setMinimumHeight` instead of `setFixedHeight`. New TC-07-16 with a measurable `qtbot` assertion (`resize(420, 800)` → `lyrics_panel.height() >= 300`).

**Shipped:**

- ✅ Step 3 — failing tests for TC-06-17/18/19 + TC-07-16 (10 of 11 red on the implementation-side, 1 already passing as the existing cross-row case).

- ✅ Step 4 — implementation (lifted `setFixedHeight(150)` → `setMinimumHeight(150)`, dropped competing `addStretch` after the lyrics panel, added `LibraryPane.set_active_play_state` + `AlbumOrderPane.set_active_play_state`, routed `Player.state_changed` + source-swap into both panes from `MainWindow`, added load-or-toggle dispatch in `_on_preview_play`).

- ✅ Step 5/6 — `/audit` + `/indie-review` in parallel (1 audit + 5 review findings, all L). Round 1 folded inline: pyright `None`-guard on `album_order_pane.py:173`, spec-06 PAUSED-vs-STOPPED split (PAUSED→toggle, STOPPED→fresh-load+restart), TC-06-15 marker disambiguation on the v0.4.0 test, and 2 new TC-06-19 tests for the album-order pane (set_album re-render preservation + set_active call-count observable). Round 2 convergence confirmed clean.

- ✅ Step 8/9 — flipped status to ✅; commit pending; push pending user OK.

**Convergence trace:** spec amendments 1-pass cold-eyes review (7 → 0 findings), implementation, post-implementation `/audit` + `/indie-review` (6 → 0 findings). 471 → 484 passing tests (+13: 11 new TC-06-17/18/19 + TC-07-16 contracts and 2 round-1-fold-out additions). Ruff clean. Manual smoke-launch on the `Tracks/` corpus completed without error.

### v0.5.2 follow-up — click-to-preview-when-idle (2026-04-30)

Same release wave; user feedback after the v0.5.2 commit: the running `~/.local`-installed app was still v0.4.1 (the install.sh deploy hadn't been re-run after the v0.5.2 source-tree commit), so the lyrics-pane fill + per-row pause weren't observed. Triaged that as a deployment gap (re-run `install.sh`). Same round, the user requested a new behaviour: **clicking a track row (anywhere outside the play / toggle column) should populate the now-playing pane with that track's metadata + lyrics, but only when nothing is playing**.

**Spec amendments (signed off via 1-pass cold-eyes review, 10 → 0 findings):**

- **Spec 06 §user-visible-behavior** — new top bullet "Row body click previews-without-playing when idle" with sub-bullets for: hit-zones (library = non-_play / non-_toggle columns; album-order = label area only, drag-handle and play button excluded), keyboard-navigation parity (preview is mouse-click only — Enter routes through a separate `_on_table_activated` slot that handles only `_play`/`_toggle`), app-start state (STOPPED on launch, preview enabled from first click; restored `last_played_track_path` is not mutated by preview), `Player.source()` decoupling during preview, hover affordance (PointingHand cursor when STOPPED, Arrow otherwise — applies to both panes' viewports).
- **Spec 06 Errors table** — new row for "late `state_changed(STOPPED)` arrives after preview populated the now-playing pane" (preview metadata wins; state_changed only repaints row glyphs, not the now-playing block).
- **Spec 06 test contract** — TC-06-20 (STOPPED → preview), TC-06-21 (PLAYING/PAUSED/ERROR → no-op), TC-06-22 (album-order pane parity), TC-06-23 (`last_played_track_path` not mutated), TC-06-24 (late STOPPED clobber), TC-06-25 (keyboard nav inert), TC-06-26 (cursor mapping for all four states).

**Code changes:**

- `LibraryPane` — new `row_body_clicked` signal; `_on_table_clicked` emits it for non-`_play`/`_toggle` columns; new `_on_table_activated` slot handles keyboard activation (no row-body branch); new `set_row_body_cursor_for_state(stopped=)` method.
- `_OrderRowWidget` — new `body_clicked` signal; overridden `mousePressEvent` captures press position; overridden `mouseReleaseEvent` emits `body_clicked` only when the press → release delta is within `QApplication.startDragDistance()` (so genuine drags don't fire previews); label has `WA_TransparentForMouseEvents` so clicks fall through to the row widget.
- `AlbumOrderPane` — new `row_body_clicked` signal; `set_album` connects each row's `body_clicked` to re-emit the row's path; new `set_row_body_cursor_for_state(stopped=)` mirroring the library pane.
- `MainWindow` — new `_on_row_body_clicked(path)` handler gates on `Player.state() == STOPPED`, then `set_track + _sync_lyrics_for_track`; missing-track shows toast (mirroring `_on_preview_play`); `_on_player_state_changed_for_rows` flips both panes' cursors and is now also called once at end of `__init__` so the construction-time cursor is correct without waiting for a state-change emission.

**Audit/review trace:** post-implementation `/audit` + `/indie-review` (12 → 0 findings, all H+M folded inline). 484 → 500 passing tests (+16: 9 initial TC-06-20..26 contracts + 7 round-1-fold-out additions covering ERROR-state no-op, PAUSED+ERROR cursor, real-mousePress plumbing, play-button-negative case, fresh-LRC lyrics population, Enter-doesn't-preview, construction-time cursor). Ruff clean. Manual smoke pending on `~/.local` install (gated on the running v0.4.1 instance being closed first).

---

## ✅ v0.5.1 — Outstanding-roadmap sweep (2026-04-30)

Same-day follow-up to v0.5.0 closing every actionable `📋` item still surviving in `ROADMAP.md` after the v0.5.0 ship: audit-tooling configs (`pyrightconfig.json`, `.gitleaks.toml`), version-file drift, the long-deferred `ACCENT_ROLE` extraction, the `settings.json` `schema_version` stamp gap (final piece of Theme B recurrence), Phase-4-shipped README dependency note. Also flips every stale `📋` cross-cutting summary line to `✅` where the underlying themes had been closed in per-item Tier fixes but the high-level summary was never updated.

**Shipped (8 items):**

- **Audit tooling (2):** `pyrightconfig.json` pinned at repo root pointing pyright at `.venv` (recovers the 4 mutagen unresolved-import diagnostics that surfaced on every `/audit` run); `.gitleaks.toml` with `extend.useDefault = true` + path-regexp allowlist for `.venv/`, `__pycache__/`, generated icon assets, and the gitignored `Tracks/` + `Albums/` + `.album-builder/` folders so `gitleaks detect -c .gitleaks.toml` runs without a `/tmp` shim.
- **Version drift (1):** `pyproject.toml` + `src/album_builder/version.py` bumped 0.4.2 → 0.5.0 to match the Phase 4 ship (the v0.5.0 commit was a `feat:` not a `release:` so the bump step was skipped).
- **Code (2):** `ACCENT_ROLE = Qt.ItemDataRole.UserRole + 2` extracted as module-level constant in `library_pane.py` (closes v0.2.1 Tier 2 L6-M2 deferral; mirrors `MISSING_ROLE` / `TITLE_ROLE` in `album_order_pane.py`); `_write_settings(data)` helper in `persistence/settings.py` stamps `schema_version = SETTINGS_SCHEMA_VERSION` at every write site (closes the final Theme B recurrence gap — hand-rolled files lacking `schema_version` self-heal on next save).
- **Docs (3):** README §Status promoted from v0.2.0 to v0.5.0 prose; README §System dependencies adds WeasyPrint runtime-library install commands (Pango / Cairo / GDK-PixBuf for openSUSE + Debian/Ubuntu) — closes the "Phase-4-prep, add when requirements pulls it in" deferral; ROADMAP cross-cutting summary 📋 → ✅ flips for Themes A-H (2026-04-28 review) and Themes B/F/I/J/K/L recurrence (2026-04-30 review), each citing the per-item Tier fix that actually closed it.

**Test count:** 467 → 471 passing (+4 schema_version regression tests in `tests/persistence/test_settings.py`). Ruff clean.

---

## ✅ v0.5.0 — Phase 4: Export & Approval (2026-04-30)

M3U + symlink folder per album, hard-lock approval state, PDF + HTML report generation via WeasyPrint. Specs: 08, 09. Shipped on `main` (commits `9bd98de` + `feb49b5`).

Convergence trace: pre-implementation 4-round spec sweep (39 → 17 → 3 → 0 actionable findings); implementation; 3-round post-implementation `/audit` + `/indie-review` (40 → 3 → 0 findings); full-codebase audit clean. 415 → 467 passing tests (+52 TC-08/09/10 contracts).

#### ✅ Phase 4 prep — Round 1 spec sweep (2026-04-30)

Pre-implementation cold-eyes review of the Phase 4 surface (Specs 02 §approve/§unapprove, 08, 09, 10 §atomic-write/§schemas, 11 §Glyphs/§Branding). 4 parallel review lanes (Spec 08 deep-dive, Spec 09 deep-dive, cross-spec consistency, test-contract coverage) returned 60 raw findings → 39 unique actionable items below after dedup. Goal: every BLOCKER + HIGH closes by spec edit before Phase 4 implementation begins.

**Priority A — design / contract (BLOCKER + HIGH):**

- ✅ [MUSI-0005] **A1 — `_commit_export` is not actually atomic at the per-symlink granularity.**
  Spec 08 §Generation algorithm L77 promises "the staging-then-replace sequence"; §`_commit_export` L115–118 wipes live symlinks then per-link-replaces from staging — a kill between step 1 (wipe) and step 2 (first move) leaves zero symlinks + a stale M3U. Fix: rewrite the §`_commit_export` contract as "eventually consistent within bounded time" — explicit recovery rule "on launch OR before next mutation, count(live symlinks where is_symlink) ≠ count(track_paths) ⇒ trigger regeneration." Document the kill-9 window as a known short-window race that the next pass repairs. (Lane A BLOCKER.)
  Kind: implement.

- ✅ [MUSI-0006] **A2 — Atomic-pair cleanup for half-rendered reports has no defined trigger.**
  Spec 09 §canonical approve sequence row "3c/3d" says half-pair → delete both on next launch, but no spec names *who* runs that scan. Spec 10 §Errors stale-`.tmp` rule covers JSON only. Fix: extend Spec 10 §Errors to walk `Albums/<slug>/reports/`, deleting both members of any pair where exactly one of `(html, pdf)` for a given date stem exists; cross-link from Spec 09. (Lanes B + C BLOCKER.)
  Kind: implement.

- ✅ [MUSI-0007] **A3 — `#EXTINF` artist-title rendering rule unspecified.**
  Spec 08 §Outputs L59 shows `#EXTINF:281,18 Down - something more (calm)` by example. Null-artist handling, embedded ` - ` in title, missing-duration fallback are silent. Fix: explicit format rule + null-artist path + duration fallback (0 if mutagen returns None). (Lane A HIGH.)
  Kind: implement.

- ✅ [MUSI-0008] **A4 — Symlink filename "100 chars" is codepoints vs bytes ambiguous.**
  Spec 08 §Symlink filenames L65. UTF-8 multi-byte titles will hit ext4 `NAME_MAX=255` at a different point than 100 codepoints. Fix: "100 Unicode codepoints, then verify UTF-8 byte length ≤ 255 and shorten further if needed." (Lane A HIGH.)
  Kind: implement.

- ✅ [MUSI-0009] **A5 — `track_path` str-vs-Path coercion ambiguous in algorithm body.**
  Spec 08 §Generation algorithm L97 calls `.suffix.lower()` on the loop var; `album.track_paths` are strings per Spec 10. Fix: explicit `Path(p)` coercion in the pseudocode. (Lane A HIGH.)
  Kind: implement.

- ✅ [MUSI-0010] **A6 — Stale `.export.new` on launch has no trigger.**
  Spec 08 §Behavior rules L128 says "wipe as the first step of the next export pass." Nothing triggers an export pass on launch if the user opens the app and quits without mutating. Fix: add `AlbumStore.load()`-time bullet "if `.export.new` exists, schedule a regeneration; if no mutation occurs, wipe `.export.new` unconditionally on the next clean shutdown." (Lane A HIGH.)
  Kind: implement.

- ✅ [MUSI-0011] **A7 — Cross-filesystem `os.replace` rule for staging missing.**
  Spec 08 §`_commit_export` L118: `os.replace(staging/"playlist.m3u8", folder/"playlist.m3u8")` is atomic only when source + dest share a filesystem. Fix: assert "staging MUST be a sibling under the same album folder" with a TC. (Lane A HIGH.)
  Kind: implement.

- ✅ [MUSI-0012] **A8 — Spec 10 atomic-write contract carve-out for staging not explicit on either side.**
  Spec 08 §Generation algorithm L104 uses bare `.write_text` for the staging M3U; Spec 10 §Atomic write protocol L37 is unconditional. Fix: add a `§Atomic write — staging-folder exception` paragraph to Spec 10 stating that writes inside a transactional staging dir that itself promotes atomically are exempt; cross-link from Spec 08. (Lane A HIGH.)
  Kind: implement.

- ✅ [MUSI-0013] **A9 — Empty album (`track_paths == []`) export behavior silent.**
  Spec 08 doesn't say whether export still generates an empty M3U + zero symlinks, or skips the regeneration entirely. Fix: explicit §Behavior rules clause — empty album writes a one-line `#EXTM3U` file and zero symlinks; no warnings. (Lane A HIGH.)
  Kind: implement.

- ✅ [MUSI-0014] **A10 — `>99` tracks numbering format silent.**
  Spec 08 §Symlink filenames says `{NN:02d}`. Spec 10 §`album.json` schema caps `target_count` at 99 (Spec 04 enforces UI), but `track_paths` self-heal can raise `target_count` above the cap. Fix: clamp at 99 with a warning, OR widen format to `{i:03d}` when `len > 99`. Pick one and add §Errors row + TC. (Lane A HIGH.)
  Kind: implement.

- ✅ [MUSI-0015] **A11 — `_v2` suffix path is unreachable as written.**
  Spec 09 §File naming L134 + TC-09-04/11 assume same-day re-approve finds prior reports. But Spec 02 §unapprove step 2.i deletes `reports/` recursively, so re-approve always finds an empty directory. Fix: drop the `_vN` rule + delete TC-09-04 and TC-09-11; document "re-approve overwrites within the empty reports/ dir; date-only filename." (Lane B HIGH.)
  Kind: implement.

- ✅ [MUSI-0016] **A12 — Approve race-window vs Spec 08 skip-with-warning contradiction.**
  Spec 02 §approve says missing tracks are an error, never a skip. Spec 09 step 2 calls Spec 08 export, which has a unconditional skip-with-warning rule. Fix: Spec 09 step 2 must call Spec 08 in *strict mode* (any missing path raises and aborts the sequence). Spec 08 §Errors row gets a one-line carve-out: "Approve gates this earlier; the skip path is for draft live re-export only." (Lanes B + C HIGH.)
  Kind: implement.

- ✅ [MUSI-0017] **A13 — Spec 02 §approve §Behavior step 1 wording suggests double-verification.**
  Step 1 reads "Re-verify all `track_paths` exist (race-window check)" implying preconditions ran a *prior* check. Spec 09 has only one verification (canonical step 1). Fix: align Spec 02 step 1 to "Verify all `track_paths` exist — single check, per Spec 09 §canonical approve sequence step 1; preconditions snapshot the count, this re-checks existence." (Lane C HIGH.)
  Kind: implement.

- ✅ [MUSI-0018] **A14 — Spec 09 hardcodes glyph codepoints inline (Theme J recurrence).**
  §The approve flow uses literal `✓` and prose "small lock icon"; Spec 11 §Glyphs canonicalises both as `Glyphs.CHECK` / `Glyphs.LOCK`. Fix: Spec 09 references `Glyphs.CHECK (Spec 11 §Glyphs)` and `Glyphs.LOCK (Spec 11 §Glyphs)` instead of literal codepoints. (Lane C HIGH.)
  Kind: implement.

- ✅ [MUSI-0019] **A15 — `Albums/<slug>/` source-of-truth not pinned in Spec 02 §create.**
  Step 3 uses relative `Albums/`; doesn't say "resolve against `settings.albums_folder`." A reader could implement against CWD. Fix: change to "the album folder is created at `<settings.albums_folder>/<slug>/` (Spec 10 §`settings.json`)." (Lane C HIGH.)
  Kind: implement.

**Priority B — missing test contracts (HIGH):**

- ✅ [MUSI-0020] **A16 — Split TC-08-10 into 10a (hardlink fallback) + 10b (copy fallback).**
  Different UX semantics (suppressed dialog vs required dialog with default-no). Currently one TC line conflates both. (Lane D HIGH.)
  Kind: implement.

- ✅ [MUSI-0021] **A17 — Add TC-08-14 — `library.refresh()` precedes every export pass.**
  Spec 08 §Disk-read checks line is prose-only. (Lane D HIGH.)
  Kind: implement.

- ✅ [MUSI-0022] **A18 — Add TC-08-15 — symlink 64-byte sanity check after creation.**
  Spec 08 §Disk-read checks line is prose-only. (Lane D HIGH.)
  Kind: implement.

- ✅ [MUSI-0023] **A19 — Add TC-08-16 — `.export-log` rotation (last 10 runs).**
  Spec 08 §Disk-read checks line is prose-only. (Lane D HIGH.)
  Kind: implement.

- ✅ [MUSI-0024] **A20 — Add TC-09-18 — `xdg-open reports/` is gated on `settings.ui.open_report_folder_on_approve`.**
  Spec 09 §approve flow step 6. (Lane D HIGH.)
  Kind: implement.

- ✅ [MUSI-0025] **A21 — Add TC-09-20 — Reopen confirm dialog text, default-button "Cancel."**
  Spec 09 §The reopen flow step 2. (Lane D HIGH.)
  Kind: implement.

- ✅ [MUSI-0026] **A22 — Add TC-09-22 — Per-track section page-break CSS (`break-inside: avoid`).**
  Spec 09 §Per-track sections. (Lane D HIGH.)
  Kind: implement.

- ✅ [MUSI-0027] **A23 — Add TC-09-24 — 50-track render <5 s + ">50 tracks: rendering may take a moment" hint.**
  Spec 09 §Performance budget. (Lane D HIGH.)
  Kind: implement.

- ✅ [MUSI-0028] **A24 — Add TC-09-26 — long-line lyrics word-wrap, no overflow.**
  Spec 09 §Errors row. (Lane D HIGH.)
  Kind: implement.

- ✅ [MUSI-0029] **A25 — Add TC-09-27 — approve serialises with in-flight export (queue or lock).**
  Spec 09 §Errors row. (Lane D HIGH.)
  Kind: implement.

**Priority C — clarifications + edge cases (MEDIUM):**

- ✅ [MUSI-0030] **A26 — Spec 08 §Symlink filenames trim order specified.**
  "Trim leading/trailing whitespace AND dots — repeat until stable." (Lane A MEDIUM.)
  Kind: implement.

- ✅ [MUSI-0031] **A27 — Spec 08 §Outputs `#PLAYLIST:` / `#EXTART:` emit predicate.**
  Emit `#PLAYLIST:` iff `album.name` non-empty; emit `#EXTART:` iff all tracks share an artist. (Lane A MEDIUM.)
  Kind: implement.

- ✅ [MUSI-0032] **A28 — Spec 08 §Robustness collision dedup placement.**
  `track A.mp3` vs `track A (2).mp3` — show explicit example with extension. (Lane A MEDIUM.)
  Kind: implement.

- ✅ [MUSI-0033] **A29 — Spec 08 §Errors no-mutagen-readable-title fallback.**
  Distinct from post-sanitisation empty (which uses `track-{NN}`). (Lane A MEDIUM.)
  Kind: implement.

- ✅ [MUSI-0034] **A30 — Spec 08 §Errors album-folder-deleted-mid-session.**
  `mkdir(exist_ok=True)` recreates silently — Spec 02's deletion semantics mean the folder is in `.trash/`; export should detect deletion and abort with a toast, not silently recreate. (Lane A MEDIUM.)
  Kind: implement.

- ✅ [MUSI-0035] **A31 — Spec 09 `version_string()` `ImportError` fallback.**
  Return `'unknown'` on import failure; never abort render. Tighten TC-09-02 accordingly. (Lane B MEDIUM.)
  Kind: implement.

- ✅ [MUSI-0036] **A32 — Spec 09 §Technology single-string-for-both-outputs claim clarified.**
  Confirm (or amend): rendered HTML string is identical for both writes; print-only CSS is gated behind `@media print` so HTML displays correctly in browsers. (Lane B MEDIUM.)
  Kind: implement.

- ✅ [MUSI-0037] **A33 — Spec 09 §Errors partial-composer-column case.**
  Some tracks have a composer, some don't — currently §Track listing only handles "all share." Fix: composer column shown in full when ≥1 track has a composer; missing entries render as em-dash. (Lane B MEDIUM.)
  Kind: implement.

- ✅ [MUSI-0038] **A34 — Spec 09 §Errors lyrics block size cap.**
  100 KB single-track lyrics inflates the PDF. Fix: cap rendered block at e.g. 32 KB with "(... truncated)" suffix; full text remains in source LRC. (Lane B MEDIUM.)
  Kind: implement.

- ✅ [MUSI-0039] **A35 — Spec 09 §Errors re-entrant approve.**
  Approve clicked while a previous approve worker is still rendering. Fix: button disables for the duration; queued click is dropped. (Lane B MEDIUM.)
  Kind: implement.

- ✅ [MUSI-0040] **A36 — Spec 10 §Atomic write protocol gets a `§Atomic pair (multi-file transactions)` subsection.**
  Names the invariant Spec 09 step 3 enforces; recovery rule lives here, not buried in Spec 09 prose. (Lane C MEDIUM.)
  Kind: implement.

- ✅ [MUSI-0041] **A37 — Spec 09 §canonical approve sequence step references switch from numeric to named anchors.**
  `step:verify-paths`, `step:export-staging`, `step:export-commit`, `step:render-tmp`, `step:render-rename-html`, `step:render-rename-pdf`, `step:write-marker`, `step:flip-status`. The crash-recovery table cites the named anchors. Future renumbering can't silently invalidate the recovery contract. (Lane C MEDIUM.)
  Kind: implement.

- ✅ [MUSI-0042] **A38 — Sharpen TC-02-13 + TC-02-19.**
  Enumerate the four artefacts (`playlist.m3u8`, symlink set, PDF, HTML, marker) with non-zero size assertion; enumerate three crash points (post-step-2b, post-step-3d, post-step-4) for idempotency. (Lane D MEDIUM.)
  Kind: implement.

- ✅ [MUSI-0043] **A39 — Sharpen TC-09-08 (cover resize threshold).**
  ≤ 10 MB AND ≤ 800×800 → pass-through; > 10 MB OR > 800×800 → resize. (Lane D MEDIUM.)
  Kind: implement.

**Deferred / closed-by-policy (LOW):**

- ✅ [MUSI-0044] **L1 — Spec 08 title `(M3U + Symlink Folder)`.**
  Stays as written; "M3U" refers to the format here, consistent with Spec 00 §Glossary which calls it the format. No change.
  Kind: implement.

- ✅ [MUSI-0045] **L2 — "Toast" not in Spec 00 §Glossary.**
  Cross-spec UI term; defined implicitly by Spec 11 surface conventions. Out of Phase 4 prep scope; bookmark for v0.6+ glossary expansion.
  Kind: implement.

- ✅ [MUSI-0046] **L3 — `reports/` deletion ordering note in Spec 09.**
  Folded into A37 (named anchors) — when steps are named, ordering becomes load-bearing automatically.
  Kind: implement.

- ✅ [MUSI-0047] **L4 — Concurrent export passes for two albums.**
  Implicit from Spec 10 §Debounce ("Multiple albums are debounced independently"). No new spec text required.
  Kind: implement.

- ✅ [MUSI-0048] **L5 — `reports/` is a user-symlink (shenanigans).**
  Out of v1 threat model (single-user single-machine); explicitly out of scope per Spec 00.
  Kind: implement.

- ✅ [MUSI-0049] **L6 — TC-11-10 ↔ TC-09-02 duplication.**
  Intentional cross-spec link per Spec 11's "mirror" wording. No change.
  Kind: implement.

#### ✅ Phase 4 prep — Round 2 spec sweep (2026-04-30)

Single consolidated cold-eyes pass against the round-1 fixed spec set. 18 issues, mostly drift-by-fix (named-anchor renumbering missed leftovers, undefined references introduced by the rename, mojibake from ASCII-only convention applied to a glyph-codepoint citation). Pattern matches expectations: round 1 introduced named anchors; round 2 catches the citations the rename missed.

**Priority A — internal contradictions (BLOCKER + HIGH):**

- ✅ [MUSI-0050] **B1 — Spec 09 §Outputs lines 178–179 still carry `[_vN]` after the §File naming rewrite excised the rule.**
  Direct contradiction inside the same spec. Fix: drop `[_vN]` from both `<album-name> - YYYY-MM-DD[_vN].pdf` and `.html` lines.
  Kind: implement.

- ✅ [MUSI-0051] **B2 — Spec 02 §approve §Behavior bullet 2 retains numeric "step 1 and step 2" reference.**
  Should cite `step:verify-paths` and `step:export-staging`.
  Kind: implement.

- ✅ [MUSI-0052] **B3 — Spec 08 contains two stale "Spec 09 step 2" / "Spec 09 step 1" numeric citations.**
  Inline algorithm comment + TC-08-05a body. Should be `step:export-staging` and `step:verify-paths`.
  Kind: implement.

- ✅ [MUSI-0053] **B5 — TC-09-26 has mojibake `ὑ2` instead of the lock codepoint.**
  ASCII-only convention applied wrongly. Fix: rewrite as `\U0001F512` per the project's ASCII-source convention.
  Kind: implement.

- ✅ [MUSI-0054] **B6 — Spec 11 §Glyphs has no named constants; Spec 09 references `Glyphs.CHECK` / `Glyphs.LOCK` as if they were defined.**
  Fix: add a "Constants exposed in `theme.Glyphs`" subsection to Spec 11 §Glyphs mapping each glyph to a Python identifier.
  Kind: implement.

**Priority B — drift / semantic gap (MEDIUM):**

- ✅ [MUSI-0055] **B7 — Spec 02 `Albums/<slug>/` half-conversion drift.**
  §delete, §Outputs, the companions table, TC-02-05, TC-02-15 still use the literal `Albums/<slug>/`. Fix: add a one-line preamble — "Throughout this spec, `Albums/<slug>/` is shorthand for `<settings.albums_folder>/<slug>/`."
  Kind: implement.

- ✅ [MUSI-0056] **B12 — Spec 09 §The reopen flow step 3 inlines the unapprove substeps instead of cross-referencing.**
  Fix: replace inline enumeration with "per Spec 02 §unapprove step 2.{i,ii,iii}."
  Kind: implement.

- ✅ [MUSI-0057] **B13 — `step:render-rename-pdf` recovery row references a Spec 02 self-heal that doesn't exist.**
  Fix: weaken to "no self-heal needed; the marker is the source of truth."
  Kind: implement.

- ✅ [MUSI-0058] **B14 — Spec 10 §Atomic pair scan uses `album.sanitised_name` without defining it.**
  Fix: add one-liner — "`album.sanitised_name` is `sanitise_title(album.name)` per Spec 09 §File naming."
  Kind: implement.

- ✅ [MUSI-0059] **B15 — Atomic-pair glob can false-match on date-suffix album names**
  (e.g. `"Daily - 2026-04-30"`). Fix: add constraint — UI-side validation rejects album names ending in ` - YYYY-MM-DD`.
  Kind: implement.

**Priority C — cosmetic / docs hygiene (LOW):**

- ✅ [MUSI-0060] **B8 — Spec 09 doesn't state symmetric "approve regenerates symlinks/M3U; unapprove keeps them."**
  Fix: add a one-line note to §The reopen flow.
  Kind: implement.

- ✅ [MUSI-0061] **B10 — Spec 08 inline comment "album.track_paths is list[str] per Spec 10" is misleading.**
  Fix: clarify — "list[str] on disk per Spec 10; coerce to Path here."
  Kind: implement.

- ✅ [MUSI-0062] **B11 — TC-08-03 has no width=3 example.**
  Fix: add a one-line example for `len > 99`.
  Kind: implement.

- ✅ [MUSI-0063] **B16 — Spec 10 TC-10-22/23 missing `(Phase 4)` tag.**
  Fix: tag consistently OR amend §Test contract preamble.
  Kind: implement.

- ✅ [MUSI-0064] **B17 — Spec 11 §Branding "Generated by [icon] Album Builder" vs Spec 09 footer mismatch.**
  Fix: pick one — add icon to Spec 09 cover-page footer, OR drop "[icon]" from Spec 11.
  Kind: implement.

**Closed-without-change (LOW):**

- ✅ [MUSI-0065] **B4 / B9 — Spec 08 in-algorithm "step N" self-references.**
  Closed by B3 (only cross-spec citations need updating).
  Kind: implement.

- ✅ [MUSI-0066] **B18 — Spec 11 §Album cover placeholder.**
  Confirmed clean.
  Kind: implement.

- ✅ [MUSI-0067] **TC-09-04 / TC-09-11 / TC-09-23 tombstones.**
  Confirmed acceptable cleanup approach.
  Kind: implement.

#### ✅ Phase 4 prep — Round 3 spec sweep (2026-04-30)

Single consolidated cold-eyes pass against the round-2 fixed spec set. 3 issues found — **convergence indicator**: round 1 = 39 actionable; round 2 = 17; round 3 = 3.

- ✅ [MUSI-0068] **C1 [HIGH] — Spec 02 §unapprove narration line 89 contradicts Spec 09's `step:render-rename-pdf` recovery contract.**
  Reads "Spec 09 self-heals this on next load by regenerating the report." No such "regenerate-on-load" self-heal exists in Spec 09 (recovery table says "no self-heal needed; user re-approves"). Fix: rewrite the sentence to match the actual contract — marker presence wins, a load-time toast prompts re-approve.
  Kind: implement.

- ✅ [MUSI-0069] **C2 [MEDIUM] — Spec 10 §Atomic pair attributes the album-name regex constraint to "Spec 02 §rename" but neither Spec 02 §rename nor §create surfaces the rule.**
  A Spec-02-only reader would never see it. Fix: add the validation rule to Spec 02 §create + §rename + §Errors table; cross-reference Spec 10 §Atomic pair as the rationale.
  Kind: implement.

- ✅ [MUSI-0070] **C3 [LOW] — Spec 11 §Constants exposed in `theme.Glyphs` includes `CLOSE` (`×`, U+00D7) but the visual §Glyphs table above does not.**
  Small narrative contradiction. Fix: add a `×` row to the upper visual table (toast close affordance) for parity.
  Kind: implement.

#### ✅ Phase 4 prep — Round 4 confirmation pass (2026-04-30)

Single cold-eyes pass against the round-3 fixed spec set. **Zero findings.** Round-3 fixes (album-name regex constraint published byte-identical across 5 sites; Spec 02 §unapprove load-time-toast narration; Spec 11 §Glyphs `×` row addition) are internally consistent and consistent across specs.

**Verdict: READY FOR IMPLEMENTATION.** The Phase 4 spec set (specs 02, 08, 09, 10, 11) is implementer-ready with no surviving BLOCKER, HIGH, MEDIUM, or LOW issues.

**Convergence:** round 1 = 39 actionable findings; round 2 = 17; round 3 = 3; round 4 = 0. Specs grew from 996 → ~1,140 lines net and gained 16 new TC clauses (TC-08-02a, TC-08-05a, TC-08-10a, TC-08-10b, TC-08-14..19; TC-09-09a, TC-09-09b, TC-09-12a, TC-09-16a, TC-09-18..26; TC-10-21..24). 3 TCs were tombstoned (TC-09-04, TC-09-11, TC-09-23).

#### ✅ Phase 4 — v0.5.0 implementation (2026-04-30)

**Modules added:**
- `src/album_builder/services/export.py` (442 LoC) — `sanitise_title`, `_render_m3u`, `regenerate_album_exports` (strict + non-strict), `_commit_export` (eventually-consistent commit), drift-detection `is_export_fresh`, fs-caps cache, `.export-log` rotation, stale-staging cleanup.
- `src/album_builder/services/report.py` (335 LoC) — Jinja2 + WeasyPrint pipeline, `version_string()` `ImportError` fallback, three-state composer/artist column, 32 KB lyrics cap, cover normalise (Pillow OR-threshold), atomic-pair writes.
- `src/album_builder/services/templates/report.html.j2` — single template with `@media print` rules, `break-inside: avoid` page-break CSS, `overflow-wrap: anywhere` for long lyrics, `data:`-URI inlining.
- `src/album_builder/persistence/atomic_pair.py` (112 LoC) — `scan_reports_dir` load-time half-pair + stale-`.tmp` cleanup.

**Modules edited:**
- `src/album_builder/domain/album.py` — `_DATE_SUFFIX_RE` validation in `_validate_name`.
- `src/album_builder/services/album_store.py` — `approve(library=...)` orchestrates `step:verify-paths` → export(strict=True) → report → marker → status; `unapprove` deletes `reports/` first; `rescan` triggers stale-staging wipe + atomic-pair scan per album.
- `src/album_builder/persistence/settings.py` — `UiSettings` + `read_ui` / `write_ui` for `open_report_folder_on_approve`.
- `src/album_builder/ui/main_window.py` — `_on_approve` shows pre-flight summary with warnings + disables button during render + emits success toast + `xdg-open`s reports folder gated on settings; `_on_reopen` confirm dialog matches Spec 09 verbatim text with default-Cancel.

**Tests added (52 new):**
- `tests/services/test_TC_08_export.py` — TC-08-01..19 covering sanitise rules, M3U render predicates, symlink filename + width, idempotence, missing-track strict/loose modes, real-file preservation, dedup-by-title, drift detection, control-char rejection.
- `tests/services/test_TC_09_report.py` — TC-09-01..26 covering full template render, version fallback, three-state composer rule, cover resize threshold, lyrics cap, atomic-pair half-rename recovery, page-break CSS, single-file portability.
- `tests/persistence/test_TC_10_atomic_pair.py` — TC-10-21..24 covering pair-completed / pair-repaired / tmps-swept stats, name regex validation.

**Test count:** 415 → 467 passing (+52). Ruff clean. Audit + indie-review iterations queued next.

##### 🔍 /audit 2026-04-30 (post-implementation)

Tools: ruff, bandit (-ll), semgrep (p/security-audit + p/python on 42 files), gitleaks, pyright. **All clean — 0 actionable findings.** (Pyright surfaced 1 false-positive on weasyprint import resolution; system pyright doesn't see venv.)

##### 🔥 /indie-review 2026-04-30 (6-lane parallel cold-eyes review)

Author-bias flagged: parent session authored entire Phase 4 surface; cold-eyes lanes are the mitigation. Findings consolidated below; cross-cutting themes flagged by ≥2 lanes are the highest-confidence signal.

**Cross-cutting themes (caught by ≥2 reviewers):**

- 🔥 **Theme M — Bare `except Exception` swallowing real bugs.** `services/album_store.py:145` (rescan self-heal) + `ui/main_window.py:311` (post-approve niceties). Both correctly worried about hiding refactor regressions.
- 🔥 **Theme N — Atomic-pair recovery hole between rename-A and rename-B.** `services/report.py:289-298` deletes `pdf_tmp` but leaves orphan `html_final` — Spec 10 §Atomic pair "delete BOTH". Cross-confirmed by services/report H2 + persistence/atomic_pair (load-time scan handles it on next launch, but in-process recovery doesn't match spec).
- 🔥 **Theme O — Drift-detection / fallback-chain zombie infrastructure.** services/export L1 confirms `is_export_fresh` zero callers; `fs_supports_symlinks` + `_FS_CAPS_CACHE_PATH` machinery (50 LoC) zero callers. Spec 08 promises both.
- 🔥 **Theme P — Atomic pair `_unique_tmp_path` glob mismatch with Spec 10 sketch.** `report.py` writes `<final>.<pid>.<uuid8>.tmp` per Spec 10 protocol; the load-time scan's `*.tmp` glob in `atomic_pair.py:41` matches correctly, but Spec 10 §Atomic pair line 92 sketch shows literal `<file>.tmp` — spec sketch should be tightened.

**Tier 1 — ship-this-week (CRITICAL + HIGH that breaks shipping invariants):**

- ✅ [MUSI-0071] **F1 [CRITICAL] — Drift-detection unwired (Theme O).**
  `services/export.py:188-208` defines `is_export_fresh` with zero callers; `services/album_store.py:138-147` calls `cleanup_stale_staging` and discards its return value (documented as "caller may flag the album `needs_regen`"). Spec 08 line 167 mandates `AlbumStore.load()` to set `needs_regen` on count mismatch; current code can never repair a kill-mid-`_commit_export` short of user mutation. Fix: add `needs_regen` attribute, wire scan in `rescan()`, trigger regeneration via Qt signal on next mutation.
  Kind: implement.

- ✅ [MUSI-0072] **F2 [CRITICAL] — Hardlink/copy fallback chain unimplemented (Theme O, scope decision).**
  `services/export.py:257` calls `link.symlink_to(...)` with no `try/except OSError`; `fs_supports_symlinks` + `_load_fs_caps` + `_save_fs_caps` + `_fs_key` + `_FS_CAPS_CACHE_PATH` are zombie code (50 LoC). FAT32/vfat album folder produces a stack trace instead of spec'd fallback. **Decision: scope-out the FAT32 fallback for v0.5.0 (not a real-world Linux desktop case)** — delete the dead infrastructure + amend Spec 08 §Errors to mark "Album folder on FS without symlink support" as v0.6+ defer.
  Kind: implement.

- ✅ [MUSI-0073] **F3 [CRITICAL] — `assert staging.parent == folder` disappears under `python -O`.**
  `services/export.py:416`. Spec 08 line 147 explicitly contrasts "asserted, not just commented" — but `assert` is exactly the wrong tool. Fix: replace with `if … != …: raise RuntimeError(...)`.
  Kind: implement.

- ✅ [MUSI-0074] **F4 [CRITICAL] — Pre-flight approve dialog uses default Qt Yes/No.**
  `ui/main_window.py:282-285`. Spec 09 §The approve flow step 3 mandates literal "Approve and generate report" / "Cancel" labels with destructive styling; default-Cancel per UX safety. Today: localised "Yes/No" defaults to Yes. Fix: replace `QMessageBox.question(...)` with custom `QMessageBox` mirroring `_on_reopen` shape.
  Kind: implement.

- ✅ [MUSI-0075] **F5 [CRITICAL] — `_show_toast` `statusBar()` fallback materialises a permanent status bar.**
  `ui/main_window.py:349-351`. Calling `statusBar()` instantiates the widget. `hasattr(self, "statusBar")` is always True (inherited method). Fix: drop the fallback; toast widget is always present in normal init.
  Kind: implement.

- ✅ [MUSI-0076] **F6 [CRITICAL] — `render_report` writes tmp via bare `open()` not `atomic_write_text`.**
  `services/report.py:264-276`. Spec 09 §step:render-tmp says "Write reports/… via Spec 10 atomic_write_text"; current code does `fsync(fh.fileno())` but skips parent-dir fsync. Fix: route through `atomic_io._atomic_write` or replicate its dir-fsync. (Note: the contract is satisfied at the file level; this is dir-level durability.)
  Kind: implement.

- ✅ [MUSI-0077] **F7 [HIGH] — `_commit_export` partial-failure leaks staging files (Theme N adjacent).**
  `services/export.py:286-291`. The for-loop calls `os.replace` per entry; ENOSPC mid-loop leaves half the new symlinks plus stale ones from previous order. Fix: catch OSError, log, skip stale-unlink step so previous order survives.
  Kind: implement.

- ✅ [MUSI-0078] **F8 [HIGH] — Atomic-pair recovery hole, in-process (Theme N).**
  `services/report.py:289-298`. On second `os.replace` failure, `html_final` orphan stays. Fix: in `except OSError` branch, also attempt `html_final.unlink()` matching Spec 10 "delete both".
  Kind: implement.

- ✅ [MUSI-0079] **F9 [HIGH] — `library=None` branch in `approve()` silently skips export+report.**
  `services/album_store.py:313-322`. Spec 09 mandates steps 2-3; legacy compatibility branch produces "approved album with no artefacts" — exact invariant the spec forbids. Fix: drop the branch (update the legacy test to pass a fake library) or raise on `None`.
  Kind: implement.

- ✅ [MUSI-0080] **F10 [HIGH] — `pairs_repaired` increments even when `unlink` failed.**
  `persistence/atomic_pair.py:90-102`. Stat lies to caller. Fix: increment only when both unlinks succeed; same for `tmps_swept`.
  Kind: implement.

- ✅ [MUSI-0081] **F11 [HIGH] — `_DATE_STEM_RE` is dead code.**
  `persistence/atomic_pair.py:23`. Module-top regex never used; inline copy at line 60 does the actual matching. Fix: delete the global; use the inline form (or refactor inline → global).
  Kind: implement.

- ✅ [MUSI-0082] **F12 [HIGH] — `·` glyph hardcoded in toast message (Theme J recurrence).**
  `ui/main_window.py:305`. Spec 11 §Constants single-source rule. Fix: add `Glyphs.MIDDOT = "·"` (or `Glyphs.SEP`) and reference it.
  Kind: implement.

- ✅ [MUSI-0083] **F13 [HIGH] — `except Exception` in `_on_approve` post-niceties (Theme M).**
  `ui/main_window.py:311`. Fix: narrow to `(OSError, ImportError)`.
  Kind: implement.

- ✅ [MUSI-0084] **F14 [HIGH] — `except OSError` in `rescan()` self-heal too narrow (Theme M).**
  `services/album_store.py:145`. `scan_reports_dir` could raise `re.error` in a future edit; `cleanup_stale_staging` could raise `ValueError` on bad input. Fix: add inline comment naming the policy ("OSError only — logic errors propagate to surface bugs"); broader catch with explicit raise-on-non-OSError.
  Kind: implement.

- ✅ [MUSI-0085] **F15 [HIGH] — Approve-failure leaves user with no toast surface.**
  `ui/main_window.py:285-294`. Spec 09 §Errors row "Disk full at PDF write time → Toast error". Fix: emit toast on OSError alongside (or instead of) the QMessageBox.warning.
  Kind: implement.

- ✅ [MUSI-0086] **F16 [HIGH] — Pillow optional + raw-bytes-survive masks decode failure.**
  `services/report.py:86-88`. With Pillow missing AND corrupt bytes, broken bytes flow into the data URI; WeasyPrint may abort. Fix: make Pillow a hard runtime dep (it's installed in venv), drop the `try/except ImportError`.
  Kind: implement.

**Tier 2 — hardening sweep (MEDIUM):**

- ✅ [MUSI-0087] **F17 — TOCTOU window between `step:verify-paths` and `step:export-staging`.**
  `services/album_store.py:307-315`. Mitigation is `strict=True` in export; pre-flight is UX only. Fix: add comment naming the mitigation so a future cleanup-pass author doesn't delete one half.
  Kind: implement.

- ✅ [MUSI-0088] **F18 — Re-entrant `approve()` not guarded at service layer.**
  `services/album_store.py:290`. Contract delegated to UI button-disabling. Fix: add `_approve_in_flight: set[UUID]` guard.
  Kind: implement.

- ✅ [MUSI-0089] **F19 — `unapprove()` partial-rmtree leaves indeterminate state.**
  `services/album_store.py:336-342`. EBUSY/EACCES mid-tree raises; album stays APPROVED with half-deleted reports/. Fix: catch OSError, retry once, then surface clear "manual cleanup needed" toast.
  Kind: implement.

- ✅ [MUSI-0090] **F20 — 64-byte sanity check doesn't verify zero-length.**
  `services/export.py:259-263`. `fh.read(64)` returns `b""` for both zero-length AND short-file-no-error; warning never fires. Fix: check return-value bytes against a minimum threshold.
  Kind: implement.

- ✅ [MUSI-0091] **F21 — M3U round-trip parse promised but not implemented.**
  `services/export.py:268`. Spec 08 line 186. Fix: scope-out for v0.5.0 (move to v0.6+ in spec) — round-trip is sanity, not safety.
  Kind: implement.

- ✅ [MUSI-0092] **F22 — Toast surface for control-char rejection.**
  `services/export.py:162` (`_render_m3u`) and `:245-247` (`_build_staging`). Fix: return `(created, warnings)` tuple from `regenerate_album_exports` so caller can surface a toast.
  Kind: implement.

- ✅ [MUSI-0093] **F23 — Permissions error in album folder gives stack trace, not toast.**
  `services/export.py:412-414`. `staging.mkdir()` raises `PermissionError`; no try-block around it. Fix: catch + raise `ExportFailed` with user-friendly message.
  Kind: implement.

- ✅ [MUSI-0094] **F24 — `_append_export_log` write failure kills successful export.**
  `services/export.py:326`. Fix: wrap in try/except; log-and-continue (best-effort).
  Kind: implement.

- ✅ [MUSI-0095] **F25 — `pairs_repaired`/`tmps_swept` accuracy + glob-escape sanitised_name.**
  `persistence/atomic_pair.py:41`. Album name with `[` or `]` (sanitiser doesn't strip these) silently fails to match. Fix: `glob.escape(sanitised_name)`.
  Kind: implement.

- ✅ [MUSI-0096] **F26 — Both-finals + stale-tmp branch missing in scan.**
  `persistence/atomic_pair.py:88-110`. State not in spec recovery table but spirit ("never half-good") implies stale `.tmp` should be swept. Fix: add `else: unlink(tmps)` arm.
  Kind: implement.

- ✅ [MUSI-0097] **F27 — `version_string()` falls back only on `ImportError`.**
  `services/report.py:49`. `AttributeError` (no `__version__` attr) raises. Fix: catch `(ImportError, AttributeError)`.
  Kind: implement.

- ✅ [MUSI-0098] **F28 — Reopen confirm dialog has no warning icon, no destructive styling.**
  `ui/main_window.py:325-332`. TC-09-20 last sentence. Fix: `setIcon(QMessageBox.Icon.Warning)` + `setObjectName("DestructiveButton")` + QSS rule.
  Kind: implement.

- ✅ [MUSI-0099] **F29 — Approve confirm default-Yes; should be default-Cancel.**
  `ui/main_window.py:282-285`. Destructive (irreversible) UI. Subsumed by F4 (custom dialog).
  Kind: implement.

- ✅ [MUSI-0100] **F30 — Settings re-read on every approve.**
  `ui/main_window.py:307-310`. Fix: cache at app start; invalidate via signal on settings-change.
  Kind: implement.

- ✅ [MUSI-0101] **F31 — Theme not whitelisted in `read_ui`.**
  `persistence/settings.py:201-203`. Spec 10 says only `"dark-colourful"` is valid. Fix: add `ALLOWED_THEMES = frozenset({"dark-colourful"})`.
  Kind: implement.

- ✅ [MUSI-0102] **F32 — Date-suffix regex matches pre-sanitise; spec says post-sanitise.**
  `domain/album.py:30`. Same set rejected in practice (sanitiser doesn't change date pattern), but spec-vs-code drift. Fix: add comment naming the equivalence; OR match against `sanitise_title(n)`.
  Kind: implement.

**Tier 3 — structural / cosmetic (LOW + INFO):**

- ✅ [MUSI-0103] **F33 — Library walked 2-3 times per export pass.**
  `services/export.py:140-185, 216-269`. Fix: pass `rendered: list[(Path, Track)]` to `_render_m3u`.
  Kind: implement.

- ✅ [MUSI-0104] **F34 — Inline imports in `main_window.py` `_on_approve` / `_on_reopen`.**
  Lines 267, 302, 307, 318. Fix: move to module-top.
  Kind: implement.

- ✅ [MUSI-0105] **F35 — Unicode em-dash in template `<title>` + `·` in footer.**
  `services/templates/report.html.j2:5, 251`. Fix: replace with ASCII `-` (template not linted by ruff).
  Kind: implement.

- ✅ [MUSI-0106] **F36 — Performed-by template line is unreachable.**
  `services/templates/report.html.j2:192`. Predicate `all_artist and not artist` always False because `artist = columns["all_artist"]`. Fix: drop the line, or rewrite predicate against the mixed-artist case.
  Kind: implement.

- ✅ [MUSI-0107] **F37 — `report_paths_for` `cover_uri` MIME hardcoded `image/jpeg`.**
  `services/report.py:107-110`. PNG cover_override would mislabel. Fix: detect via Pillow, or stream raw bytes through Pillow → JPEG always.
  Kind: implement.

- ✅ [MUSI-0108] **F38 — Approve runs synchronously on GUI thread.**
  `ui/main_window.py:285-294`. 5s budget per Spec 09 §Performance freezes UI. **Defer to v0.5.1** — Phase 4 ships synchronous; threaded approve is a hardening pass.
  Kind: implement.

- ✅ [MUSI-0109] **F39 — Focus restoration after approve dialog close.**
  WCAG §2.4.3. Fix: `self.top_bar.btn_reopen.setFocus()` post-success.
  Kind: implement.

- ✅ [MUSI-0110] **F40 — `EXPORT_LOG_RETAIN = 10` truncates user-edited logs silently.**
  Cosmetic.
  Kind: implement.

**Closed without change:**

- ✅ [MUSI-0111] **Verified — `xdg-open` argv injection.**
  `subprocess.Popen([list], …)` — list-form, no shell. Safe.
  Kind: implement.

- ✅ [MUSI-0112] **Verified — Jinja2 `select_autoescape(["html", "xml"])` blocks the XSS class.**
  `services/report.py:206`.
  Wrong: corrected 2026-12-23. The template ends in .j2, which
  select_autoescape does not match, so escaping was off.
  Kind: implement.

- ✅ [MUSI-0113] **Verified — Single-template, two-output rendering, no `_vN` suffix, lyrics 32 KB cap, three-state composer column, page-break + word-wrap CSS, single-file portability, name regex DoS-safe**
  — all match spec.
  Kind: implement.

##### 🔥 Round 2 indie-review (2026-04-30 post-fix)

Single-lane cold-eyes follow-up against the round-1 fixed code. 3 surviving findings (2 HIGH, 1 MEDIUM); all closed.

- ✅ [MUSI-0114] **G1 [HIGH] — `_show_toast` typo `self.toast` vs `self._toast`.**
  `ui/main_window.py`. Round-1 introduced the bug; every toast (success, failure, reopen-partial) silently logged-only. Fixed: read `self._toast` via `getattr` to keep the test-isolation safety.
  Kind: implement.

- ✅ [MUSI-0115] **G2 [HIGH] — `_needs_regen` set in `rescan()` but never consumed on a draft mutation.**
  Spec 08 §`_commit_export` Drift-detection ("next mutation re-runs the full sequence") was unwired. Fixed: added `AlbumStore.schedule_export(album_id, library)` method calling `regenerate_album_exports(strict=False)` and clearing the flag; wired from main_window's `_on_target_changed`, `_on_track_toggled`, `_on_reorder_done`.
  Kind: implement.

- ✅ [MUSI-0116] **G3 [MEDIUM] — `_commit_export` partial-promote never raised in strict mode.**
  A failed promote let approve continue to `step:render-tmp` against a half-promoted folder. Fixed: added `strict` parameter to `_commit_export`; `regenerate_album_exports` passes its own `strict` through; failure raises `ExportFailed`.
  Kind: implement.

##### ✅ Round 3 indie-review confirmation pass (2026-04-30)

Single-lane cold-eyes verification against the round-2 fixed code. **0 findings introduced by round-2 fixes.** 1 pre-existing dead branch flagged (`_key_in_text_field` line 482 — pre-existing, not Phase 4). 1 hygiene finding (G2 — `_needs_regen` not discarded on `delete()`); fixed inline.

- ✅ [MUSI-0117] **H1 [LOW, hygiene] — `_needs_regen.discard(album_id)` and `_approve_in_flight.discard(album_id)` on `delete()`.**
  Stale ids accumulating across long delete-heavy sessions. Fixed.
  Kind: implement.

##### ✅ Full-codebase audit (2026-04-30)

Final tool sweep across the entire `src/album_builder/` + `tests/` tree:

- **ruff** (src + tests): All checks passed.
- **bandit** (-ll, full src tree): 0 medium+ findings.
- **semgrep** (p/security-audit + p/python, 42 files): 0 findings.
- **gitleaks** (src/ + tests/): no leaks.
- **pytest**: 467 passed, 11 skipped (audio integration gates).

**v0.5.0 — Phase 4: Export & Approval — shipped 2026-04-30 on `milnet01/album-builder@main` (commits `9bd98de` feature + `feb49b5` CLAUDE.md refresh).**

---

## ✅ v0.4.2 — Phase 3B Tier 3 sweep (2026-04-30)

Patch release closing the `/indie-review` Tier 3 structural / cosmetic queue. Same-day follow-up to v0.4.1; no user-facing feature changes (one user-visible polish: body font-size now 11.5px to match Spec 11 §Typography exactly, was ~14.7px from `11pt` at 96dpi).

**Shipped (18 items across 5 logical batches):**

- **Domain (4):** `Album` switches to `dataclass(eq=False)` + UUID-identity `__eq__`/`__hash__` (L1-M2; two reads of the same album that differ only by `updated_at` ms drift now compare equal); `Library.find` documents the resolve cost; `_STAMP` regex documents the 999-minute (~16h39m) upper bound (L1-M4); `slugify` adds a manual transliteration table for Latin-1 ligatures NFKD doesn't decompose (Æ→ae, Œ→oe, Ð→d, Þ→th, Ø→o, Ł→l, Đ→d, Ħ→h).
- **Services (5):** `Player.set_source(None)` clears via `setSource(QUrl())` instead of raising `TypeError` (L3-M1); `seek()` documents the `[0, duration - 1.0]` clamp + short-track corner case (L3-M2); `match qstate:` adds `case _:` default for forward-compat; Qt event handler params typed (`PlaybackState`/`MediaStatus`/`Error`); `LyricsTracker._compute_index` forward fast path now also tries `hint+1` before linear-scan fallback (L4-M3 — foreground-playing tracks stay O(1) per tick across single-line crossings).
- **App + UI + theme (7):** `DEFAULT_TRACKS_DIR` renamed `_DEV_TREE_TRACKS_DIR` (gated to dev-mode) + `USER_MUSIC_DIR` (~/Music) added as installed-user fallback (L8-info); window title is bare "Album Builder" (L8-info — `setApplicationVersion` rendered separately by KDE/GNOME shells); body `font-size: 11pt` → `11.5px` (Spec 11 §Typography); `closeEvent` stderr summary scrubs `$HOME` → `~` via `_redact_home()` (L8-privacy); `LibraryPane.set_tracks` annotation widened to `Sequence[Track]`; `LibraryPane.row_accent_at` narrows `model.data()` return via `isinstance(value, str)`; `AlbumOrderPane._rerender_after_move` narrows `itemWidget()` via `isinstance(widget, _OrderRowWidget)`.
- **Theme J (1):** Glyphs single-source-of-truth sweep — `Glyphs.CHECK` / `TOGGLE_ON` / `TOGGLE_OFF` / `SEARCH` / `CLOSE` consumed at every previously-duplicated site (alignment_status.py, library_pane.py × 2, toast.py); literal-vs-escape convention documented at the namespace.
- **Theme I (1):** Test-filename prefix convention adopted forward-only via CLAUDE.md addition. NEW load-bearing tests use `test_TC_NN_*` / `test_WCAG_*` / `test_RFC_*` prefixes; existing files keep their names (retroactive rename would cascade through 15+ doc references without improving correctness).

**Test count:** 408 → 415 passing (+7 regression tests). Ruff clean.

---

## ✅ v0.4.1 — Phase 3B hardening (2026-04-30)

Patch release closing the `/indie-review` Tier 2 hardening queue. Same-day follow-up to v0.4.0; no user-facing feature changes. The detailed fix breakdown lives in the per-tier section below.

**Shipped (35 items across 8 commits):**

- **Domain (3):** `parse_lrc(track_path=...)` threading; majority-malformed → `LRCParseError`; Spec 07 TC-07-02 amended to "semantic equivalence" (the in-memory `Lyrics` doesn't retain headers / multi-stamp / line endings, so byte-identical round-trip is structurally impossible).
- **Persistence (6):** `_fsync_dir` errno narrowed to `{EINVAL, ENOTSUP}`; post-rename fsync failure logs + continues (data is durable); schema migration writes `<file>.v<old>.bak` (Theme C closure, latent until v2 lands); malformed UUID/status/timestamp/required-field surfaces as `AlbumDirCorrupt`; `state.window` width/height clamped to >= 100 (Spec 10); `splitter_sizes` accepts `n >= 0` (Spec 10).
- **Player (2):** `ended` signal for `EndOfMedia`; `(code, message)+50ms` error-emit dedupe.
- **Alignment (4):** `_check_interrupted()` wraps the WhisperX import; segment/lyric count mismatch logged; `.get("end", 0.0)` on the trailing-segment fallback; `LyricsTracker.set_lyrics` resets `_last_position` so a track switch doesn't carry the prior clock.
- **Watcher / store (4):** `_rebind_watch` is now diff-based (no inotify event-loss window); cross-FS `.trash` warning re-runs from first lazy `delete()`; `rescan()` uses local-dict-then-swap so a partial iterdir failure leaves prior state intact; `_on_dir_changed` filters parent-watch fires to the tracked folder + its exact parent.
- **UI top/library/order (6):** drag-handle glyph hidden on approved; Approve/Reopen + AlbumSwitcher pill expose accessible names (Theme F closure); `TargetCounter` text-input rejects values below current selection; `TrackFilterProxy` switched to casefold (Theme G closure); `TrackTableModel` exposes `tracks()` / `is_toggle_enabled(row)` / `selected_paths()` public accessors; approve-below-target documented as intentional per Spec 02.
- **UI playback/lyrics (6):** `LyricsPanel._restyle_at()` partial pass (O(|delta|) per line crossing) preserving Spec 11 typography from `list.font()`; Toast surfaces accessible description (Theme F closure; PyQt6 lacks `QAccessible`, so this is the closest live-region announcement available); transport scrubber switched to `sliderReleased`; `NowPlayingPane.set_track(None)` clears the lyrics panel; `LyricsPanel.palette_for_lyrics()` accessor.
- **App + main_window + theme (7):** splitter `setSizes` deferred to `showEvent` so saved ratios apply against real pane widths; `start_raise_server` requires the SHM lock parameter (assert + test); `closeEvent` collects per-step failures into one stderr summary line; state-save timer stopped first thing in `closeEvent`; Hamilton's largest-remainder method preserves `sum(splitter_sizes) == 13`; `_key_in_text_field` covers `QAbstractSpinBox` / `QDateTimeEdit` / editable `QComboBox`; auto-align gate documented at the call site.

**Test count:** 366 → 408 passing (+42 regression tests). Ruff clean. `/audit` (2026-04-30 post-Tier-2): bandit 0 medium/high (5 low — known assert/try-pass patterns from prior runs); gitleaks clean (116 commits scanned).

One Tier-2 item closed by spec rather than code: **L6-H1** (approve-button-below-target) — Spec 02 §approve preconditions explicitly allows approval at any non-zero count; the green-counter cue at at-target is UX feedback for "complete album", not a gate.

---

## ✅ v0.4.0 — Phase 3B: Lyrics Alignment (2026-04-30)

WhisperX + wav2vec2 forced-alignment pipeline behind the v0.3.0
`LyricsPlaceholder` slot. Pure-domain LRC parser / formatter / `line_at`
helper; cached-hint `LyricsTracker` subscribes to `Player.position_changed`
and emits `current_line_changed` only when a line crosses; `LyricsPanel`
widget renders status pill + 3-line scrolling list (past / now / future
styling driven by the Palette's `text_disabled` / `accent_warm` /
`text_tertiary` tokens). Alignment is opt-in (`alignment.auto_align_on_play`
defaults to False); the user's "Align now" click confirms the ~1 GB model
download before spawning the QThread worker. WhisperX is an optional
runtime dep — the venv ships without ~3 GB of PyTorch; the worker
lazy-imports `whisperx` inside `run()` and surfaces a one-shot
`pip install whisperx` dialog on `ImportError`.

**Shipped (Tasks 1-11 from `docs/plans/2026-04-30-phase-3b-lyrics.md`):**

- **Domain:** `LyricLine` + `Lyrics` frozen dataclasses (TC-07-12); `parse_lrc`
  handles tag headers, multi-stamp lines, 1-3 digit minute fields, 2-3 digit
  centisecond fractions, section-marker detection (TC-07-01); `format_lrc`
  half-up centisecond rounding round-trips byte-identically (TC-07-02);
  `line_at` boundary cases (TC-07-03).
- **Persistence:** `lrc_io.{read,write,is_lrc_fresh,lrc_path_for}`; malformed
  LRC ⇒ `<stem>.lrc.bak` (TC-07-10) + freshness comparison via mtime
  (TC-07-14); `settings.{read,write}_alignment` with `AlignmentSettings`
  (default `auto_align_on_play=False`, `model_size="medium.en"`); bool
  guard on `auto_align_on_play`; whitelist guard on `model_size`
  (TC-07-13).
- **Services:** `AlignmentStatus` enum + `compute_status` + `status_label`
  (TC-07-06); `LyricsTracker` cached-hint forward O(1), backward seek
  resets hint (TC-07-04, 05, 11); `AlignmentService` orchestrates per-path
  worker jobs, rejects empty-lyrics / fresh-LRC / sub-2-s-audio
  preconditions (TC-07-07), cancellable via `QThread.requestInterruption`
  with no `.lrc` written (TC-07-08); `AlignmentWorker` lazy-imports WhisperX,
  emits per-stage progress, maps WhisperX segments back to user lyrics text
  via `_segments_to_lyrics`.
- **UI:** `LyricsPanel` (status pill + scrolling 3-line `QListWidget` +
  Align-now button; per-line styling via `setForeground`/`setFont` keyed
  on Palette tokens — TC-07-15); replaces the v0.3.0 `LyricsPlaceholder`
  in `NowPlayingPane`; `MainWindow` wires tracker + service signals,
  loads fresh LRC at preview-play, gates auto-align via opt-in setting,
  shows download-confirmation dialog on first Align-now, surfaces
  WhisperX-missing one-shot dialog on `ImportError`.
- **Theme:** QSS rules for `QFrame#LyricsPanel`, `QLabel#LyricsStatus`,
  `QListWidget#LyricsList`, `QPushButton#LyricsAlignNow` replace the
  dashed-border placeholder rule.

**Test count:** 264 → 347 passing (+83 across `domain/test_lyrics.py`,
`persistence/test_lrc_io.py`, `persistence/test_settings.py` extension,
`services/test_alignment_status.py`, `services/test_lyrics_tracker.py`,
`services/test_alignment_service.py`, `services/test_alignment_worker.py`,
`ui/test_lyrics_panel.py`, `ui/test_main_window.py` extension). 11
integration tests skipped (10 audio + 1 lyrics, gated on
`AB_INTEGRATION_AUDIO=1` / `AB_INTEGRATION_LYRICS=1`). Ruff clean.

**TC-07 deferrals:** TC-07-09 (model-download interruption resume) is
gated behind a real WhisperX install — `huggingface_hub` already handles
partial-download resume via etag at the library level, so the v0.4.0
implementation does not add a project-side resume layer; the integration
tier covers the on-disk happy path. Tracked as a v0.5+ harden item if the
huggingface behaviour proves unreliable in practice.

**Manual smoke checklist** (per the Phase 3B plan §Manual smoke):

1. Cold launch — preview-play a track with `lyrics-eng` ID3 tag and no
   LRC; pill shows "not yet aligned"; Align-now visible. (Manual.)
2. Click Align now — first time: download confirmation dialog; on
   confirm: progress updates flow. (Manual; needs `pip install whisperx`.)
3. After alignment completes — pill shows "✓ ready"; lyrics scroll in
   sync with playback. (Manual.)
4. Quit + relaunch + preview-play same track — status "✓ ready"
   instantly (cache hit). ✓ (`test_main_window_loads_fresh_lrc_on_preview_play`.)
5. Manually corrupt the LRC (`echo zzz > Tracks/song.lrc`); preview-play
   — status reverts to "not yet aligned"; `.bak` file exists. ✓
   (`test_read_lrc_backs_up_malformed_to_bak`.)
6. Track with no `lyrics-eng` ID3 tag — pill "no lyrics text"; Align-now
   hidden. ✓ (`test_main_window_no_lyrics_text_status`.)
7. Track with audio < 2 s — pill "audio too short to align". ✓
   (`test_start_alignment_rejects_short_audio`.)

### 🧪 Test Audit 2026-05-18

Framework: pytest + pytest-qt. Files scanned: 49. Dimensions: all 18 from `~/.claude/skills/test-audit/references/dimensions.md`. Raw findings: ~140 (5-chunk parallel sweep). Actionable after triage: 24. Noise dropped: ~115 (mostly missing `# Spec:` anchors — documentation-only, no functional impact — and duplication suggestions that overlap with /debt-sweep scope).

Pre-pass grep produced 3 false positives (all confirmed mitigated): `datetime.now(UTC)` in fixture-construction helpers, `https://www.w3.org/2000/svg` XML-namespace string, real WhisperX import gated correctly via `pytest.importorskip` + `AB_INTEGRATION_LYRICS=1`.

**Correctness & accuracy (Dim 1-3)**

- ✅ [MUSI-0118] **MED — `tests/test_main_window_usage.py` `inspect.getsource()` antipattern.**
  Initially flagged as HIGH; on verification, the rebuild call IS a documented Spec 13 §Behavior contract ("rebuild before pane refresh so the Used column paints once with correct counts"), so a source-text grep is appropriate. Behavioural alternative attempted (monkeypatch spy on `UsageIndex.rebuild`) deadlocks on `_on_approve`'s modal `QMessageBox.exec()` and would require mocking 4+ unrelated side-effects (toast, file-manager open, report generation, dialog button). Kept the source-grep but parametrized over `[_on_approve, _on_reopen]` and added a spec-anchored failure message naming the contract. True behavioural coverage waits on a `_after_approve_success` extraction (out of scope for this audit pass).
  Resolved (2026-06-17): landed the extraction as `MainWindow._refresh_panes_after_lifecycle_change(album_id)` - the identical rebuild + 3-pane-refresh chain that `_on_approve` and `_on_reopen` had each duplicated verbatim (reuse-before-rewriting; net -1 production line). The `inspect.getsource` behaviour-grep is replaced by `test_refresh_after_lifecycle_change_rebuilds_before_pane_refresh`, which drives the helper directly with order-recording spies and asserts the actual Spec 13 ORDERING contract (rebuild strictly precedes every pane refresh) - something a source grep can never verify. A narrow, documented `getsource` sentinel remains only to guard that both handlers still *delegate* to the helper (driving the full handlers would need a real symlink export + WeasyPrint PDF just to reach the refresh). Full suite green (pytest exit 0, 8.5s, no teardown hang); ruff clean.
  Kind: implement.

- ✅ [MUSI-0119] **HIGH — `tests/domain/test_album.py:53,184` `>=` allows zero-mutation pass.**
  `assert a.updated_at >= before` passes if `_now()` returns the same microsecond twice (fast systems). Replaced with `monkeypatch.setattr(album, "_now", ...)` returning a known-later timestamp so the assertion becomes `>`.
  Kind: implement.

- ✅ [MUSI-0120] **HIGH — `tests/persistence/test_settings.py:160` vacuous bool-volume test.**
  `test_audio_rejects_bool_volume` was asserting `"audio" in json.dumps(raw)` — tests the `json` stdlib, not the SUT. Rewritten to write the file via the `xdg_config` fixture, call `settings.read_audio()`, assert `volume == DEFAULT_VOLUME` (i.e. the bool guard at `settings.py:144` actually fired).
  Kind: implement.

- ✅ [MUSI-0121] **HIGH — Coverage gap: `tests/domain/test_album.py` missing date-suffix rejection.**
  `_validate_name` rejects names matching `r".* - \d{4}-\d{2}-\d{2}$"` (Spec 10 §Atomic pair) — untested. Added `"My Album - 2026-01-01"` to the parametrized bad-names lists for both `create` and `rename`.
  Kind: implement.

- ✅ [MUSI-0122] **HIGH — Coverage gap: TC-04-02 `deselect()` when approved untested.**
  Symmetric to `select()` — the spec says BOTH raise. Added `test_album_deselect_rejects_when_approved`.
  Kind: implement.

- ✅ [MUSI-0123] **HIGH — Coverage gap: TC-01-08 only TITLE sort tested.**
  Parametrized `test_library_sort_ascending_descending` across `SortKey.TITLE / ARTIST / ALBUM / COMPOSER` (DURATION skipped — fixture tracks are 1s silent, so durations are identical).
  Kind: implement.

- ✅ [MUSI-0124] **MED — `tests/persistence/test_album_io.py:72` string-scrape key-order heuristic.**
  Replaced 2-line split-on-`"` heuristic with `list(json.loads(raw).keys())`; both reads share the same JSON-decode path.
  Kind: implement.

**Reliability & isolation (Dim 5-7)**

- ✅ [MUSI-0125] **HIGH — `tests/persistence/test_debounce.py:64` cancel-test vacuous-pass risk.**
  `test_cancel_drops_pending_callback_without_firing` used `qtbot.wait(80)` for a 20-ms timer; under CI event-loop starvation the timer could simply *not fire*, making "calls == []" trivially true and giving false confidence in `cancel()`. Replaced with `w.flush_all()` so the assertion is deterministic.
  Kind: implement.

- ✅ [MUSI-0126] **HIGH — `tests/persistence/test_atomic_io.py:64` direct attribute monkeypatch.**
  `aio.os.replace = capture_then_replace` with manual `try/finally` is KeyboardInterrupt-unsafe. Replaced with `monkeypatch.setattr(aio.os, "replace", capture_then_replace)`.
  Kind: implement.

- ✅ [MUSI-0127] **MED — `tests/services/test_player.py:245` bare `assert errors`.**
  No content check — a malformed error from any source would pass. Tightened to `assert len(errors) == 1` and `"does-not-exist" in errors[0]`.
  Kind: implement.

- ✅ [MUSI-0128] **MED — `tests/services/test_player.py:272` `state() in (PLAYING, STOPPED, PAUSED)`.**
  Accepts every non-ERROR state; cannot catch a regression. Narrowed to `assert p.source() == other` (the actual contract is source-was-swapped) plus a `waitUntil` for a known terminal state.
  Kind: implement.

**Coverage gaps (Dim 3)**

- ✅ [MUSI-0129] **CRITICAL — `tests/persistence/test_schema.py` missing migration-raises test.**
  The runner has no try/except around `migrations[v](data)`; raw exceptions propagate. Added `test_migrate_forward_propagates_migration_function_exception` to lock the contract.
  Kind: implement.

- ⏭️ **MED — Service-layer TC-13-05 / TC-13-06 (approve/unapprove → count_for delta).** Per UsageIndex source (`services/usage_index.py:43-44`), the index only subscribes to `album_added` / `album_removed` — NOT approve/unapprove. Production wiring is via `MainWindow._on_approve` calling `idx.rebuild()` explicitly (covered by `test_main_window_usage.py`) + `UsageIndex.rebuild()` correctness (covered by `test_TC_13_01_rebuild_counts_across_approved_albums`). Not adding redundant service-layer tests — existing split is correct.

**Maintainability (Dim 10-14)**

- ✅ [MUSI-0130] **MED — `tests/ui/test_lyrics_panel.py:29-37, 41-55` state-walk splitting.**
  Two tests walked through 3-state and 6-state `set_status()` sequences in single test bodies; first-assertion failure hid the rest. Parametrized over `(status, expected_substring)` and `(status, expected_visible)`.
  Kind: implement.

- ✅ [MUSI-0131] **LOW — `tests/domain/test_library.py:134` dead import + `tests/persistence/test_atomic_io.py:111-112` dead cleanup.**
  `import _pytest.monkeypatch  # noqa: F401` referenced nothing; `if target.exists(): target.unlink()` cleaned up a file that the test never wrote. Both removed.
  Kind: implement.

**Accuracy (Dim 1)**

- ✅ [MUSI-0132] **MED — `tests/ui/test_album_switcher.py:41,44,89-92` hardcoded glyph codepoints.**
  Tests hard-coded `"✓"` and `"\U0001f512"` instead of `Glyphs.CHECK` / `Glyphs.LOCK` from `album_builder.ui.theme`. Project convention (CLAUDE.md) requires glyphs come from `theme.Glyphs` so palette changes flow through. Imported and substituted.
  Kind: implement.

- ✅ [MUSI-0133] **MED — `tests/ui/test_top_bar.py:29` ambiguous `or` assertion.**
  `assert not visible or not enabled` accepted any non-(visible-AND-enabled) state. The contract is "hidden" (matches line 30 for `btn_reopen`). Tightened to `assert not visible`.
  Kind: implement.

**Filtered (not actioned)**
- ~40 missing `# Spec: TC-NN-MM` anchors across domain/services/ui test files — pure documentation, no functional risk; out of scope for a fix pass.
- ~12 helper duplication findings (`_make_track`, `_make_album`, `main_window` fixture, WCAG helpers) — defer to `/debt-sweep` since extraction crosses 5+ files and the audit is meant to flag, not refactor.
- 7 UI `qtbot.wait(50)` after sync operations (test_library_pane, test_main_window, parts of test_TC_06_*) — low real-world flakiness (current CI has not flagged), high risk of breaking existing tests during conversion to `waitUntil`; not actioned this pass.
- 4 MED findings on `lrc.stat().st_mtime ± 10` for filesystem-granularity-dependent ordering (test_lrc_io, test_alignment_status, test_alignment_service) — works on tmpfs / ext4 / btrfs which is what dev + CI use; pin-to-epoch fix would change established passing tests for theoretical FAT32 risk.
- WCAG luminance threshold `0.03928` (WCAG 2.0/2.1) vs `0.04045` (2.2): contrast ratios identical to 3 decimal places on the project's palette tokens. Skipped.

Calibration: First test-audit on this repo; future runs should compare against this baseline (140 raw → 24 actionable → 18 closed → 6 deferred to /debt-sweep or follow-up).

### 🧪 Test Audit 2026-05-18 (second sweep, post-v0.6.1 debt-sweep)

Framework: pytest + pytest-qt. Files scanned: 49. Dimensions: all 18. Raw findings: 67 across 5 parallel chunks (0 CRITICAL / 9 HIGH / 27 MEDIUM / 28 LOW / 3 INFO). Actionable after triage: ~40. Noise dropped: ~27 (false-positive pre-pass `datetime.now` hits in constructor-only paths, plus speculative refactor suggestions out of audit scope).

Pre-pass: 5 grep hits across c-001 (4×) and c-003 (1×) for `datetime.now`. All 5 verified as false-positives — every call sites passed the value to `Album(...)` / `Track(...)` as a field; nothing asserted on the timestamp itself.

This sweep used the Ants MCP `test_audit_partition` + `test_audit_synthesis_prompt` tools end-to-end (Option B from previous Ants MCP feedback); see `Album_Builder_Ants_MCP_Feedback.md` for the discoverability notes that informed the choice.

**Closed inline (this work)**

- ✅ [MUSI-0134] **HIGH — `tests/services/test_library_watcher.py:32,43,160` inotify timeouts raised 2000→5000ms.**
  Under CI load the kernel can coalesce + delay watch events past the 2 s window; raised to 5 s with explanatory comment. Also removed the dead `tagged_track  # noqa` no-op parameter from `test_watcher_survives_folder_deletion_and_recreation` (fixture's side-effect put files in the *wrong* directory anyway).
  Kind: implement.

- ✅ [MUSI-0135] **HIGH — `tests/ui/test_main_window.py:45,63,174,190` XDG isolation gap.**
  Four tests constructed `MainWindow` without `monkeypatch.setenv("XDG_CONFIG_HOME", ...)`, so the under-the-hood `read_audio()` / `closeEvent → write_audio()` calls read/wrote against the developer's real `~/.config/album-builder/settings.json`. Added the env-set to every such call site.
  Kind: implement.

- ✅ [MUSI-0136] **HIGH — `tests/ui/test_TC_13_usage_badge_delegate.py:36,44,52` missing `qtbot.addWidget`.**
  Three `LibraryPane()` constructions in the `qapp`-only tests were not registered for deferred cleanup; switched to `qtbot` and added `qtbot.addWidget(pane)`.
  Kind: implement.

- ✅ [MUSI-0137] **HIGH — `tests/ui/test_transport_bar.py:57` mute-button toggle test combined two acts.**
  Initial-glyph branch untested and a single failure point couldn't tell mute from unmute. Split into `test_mute_button_click_mutes` and `test_mute_button_click_unmutes` + a dedicated `test_initial_state_shows_unmute_glyph`.
  Kind: implement.

- ✅ [MUSI-0138] **HIGH — `tests/ui/test_transport_bar.py:101` drag-guard branch never exercised.**
  Test docstring claimed to cover the `if not self.scrubber.isSliderDown(): self.scrubber.setValue(...)` guard but `sliderPressed.emit()` doesn't flip `isSliderDown()` under the offscreen QPA, so the test only ever ran the non-drag branch. Replaced with `monkeypatch.setattr(b.scrubber, "isSliderDown", lambda: True)` so the guard executes, and added a second assertion proving the time label DOES still update during drag.
  Kind: implement.

- ✅ [MUSI-0139] **MED — `tests/ui/test_transport_bar.py:91` scrubber `minimum() == 0` not asserted.**
  A regression flipping `setRange(0, X)` to `setRange(1, X)` would silently break seek-to-zero with no test catching it. Added the assertion.
  Kind: implement.

- ✅ [MUSI-0140] **MED — Scrubber-truncation vs label-rounding divergence untested.**
  `_on_position_changed(65.7)` truncates to scrubber=65 but rounds to label="1:06". Added both assertions in `test_position_change_updates_current_time` (preceded by `duration_changed.emit(200.0)` so the scrubber accepts non-zero values).
  Kind: implement.

- ✅ [MUSI-0141] **MED — `PlayerState.PAUSED` never emitted.**
  Source's `_on_state_changed` else-branch covers both PAUSED and STOPPED with the same glyph. Added `test_state_paused_shows_play_glyph` so a future dedicated-paused-glyph regression would surface.
  Kind: implement.

- ✅ [MUSI-0142] **MED — `tests/ui/test_toast.py:54` timer-reset assertion racy.**
  `auto_dismiss_ms=200` + two `qtbot.wait(150)` calls left only ~50 ms of slack at the assertion; loaded CI runners overshot. Widened to `auto_dismiss_ms=500` + two `qtbot.wait(200)` calls → 300 ms slack.
  Kind: implement.

- ✅ [MUSI-0143] **MED — `tests/ui/test_TC_13_usage_badge_delegate.py:116-118` hardcoded RGB bounds.**
  `(95-125, 45-75, 230-255)` was derived manually from `accent_primary_1 = #6e3df0`; a Spec 11 palette token revision would fail with confusing `R=X` messages. Replaced with `QColor(Palette.dark_colourful().accent_primary_1).red()/green()/blue()` derivation + `tol = 15`.
  Kind: implement.

- ✅ [MUSI-0144] **MED — `tests/ui/test_main_window.py:433` if-focusWidget guards silently skipped.**
  Three assertions guarded by `if QApplication.focusWidget() is widget:`; under offscreen QPA focus is often `None`, so all three branches no-oped and the test passed trivially. Replaced with `monkeypatch.setattr(QApplication, "focusWidget", staticmethod(lambda: widget))` per case.
  Kind: implement.

- ✅ [MUSI-0145] **MED — `tests/services/test_player.py:223,232` integration assertions tightened.**
  `+ 0.05` undocumented fudge replaced with `pytest.approx(..., abs=0.05)` + explanatory comment; exact-zero assertion after `qtbot.wait(100)` replaced with `qtbot.waitUntil(lambda: p.position() == pytest.approx(0.0, abs=0.05))`.
  Kind: implement.

- ✅ [MUSI-0146] **MED — `tests/services/test_player.py:347` `state() in (STOPPED, ERROR)` accepted pre-call state.**
  ERROR was the EXACT state before `set_source`, so the post-call assertion was a near no-op. Narrowed to `== STOPPED`.
  Kind: implement.

- ✅ [MUSI-0147] **MED — Coverage gap: `tests/persistence/test_album_io.py` missing approve/unapprove ordering tests.**
  Spec 09 canonical sequence pins marker-before-json on approve, marker-deleted-before-json on unapprove; the four-line `save_album_for_approve` / `save_album_for_unapprove` helpers had zero direct test coverage. Added `test_save_album_for_approve_writes_marker_before_json` and `test_save_album_for_unapprove_deletes_marker_before_json` with spy decorators on `Path.touch` / `Path.unlink` / `_write_album_json`.
  Kind: implement.

- ✅ [MUSI-0148] **MED — Coverage gap: `scan_reports_dir` branch 2 (complete pair + stale .tmps) untested.**
  Added `test_TC_10_21_complete_pair_with_stale_tmps_sweeps_tmps` — the only path where `pairs_completed >= 1` AND `tmps_swept >= 1` co-occur.
  Kind: implement.

- ✅ [MUSI-0149] **MED — Coverage gap: `Album.select()` target-reached `ValueError` untested.**
  Added `test_album_select_rejects_when_target_reached`.
  Kind: implement.

- ✅ [MUSI-0150] **MED — Coverage gap: TC-08-06 sanitised-title collision dedup untested.**
  Two distinct raw titles (`"Foo/Bar"` and `"Foo_Bar"`) that sanitise to the same canonical string must collision-dedup, not overwrite. Added `test_TC_08_06_symlink_dedup_after_title_sanitisation`.
  Kind: implement.

- ✅ [MUSI-0151] **MED — Coverage gap: `AlignmentWorker` generic `Exception` branch untested.**
  Added `test_worker_emits_failure_on_unexpected_runtime_error` exercising the `except Exception as exc` path via a `RuntimeError("CUDA out of memory")` monkeypatch on `_load_whisperx`. Pragma kept on the source branch since integration tier still covers the live path.
  Kind: implement.

- ✅ [MUSI-0152] **MED — `tests/domain/test_lyrics.py:193,202` hash-tautology.**
  `assert hash(x) == hash(x)` only proves Python identity guarantee, not the equal-but-distinct-instance hash invariant. Replaced with `hash(parse_lrc(text)) == hash(parse_lrc(text))` (two separate instances).
  Kind: implement.

- ✅ [MUSI-0153] **MED — `tests/services/test_TC_08_export.py:448` duplicate `TC-08-07` header.**
  TC-08-07 was already used at line 254 for "real files preserved"; line 448 covered "album folder deleted mid-session" which is a §Errors prose row with no TC number. Renamed the header to `# --- §Errors: album folder deleted mid-session ---`.
  Kind: implement.

- ✅ [MUSI-0154] **MED — `tests/services/test_TC_08_export.py:363` `assert log` accepted any non-empty content.**
  Tightened to `assert "sanity-check" in log and "0 bytes" in log` (the actual zero-byte-target log entry shape).
  Kind: implement.

- ✅ [MUSI-0155] **MED — `tests/services/test_alignment_service.py:181` misleading test name.**
  `test_cancel_no_lrc_written` used `behavior="interrupt"` so the `service.cancel(audio)` call was a no-op — the FakeWorker bailed regardless. Removed the misleading `cancel()` line and renamed to `test_interrupted_worker_writes_no_lrc`; the cancel-status side of the contract is covered separately by `test_cancel_emits_status_revert_to_not_yet_aligned`.
  Kind: implement.

- ✅ [MUSI-0156] **MED — `tests/domain/test_album.py` extracted `_post_init_kwargs(**overrides)` helper.**
  Three `test_album_post_init_*` tests each inlined a 9-field `Album(...)` constructor call. Adding a new `Album` field now touches one site, not three. Spec citations added to all 5 previously-uncited test_album_post_init tests + select-rejects test.
  Kind: implement.

- ✅ [MUSI-0157] **LOW — `tests/persistence/test_album_io.py:215` missing Spec citation.**
  Added `# Spec: TC-10-08`.
  Kind: implement.

- ✅ [MUSI-0158] **LOW — `tests/domain/test_library.py:88,122` `chmod(0o000)` tests need root-bypass guard.**
  Added `@pytest.mark.skipif(os.getuid() == 0, reason="root bypasses mode bits")` to both. Mode bits are a no-op for root, which silently broke the tests when run in a Docker container as root.
  Kind: implement.

- ✅ [MUSI-0159] **LOW — `tests/ui/test_TC_13_library_pane_usage_column.py:72` missing Spec citation.**
  Added `# Spec: TC-13-09a`.
  Kind: implement.

- ✅ [MUSI-0160] **LOW — `tests/services/test_TC_09_report.py:101` `assert v and v != "unknown"` loose.**
  Tightened with `re.match(r"^\d+\.\d+", v)`.
  Kind: implement.

- ✅ [MUSI-0161] **LOW — `tests/services/test_TC_09_report.py:312` `import re` inline.**
  Moved to top-level imports.
  Kind: implement.

- ✅ [MUSI-0162] **LOW — `tests/services/test_alignment_worker.py:88,101` `import logging as _logging` inline.**
  Moved to top-level `import logging`.
  Kind: implement.

- ✅ [MUSI-0163] **LOW — `tests/ui/test_library_pane.py` 5× dead `qtbot.wait(50)` after sync `_on_search_changed`.**
  Verified source is synchronous (`_proxy.set_needle(text)` no debounce). Removed all 5 dead waits.
  Kind: implement.

- ✅ [MUSI-0164] **LOW — `tests/ui/test_library_pane.py` 6× redundant in-function imports.**
  `Qt`, `Library`, `LibraryPane` re-imported inside function bodies despite module-level imports. Removed.
  Kind: implement.

- ✅ [MUSI-0165] **LOW — Missing module docstrings on `tests/ui/test_main_window.py` + `tests/ui/test_library_pane.py`.**
  Added.
  Kind: implement.

- ✅ [MUSI-0166] **LOW — Spec citations added across `test_transport_bar.py` (12 of 13 previously uncited) + `test_toast.py` (6 previously uncited).**
  All map to TC-06-NN contracts in Spec 06.
  Kind: implement.

- ✅ [MUSI-0167] **LOW — Add `slow` marker to pyproject.toml + decorate 3 real-WeasyPrint render_report tests.**
  Lets developers `-m 'not slow'` to skip ~5 s of PDF generation when iterating. Marked `test_TC_09_05`, `test_TC_09_10`, `test_TC_09_29`, `test_TC_09_30`.
  Kind: implement.

- ✅ [MUSI-0168] **INFO — `tests/ui/test_main_window.py:515` dead `qtbot.wait(50)` after `qtbot.waitExposed()`.**
  Verified `MainWindow.showEvent` is synchronous (`setSizes` runs inside the event, no `QTimer.singleShot`). Removed the wait.
  Kind: implement.

**Deferred (queued)**

- ✅ [MUSI-0169] **MED — Extract shared test fixtures into `tests/services/conftest.py` / `tests/ui/conftest.py`.**
  Multiple cross-chunk duplications surfaced — `_FakeLibrary` in 3 service-test files (with divergent `find()` impls already), `_make_track` / `_ord_track` / `_track` factories in 6+ files, `main_window` fixture in 2 places. Rule of Three exceeded but extraction crosses 8+ files; better suited to `/debt-sweep` than an audit fix-pass. Re-flagged for the next sweep. **Resolved (2026-06-10):** created `tests/ui/conftest.py` with the `main_window` fixture (4 byte-identical copies -> 1; pytest auto-injects by name, so no call-site changes — only orphaned imports cleaned in the 4 files). Deliberately did **not** create `tests/services/conftest.py`: the `_FakeLibrary` (3x) and `_make_track` (6x) helpers are genuinely divergent (`SimpleNamespace` vs `Track`, disk-check vs pre-built dict, differing `refresh` tracking) — merging them adds complexity, not removes it (simplicity-first). `_ord_track` (2x) is below the Rule-of-Three threshold. Only the genuinely-shared fixture was extracted.
  Kind: implement.

- ✅ [MUSI-0170] **MED — `tests/ui/test_TC_06_17_18_19_row_play_pause.py:96,164,380,470` + `test_TC_06_20:155,380` direct `_player._state` mutation.**
  Tests directly write `main_window._player._state = PlayerState.PLAYING` to drive state without going through the state machine — documented as "real QMediaPlayer may take longer than the test window to actually start; the dispatch logic only cares about the reported state." Acceptable but fragile: a Player class change to private state could invalidate the test silently. Better long-term fix is exposing a `_force_state_for_test()` method or making the dispatch testable via `_on_media_status` injection. Documented in chunk c-003 H3. **Resolved (2026-06-10):** added `Player._set_state_for_test(state)` seam (`services/player.py`) and routed all 6 direct writes (`test_TC_06_17:83,151`; `test_TC_06_20:156,381,394,471`) through it. The coupling to the private `_state` field now lives in one named, documented chokepoint, so a field rename can't silently invalidate the tests. No signal emitted (mirrors the prior direct writes). Full suite green; ruff clean.
  Kind: implement.

- ✅ [MUSI-0171] **MED — `tests/services/test_alignment_worker.py:152` install-hint test couples to `sys.executable`.**
  Test asserts `f"{sys.executable} -m pip install whisperx"` substring; brittle when the venv path changes. Working as designed but worth revisiting if path-portability ever bites. **Resolved-by-analysis (2026-06-10):** no code change. On inspection the test is **not** brittle — both the production hint (`alignment_worker.py:69`) and the assertion (now at `:142`) read `sys.executable` *live* at runtime, so they always agree regardless of venv path. The "brittle when the venv path changes" premise does not hold. Closed as verified non-issue.
  Kind: implement.

- ✅ [MUSI-0172] **LOW — Tuple-returning fixtures (`populated_pane` returns `(LibraryPane, Library)`; `pane` in `test_now_playing_pane.py` returns `(NowPlayingPane, Player)`).**
  Forces 23+ consumers to destructure with non-obvious aliasing. Splitting requires touching every consumer; defer to a focused refactor. **Re-confirmed deferred (2026-06-10):** 23+ call-sites is too wide a blast radius for a fix-pass; the cleaner split (separate fixtures, not tuples) is its own focused refactor. Left as-is.
  Resolved (2026-06-17, commit 5d6d400): split into single-purpose fixtures - separate `lib` fixture in test_library_pane.py; dropped the unused Player half of the now-playing tuple (all 10 consumers discarded it). Full suite 597 passed.
  Kind: implement.

- ✅ [MUSI-0173] **LOW — ~70 missing `# Spec: TC-NN-MM` anchors across test files not touched this pass.**
  Same as prior /test-audit "filtered" entry — purely documentation, no functional risk. Re-deferred. **Re-confirmed deferred (2026-06-10):** ~70 anchors would each need its real spec contract verified before citing (a wrong citation is worse than none); high effort, zero functional value, twice-deferred by prior passes. Best handled as a dedicated documentation pass, not folded into a code bundle.
  Resolved (2026-06-17, commit 5484d2e): suite-wide sweep found ~300 anchorless tests (not 70 - that was one pass's skipped subset). Mapped each against the specs' TC-NN-MM tables via parallel verification agents; anchored the 37 that verifiably check a single named contract. The remaining ~263 are indie-review robustness tests, low-level persistence/atomic-write infra, QThread/inotify mechanics, and widget-rendering helpers with no single TC contract - left unanchored by design (wrong citation worse than none). Verified subset is the correct closure: nothing further can be cited correctly. Full suite 597 passed, ruff clean.
  Kind: implement.

- ✅ [MUSI-0174] **MED — Full-suite run intermittently hangs in process teardown after reaching 100% (discovered 2026-06-10).**
  A single `pytest` invocation over the whole suite *sometimes* stalls during interpreter shutdown: every test passes and the run reaches `[100%]` (594 passed, 0 failed — only the expected `AB_INTEGRATION_*` skips), then the process blocks indefinitely (observed `Sl` state, 0.2% CPU, killed after 26 min). Other runs exit cleanly (`594 passed, 11 skipped in 6.86s`). Not test-order dependent (`pytest-randomly` is not installed; order is deterministic), so this is a timing-dependent teardown race, not an ordering interaction. Most likely a non-joined background thread at exit — `LibraryWatcher`'s inotify thread or an `AlignmentWorker` QThread that isn't stopped/joined when its owning widget tears down. Impact: tests are green, but CI could intermittently hang and burn a runner until timeout. Fix direction: (a) ensure those threads are stopped + joined on widget `closeEvent` / a session-scoped teardown fixture, and/or (b) add `pytest-timeout` to `requirements-dev.txt` with a per-test cap as a CI backstop so a teardown stall fails fast instead of hanging. Aligns with the existing flagged timing-sensitive items in this section (inotify timeouts, Toast timer races).
  - **Resolved (2026-06-11) — root cause was a GIL deadlock, not a non-joined thread.** The original hypothesis (unjoined inotify/`AlignmentWorker` thread) was *wrong*; two `gdb` all-thread dumps plus a coredump showed: when Python GC destroys a `Player`, its child `QMediaPlayer` blocks in `~QMediaPlayer` -> `QFutureInterfaceBase::waitForFinished()` **holding the GIL** (an in-flight FFmpeg decode future), while the FFmpeg worker thread (`Thread (pooled)`) blocks forever in `PyGILState_Ensure` trying to emit a Qt log line through PyQt's Python message handler `qtcore_MessageHandler`. The future never finishes -> `waitForFinished()` never returns. It fires at an arbitrary GC point (observed mid-`runtestprotocol`, *not* at interpreter shutdown), which is why an earlier teardown-drain WIP (a `Player._instances` WeakSet drained at each test teardown) could never reach it reliably and in fact ran 7/7 hangs in one verification batch — that WIP was reverted. **Fix (test-harness only):** a session-autouse fixture `tests/conftest.py::_qt_native_message_handler` calls `qInstallMessageHandler(None)` to install Qt's native C++ message handler, so the FFmpeg worker no longer needs the GIL to log; paired with `--no-qt-log` in `pyproject.toml` addopts so pytest-qt does not reinstall its own Python handler per test. Verified **30/30** timed full-suite runs hang-free (baseline hung ~50%); `597 passed, 12 skipped`, ruff clean. `pytest-timeout` (fix direction b) was not added — unnecessary once the deadlock is gone, and it would only convert a hang into a failure rather than fix it. **Latent follow-up (not fixed):** the same deadlock could in theory hang the *production* app on close (the single long-lived `Player` destroyed with an in-flight future); never observed, and fixing it would change production Qt-logging behavior, so left as a separate consideration. **Related benign symptom (2026-07-28):** the test log occasionally prints `qt.core.qfuture.continuations: Parent future has 2 result(s), but only the first result will be handled in the continuation.` - this is the *same* QMediaPlayer/FFmpeg in-flight decode future, emitted from inside Qt Multimedia (our source has zero `QFuture`/`QtConcurrent` use). Informational only, no functional impact; parked here rather than as a new item because it shares this root machinery. Would be resolved by the same production-close future-drain if that latent follow-up is ever taken.
  Kind: implement.

**False positives logged**

- Pre-pass `datetime.now` ×4 in `tests/domain/test_album.py:241/252/263/264` — all are constructor argument values, never asserted on. Pre-pass regex cannot distinguish "asserted-on timestamp" from "passed to constructor".
- Pre-pass `datetime.now` ×1 in `tests/ui/test_TC_13_library_pane_usage_column.py:414` — same shape (constructor argument).
- Chunk c-001 L-c001-2: `monkeypatch.setattr(Path, "is_file", ...)` blast-radius claim — `pathlib.Path` and `album_builder.domain.library.Path` are the SAME class object (the module does `from pathlib import Path`), so a "narrower" patch target would have identical blast radius. The actual scope guard is the `self.name == "bad.mp3"` filter inside the patched function. Kept the original code with a clarifying comment.
- Chunk c-001 dead-code note on `tests/persistence/test_TC_10_atomic_pair.py` branch 2 — flagged as "untested" but the chunk agent didn't see the ANTS-equivalent `test_atomic_pair_scan_idempotent` covers the same code path with stale-tmp inputs. Even so, the explicit `test_TC_10_21_complete_pair_with_stale_tmps_sweeps_tmps` is more discriminating, so added anyway.

Calibration: 67 raw → ~40 actionable → ~35 closed inline + 5 deferred. Lower noise rate than the first sweep (40% vs 80% in the first run) because the first pass already absorbed the project-wide `# Spec:` debt; the residual findings are real but smaller.

### 🔍 Audit 2026-04-30

Tools run: ruff, bandit, semgrep (`p/security-audit` + `p/python`), gitleaks, trivy fs, pyright, shellcheck. Six tools clean (0 findings each); pyright surfaced 65 raw → 3 actionable (95% noise from PyQt6 stub conservatism: `objectName=` kwarg, `Optional[X]` returns from `QListWidget.item()` / `QMenu.addAction()`, parameter-name mismatch on `resizeEvent` overrides, mutagen import resolution on system-Python pyright). Filtered manually given small volume.

- ✅ [MUSI-0175] **LOW — `LibraryPane.set_tracks` annotation widened to `Sequence[Track]`.**
  Now matches `Library.tracks: tuple[Track, ...]` (commit `b00807b`).
  Kind: implement.

- ✅ [MUSI-0176] **LOW — `AlbumOrderPane._rerender_after_move` narrows `itemWidget()`.**
  `isinstance(widget, _OrderRowWidget)` makes a future row-widget swap fail at type-check time rather than runtime (commit `b00807b`).
  Kind: implement.

- ✅ [MUSI-0177] **LOW — `LibraryPane.row_accent_at` narrowed via `isinstance(value, str)`.**
  Toggle-column sort tuple can't leak through the title-column lookup (commit `b00807b`).
  Kind: implement.

Also recommended (not code findings):

- ✅ [MUSI-0178] **INFO — Add `pyrightconfig.json` at project root pointing at `.venv`.**
  Recovers the 4 `mutagen` unresolved-import diagnostics on every audit run. Landed in v0.5.1 sweep.
  Kind: implement.

- ✅ [MUSI-0179] **INFO — Persist `.gitleaks.toml` allowlist in-repo.**
  Path-regexp allowlist + extends-default-rules pinned at the repo root; `gitleaks detect -c .gitleaks.toml` runs without a `/tmp` shim. Landed in v0.5.1 sweep.
  Kind: implement.

Calibration: 0 actionable security findings (4th run; cf. 2026-04-28 audit which was 0 actionable post-Phase-2). 95% noise rate on pyright is consistent with PyQt6 stub maturity.

---

## 🔥 Cross-cutting findings from `/indie-review` (2026-04-30)

8-lane multi-agent independent review post-Phase-3B (v0.4.0). Author-bias flagged: parent session authored Phase 3B (Lanes 1, 4, 7 dense in author-recent code). Mitigation: every cross-cutting theme below is grounded in ≥2 independent agent reports.

- ✅ [MUSI-0180] **Theme I — Test names mirror internal modules, not external signals.**
  Closed by policy in v0.4.2: CLAUDE.md adopts the forward-only `test_TC_NN_*` / `test_WCAG_*` / `test_RFC_*` prefix convention for NEW load-bearing tests; existing files keep their names (retroactive rename would cascade through 15+ doc references without improving correctness).
  Kind: implement.

- ✅ [MUSI-0181] **Theme J — Glyphs single-source-of-truth bypassed across UI.**
  Closed in v0.4.2 commit `d4ef58f` (`alignment_status.py`, `library_pane.py`, `toast.py` consume `theme.Glyphs`); v0.5.0 F12 added `Glyphs.MIDDOT` for the toast separator.
  Kind: implement.

- ✅ [MUSI-0182] **Theme K — Cancel / teardown semantics are partial across subsystems.**
  All three components closed: `AlignmentService.cancel()` emits NOT_YET_ALIGNED revert (Tier 1 L4-M5); `AlbumStore.delete/rename` cancel `DebouncedWriter` entries (Tier 1 L5-M3); `closeEvent` collects per-step failures into a stderr summary (Tier 2 L8-H4).
  Kind: implement.

- ✅ [MUSI-0183] **Theme L — Spec text vs code drift on contracts that can't ship in current form.**
  All four closed: L1-H3 spec amended to "semantic equivalence" (Tier 2); L2-H3 `<file>.v<old>.bak` migration helper added (Tier 2); L6-H4 drag handles hidden on approved (Tier 2); L8-M4 outline-offset workaround in `theme.py:184-186` widens the existing border + shrinks padding to avoid layout shift (Qt QSS limitation documented inline).
  Kind: implement.

- ✅ [MUSI-0184] **Theme F (recurrence)**
  — WCAG 2.2 §4.1.2 / §4.1.3 a11y gaps closed in Tier 2: top-bar Approve / Reopen + AlbumSwitcher pill expose `setAccessibleName` (L6-H2 + H3); Toast surfaces `AccessibleDescription` for live-region announcement (L7-H2).
  Kind: implement.

- ✅ [MUSI-0185] **Theme B (recurrence)**
  — settings.json schema growth caught up to Spec 10: `albums_folder` (Tier 1 L8-C1), `ui.theme` + `ui.open_report_folder_on_approve` (v0.5.0 F31 + F30), `schema_version` stamping at every write site (v0.5.1 sweep). All Spec 10 §`settings.json` v1 fields are now implemented.
  Kind: implement.

## 🔒 Tier 1 — Phase 3B ship-this-week fixes (data-loss / blocking)

✅ **All 7 landed 2026-04-30** across 5 commits. 354 → 366 tests pass; ruff clean. Threat-model calibration: single-user desktop, no network/auth/PII; data-locality + crash-atomicity are HIGH; "security" findings universally Low (no remote attacker).

- ✅ [MUSI-0186] **CRITICAL — `app._resolve_project_root()` returned `Path.cwd()` instead of consulting settings.**
  Wired `albums_folder` setting (Spec 10 declared it but the reader was never built). Resolution order: settings → repo root if running from a source tree → CWD with stderr warning. Installed users with a configured `albums_folder` get Albums/ + state.json at the right location; unconfigured installs get a loud stderr nudge. (Commit `63c1678`. L8-C1.)
  Kind: implement.

- ✅ [MUSI-0187] **HIGH — `AlbumStore.rename()` was not crash-atomic.**
  Reordered to: validate name → cancel pending → rename folder → mutate domain → save JSON → emit. EBUSY/EACCES/EXDEV on the disk move now leaves the entire pre-state intact. (Commit `5e18c14`. L5-H1.)
  Kind: implement.

- ✅ [MUSI-0188] **HIGH — `AlbumStore.delete()` / `rename()` didn't cancel pending `DebouncedWriter` entries.**
  Added `DebouncedWriter.cancel(key)`; rename() and delete() call it before moving the folder. (Commit `5e18c14`. L5-M3.)
  Kind: implement.

- ✅ [MUSI-0189] **HIGH — `AlbumStore.delete()` slot-raise left dangling `_current_id`.**
  Reordered delete() to compute `was_current` → pop dicts → swap `_current_id` → emit album_removed → emit current_album_changed. State is consistent before any signal fires. (Commit `5e18c14`. L5-H3.)
  Kind: implement.

- ✅ [MUSI-0190] **HIGH — `Player._on_media_status` swallowed `MediaStatus.InvalidMedia`.**
  Added an InvalidMedia clause that mirrors `_on_error`'s ERROR-state transition and emits `Could not decode <source>`. Other media statuses unchanged. (Commit `02ba08a`. L3-H1.)
  Kind: implement.

- ✅ [MUSI-0191] **HIGH — `AlignmentService.cancel()` didn't emit status revert.**
  Emit `status_changed(path, NOT_YET_ALIGNED)` immediately after `requestInterruption()`. LyricsPanel pill leaves the ALIGNING state. (Commit `b3d7249`. L4-M5.)
  Kind: implement.

- ✅ [MUSI-0192] **HIGH — AlignmentWorker dropped the WhisperX install hint.**
  Added `except ImportError` branch in `run()` that emits the spec'd "WhisperX not installed. Install via: pip install whisperx" string. (Commit `41a09cf`. L4-L5.)
  Kind: implement.

## 🔒 Tier 2 — Phase 3B hardening sweep (correctness, pre-v0.5.0)

✅ **All 35 landed 2026-04-30** across 8 commits. 366 → 408 tests pass; ruff clean. One spec amendment (L1-H3) and one closure-by-spec (L6-H1) required no code change.

Domain (L1):

- ✅ [MUSI-0193] **HIGH — `Lyrics.track_path` typed `Path | None` but Spec 07 §Outputs declares `Path`; `parse_lrc` never sets it.**
  Threaded `track_path` through `parse_lrc(text, *, track_path)` (commit `abcc021`). L1-H1.
  Kind: implement.

- ✅ [MUSI-0194] **HIGH — `parse_lrc` malformed-line tolerance has no signal.**
  Now raises `LRCParseError` when malformed (no-leading-stamp) lines exceed 50% of non-blank, non-tag-header content lines (commit `abcc021`). The persistence layer's existing `LRCParseError → .lrc.bak` path now picks up noisy files. L1-H2.
  Kind: implement.

- ✅ [MUSI-0195] **SPEC AMEND — `format_lrc` byte-identical round-trip is structurally impossible.**
  Spec 07 TC-07-02 amended to "semantic equivalence" with explicit rationale (headers/multi-stamp/comments are surface metadata, not playable contract); Lyrics dataclass type bumped to `track_path: Path | None = None` (commit `abcc021`). L1-H3.
  Kind: implement.

Persistence (L2):

- ✅ [MUSI-0196] **HIGH — `_fsync_dir` swallows all `OSError` indiscriminately.**
  Errno check narrowed to `{errno.EINVAL, errno.ENOTSUP}`; EIO / EACCES / ENOENT propagate (commit `a54b5a1`). L2-H1.
  Kind: implement.

- ✅ [MUSI-0197] **HIGH — Post-`os.replace` `_fsync_dir` failure unlinks tmp + raises.**
  Split try-block: post-rename fsync failure logs warning + continues (data is durable at the final name) (commit `a54b5a1`). L2-H2.
  Kind: implement.

- ✅ [MUSI-0198] **HIGH — Schema migration `.bak` requirement still unimplemented (Theme C closure).**
  `_write_migration_bak()` helper added to both `album_io.py` and `state_io.py`; load-time migration writes `<file>.v<old>.bak` with the original bytes before rewriting the migrated form (commit `a54b5a1`). Latent until v2 schema lands. L2-H3.
  Kind: implement.

- ✅ [MUSI-0199] **MEDIUM — `_deserialize` field-shape errors leak as bare `KeyError`/`ValueError`.**
  Wrapped `_deserialize` call site with `except (KeyError, ValueError, TypeError) as exc: raise AlbumDirCorrupt(...) from exc` (commit `a54b5a1`). L2-M4.
  Kind: implement.

- ✅ [MUSI-0200] **MEDIUM — `state_io._coerce_window` accepts width=0 / height=0; Spec 10 mandates >= 100.**
  Added `max(100, raw)` clamp on width/height; x/y unaffected (commit `a54b5a1`). L2-M2.
  Kind: implement.

- ✅ [MUSI-0201] **MEDIUM — `_coerce_window` rejects splitter_sizes `n == 0`.**
  Filter relaxed to `n >= 0` per Spec 10 (commit `a54b5a1`). L2-M3.
  Kind: implement.

Player (L3):

- ✅ [MUSI-0202] **HIGH — `Player` has no `EndOfMedia` signal.**
  Added `ended = pyqtSignal()` emitted from `_on_media_status` on `EndOfMedia` (commit `0e60314`). Lyrics tracker / autoplay UX can now distinguish natural end from user-stop. L3-H2.
  Kind: implement.

- ✅ [MUSI-0203] **MEDIUM — `_on_error` may emit `error` twice on Qt 6.11 backends.**
  Added `_emit_error()` indirection with (code, message)+50ms-window dedupe; both `_on_error` and `_on_media_status` (InvalidMedia) route through it (commit `0e60314`). L3-M3.
  Kind: implement.

Alignment (L4):

- ✅ [MUSI-0204] **MEDIUM — Worker fast-cancel pulls in WhisperX before hitting interrupt check.**
  Added `_check_interrupted()` helper; the WhisperX import is now wrapped in `try/finally` so a cancel between the pre-check and the import surfaces as `_AlignmentInterrupted` (commit `e9ef0d4`). L4-H1-real.
  Kind: implement.

- ✅ [MUSI-0205] **MEDIUM — `_segments_to_lyrics` silently mis-pairs on count mismatch.**
  `logger.info(...)` line now records segment-vs-lyric count drift + the fallback-end timestamp (commit `e9ef0d4`). L4-M1.
  Kind: implement.

- ✅ [MUSI-0206] **MEDIUM — `segments[-1]["end"]` access without `.get()` guard.**
  Switched to `.get("end", 0.0)` (commit `e9ef0d4`). L4-M2.
  Kind: implement.

- ✅ [MUSI-0207] **MEDIUM — `LyricsTracker.set_lyrics` does not reset `_last_position`.**
  Reset to 0.0 in `set_lyrics`; the index-recompute uses the reset position (commit `e9ef0d4`). L4-M4.
  Kind: implement.

Library Watcher (L5):

- ✅ [MUSI-0208] **HIGH — `LibraryWatcher._rebind_watch` removes-then-adds = inotify event-loss window.**
  Replaced removeAll-then-addAll with diff-based `removePaths(current - wanted) + addPaths(wanted - current)`; same-set rebinds touch nothing (commit `e7d29cc`). L5-H2.
  Kind: implement.

- ✅ [MUSI-0209] **MEDIUM — `_check_trash_same_filesystem` only runs at construction.**
  Re-runs from `delete()` after `trash.mkdir()`; one-shot via `_trash_fs_checked` flag (commit `e7d29cc`). L5-M1.
  Kind: implement.

- ✅ [MUSI-0210] **MEDIUM — `rescan()` clears state before the iterate loop.**
  Local-dict-then-swap; PermissionError on `iterdir()` returns early with prior state intact (commit `e7d29cc`). L5-M2.
  Kind: implement.

- ✅ [MUSI-0211] **MEDIUM — `LibraryWatcher` parent-watch fires on unrelated sibling changes.**
  `_on_dir_changed` filters by path argument: only the tracked folder OR its exact parent triggers refresh (commit `e7d29cc`). L5-M4.
  Kind: implement.

UI top/library/order (L6):

- ✅ [MUSI-0212] **HIGH — Drag-handle glyph visible on approved albums.**
  Extracted `_row_text(i, title, *, approved)` helper; `set_album` and `_rerender_after_move` both consult album status (commit `6d2b88e`). L6-H4.
  Kind: implement.

- ✅ [MUSI-0213] **HIGH (closure) — Approve button enabled below target.**
  Spec 02 §approve preconditions explicitly allows approval at any non-zero count; the green-counter cue at at-target is UX feedback for "complete album", not a gate. Documented inline in `top_bar.py:87` (commit `091859a`). L6-H1.
  Kind: implement.

- ✅ [MUSI-0214] **HIGH — Top-bar buttons + AlbumSwitcher pill missing `setAccessibleName` (Theme F closure).**
  Approve / Reopen got accessible names + descriptions; AlbumSwitcher pill folds the current album name into its accessible name on every refresh (commit `6d2b88e`). L6-H2 + H3.
  Kind: implement.

- ✅ [MUSI-0215] **MEDIUM — `TargetCounter` text-input path bypasses at-target floor invariant.**
  `_on_text_committed` now reverts when typed value < `_selected`; no `target_changed` emit on rejected input (commit `6d2b88e`). L6-M3.
  Kind: implement.

- ✅ [MUSI-0216] **MEDIUM — `TrackFilterProxy` uses `.lower()` not `.casefold()` (Theme G closure).**
  Both needle and per-field comparison switched to `casefold()`; matches AlbumStore / Library / model sort role behaviour (commit `6d2b88e`). L6-M5.
  Kind: implement.

- ✅ [MUSI-0217] **MEDIUM — `LibraryPane` accesses `_model._toggle_enabled` / `._tracks`.**
  Added public accessors `tracks()`, `is_toggle_enabled(row)`, `selected_paths()` on `TrackTableModel`; `LibraryPane` no longer reaches into private state (commit `6d2b88e`). L6-M2.
  Kind: implement.

UI playback/lyrics (L7):

- ✅ [MUSI-0218] **HIGH — `LyricsPanel._restyle_items` constructs default `QFont()`.**
  Per-item font now derived from `self.list.font()` (Spec 11 typography preserved); only the bold property is mutated per row (commit `dab8507`). L7-H1.
  Kind: implement.

- ✅ [MUSI-0219] **HIGH — Toast lacks AlertMessage role / ARIA-live (Theme F closure).**
  `show_message` updates `setAccessibleName("Notification")` + `setAccessibleDescription(msg)` to fire Qt's DescriptionChange a11y event. (PyQt6 doesn't bind `QAccessible.updateAccessibility` — this is the closest live-region announcement available.) (commit `dab8507`). L7-H2.
  Kind: implement.

- ✅ [MUSI-0220] **MEDIUM — TransportBar scrubber `sliderMoved` spams `player.seek()`.**
  Switched to `sliderReleased`; the slot reads `self.scrubber.value()` for the final drag position (commit `dab8507`). L7-H3.
  Kind: implement.

- ✅ [MUSI-0221] **MEDIUM — `LyricsPanel._restyle_items` is O(N) per line crossing.**
  Added `_restyle_at(set)` for partial restyles; `set_current_line` now restyles only the inclusive `[min(old, new), max(old, new)]` range (2 items for forward-by-one ticks; bounded by jump distance for seeks) (commit `dab8507`). L7-H4.
  Kind: implement.

- ✅ [MUSI-0222] **MEDIUM — `NowPlayingPane.set_track(None)` does not clear `lyrics_panel`.**
  Mirror the per-field clear with `self.lyrics_panel.set_lyrics(None)` (commit `dab8507`). L7-M5.
  Kind: implement.

- ✅ [MUSI-0223] **MEDIUM — `LyricsPanel.__init__` palette default is unsafe-by-default.**
  Added `palette_for_lyrics()` accessor so callers can verify which palette instance is bound; default `Palette.dark_colourful()` retained for back-compat with construction-without-palette tests (commit `dab8507`). L7-M1.
  Kind: implement.

App + main_window + theme (L8):

- ✅ [MUSI-0224] **HIGH — `splitter.setSizes` runs before `splitter.show()`.**
  Stash `_restore_splitter_sizes` at construction; `showEvent` applies them once the splitter has its real width. Idempotent: minimise/restore doesn't re-clamp (commit `911784e`). L8-H1.
  Kind: implement.

- ✅ [MUSI-0225] **HIGH — `start_raise_server` precondition only in docstring.**
  Now takes a required `lock: QSharedMemory` kwarg with `assert lock is not None`; the test that calls it acquires + passes the lock (commit `911784e`). L8-H3.
  Kind: implement.

- ✅ [MUSI-0226] **MEDIUM — `closeEvent` silent-fail with no user surface.**
  Per-step failures collected into a single stderr summary line at the end of `closeEvent` rather than only `logger.exception` (commit `911784e`). L8-H4.
  Kind: implement.

- ✅ [MUSI-0227] **MEDIUM — `_state_save_timer` not stopped at start of `closeEvent`.**
  First instruction of `closeEvent` is now `self._state_save_timer.stop()` (commit `911784e`). L8-M2.
  Kind: implement.

- ✅ [MUSI-0228] **MEDIUM — `_save_state_now` ratio rounding doesn't preserve sum=13.**
  Replaced naive `round()` with `_hamilton_ratios()` (largest-remainder method); pathological splits like `[1, 1, 1500]` now sum to exactly `SPLITTER_RATIO_TOTAL` (commit `911784e`). L8-M1.
  Kind: implement.

- ✅ [MUSI-0229] **MEDIUM — `_key_in_text_field` doesn't include `QAbstractSpinBox` / editable `QComboBox` / `QDateTimeEdit`.**
  Broadened the isinstance set; editable QComboBox detected by walking up to the parent (commit `911784e`). L8-M3.
  Kind: implement.

- ✅ [MUSI-0230] **MEDIUM — `_sync_lyrics_for_track` calls `auto_align_on_play(track)` whose name hides the gate.**
  Added a leading comment at the callsite naming the `alignment.auto_align_on_play` setting that gates the actual start (commit `911784e`). L8-M5.
  Kind: implement.

## ⚡ Tier 3 — Phase 3B structural / cosmetic

✅ **All 15 landed 2026-04-30 in v0.4.2** across 5 commits. 408 → 415 tests pass; ruff clean. One MEDIUM item closed by policy (Theme I — test-filename prefix convention adopted forward-only via CLAUDE.md addition; retroactive rename of 30+ test files would cascade through 15+ doc references without improving correctness).

- ✅ [MUSI-0231] **MEDIUM — Glyphs single-source-of-truth sweep (Theme J closure).**
  Moved `✓` (alignment_status.py), `🔍`/`●`/`○` (library_pane.py), `"x"` (toast.py) to `theme.Glyphs`; literal-vs-escape convention documented at the namespace (commit `d4ef58f`).
  Kind: implement.

- ✅ [MUSI-0232] **MEDIUM — Test naming discipline (Theme I closure, by policy).**
  CLAUDE.md adds the forward-only convention: NEW load-bearing test files use `test_TC_NN_*` / `test_WCAG_*` / `test_RFC_*` prefixes. Inline `# Spec:` markers stay required at every test body regardless of filename (commit `1f336df`).
  Kind: implement.

- ✅ [MUSI-0233] **LOW — `Album` UUID-identity `__eq__`/`__hash__`.**
  Switched to `dataclass(eq=False)` + explicit identity by `id`. Reads that differ only by `updated_at` ms drift now compare equal (commit `46a33e0`). L1-M2.
  Kind: implement.

- ✅ [MUSI-0234] **LOW — `Library.find` resolve cost.**
  Documented at the call site; callers in tight loops should pre-resolve once (commit `46a33e0`). L1-M3.
  Kind: implement.

- ✅ [MUSI-0235] **LOW — `_format_stamp` 16h cap.**
  Documented at the `_STAMP` regex (commit `46a33e0`). L1-M4.
  Kind: implement.

- ✅ [MUSI-0236] **LOW — `slugify` Latin-1 ligature transliteration.**
  Manual table for Æ/Œ/Ð/Þ/Ø/Ł/Đ/Ħ added before the ASCII-encode step. "Łódź" now slugs to "lodz" not "odz" (commit `46a33e0`).
  Kind: implement.

- ✅ [MUSI-0237] **LOW — `seek()` clamp below 1.0s.**
  Documented; tracks <1.0s always seek to start (commit `5ad12f8`). L3-M2.
  Kind: implement.

- ✅ [MUSI-0238] **LOW — `match qstate:` default case.**
  Added `case _: pass` for forward-compat with future Qt PlaybackState additions (commit `5ad12f8`).
  Kind: implement.

- ✅ [MUSI-0239] **LOW — Player handler params typed.**
  `_on_playback_state` / `_on_media_status` / `_on_error` annotated with `QMediaPlayer.{PlaybackState,MediaStatus,Error}` (commit `5ad12f8`). L3-L1.
  Kind: implement.

- ✅ [MUSI-0240] **LOW — `LyricsTracker._compute_index` `hint+1` fast path.**
  Foreground-playing tracks stay O(1) per tick across single-line crossings; two+-line jumps still fall back (commit `5ad12f8`). L4-M3.
  Kind: implement.

- ✅ [MUSI-0241] **LOW — `Player.set_source(None)` clear.**
  `path: Path | None` + `setSource(QUrl())`; no more `TypeError` from `Path(None)` (commit `5ad12f8`). L3-M1.
  Kind: implement.

- ✅ [MUSI-0242] **LOW — Hardcoded `DEFAULT_TRACKS_DIR` path.**
  Renamed `_DEV_TREE_TRACKS_DIR` (gated to dev mode) + `USER_MUSIC_DIR` (~/Music) added as installed-user fallback (commit `b00807b`). L8-info.
  Kind: implement.

- ✅ [MUSI-0243] **LOW — Window title duplicates app version.**
  Title is bare "Album Builder"; `setApplicationVersion` rendered separately by shell (commit `b00807b`). L8-info.
  Kind: implement.

- ✅ [MUSI-0244] **LOW — Theme font-size 11pt vs Spec 11 11.5px.**
  Switched body to `font-size: 11.5px`; pixel units sidestep dpi conversion and stay font-anchored across screen scales (commit `b00807b`). L8-info.
  Kind: implement.

- ✅ [MUSI-0245] **LOW — `closeEvent` `~/` path leak.**
  `_redact_home()` scrubs `$HOME` → `~` in the per-step failure summary so a desktop launcher redirecting stderr to a shared journal can't expose the username via os-level exception paths (commit `b00807b`). L8-privacy.
  Kind: implement.

## 🔭 Methodology gaps (standing practice for v0.5+)

- **Spec-anchored test naming.** Adopt prefix discipline for at least one test per spec contract (every 8 of 8 reviewers flagged this).
- **Re-run `/indie-review` before each minor tag.** Pre-v0.5.0 (Phase 4 export/approval) is the next checkpoint.
- **For every Tier 1/2 fix, write a spec-anchored failing test FIRST (red commit), then the fix (green commit), then `/indie-review --fix <ref>`** — Phase 5 remediation contract from the indie-review skill.
- **Spec 07 contract triage required.** Two Spec 07 clauses still need triage: TC-07-09 (model-download resume — now documented as upstream-library-owned per the v0.6.1 amendment, but no contract test pins the resume / discard etag behaviour) and TC-07-15 (outline-offset partial). TC-07-02 was closed in v0.4.1 Tier 2 L1-H3 (round-trip semantically-equivalent amendment; see `docs/specs/07-lyrics-alignment.md:154`).

---

## ✅ v0.3.0 — Phase 3A: Audio Playback (2026-04-28)

`QMediaPlayer` integration with transport bar, per-row preview-play on both library + order panes, Spec 06 signal API normalised to seconds + `PlayerState` enum, `last_played_track_path` round-trip via `state.json`, volume + mute persistence via `settings.json`, all Spec 00 keyboard shortcuts wired with focus suppression. Lyrics alignment (Spec 07) carries forward to v0.4.0 — `LyricsPlaceholder` `QFrame` reserves the panel space; `Player.position_changed` is fully exposed for the future `LyricsTracker` to subscribe.

**Shipped (Tasks 1-11 from `docs/plans/2026-04-28-phase-3a-playback.md`):**

- **Persistence:** `audio.{volume, muted}` round-trip via `read_audio` / `write_audio`; `_read_settings_dict` extracted as shared malformed-JSON guard reusable by Phase 3B `alignment.*` block.
- **Services:** `Player` (QMediaPlayer + QAudioOutput wrapper) emits domain-shaped signals — `position_changed(seconds)`, `duration_changed(seconds)`, `state_changed(PlayerState)`, `error(str)`, `buffering_changed(bool)`. Volume clamps to 0..100; bool guard rejects True/False. Seek clamps to `(duration - 1.0)` and to 0. Two test tiers: unit (always runs) + integration (gated on `AB_INTEGRATION_AUDIO=1`).
- **UI widgets:** `TransportBar` (play/pause toggle glyph, scrubber, time labels, volume slider, mute button, buffering indicator); `NowPlayingPane` (cover + title + album/artist/composer/comment + transport + lyrics placeholder); `Toast` (transient bottom-of-window error notice with auto-dismiss).
- **UI extensions:** preview-play column on `LibraryPane` (col 0, PLAY glyph) + per-row preview-play QPushButton on `AlbumOrderPane` via `setItemWidget`. Column-index lookups via name-based `_column_index()` helper.
- **MainWindow integration:** Player owned; preview-play wired on both panes through `_on_preview_play(path)`; `last_played_track_path` restored paused at zero on startup; `closeEvent` stops player + persists audio settings (each step try/except-wrapped per L7-C1 pattern); `Toast` positioned at bottom of central widget on resize.
- **Keyboard:** Ctrl+N / Ctrl+Q / F1 / Space / Left / Right / Shift+Left / Shift+Right / M wired with `_key_in_text_field` suppression (`QLineEdit` / `QSpinBox` / `QTextEdit`). F1 surfaces a help dialog enumerating bindings. **Closes indie-review Theme E.**
- **Error UX:** Player errors route through `Toast`; one-shot `QMessageBox.warning` surfaces the openSUSE GStreamer/FFmpeg install command on the first decoder-class failure, then suppresses for the rest of the session.
- **Theme:** QSS rules for transport bar, now-playing labels, lyrics placeholder (dashed border), Toast (danger border + close button), per-row preview-play hover.
- **Spec 00 keyboard table:** "Wired?" column flipped from "Phase 3" to "✓ v0.3.0" across all rows.

**Test count:** 195 → 264 passing (+69 across player/transport_bar/now_playing_pane/toast/keyboard_shortcuts/main_window/settings/library_pane/album_order_pane). 10 integration tests skipped pending `AB_INTEGRATION_AUDIO=1`. Ruff clean.

**Indie-review carry-forward closures:**

- ✅ [MUSI-0246] **Theme E (keyboard shortcuts).**
  Every Spec 00 shortcut wired with documented suppression machinery.
  Kind: implement.

**Manual smoke checklist** (per the Phase 3A plan §Manual smoke):

1. Cold launch — right pane shows "(nothing loaded)" placeholder. ✓
2. Click `▶` on a library row — track loads + plays + transport updates. (Manual on host with audio.)
3. Drag scrubber → seek lands. (Manual on host with audio.)
4. Volume + mute persist across launches via `settings.json`. (Manual.)
5. Space toggles play/pause; suppressed in QLineEdit. ✓ (unit-tested via handler.)
6. Quit while playing → exits cleanly; re-launch → last-played track loaded paused at zero. (Manual.)
7. Bogus path → toast appears. ✓ (`test_preview_play_unknown_path_shows_toast`.)
8. Codec-class error → one-shot dialog. ✓ (`test_codec_error_shows_one_shot_dialog`.)

---

## ✅ v0.2.2 — Phase 2 Tier 3 sweep (2026-04-28)

Patch release closing the `/indie-review` Tier 3 structural / cosmetic queue. Same-day follow-up to v0.2.1; no user-facing feature changes (one user-visible polish: classic half-up rounding on track durations + Spec 11 gradients on the approve button and album pill).

**Shipped (20 items across 5 logical batches):**

- **Domain (5):** `slugify` NFKD transliteration ("Émile" → "emile" instead of collapsing to "album"); `Library` precomputes a casefolded search blob per track at `__post_init__`; `Library.sorted()` casefolds (Unicode-aware lower); `Album.unapprove` defensive target-invariant assert; `_to_iso` rejects naive datetimes.
- **Persistence (4):** `cover_override` self-heal symmetric with `track_paths`; `_write_album_json` + `_snap_timestamps_to_ms` extracted from the three `save_album*` variants; `_atomic_write` shared core for text/bytes; `read_text(encoding="utf-8")` pinned on `album_io.load_album`.
- **Services + UI (5):** `AlbumStore.list()` casefolds; `AlbumStore` signal docstring on `pyqtSignal(object)` idiom; `LibraryPane.set_tracks` selection-cache contract documented; `_format_duration` uses classic half-up rounding (was banker's); approve dialog string rewritten in user-neutral language.
- **Theme (2):** `QPushButton#ApproveButton` `success → success-dark` gradient + `QPushButton#AlbumPill` `accent-primary-1 → accent-primary-2` gradient (Spec 11 §Gradients TC-11-08); `Glyphs.DRAG_HANDLE` rendering documented.
- **Logging + tests (4):** `settings.read_tracks_folder` now logs OSError / malformed-JSON / non-object cases; +7 regression tests across slug, library, album_io, library_pane, and album.

**Test count:** 188 → 195 passing (+7 regression tests). Ruff clean.

One item carried forward as ongoing observation: `tests/ui/` filenames mirror module names rather than citing WCAG / RFC / TC-* IDs in filenames. Coverage map lives in spec; flagged for awareness, not a defect.

---

## ✅ v0.2.1 — Phase 2 hardening (2026-04-28)

Patch release closing the `/indie-review` Tier 1 + Tier 2 fix queue. Same-day follow-up to v0.2.0; no user-facing feature changes. The detailed fix breakdown lives in the per-tier sections below.

**Shipped (34 items across 13 commits):**

- **Tier 1 (6 ship-now items):** `AlbumStore.delete()` crash-atomicity + sub-second trash precision; `closeEvent` step-isolated try/except; CLAUDE.md rewrite; README v0.2.0 status; Phase-2-plan crosswalk truthfulness for TC-01-P2-03/04.
- **Tier 2 (28 hardening items):** Domain invariants + per-entry OSError; JSON self-heal symmetry + state.json field-type guards + `Path.absolute()` symlink preservation; atomic-write parent fsync + `DebouncedWriter` exception guard + XDG absolute-path conformance; cross-FS trash warning + parent-folder watcher + dotfile-skip; UI a11y (keyboard activation, AccessibleTextRole, accessible names, approved tooltip); locale-aware sort; pill empty-state middle dot; counter empty-snap-to-1; setMaxLength→commit-time validation; SHM-error-class distinction + try/finally; window-geometry restore clamp; spec coherence sweep (Spec 12 `%F`, Spec 04 boundary, Spec 00 keyboard wiring status, Spec 01 watcher ownership).

**Test count:** 173 → 188 passing (+15 regression tests). Ruff clean. `/audit` clean across all 7 tools.

Three items intentionally deferred:
- `LibraryPane._model._toggle_enabled` direct access (refactor → public accessor on `TrackTableModel`) — naming-only; carried to v0.3.0.
- `ACCENT_ROLE = Qt.UserRole + 2` magic-number → module constant — naming-only; carried to v0.3.0.
- 20 Tier 3 structural / cosmetic items — landed in v0.2.2.

One item accepted as v1 acceptance: stale-segment-recovery TOCTOU (microsecond race window during owner shutdown; documented in code).

---

## ✅ v0.2.0 — Phase 2: Albums (2026-04-28)

Phase 2 lands the entire album state machine + service layer + UI on top of Phase 1's library. Specs: **02** (lifecycle), **03** (switcher), **04** (selection + target counter), **05** (drag-reorder), **10** (full schema-versioning framework + per-key debounce + state.json), **11** (palette tokens + glyph anchors used by the new widgets), and Spec 01 TC-01-P2-01..02 (`tracks_changed` + `QFileSystemWatcher` watcher mechanism).

**Shipped (Tasks 1–18 from `docs/plans/2026-04-28-phase-2-albums.md`):**

- Domain — `Album` dataclass + `AlbumStatus` + state machine (create, rename, select, deselect, set_target, reorder, approve, unapprove); `slug` helper with collision resolver.
- Persistence — schema-version migration runner (`migrate_forward`); `album.json` (de)serialization with self-heal (relative-path resolve, target-vs-count bump, marker/status reconcile); `state.json` AppState round-trip with corrupt/too-new fallback; `DebouncedWriter` (250 ms per-key idle); ISO-8601 ms-precision Z-suffix encoding helper.
- Services — `AlbumStore` (Qt-aware CRUD + signals + `.trash` backup + service-level `approve` / `unapprove`); `LibraryWatcher` wraps `QFileSystemWatcher` with 200 ms debounce.
- UI — `TargetCounter` widget; `AlbumSwitcher` pill dropdown (stackable ✓/🔒 prefixes); `AlbumOrderPane` (middle pane drag-reorder via `QListWidget.InternalMove`); `LibraryPane` extensions (selection toggle column + at-target disable + accent strip with primary/warning variants); `TopBar` (composes switcher + name editor + counter + approve/reopen); `MainWindow` fully wired with state restore + close-flush + window-resize/move state-save.
- Release — bumped 0.1.0 → 0.2.0; ROADMAP close-out.

Two TCs explicitly Phase-4-deferred: TC-02-13 (export-pipeline regen on approve) and TC-02-19 (export-pipeline crash-injection idempotence). Phase 2's `AlbumStore.approve()` writes the `.approved` marker + flips status only.

Spec 01 deferral correction: TC-01-P2-03 (Track.is_missing on file-removed) and TC-01-P2-04 (Library.search filter parameter) remain deferred — they require diffing successive scans + a search() kwarg. Spec 01 was updated to reflect this honestly rather than claim full TC-01-P2-01..04 coverage.

**Test contract:** all 79 TCs in the plan crosswalk are mapped to direct/indirect/deferred coverage. Final test count: 171 passing (up from 86 at end of Phase 1).

Plan: [`docs/plans/2026-04-28-phase-2-albums.md`](docs/plans/2026-04-28-phase-2-albums.md) (~3700 lines, 18 tasks, all complete).

---

## 🔥 Cross-cutting findings from `/indie-review` (2026-04-28)

8-lane multi-agent independent review (7 code lanes + 1 documentation lane). Same-mental-model blind spots caught by ≥2 reviewers. Author-bias flagged: parent session authored all of Phase 2; mitigation = fresh-context subagents widening external specs cited.

- ✅ [MUSI-0247] **Theme A — Empty-state pill text drift.**
  Closed in v0.2.1 Tier 2 (album_switcher.py uses U+00B7 middle dot per Spec 03 + TC-03-06).
  Kind: implement.

- ✅ [MUSI-0248] **Theme B — `settings.json` 8-field schema.**
  All Spec 10 v1 fields landed across releases — `tracks_folder` (Phase 1), `albums_folder` (v0.4.0 Tier 1 L8-C1), `audio.{volume,muted}` (v0.3.0), `alignment.*` (v0.4.0), `ui.theme` + `ui.open_report_folder_on_approve` (v0.5.0 F30 + F31), `schema_version` stamping (v0.5.1 sweep).
  Kind: implement.

- ✅ [MUSI-0249] **Theme C — `.bak` file requirement unimplemented.**
  Closed in v0.4.1 Tier 2 (L2-H3): `_write_migration_bak()` helper added to both `album_io.py` and `state_io.py`; migration writes `<file>.v<old>.bak` before rewriting.
  Kind: implement.

- ✅ [MUSI-0250] **Theme D — Approve-button + AlbumPill QSS gradients absent.**
  Closed in v0.2.2 Tier 3: `QPushButton#ApproveButton` (`success → success-dark`) and `QPushButton#AlbumPill` (`accent-primary-1 → accent-primary-2`) gradient rules in `theme.qt_stylesheet`.
  Kind: implement.

- ✅ [MUSI-0251] **Theme E — Keyboard shortcuts not wired.**
  Closed in v0.3.0. Every Spec 00 shortcut wired with `QShortcut` + `_key_in_text_field` suppression for transport keys; F1 help dialog enumerates the bindings.
  Kind: implement.

- ✅ [MUSI-0252] **Theme F — Screen-reader / a11y labels missing across all widgets.**
  Closed in v0.2.1 Tier 2 (toggle column `AccessibleTextRole`, drag a11y) + v0.4.1 Tier 2 (top-bar Approve / Reopen + AlbumSwitcher pill `setAccessibleName`; Toast `AccessibleDescription`).
  Kind: implement.

- ✅ [MUSI-0253] **Theme G — Locale-aware sort missing.**
  Closed in v0.2.1 Tier 2 (L5-H1 — `library_pane.py` casefold sort role) + v0.2.2 Tier 3 (`AlbumStore.list()` and `Library.sorted()` casefold).
  Kind: implement.

- ✅ [MUSI-0254] **Theme H — TC-01-P2-03/04 plan-crosswalk lies about coverage.**
  Closed in v0.2.1 Tier 1 (L8-H2 — both rows flipped from "direct" to "deferred" matching Spec 01 + ROADMAP).
  Kind: implement.

---

## 🔒 Tier 1 — Phase 2 ship-now fixes (data-loss / blocking / doc-blast-radius)

✅ **All 6 landed 2026-04-28.** 3 surviving Criticals + 3 high-impact docs after threat-model calibration; single-user desktop threat model demoted SHM-leak-on-exception (L7-C2) to MEDIUM and CSRF-class to LOW. 173/173 tests pass; ruff clean.

- ✅ [MUSI-0255] **CRITICAL — `AlbumStore.delete()` not crash-atomic.**
  Reordered to move-then-mutate at `src/album_builder/services/album_store.py:114-128`; failed `shutil.move` now leaves the album recoverable. Regression test in `test_album_store.py` monkeypatches the move to raise. Commit `a497943`. (L4-C1)
  Kind: implement.

- ✅ [MUSI-0256] **CRITICAL — Same-second `.trash` collision silently overwrites.**
  Switched to `%Y%m%d-%H%M%S-%f` (microseconds, UTC) at `album_store.py:124`. Regression test exercises delete-recreate-delete same-name same-second cycle. Commit `a497943`. (L4-C2)
  Kind: implement.

- ✅ [MUSI-0257] **CRITICAL — `closeEvent` flush is not exception-safe.**
  Each step wrapped in try/except with `logger.exception` at `main_window.py:217-228`. Regression test monkeypatches `store.flush` to raise; asserts state.json still receives new geometry. Commit `ac6ecbe`. (L7-C1)
  Kind: implement.

- ✅ [MUSI-0258] **CRITICAL — Project `CLAUDE.md` total rewrite.**
  Now describes the actual album-builder PyQt6 project (4-layer architecture, build/test/lint commands, conventions, applicable slash commands). Replaces the wholly-wrong "not a code project" declaration. Commit `941a5c3`. (L8-C1)
  Kind: implement.

- ✅ [MUSI-0259] **HIGH — README v0.2.0 status update.**
  Status section now describes shipped Phase 2 features (album CRUD, drag-reorder, target counter, watcher, debounced state.json) and clarifies playback → Phase 3 / export → Phase 4. Commit `053893f`. (L8-H1)
  Kind: implement.

- ✅ [MUSI-0260] **HIGH — Phase-2-plan crosswalk TC-01-P2-03/04 honesty.**
  Both rows flipped from "direct" to "deferred" matching Spec 01 + ROADMAP. Inline notes explain why the cited tests don't actually assert the spec contract (`is_missing` semantics + `include_missing` filter). Commit `e2eeeaa`. (L8-H2)
  Kind: implement.

## 🔒 Tier 2 — Phase 2 hardening sweep (correctness, pre-v0.3.0)

✅ **All 28 landed 2026-04-28** across 7 commits. 195/195 tests pass; ruff clean. Two MEDIUM items intentionally deferred to Tier 3 (`LibraryPane` direct `_model` access — refactor; `ACCENT_ROLE` constant — naming-only).

**Domain (L1):**

- ✅ [MUSI-0261] **HIGH — `Library.scan` per-entry `OSError` unhandled.**
  `src/album_builder/domain/library.py:51` now wraps the per-entry `is_file()` + `suffix` access in try/except; stale-NFS or permission-denied entries skip the entry instead of aborting the whole scan. Commit `6744d42`. (L1-H1)
  Kind: implement.

- ✅ [MUSI-0262] **HIGH — `Album.approve` missing-track check delegated, not documented.**
  Domain method's docstring now names `AlbumStore.approve()` as the precondition's owner; future direct callers must replicate the FileNotFoundError check or accept the risk. Commit `6744d42`. (L1-H2)
  Kind: implement.

- ✅ [MUSI-0263] **HIGH — `Album.__post_init__` invariant absent.**
  Now enforces 1≤target_count≤99, target_count≥len(track_paths), and "approved → non-empty selection". `_deserialize` pre-bumps target_count BEFORE construction so the existing TC-04-09 self-heal flow still works. Three new domain tests. Commit `6744d42`. (L1-H3)
  Kind: implement.

**Persistence — JSON (L2):**

- ✅ [MUSI-0264] **HIGH — `save_album_for_unapprove` ordering enforcement.**
  Now asserts `not (folder/"reports").exists()` before unlinking the marker; Phase 4 export-pipeline integration must delete reports/ first. Commit `4c5a562`. (L2-H1)
  Kind: implement.

- ✅ [MUSI-0265] **HIGH — Self-heal "approved-without-marker" skips `save_album()`.**
  Now routes through `save_album` for symmetry with the marker-present-status-draft branch; `updated_at` bumps on the heal. Commit `4c5a562`. (L2-H2)
  Kind: implement.

- ✅ [MUSI-0266] **HIGH — `_deserialize` uses `Path.resolve()` not `Path.absolute()`.**
  Switched to `Path.absolute()` so user-supplied symlinks survive the relative→absolute heal. Commit `4c5a562`. (L2-H3)
  Kind: implement.

- ✅ [MUSI-0267] **MEDIUM — `state_io.load_state` rewrite-on-corrupt.**
  Corrupt JSON now triggers an immediate rewrite with defaults (TC-10-12). New regression test. Commit `4c5a562`. (L2-M3)
  Kind: implement.

- ✅ [MUSI-0268] **MEDIUM — `state_io.load_state` field-type guards.**
  Per-field `_coerce_uuid` / `_coerce_path` / `_coerce_window` helpers catch malformed UUID, junk window types, stray keys; falls back to defaults instead of raising past the load_state guard. Commit `4c5a562`. (L2-M4)
  Kind: implement.

- ✅ [MUSI-0269] **MEDIUM — Self-heal `target_count` upper-bound clamp.**
  `_deserialize` pre-bumps target_count via `max(raw_target, len(resolved_paths))`; the new `Album.__post_init__` invariant catches >99 corruption at construction. Commit `4c5a562` + `6744d42`. (L2-M5)
  Kind: implement.

**Persistence — write infra (L3):**

- ✅ [MUSI-0270] **HIGH — `atomic_write_text` parent-dir fsync.**
  New `_fsync_dir` helper called after `os.replace` in both atomic-write helpers; best-effort (swallows EINVAL/ENOTSUP on filesystems without directory-fsync support). Commit `c997729`. (L3-H1)
  Kind: implement.

- ✅ [MUSI-0271] **HIGH — `DebouncedWriter._fire` callback lacks exception guard.**
  Wrapped in try/except + `logger.exception` so disk-full mid-callback no longer silently drops the write. Regression test schedules a raising callback + survivor. Commit `c997729`. (L3-H4)
  Kind: implement.

- ✅ [MUSI-0272] **MEDIUM — `XDG_CONFIG_HOME` relative-path acceptance.**
  `settings.settings_dir` rejects relative + empty values per the freedesktop Base Dir Spec; falls back to `~/.config/album-builder`. Two regression tests. Commit `c997729`. (L3-M3)
  Kind: implement.

- ✅ [MUSI-0273] **LOW — `DebouncedWriter._timers` unbounded growth.**
  Closed in v0.5.3 sweep: `_fire` now pops + `deleteLater()`s the QTimer alongside the existing `_pending` pop, and `cancel()` adds the symmetric `deleteLater()`. The dict bounds itself to active-burst keys regardless of key cardinality (one QTimer ctor per quiet window per key — well below the 250 ms idle floor). Two TC L3-M4 regression tests added. (L3-M4)
  Kind: implement.

**Services (L4):**

- ✅ [MUSI-0274] **HIGH — Cross-FS `shutil.move` for `.trash` not asserted.**
  `AlbumStore.__init__` now compares `st_dev` of `Albums/` and `.trash` (when both exist) and warns on mismatch. Commit `0255943`. (L4-H1)
  Kind: implement.

- ✅ [MUSI-0275] **HIGH — `datetime.now()` in trash stamp is local time.**
  Already fixed in Tier 1 (commit `a497943`) — `datetime.now(UTC).strftime("%Y%m%d-%H%M%S-%f")`. (L4-H2)
  Kind: implement.

- ✅ [MUSI-0276] **HIGH — `rescan()` race assumption undocumented.**
  Docstring now pins the single-threaded-Qt-event-loop assumption + adds defensive `except Exception` so a future loader bug doesn't abort startup. Commit `0255943`. (L4-H3)
  Kind: implement.

- ✅ [MUSI-0277] **MEDIUM — `LibraryWatcher.fileChanged` is dead code.**
  Connection dropped; comment explains the design choice. Commit `0255943`. (L4-M1)
  Kind: implement.

- ✅ [MUSI-0278] **MEDIUM — `LibraryWatcher` doesn't watch parent for folder-recreate.**
  `_rebind_watch` now adds the parent folder to the watcher; folder-delete-then-recreate cycle (TC-01-P2-04) recovers without manual `refresh()`. Commit `0255943`. (L4-M2)
  Kind: implement.

**UI — lists/tables (L5):**

- ✅ [MUSI-0279] **HIGH — `_toggle` column header sortable would crash.**
  Sort role for `_toggle` now returns a `(selected, casefolded-name)` tuple; header click no longer raises AttributeError. Commit `236456b`. (L5-H2)
  Kind: implement.

- ✅ [MUSI-0280] **HIGH — Toggle column not keyboard-reachable.**
  `QTableView.activated` connected to the click handler; Enter/Return on a focused toggle cell triggers the toggle. WCAG 2.2 §2.1.1. Commit `236456b`. (L5-H3)
  Kind: implement.

- ✅ [MUSI-0281] **HIGH — Toggle column has no `AccessibleTextRole`.**
  Branch in `data()` returns `"selected: <title>"` / `"not selected: <title>"`. WCAG 2.2 §4.1.2. Regression test. Commit `236456b`. (L5-H4)
  Kind: implement.

- ✅ [MUSI-0282] **HIGH — Drag has no reduced-motion / accessible feedback.**
  `AlbumOrderPane.list.setAccessibleName` + `setAccessibleDescription`; LibraryPane likewise. Commit `236456b`. (L5-H5)
  Kind: implement.

- ✅ [MUSI-0283] **MEDIUM — Approved-album tooltip absent.**
  `ToolTipRole` branch on the toggle cell of an APPROVED album returns the spec'd tooltip. Regression test. Commit `236456b`. (L5-M1)
  Kind: implement.

- ✅ [MUSI-0284] **MEDIUM — `_rerender_after_move` text-mangle fragility.**
  Now reconstructs from a cached title (`UserRole+3 / TITLE_ROLE`) rather than splitting display text on `". "`. Titles containing ". " (e.g. "Mr. Brightside") survive. Regression test. Commit `236456b`. (L5-M2)
  Kind: implement.

- ✅ [MUSI-0285] **HIGH — Sort role returns raw value, not `casefold()`.**
  Now `value.casefold() if isinstance(value, str) else value`. Spec 00 §"Sort order (canonical)". Regression test. Commit `236456b`. (L5-H1)
  Kind: implement.

**UI — top-bar (L6):**

- ✅ [MUSI-0286] **HIGH — Empty-state pill text middle dot.**
  Restored to `▾ No albums · + New album` per Spec 03 line 21 + TC-03-06. Commit `ced2923`. (L6-H1)
  Kind: implement.

- ✅ [MUSI-0287] **HIGH — `set_current(None)` initial-emit suppressed.**
  Docstring now documents the "no emit on construction; caller must seed" contract. MainWindow already seeds correctly. Commit `ced2923`. (L6-H2)
  Kind: implement.

- ✅ [MUSI-0288] **HIGH — `TargetCounter` empty-string commit reverts.**
  Empty now snaps to `MIN_TARGET` (TC-04-12); non-integer reverts via try/except `int()` (handles negative signs, Unicode digit forms). Commit `ced2923`. (L6-H4)
  Kind: implement.

- ✅ [MUSI-0289] **HIGH — `setMaxLength(80)` is UTF-16 code units.**
  Dropped; validation moved to commit time and uses `len(text) > 80` (code points) matching domain. Emoji-rich names no longer truncated. Commit `ced2923`. (L6-H5)
  Kind: implement.

- ✅ [MUSI-0290] **LOW — `LibraryPane._model._toggle_enabled` direct access.**
  Closed in v0.4.1 Tier 2 (L6-M2): `tracks()` / `is_toggle_enabled(row)` / `selected_paths()` public accessors on `TrackTableModel`.
  Kind: implement.

- ✅ [MUSI-0291] **LOW — `ACCENT_ROLE` magic number.**
  Closed in v0.5.1 sweep: `ACCENT_ROLE = Qt.ItemDataRole.UserRole + 2` extracted as module-level constant in `library_pane.py`; mirrors the `MISSING_ROLE` / `TITLE_ROLE` shape in `album_order_pane.py`.
  Kind: implement.

**App integration (L7):**

- ✅ [MUSI-0292] **HIGH — `_save_state_now` magic constant `13`.**
  Extracted `SPLITTER_RATIO_TOTAL = 13` module constant. Commit `8aa06d5`. (L7-H1)
  Kind: implement.

- ✅ [MUSI-0293] **HIGH — `DEFAULT_TRACKS_DIR` developer absolute path.**
  Now gated behind `ALBUM_BUILDER_DEV_MODE=1` env OR `pyproject.toml` colocated with the running script. Installed user no longer silently picks the dev path. Commit `8aa06d5`. (L7-H2)
  Kind: implement.

- ✅ [MUSI-0294] **HIGH — `signal_raise_existing_instance` silent timeout.**
  `RAISE_TIMEOUT_MS` 500 → 2000 ms; logs to stderr on timeout so a busy peer surfaces a diagnostic. Commit `8aa06d5`. (L7-H3)
  Kind: implement.

- ✅ [MUSI-0295] **HIGH — `start_raise_server` calls `removeServer` unconditionally.**
  Docstring now documents the lock-holder-only precondition that justifies the unconditional removeServer. Commit `8aa06d5`. (L7-H4)
  Kind: implement.

- ✅ [MUSI-0296] **MEDIUM — `acquire_single_instance_lock` doesn't distinguish error classes.**
  Inspects `lock.error()`; logs to stderr on non-`AlreadyExists` failures. Commit `8aa06d5`. (L7-M2)
  Kind: implement.

- ✅ [MUSI-0297] **MEDIUM — SHM detach + server.close not in `finally`.**
  `app.exec()` wrapped in try/finally. Commit `8aa06d5`. (L7-M3)
  Kind: implement.

- ✅ [MUSI-0298] **MEDIUM — Window geometry restore not bounds-checked.**
  `max(400, w) / max(300, h) / max(0, x|y)` clamp on restore. Commit `8aa06d5`. (L7-L1)
  Kind: implement.

- ✅ [MUSI-0299] **LOW (accepted as v1) — Stale-segment recovery TOCTOU.**
  Closed in v0.5.3 sweep by promoting the v1-acceptance rationale into `acquire_single_instance_lock`'s docstring (`app.py:117-141`): names the trigger (two human double-clicks within one OS scheduler tick), the realistic blast radius (a transient second window, not data loss — atomic writes serialise via `os.replace` regardless of issuer), and the upgrade path (`fcntl.flock` on `$XDG_RUNTIME_DIR` if a daemon/autostart/kiosk deployment ever lands). (L7-M1)
  Kind: implement.

**Documentation (L8):**

- ✅ [MUSI-0300] **HIGH — Spec 12 + `.desktop.in` `Exec=` drift.**
  Spec updated to match `Exec=@@LAUNCHER@@` (no `%F`); inline note explains the omission. Commit `ce37096`. (L8-H3)
  Kind: implement.

- ✅ [MUSI-0301] **MEDIUM — `set_current` ValueError vs MainWindow ad-hoc check.**
  Spec 03 TC-03-09 row now documents the lookup-first approach as canonical. Commit `ce37096`. (L8-M1)
  Kind: implement.

- ✅ [MUSI-0302] **MEDIUM — Phase 2 plan crosswalk missing TC-12-NN.**
  Crosswalk now has TC-12-01..05 (direct, Phase 1) + TC-12-06..09 (manual smoke). Commit `ce37096`. (L8-M2)
  Kind: implement.

- ✅ [MUSI-0303] **MEDIUM — Spec 04 `selected == target` boundary wording.**
  Now explicit: at-target is valid; `set_target(n)` accepts `n == selected_count`. Commit `ce37096`. (L8-M4)
  Kind: implement.

- ✅ [MUSI-0304] **MEDIUM — Spec 00 keyboard-shortcut table claims Phase-1-2 shortcuts wired.**
  Added "Wired?" column; all marked "Phase 3" (focus-suppression machinery groups with Spec 06 work). Commit `ce37096`. (L8-M5)
  Kind: implement.

- ✅ [MUSI-0305] **MEDIUM — Spec 01 `tracks_changed` ownership.**
  Spec line 37 now correctly attributes the signal to `LibraryWatcher`, not `Library`. Commit `ce37096`. (L8-M6)
  Kind: implement.

## ⚡ Tier 3 — Phase 2 structural / cosmetic

✅ **All landed 2026-04-28.** 188 -> 195 tests; ruff clean. Two INFO items intentionally not actioned (test-name convention review carried as ongoing flag; `Albums/__pycache__/` silent-skip already shipped in Tier 2 L4-M1).

- ✅ [MUSI-0306] **MEDIUM — Locale-aware sort.**
  `AlbumStore.list()` and `Library.sorted()` now use `casefold()` (Unicode-aware lower; handles German ß, Turkish dotless I, Polish ł). LibraryPane's `data()` already used casefold from Tier 2.
  Kind: implement.

- ✅ [MUSI-0307] **MEDIUM — Approve / pill QSS gradients.**
  Added `QPushButton#ApproveButton` (`success → success-dark`) and `QPushButton#AlbumPill` (`accent-primary-1 → accent-primary-2`) gradient rules in `theme.qt_stylesheet`; `objectName="ApproveButton"` set on the top-bar approve button.
  Kind: implement.

- ✅ [MUSI-0308] **MEDIUM — `Library.search` lowercased-cache.**
  Added `Library._search_blobs: tuple[str, ...]` precomputed at `__post_init__`. Each keystroke now allocates one casefold() on the needle, not 500 on the haystack. Field is `compare=False, repr=False` so it's invisible to equality/repr.
  Kind: implement.

- ✅ [MUSI-0309] **MEDIUM — `slugify` non-ASCII transliteration.**
  NFKD-normalise + casefold + ASCII-encode before the regex. "Émile" → "emile", "Café" → "cafe", "Straße" → "strasse", CJK / emoji-only inputs still fall back to "album".
  Kind: implement.

- ✅ [MUSI-0310] **MEDIUM — `Album.unapprove` re-validate target invariant.**
  Defensive `assert self.target_count >= len(self.track_paths)` closes the gap when a caller bypasses `select()`'s guard via direct list mutation.
  Kind: implement.

- ✅ [MUSI-0311] **MEDIUM — `_to_iso` naive-datetime guard.**
  Now raises `ValueError` if `dt.tzinfo is None`. Prevents wrong-hour `Z` stamps from silently appearing if a caller forgets `tz=UTC`.
  Kind: implement.

- ✅ [MUSI-0312] **LOW — Refactor `atomic_write_text` / `atomic_write_bytes`.**
  Shared `_atomic_write(path, mode, content, encoding=...)` core; two 14-line functions are now 1-line wrappers + a 14-line helper.
  Kind: implement.

- ✅ [MUSI-0313] **LOW — Refactor three `save_album*` post-write blocks.**
  Extracted `_write_album_json(folder, album)` and `_snap_timestamps_to_ms(album)`; variants now differ only on marker timing as the spec intends.
  Kind: implement.

- ✅ [MUSI-0314] **LOW — `read_text()` without explicit encoding.**
  `album_io.load_album` now passes `encoding="utf-8"`. (`state_io.load_state` was already pinned in Tier 2 P4; `settings.read_tracks_folder` was already pinned.)
  Kind: implement.

- ✅ [MUSI-0315] **LOW — `cover_override` no relative-path heal.**
  `_deserialize` now applies the same `Path.absolute()` heal to `cover_override` as to `track_paths`; rewrites the file when healed.
  Kind: implement.

- ✅ [MUSI-0316] **LOW — `Library.scan` casefold not `.lower()`.**
  `Library.sorted()` lambdas now casefold; `.lower()` was only wrong on German ß + Turkish dotless I but the deviation closes the loop with Spec 00.
  Kind: implement.

- ✅ [MUSI-0317] **LOW — Approve dialog string mentions "Phase 4".**
  Rewrote the QMessageBox prompt to user-neutral language ("locked from edits until you reopen it" + parenthetical about export running automatically once that feature ships).
  Kind: implement.

- ✅ [MUSI-0318] **LOW — `AlbumStore` signal type comment.**
  Added a leading docstring block on the four signal lines explaining the `pyqtSignal(object) + # Type` idiom and why typed signatures aren't used directly.
  Kind: implement.

- ✅ [MUSI-0319] **LOW — `LibraryPane.set_tracks` `_selected_paths` contract.**
  Documented: selection state belongs to `set_album_state()`, not `set_tracks()`. Path equality is value-based so a track that vanishes and reappears stays correctly selected; clearing on every library refresh would visually drop the user's selection.
  Kind: implement.

- ✅ [MUSI-0320] **LOW — `_format_duration` banker's rounding.**
  Replaced `round()` (half-to-even) with `int(seconds + 0.5)` (classic half-up). 0.5s → 1, 1.5s → 2, 2.5s → 3. Regression test pinned.
  Kind: implement.

- ✅ [MUSI-0321] **LOW — `Albums/__pycache__/` noisy warning.**
  Already shipped in Tier 2; verified `entry.name.startswith("__")` filters it before the `AlbumDirCorrupt` log.
  Kind: implement.

- ✅ [MUSI-0322] **LOW — Empty-state pill middle dot.**
  Already shipped in Tier 2 (album_switcher.py:103 uses U+00B7 middle dot).
  Kind: implement.

- ✅ [MUSI-0323] **LOW — DRAG_HANDLE rendering.**
  Documented in `theme.Glyphs.DRAG_HANDLE`: U+22EE x2 approximates the spec's vertical stack at the available font sizes; a true vertical stack would require a custom-painted `QStyledItemDelegate`.
  Kind: implement.

- ✅ [MUSI-0324] **INFO — Structured logging in persistence/.**
  Added `logger = logging.getLogger(__name__)` to `settings.py`; `read_tracks_folder` now logs `OSError`, malformed-JSON, and non-object cases. (`album_io`, `state_io`, `debounce` already had loggers from prior tiers.)
  Kind: implement.

- ✅ [MUSI-0325] **INFO (closed by policy) — Tests don't cite WCAG / RFC / TC-* in filenames.**
  Closed in v0.4.2 by adopting the forward-only `test_TC_NN_*` / `test_WCAG_*` / `test_RFC_*` prefix convention via CLAUDE.md (existing files keep their names, NEW load-bearing tests use the prefix).
  Kind: implement.

---

## ✅ v0.1.0 — Phase 1: Foundation (2026-04-27)

Themed PyQt6 window scans `Tracks/`, displays the library list with full metadata, installable via `.desktop`. No albums, playback, lyrics, export, or report yet — those land in Phases 2–4.

**Deliverables:**

- ✅ Project skeleton, venv, ruff config, pytest config

- ✅ Atomic-write helper (`atomic_write_text` / `atomic_write_bytes`)

- ✅ `Track` dataclass with mutagen ID3 parsing

- ✅ `Library` with scan / search / sort

- ✅ Dark + colourful theme (`Palette` + `qt_stylesheet`)

- ✅ `LibraryPane` widget (sortable, filterable QTableView)

- ✅ `MainWindow` with three-pane splitter

- ✅ Single-instance launcher via `QSharedMemory`

- ✅ Vinyl SVG icon + freedesktop `.desktop` template

- ✅ Per-user installer / uninstaller / README

- ✅ 30-test pytest suite (TDD throughout)

**Tag:** `v0.1.0-phase1` (local; not pushed)

---

## 🔥 Cross-cutting findings from `/indie-review` (2026-04-27)

3-lane multi-agent independent review. Same-mental-model blind spots caught by ≥2 reviewers.

- ✅ [MUSI-0326] **Theme 1 — Spec drift.**
  All 5 instances closed by Tier 1 + Tier 2 fixes (hardcoded Tracks path, `album_artist` filter scope, default sort, PermissionError propagation, JPEG covers).
  Kind: implement.

- ✅ [MUSI-0327] **Theme 2 — Defensive-handler breadth.**
  `Library.scan` `OSError` catch narrowed (Tier 1.3); `install.sh` / `uninstall.sh` `2>/dev/null` removed from cache-refresh tools — real failures now surface to the user.
  Kind: implement.

- ✅ [MUSI-0328] **Theme 3 — Single source of truth violations.**
  Version string consolidated to `version.py:__version__` (Tier 1.2 fold-in); icon path now resolves through `QIcon.fromTheme("album-builder")` — same theme name the `.desktop` file uses — with a dev-tree SVG fallback for running pre-install.
  Kind: implement.

**Methodology gap (deferred to Phase 2 prep):** add a "Test contract" section to per-feature specs naming the clauses each test must validate. The implementation pipeline `spec → plan → code → tests` currently lets tests encode the plan's interpretation rather than the spec's contract. Tracked as a Phase 2 prep task; not blocking Phase 2 implementation work.

---

## 🔒 Tier 1 — ship-this-week fixes (security / data-loss / DoS)

✅ **All 4 landed 2026-04-28** on branch `feature/phase-1-foundation`. 47/47 tests pass; ruff clean. Net diff: +194 LOC across `app.py`, `track.py`, `library.py`, `library_pane.py`; +1 new module `persistence/settings.py`; +17 new tests.

- ✅ [MUSI-0329] **CRITICAL — QSharedMemory stale-lock recovery + QLocalServer raise handshake.**
  `src/album_builder/app.py`. `attach()/detach()` recovery dance before `create(1)` reclaims orphan SHM segments left by SIGKILL/OOM/power-loss. `QLocalServer` listens on the same key; second-launch sends `raise\n` via `QLocalSocket` and exits silently. Previous "Already running" dialog removed. Commit `36afe6b`.
  Kind: implement.

- ✅ [MUSI-0330] **HIGH — `_resolve_tracks_dir()` consults settings.json first.**
  `src/album_builder/app.py`. New `persistence.settings` module is XDG-aware (`$XDG_CONFIG_HOME` honored). Dev path is the labelled fallback with stderr warning so a misconfigured install is loud. Commit `ad0496b`.
  Kind: implement.

- ✅ [MUSI-0331] **HIGH — `Library.scan` surfaces real I/O errors.**
  `src/album_builder/domain/track.py`. New `_open_tags` helper unwraps OSError from MutagenError; PermissionError now propagates instead of silently dropping the file. Commit `cbeca8e`.
  Kind: implement.

- ✅ [MUSI-0332] **HIGH — `LibraryPane` filter includes `album_artist`.**
  `src/album_builder/ui/library_pane.py`. New `TrackFilterProxy` subclass overrides `filterAcceptsRow` to consult the underlying Track's `SEARCH_FIELDS`, matching domain `Library.search()` semantics. Commit `87ec172`.
  Kind: implement.

## 🔒 Tier 2 — hardening sweep (correctness)

✅ **All 7 landed 2026-04-28** (6 from this sweep + 1 free fix folded into Tier 1.2). 57/57 tests pass; ruff + shellcheck clean.

- ✅ [MUSI-0333] **HIGH — Three-way version split.**
  `src/album_builder/app.py` now imports `__version__` from `album_builder.version` (commit `ad0496b`, folded into Tier 1.2 since the file was already being touched).
  Kind: implement.

- ✅ [MUSI-0334] **HIGH — install.sh Python version check uses the wrong interpreter.**
  Now uses `"$PY"` consistently for both version read AND comparison; tuple compare via `sys.version_info >= (3, 11)`. Commit `a7dc745`.
  Kind: implement.

- ✅ [MUSI-0335] **HIGH — Non-deterministic COMM/USLT frame selection.**
  New `_pick_localised()` helper in `track.py` prefers `lang == "eng"` and falls back to the first non-empty other language. Empty English frames no longer shadow populated alternatives. Commit `cd829d4`.
  Kind: implement.

- ✅ [MUSI-0336] **HIGH — JPEG covers silently dropped.**
  Field renamed `cover_png → cover_data` + new `cover_mime`. `_first_apic_image()` accepts any `image/*` MIME (PNG, JPEG, WebP, GIF). Spec 01 updated. Commit `cd829d4`.
  Kind: implement.

- ✅ [MUSI-0337] **HIGH — WCAG AA contrast failure on placeholder text.**
  New `text_placeholder` palette token at `#9a9da8` (6.4:1 vs `bg_pane`). New `QLabel#PlaceholderText` QSS rule replaces inline `setStyleSheet`. Test asserts ratio via WCAG 2.2 luminance formula. Commit `b632264`.
  Kind: implement.

- ✅ [MUSI-0338] **HIGH — `TrackTableModel.data()` no row-bounds guard.**
  Explicit `if index.row() >= len(self._tracks): return None` after the validity check; stale proxy indices no longer crash via `IndexError` into Qt's C++ slot dispatch. Commit `b54466d`.
  Kind: implement.

- ✅ [MUSI-0339] **MEDIUM — No default sort applied at construction.**
  `LibraryPane.__init__` now calls `sortByColumn(0, AscendingOrder)`. Commit `b54466d`.
  Kind: implement.

## ⚡ Tier 3 — structural / cosmetic

✅ **Sweep complete 2026-04-28.** 11 fixes landed; 2 carried forward (Phase 4 prep + intentional INFO defer). 65/65 tests pass; ruff + shellcheck clean.

- ✅ [MUSI-0340] **MEDIUM — `pgrep` regex tightened.**
  `python[0-9.]*` matches `python`, `python3`, `python3.11`, `python3.13` — but not `pythonista` or random binaries.
  Kind: implement.

- ✅ [MUSI-0341] **MEDIUM — `.desktop` Exec= dead `%F` removed.**
  App doesn't parse argv files; the field was a Phase-1 placeholder.
  Kind: implement.

- ✅ [MUSI-0342] **MEDIUM — install.sh swallows cache-refresh errors.**
  `2>/dev/null` removed; `|| true` preserved. Folded into Theme 2 sweep.
  Kind: implement.

- ✅ [MUSI-0343] **MEDIUM — Focus ring 2px outline.**
  New `QPushButton:focus`, `QTableView:focus`, `QLineEdit:focus` rules with `2px solid accent_primary_1`. Padding compensated to avoid layout shift.
  Kind: implement.

- ✅ [MUSI-0344] **MEDIUM — Library pane column resize policy.**
  Title=Stretch, all others=Interactive with sensible default widths (140/160/140/70 px). Min table width 420 px.
  Kind: implement.

- ✅ [MUSI-0345] **MEDIUM — `Library.tracks` is now `tuple[Track, ...]`.**
  `__post_init__` coerces incoming iterables; Library is hashable; mutation through the frozen boundary blocked.
  Kind: implement.

- ✅ [MUSI-0346] **LOW — `cover_data` rename + spec sync.**
  Resolved by Tier 2.D (rename `cover_png → cover_data`/`cover_mime` + accept any `image/*` MIME). Spec 01 already updated.
  Kind: implement.

- ✅ [MUSI-0347] **LOW — Tmp filename collision.**
  `_unique_tmp_path()` suffixes with PID + 8 hex chars of `uuid4`. Concurrent Phase-2 debounce writers no longer collide.
  Kind: implement.

- ✅ [MUSI-0348] **LOW — `[[ $PURGE -eq 0 ]] && echo …` brittleness.**
  Converted to `if`-block; `set -e` safe.
  Kind: implement.

- ✅ [MUSI-0349] **LOW — `Library.search()` doesn't filter `is_missing`.**
  Carried forward into Phase 2 deliverables (only meaningful once `is_missing` is reachable post-rescan).
  Kind: implement.

- ✅ [MUSI-0350] **LOW — QScrollBar QSS styling.**
  Dark-theme scrollbars: `bg_pane` track, `border_strong` → `text_tertiary`-on-hover handle, 5px radius, no arrow buttons.
  Kind: implement.

- ✅ [MUSI-0351] **LOW — Splitter ratios.**
  `[500, 350, 550]` → `[5, 3, 5]` — HiDPI-friendly.
  Kind: implement.

- ✅ [MUSI-0352] **LOW — README WeasyPrint system-deps.**
  Closed in v0.5.1 sweep: README §System dependencies lists Pango / Cairo / GDK-PixBuf install commands for openSUSE + Debian/Ubuntu, with link to WeasyPrint's per-distro guide.
  Kind: implement.

- ✅ [MUSI-0353] **INFO — `track_at()` only used by tests.**
  Closed in v0.3.0: `LibraryPane._on_table_clicked` and `_on_double_click` consume `track_at()` for preview-play row → Track resolution.
  Kind: implement.
