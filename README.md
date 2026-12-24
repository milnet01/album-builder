# Album Builder

Album Builder helps you put an album together from a folder of songs.
Pick the tracks you want, drag them into order, listen through with the
lyrics scrolling along, and when you are happy, approve it. Approving
makes a ready-to-share album folder: a playlist, the tracks numbered in
order, and a printable report.

It is for musicians choosing which songs go on an album, and for
anyone who wants a simple music player with lyrics. It is a desktop app
for Linux (built on KDE Plasma), with a Windows download too.

![Album Builder's main screen: the song library on the left, the album's
track order in the middle, and the song now playing with its cover art on the
right.](docs/screenshots/album-builder-curate.png)

## Status

**v1.4.0 (2026-12-24): take your albums and playlists anywhere, and safer reports.**
Copy an album or playlist to a USB stick, swap playlists with other music
players, and stop the music after the current song. If you made reports from
other people's song files with an earlier version, make them again before
sharing them. Version 1.3.1 brought back the pictures on the icon buttons in
the Linux download. Version 1.3.0 added a mini player, and playlists that fill themselves. One
click shrinks the app into a small window that stays above your others. Smart playlists fill themselves from rules you choose. You can
mark favourite songs with a heart, and browse by artist or album. On
Windows there is now an installer, and a copy it installs updates itself.
Version 1.2.0 taught the Linux AppImage to update itself, asking you first.
Version 1.1.0 brought back your song, your place in it and the play
queue when you reopen the app. Version 1.0.0 added undoing a removed song with Ctrl+Z and
printed album reports on white paper. The 0.9 releases brought finding songs you have twice
(File → Find Duplicates...); adding music by dragging songs
onto the window or with File → Add Music...; more
languages, including Arabic and Hebrew, which mirror the
window right to left; a music library in the Player tab;
choosing your music folder from the File menu; bringing back
an album you deleted; and a window that fits smaller screens.

See [`CHANGELOG.md`](CHANGELOG.md) for what changed in each release.

## What it does

- **Builds albums.** Tick the songs you want from your library, set how
  many tracks the album should have, and drag them into order. Keep as
  many draft albums as you like and switch between them.
- **Approves and exports.** Approving an album creates its own folder
  with a playlist file (`.m3u8`), a CUE sheet (`.cue`) for CD-burning
  tools, the songs numbered in album order, and a PDF and web-page report. There is also a shorter "artist view"
  report for sharing.
- **Shows what is already used.** A badge marks songs that are already
  on an approved album, so you don't use one twice by accident.
- **Plays music.** A separate player tab plays your whole library, with
  a play queue, shuffle, repeat and saved playlists, which you can swap
  with other players as M3U, XSPF or PLS files. Copy any album or
  playlist to a USB stick to take it with you. Close the app and
  open it again, and it picks up where you left off: the same song at
  the same spot, the same queue, waiting for you to press play.
- **Knows your favourites.** Mark songs you love with a heart. The player
  counts how often you really listen to each song, and its Playlists list
  starts with three lists that fill themselves: Favourites, Recently
  played and Most played.
- **Makes smart playlists.** They fill themselves from rules you choose,
  such as "never played" or "jazz from before 1990", and keep up as your
  library and listening change.
- **Shrinks to a mini player.** *View → Mini player* turns the app into a
  small window that stays above your other windows, for background
  listening.

  ![The mini player: cover, song name, play buttons, volume, heart and
  pin.](docs/screenshots/album-builder-mini.png)
- **Browses by artist or album.** In the drop-down beside the search box
  (it starts at *No grouping*), pick *By artist* or *By album*, then click
  a name to see only its songs.
- **Shows lyrics in time with the song.** Lyrics files (`.lrc`) scroll
  along as the song plays. The app can also line up plain lyrics with
  the song automatically; that part is an optional extra (see below).
  To set or fix the timing by hand, click *Edit timing* and press Space as
  each line starts (not released yet).
