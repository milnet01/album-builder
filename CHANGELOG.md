# Changelog

What changed in each release of Album Builder, in plain words.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Version numbers follow [Semantic Versioning](https://semver.org/).
Releases before 0.8.0 are recorded in `ROADMAP.md`.

## [Unreleased]

### Added

- **Time the lyrics yourself.** (MUSI-0417)
  Click Edit timing under the lyrics, then press Space as each line
  starts. You can also move every line earlier or later at once, and undo
  a mistake. The first time you save, the old lyrics file is kept as a copy.

- **See how long your album is, and whether it fits a CD or a record.** (MUSI-0416)
  The total time shows under the album order. Click it to check it against
  a CD, and to see the most even way to split it over two sides of a
  vinyl record.

- **Before you approve an album, see what a music shop would ask you to improve.** (MUSI-0415)
  The approval window points out a cover that is missing, too small or not
  square, songs below CD quality, and songs with no lyrics. These are only
  advice and never stop you approving.

### Fixed

- **A damaged cover picture is no longer printed half finished in an album report.**
  The report now passes over a cover file that is cut off.

## [1.4.0] - 2026-12-24

**Theme:** Take your albums and playlists anywhere, and safer reports

### Added

- **Copy an album or playlist to a USB stick.** (MUSI-0423)
  File > Copy Album to a Folder and File > Copy Playlist to a Folder put
  the songs in a new folder, numbered in play order, with a playlist file.
  Nothing already on the stick is replaced, and your own song files are
  never changed.

- **Swap playlists with other music players.** (MUSI-0422)
  File > Import Playlist brings in an M3U, XSPF or PLS file, using the
  songs you already have and listing any you don't. File > Export Playlist
  saves the selected playlist for another player. Your song files are never
  copied or changed.

- **A CUE sheet with every album.** (MUSI-0419)
  The album's folder now also holds playlist.cue, a track list that
  CD-burning programs can read. Albums of up to 99 songs get one. An album
  you approved earlier gets one when you approve it again.

- **Stop after this song.** (MUSI-0420)
  Tick Playback → Stop after this song, and the music stops when the
  current song ends. The next song is ready, so press Play to carry on.
  The tick clears itself after it has stopped once.

### Fixed

- **A Windows update that fails part-way no longer breaks the app.** (MUSI-0436)
  The old version is kept until the new one is fully in place, and comes
  back if anything goes wrong.

- **A backup copy of an album folder no longer takes over from the original.** (MUSI-0437)
  The app keeps using the original, and tells you at start which folder it
  left out.

- **Starting with your albums drive unplugged now asks what to do.** (MUSI-0439)
  The app used to make a second, empty library, or show no window at all.

- **An album that cannot be opened is named instead of vanishing.** (MUSI-0440)

- **One damaged song no longer stops the rest of your music loading.** (MUSI-0442)

- **A full or unplugged drive no longer closes the app.** (MUSI-0435)
  It now tells you a change could not be saved, and tries again with the
  next change and when you quit.

- **Quitting from the tray while the window is hidden now saves everything.**

- **The full window keeps its pane widths after a start in the mini player.** (MUSI-0441)

- **Renaming an album now updates its playlist file.**
  The playlist kept the old album name until you next changed the album.

- **Album reports with Chinese, Japanese or Korean text are faster in the Linux download.** (MUSI-0431)
  Approving an album with titles in these scripts could freeze the
  AppImage's window for about half a minute. The report now takes about
  a third of the time.

- **The Linux download no longer picks up unrelated Python add-ons from your computer.** (MUSI-0432)
  The AppImage could load add-ons from your home folder in place of its
  own, which could make it misbehave. It now uses its own. WhisperX, the
  optional tool that times lyrics, still works if you have installed it.

- **Chinese, Japanese, Korean, Thai and similar text now shows in the Linux download.** (MUSI-0430)
  In the AppImage, song titles and lyrics in these scripts were empty
  boxes, on screen and in the album report. The app now also uses the
  fonts on your computer. If your computer has no font for a script,
  install one (for example a Noto font) and restart the app.

### Security

- **Song details can no longer pull private files into a report.** (MUSI-0434)
  A specially made song file could hide commands in its title or lyrics,
  and the album report could then include a file from your computer. This
  affects 1.3.1 and earlier. If you made reports from other people's song
  files, make them again before sharing them.

## [1.3.1] - 2026-12-23

**Theme:** Icon buttons show their pictures again in the Linux download

### Fixed

- **Icon buttons show their pictures again in the Linux download.** (MUSI-0428)
  In the AppImage, the Back, Next, Shuffle, Repeat, Mute, Mini player
  and pin buttons showed an empty box. The download now carries a font
  that has these pictures, so they look right on every Linux system.

## [1.3.0] - 2026-12-23

**Theme:** A mini player, and playlists that fill themselves

### Added

- **Smart playlists that fill themselves from your rules** (part of MUSI-0356)
  In the Player tab, "New smart" makes a playlist from rules you
  choose, such as "Genre is Jazz" and "Year is less than 1990", or
  "Date added is in the last 30 days". Pick whether a song must match
  all the rules or any one, how to order the songs, and an optional
  limit. The list updates itself as your library and listening change.
  "Never played" and "Recently added" are there to start with; you can
  rename, edit or delete them like any other. "Date added" is the date
  the song file was last changed.

- **A mini player.**
  The new ⤡ button beside the volume slider (or View → Mini player, or
  Ctrl+Shift+M) shrinks Album Builder into a small window. It shows the
  cover, song and artist, Back / Play / Next, a progress bar, volume and
  the heart, and stays above your other windows; the 📌 pin turns that
  off. The ⤢ button, or Ctrl+Shift+M again, brings the full window
  back. If you close the app from the mini player, it opens as the mini
  player next time, in the same spot.

- **Browse your library by artist or album** (part of MUSI-0356)
  A new Group menu next to the search box. Pick "By artist" or
  "By album" and a list of names appears beside your songs. Click
  a name to see only those songs; the search box still works within
  them. "All songs" brings everything back.

- **Favourite hearts, play counts, and three lists that fill themselves** (part of MUSI-0356)
  In the Player tab, click the heart beside a song, or on the
  now-playing card, to mark it as a favourite. Right-click a song to
  do the same. A new Plays column counts how often you have really
  listened to each song: a play counts once half the song, or 4
  minutes, has played. Songs of 30 seconds or less are not counted.
  The Playlists list now starts with Favourites, Recently played and
  Most played. They fill themselves and can be played like any
  playlist, but not renamed or deleted.
  Hearts and counts are kept in `play_history.json` next to your
  other app files, never in your song files. Renaming or moving one
  song file loses its heart and count; moving the whole music folder
  keeps them.

- **A Windows MSI installer, for installing on every account of a PC** (MUSI-0407)
  A third Windows download, `AlbumBuilder-<version>-windows-x64.msi`,
  installs Album Builder into Program Files for everyone who uses the
  PC. It asks for an administrator's approval once. This is the kind
  of installer IT departments use to set up many PCs.
  A copy installed this way tells you when a new version is out and
  opens the download page; it does not install the update itself.
  Uninstalling keeps each person's albums and settings.
  The other installer and the zip work as before.

- **Windows installer, and Windows updates itself** (MUSI-0406)
  A new Windows download, `AlbumBuilder-<version>-windows-x64-setup.exe`,
  installs Album Builder like any other program: no admin password, a
  Start menu entry, and an uninstaller in Windows Settings. Uninstalling
  keeps your albums and settings. An installed copy keeps its albums in
  `Music\Album Builder` unless you choose another folder.
  Once installed, it checks for new versions once a day, asks you, and
  installs the update itself, closing and reopening the app.
  The zip download still works as before and does not update itself.

### Changed

- **Help wanted: native speakers to check the translations**
  The README now asks speakers of Afrikaans, Arabic, Hebrew,
  Spanish, French, German and Portuguese to report wording that
  reads wrongly, on GitHub. A new CONTRIBUTING.md explains how,
  step by step.

### Fixed

- **Opening your playlists with an older copy of the app no longer replaces them** (MUSI-0410)
  If a newer version of Album Builder saved your playlists, an older
  version now leaves that file alone and tells you to update, instead of
  setting it aside as damaged and saving an empty list over it.

- **A playlist change made just before closing the app is now kept** (MUSI-0409)
  Before, a change to a saved playlist made in the last quarter of a
  second before you closed the app could be lost.

## [1.2.0] - 2026-11-18

**Theme:** Self-update on Linux

### Added

- **The Linux AppImage can update itself** (part of MUSI-0389)
  Once a day it asks GitHub whether a newer version is out, and asks you
  before installing anything. It only installs a download it can prove
  came from this project. You can also check by hand from the Help menu,
  or switch the daily check off there. The Windows download does not
  update itself yet.

## [1.1.0] - 2026-11-13

**Theme:** The player picks up where you left off

### Added

- **Songs in the current album show a purple strip down the left of the library; songs whose file is missing show an orange one.** (MUSI-0403)

- **Press Ctrl+F to search your music** (part of MUSI-0356)
  Ctrl+F puts the cursor in the search box of the tab you are on, with
  the old search selected, so you can type a new one straight away.
  F1 lists it with the other shortcuts.

- **The player picks up where you left off** (part of MUSI-0356)
  Close Album Builder and open it again, and your song is back at the
  spot where you stopped. It waits for you to press play. The play
  queue comes back in the same order, so Next and Previous carry on
  through the same list. Shuffle, repeat, the tab you had open and a
  maximised window are remembered too. If a song in the queue has been
  moved or deleted, it is skipped and the rest of the queue still loads.

### Changed

- **Lyrics are aligned one song at a time**
  Asking to align several songs no longer runs them all at once and uses huge
  amounts of memory. Songs wait their turn and show "waiting...", and the
  memory is freed after each song. (MUSI-0404)

- **Files saved in your home folder no longer make the app re-read every song when your music is in ~/Music. Closing the app during a duplicate check is now quick. (MUSI-0400, MUSI-0403)**

### Fixed

- **A garbled playlists file no longer stops the app starting** (MUSI-0408)
  If the saved playlists file was damaged in a certain way (for example,
  saved by another program in the wrong text format), Album Builder
  refused to open. Now it opens with no playlists and tells you. The
  damaged file is kept aside as `playlists.json.corrupt.bak`, so it can
  still be repaired by hand.

- **Clearer wording in Spanish, Portuguese, Afrikaans and Arabic** (part of MUSI-0369)
  Four small fixes. In Afrikaans, the "Now playing" heading no longer
  reads like the command "play now". In Arabic, the "Used" column
  header no longer reads as "User". Screen readers now announce
  pop-up messages in Portuguese as notifications, not warnings. In
  Spanish they say that the Used column is a count.

- **On Windows, clicking the tray icon now hides the window again** (MUSI-0405)
  Before, a click on the tray icon only ever brought the window forward on
  Windows, because the click itself pulled focus away from the app. Now, if
  the window was in front just before you clicked, the click hides it. If it
  was behind other programs, the click still brings it forward.

- **Synced lyrics light up at the right moment more often**
  Each lyric line is now timed by matching its words to the words the app
  hears in the song. Before, if the singing ran two of your lines together,
  every later line was shown a line late. (MUSI-0404)

- **A song with no singing no longer claims its lyrics are ready**
  If no singing is heard, the lyrics panel now says the alignment failed and
  why, instead of saying "ready" with every line stuck at 0:00. (MUSI-0404)

- **Lyrics that finish aligning mid-song highlight the right line straight away**
  Before, the highlight jumped to the first line until the song moved on.
  (MUSI-0404)

- **Renaming an album to a name ending in a date (like "Demo - 2026-11-05") no longer closes the app. You get a clear message instead.** (MUSI-0399)

- **Deleting the album you are on now switches cleanly to another album, instead of leaving the screen half empty.** (MUSI-0403)

- **Moving or deleting songs in your music folder while the app is open no longer closes it. If a song can't be read, the app tells you which.** (MUSI-0400)

- **After adding songs to an empty queue, pressing Play (or Space, or the tray or keyboard media key) now plays them.** (MUSI-0401)

- **Small arrow buttons no longer get squashed after you click them.** (MUSI-0403)

- **A damaged settings or album file no longer stops the app starting. A damaged playlists file is backed up and reported instead of loading nonsense. (MUSI-0398, MUSI-0402)**

- **Opening Album Builder a second time brings the open window forward more reliably.**
  If the "bring the window forward" request arrived in pieces, the app could ignore it.
  It now waits for the whole request.

- **The app no longer scans a stray `Tracks` folder by accident.**
  If you had not chosen a music folder and started the app from a folder that held a
  `Tracks` folder, the app scanned it. It now uses your `Music` folder, or the one you choose.

- **Playing a track whose file has gone missing now shows one clear message, "Track file not found", with where the file should be. Before, you got two pop-ups and the first didn't say which file.** (MUSI-0397)

## [1.0.0] - 2026-11-04

**Theme:** Every sign of success proven

### Added

- **You can undo removing a song from an album** (MUSI-0357)
  Removed a song by mistake? Choose Edit > Undo Remove Song, or press Ctrl+Z.
  The song goes back to the same place in the album's running order. Before,
  adding it again put it at the end. Undo remembers only the last song you
  removed, and forgets it when you close the app.

### Changed

- **The album report now prints on white paper colours** (MUSI-0393)
  The PDF, and the report printed from a web browser, use a white
  background with dark text, which saves ink. Opening the report on
  screen still shows the dark look.

- **The automatic check on each download now also tests saving a file** (MUSI-0380)
  Before a new Linux or Windows download is published, it now proves it can save a file. A save problem like the one that closed the Windows app in 0.9.1 would stop the release instead of reaching you.

### Fixed

- **The tick column for adding songs to an album is now right next to the play button** (MUSI-0392)
  On a smaller screen it used to sit off to the right, so you had to
  scroll sideways before you could build an album. It is now the second
  column and is always in view.

- **Printed album reports keep their bold title and symbols** (MUSI-0390)
  On computers with the Cantarell font, the report PDF carried a damaged copy of that font. Some printers then printed the title in plain type and left out the dots and other symbols. The report now uses fonts that PDF viewers and printing software read correctly.

- **The app no longer risks freezing when music stops as you close it** (MUSI-0388)
  Rarely, stopping playback while the window closed could leave the app
  stuck. The automatic checks caught it happening, and it is now fixed.

## [0.9.6] - 2026-10-10

**Theme:** Find duplicates.

### Added

- **Find songs you have twice: File → Find Duplicates...** (MUSI-0386)
  It shows two lists. The first is exact copies: the same file saved
  more than once. The second is likely copies: songs with the same
  title and artist, such as a song saved again from a different
  download. It only lists them. Album Builder never deletes a song,
  so you remove the copies you don't want in your file manager.

## [0.9.5] - 2026-10-08

**Theme:** Linux download is back.

### Fixed

- **The Linux download (AppImage) is back.** (MUSI-0387)
  The previous release came out with only the Windows download, because
  a file the Linux build needs had been renamed by the project that
  provides it. The build now finds the current file by itself, so the
  same thing should not stop a Linux download again. This release has
  everything the previous one added, including Add music.

## [0.9.4] - 2026-10-08

**Theme:** Add music.

### Added

- **Add music: drag songs onto the window, or use File → Add Music...** (MUSI-0371)
  Songs and whole folders (with their subfolders) are copied into your
  music folder and show up in the library straight away. Your original
  files are left exactly where they were. If a song has the same name as
  one you already have, both are kept: the new copy gets a number, like
  "Song (2).mp3", and a message tells you which ones.

### Fixed

- **Going back to an older copy of the app no longer wipes your settings.** (MUSI-0384)
  If a newer version of Album Builder saved your settings or window
  layout, an older version used to reset them or read them wrongly. Now
  it uses its own defaults for that session and leaves the newer files
  exactly as they were, so the newer version finds them intact.

- **On Windows, the "Album Builder" and "Player" tabs are readable again.** (MUSI-0382)
  They showed as white boxes with faint text. They now follow the
  chosen colour theme, like the rest of the window.

## [0.9.3] - 2026-09-28

**Theme:** The window fits smaller screens.

### Fixed

- **The window now fits on smaller screens.** (MUSI-0381)
  On a 1280-pixel-wide screen the window used to spill off the right
  edge, hiding the menu and the tabs. It now fits, and a window saved on
  a bigger screen opens inside the current one.

## [0.9.2] - 2026-09-28

**Theme:** The Windows download works again.

### Fixed

- **The Windows download no longer closes itself right after starting.** (MUSI-0379)
  On Windows the app crashed the first time it saved its settings, so
  it vanished a moment after opening. It now saves normally. Linux was
  not affected.

## [0.9.1] - 2026-09-28

**Theme:** Better translations, and a smoother shutdown.

### Fixed

- **Closing the app no longer waits on your desktop's media controls.** (MUSI-0367)
  The app now disconnects from the desktop's play/pause controls before
  it stops the music, so closing it cannot get stuck there.

- **The "WhisperX not installed" message now appears in your language.** (MUSI-0370)
  It was the one message still shown in English. The install help
  still appears once, the first time lyrics syncing needs it.

- **Better wording in every translated language.**
  A second proofread corrected words that read oddly or wrongly: the
  exported song links no longer share a name with keyboard shortcuts,
  Afrikaans says "pouseer" for pause, and Arabic calls a composer a
  composer. In Arabic and Hebrew, the lyrics status line now reads right
  to left. The translations are still AI drafts awaiting native
  speakers.

## [0.9.0] - 2026-09-28

**Theme:** More languages including Arabic and Hebrew, a Player-tab library, and choosing your music folder.

### Added

- **Choose your music folder from inside the app.** (part of MUSI-0357)
  Use File > Choose Music Folder..., and your library reloads straight
  away. When no music is found, the library shows a friendly message
  with a button to pick the right folder, so a fresh install no longer
  opens to an empty window. No more editing settings files by hand.

- **The app now speaks eight languages, including Arabic and Hebrew.** (MUSI-0368)
  English, Afrikaans, Arabic, Hebrew, Spanish, French, German and
  Portuguese. It follows your computer's language, or choose one under
  View > Language and reopen the app. Arabic and Hebrew mirror the whole
  window right to left; the play controls stay the usual way round.
  Approval reports come out in the chosen language too. The translations
  are AI drafts, not yet checked by native speakers.

- **The Player tab now has its own music library.** (part of MUSI-0356)
  Search and browse your songs right in the Player, without switching
  to the Album Builder tab. Double-click a song, or press Enter, to play
  from there. Right-click for play next, add to queue and playlists.
  Both tabs show the same songs and update together. The song details
  now read Title, Artist, Album, like most music players.

- **You can now bring back an album you deleted.** (part of MUSI-0357)
  Choose File > Restore Deleted Album, pick it from the list, and it
  returns exactly as it was, with its tracks, order and reports.

### Fixed

- **No more dark boxes behind text.**
  Song details, headings, the lyrics status line and the time readouts
  now sit cleanly on their panel instead of each drawing a dark strip.

## [0.8.1] - 2026-09-25

**Theme:** The Linux download is back, plus display fixes.

### Fixed

- **The Linux download is back.**
  The 0.8.0 Linux AppImage failed to build because a part it downloads
  had been replaced upstream, so 0.8.0 shipped with only the Windows
  download. This release has both.

- **Song titles now show in the library.** (MUSI-0364)
  The Title column shrank to nothing unless the window was very wide.
  It now always has room, and the Composer column gives way instead.

- **Album-order rows no longer show their text twice.** (MUSI-0365)
  Each track's number and name appeared twice, overlapping. Now each
  row reads once.

- **Small buttons now show their symbols.** (MUSI-0366)
  The play button beside each album-order track, the - and + buttons
  for the track count, and the x that closes a notification were blank
  or cut to a thin line. They now show properly.

## [0.8.0] - 2026-09-25

**Theme:** Many more music file types now work properly.

### Added

- **Five more kinds of music file.** The library now picks up AAC,
  AIFF (`.aiff` and `.aif`), Ogg audio (`.oga`) and Windows Media
  (`.wma`) files, as well as the types it already read. (MUSI-0358)
- **A clearer drag when reordering an album.** The track you are
  dragging fades to half strength, and a line in your theme's colour
  shows exactly where it will land. (MUSI-0361)

### Fixed

- **Song details now show for every file type, not just MP3.** FLAC,
  Ogg, Opus, M4A, WMA, WAV and AIFF files used to show "Unknown
  artist" with no title or album, even when the file had them. They
  now show the real title, artist, album and composer. AAC files are
  the one exception: that format has no place to store song details,
  so they show the file name instead. (MUSI-0359)
- **Album artwork now shows for every file type.** Cover pictures
  stored inside FLAC, Ogg, Opus, M4A, WMA, WAV and AIFF files appear in
  the app, the approval report and your desktop's media controls.
  Before, only MP3 artwork appeared. (MUSI-0359, MUSI-0362)
- **Volume levelling now works for every file type.** If you use
  volume levelling (ReplayGain), FLAC, Ogg, Opus, M4A, WMA, WAV and
  AIFF tracks are now evened out too, instead of playing louder or
  quieter than the rest of the album. Before, only MP3 was.
  (MUSI-0359, MUSI-0363)
- **Songs without any tags no longer show a length of 0:00.** A file
  with no song details at all now shows its real length, so exported
  playlists and sorting by length are correct. (MUSI-0360)