- **Fits into your desktop.** Play, pause and skip from your desktop's
  media controls, your keyboard's media keys, the lock screen or the
  system tray icon.
- **Stops when you want.** Tick *Playback → Stop after this song* and the
  music stops when the current song ends (not released yet).
- **Evens out volume.** Turn on *Playback → Volume Levelling* and songs
  that carry ReplayGain tags play at a matched loudness.
- **Has themes.** Choose a light or dark look under *View → Theme*.
- **Stays up to date.** Add or remove songs in your music folder and the
  library updates by itself. Your albums and choices are remembered
  between sessions.
- **Adds music for you.** Drag songs or whole folders onto the window,
  or use *File → Add Music...*. They are copied into your music folder
  and the originals stay where they were. If a song has the same name as
  one you already have, both are kept and you are told the new name.
- **Finds songs you have twice.** *File → Find Duplicates...* shows two
  lists: exact copies of the same file, and songs with the same title and
  artist. It only lists them. It never deletes a song; you remove the
  copies you don't want in your file manager.

### Music files it reads

MP3, M4A, AAC, FLAC, Ogg (`.ogg` and `.oga`), Opus, WAV, AIFF (`.aiff`
and `.aif`) and WMA.

Every type except AAC can carry the song's title, artist, album,
artwork and volume-levelling tags, and the app reads them all. AAC files
have nowhere to store those details, so they show the file name instead.

### Languages

The app comes in English, Afrikaans, Arabic, Hebrew, Spanish, French,
German and Portuguese. It follows your computer's language, or pick one
under **View > Language**; the change applies the next time you open the
app. Arabic and Hebrew lay the whole window out right to left.

The translations were drafted by an AI and have not yet been checked by
native speakers, so some wording may be off.

**Do you speak one of these languages? Please help.** If a word or
sentence in the app reads wrongly, tell us on
[GitHub issues](https://github.com/milnet01/album-builder/issues): say
the language, what the app shows and what it should say. A screenshot
helps. [`CONTRIBUTING.md`](CONTRIBUTING.md) has the details.

## How we know it works

[`docs/discovery.md`](docs/discovery.md) lists the signs of success: for
example, lyrics that light up within half a second of being sung, and
an approved playlist that plays in the order you set. It also says who the app
is for and what it deliberately does not do.

## Where your music and albums live

- **Your music** is read from `~/Music` unless you choose another
  folder with **File > Choose Music Folder...** (or the button that
  appears when no music is found). The change applies straight away.
  (Run from this source folder, it reads the `Tracks` folder here
  instead.)
- **Your albums** are saved in an `Albums` folder. Set `albums_folder`
  below so they always land in the same place.

To choose your own folders, put their paths in
`~/.config/album-builder/settings.json`:

```json
{
  "tracks_folder": "/path/to/your/songs",
  "albums_folder": "/path/to/where/albums/go/Albums"
}
```

Album Builder never renames, moves or changes your music files. The
one thing it adds beside them is a lyrics file (`.lrc`) when it lines
up lyrics for a song or you time them by hand. The first time you edit
a lyrics file, it keeps a copy of the old one, ending in `.lrc.bak`.

## Download for Linux (AppImage) - nothing to install

This is the quickest way to run Album Builder on Linux.

1. Download the `.AppImage` file from the
   [latest release](https://github.com/milnet01/album-builder/releases/latest).
2. Make it runnable and start it:

   ```bash
   chmod +x AlbumBuilder-*-x86_64.AppImage
   ./AlbumBuilder-*-x86_64.AppImage
   ```

Everything the app needs comes inside that one file. It runs on most
Linux systems from 2022 onward (it needs glibc 2.35 or newer).

If something goes wrong:

- **The window will not open, with a `Qt xcb` error:** install your
  system's basic X11 and OpenGL libraries. Any normal desktop already
  has them.
- **The file will not start at all (no FUSE):** run it as
  `./AlbumBuilder-*-x86_64.AppImage --appimage-extract-and-run`.
- **A `GLIBC_2.35 not found` message:** your system is older than the
  app supports.

Automatic lyric alignment is not included in the AppImage, because it
is very large. Use the full install below if you want it.

### Updates

Once a day the AppImage asks GitHub whether a newer version is out. It
tells GitHub only which version you have. If there is a newer one, it
asks you first:

- **Install now** downloads it, checks that it really came from this
  project, and replaces the file you started. Your shortcuts keep
  working.
- **Remind me tomorrow** asks again the next day.
- **Skip this version** stops asking until an even newer version is out.

**Help > Check for updates now** checks straight away. To stop the
daily check, untick **Help > Check for updates automatically**.

From 1.3.0, the Windows installer updates itself the same way (see below). The
portable Windows zip and the full install do not.

## Download for Windows

The [latest release](https://github.com/milnet01/album-builder/releases/latest)
offers these Windows downloads. Pick one:

- **Installer** (`AlbumBuilder-<version>-windows-x64-setup.exe`) - the
  usual choice. Double-click it. It installs for you alone, needs no
  administrator password, and adds Album Builder to the Start menu. This
  copy updates itself, the same way as the AppImage (see *Updates* above).
- **MSI** (`AlbumBuilder-<version>-windows-x64.msi`) - installs for
  every user of the computer, so it needs an administrator. Meant for
  offices that install software centrally. When a newer version is out,
  the app tells you and opens the download page; install the new MSI
  over the old one.
- **Portable zip** (`AlbumBuilder-<version>-windows-x64.zip`) - nothing
  to install. Unzip it and double-click `AlbumBuilder.exe`. It does not
  update itself.

All three need 64-bit Windows 10 or newer. The app is not code-signed
yet, so the first time you run it Windows shows "Windows protected your
PC". Click **More info**, then **Run anyway**.

Automatic lyric alignment is not included here either.

## Full install (openSUSE Tumbleweed + KDE Plasma)

This copies Album Builder into `~/.local/share/album-builder` and adds
it to your K Menu. Run it again after updating this folder to install
the newer version.

```bash
./install.sh
```

Then open it from the K Menu under **Multimedia → Album Builder**, or
type `album-builder` in a terminal.

### What the installer expects to find

- **Python 3.11 or newer** (`zypper install python311`).
- **Sound output** (PipeWire, PulseAudio or ALSA). Any desktop already
  has this. No extra codec packages are needed: the app brings its own
  audio decoder.
- **The libraries PDF reports need**: Pango, HarfBuzz and fontconfig
  (`zypper install pango harfbuzz fontconfig`). On Debian or Ubuntu:
  `libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz0b libfontconfig1`. If
  reports fail to render, WeasyPrint's
  [installation guide](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html)
  lists what each system needs. If the PDF part cannot load, the app
  still saves the web-page report.
- **Optional:** `desktop-file-utils`, and one of Inkscape, `rsvg-convert`
  or `cairosvg` for the menu icon. The installer falls back to
  `cairosvg` if none is present.

## Uninstall

```bash
./uninstall.sh           # removes the app, keeps your settings
./uninstall.sh --purge   # also removes ~/.config/album-builder and ~/.cache/album-builder
```

## For developers

```bash
python3.11 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest                                  # run the tests
PYTHONPATH=src .venv/bin/python -m album_builder  # run from source
```

`PYTHONPATH=src` is needed because the package is not installed into
`.venv`. `./local-CI.sh` runs the same checks as GitHub's CI.

- `src/album_builder/` - the app's source code
- `tests/` - automated tests
- `docs/specs/` - what each feature must do
- `docs/plans/` - how each phase was built
- `packaging/` - AppImage and Windows build scripts, and the menu entry
- `assets/` - the icon
- [`ROADMAP.md`](ROADMAP.md) - what is planned and what has shipped

## License

MIT. See [LICENSE](LICENSE).
