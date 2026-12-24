# 24 - Windows bundle (PyInstaller .exe distribution)

**Status:** accepted (2026-07-28); amended 2026-11-18 to add the installer (§4.7, MUSI-0406) and the MSI (§4.8, MUSI-0407).
**Kind:** implement.
**Source:** ROADMAP "Distribution & cross-platform packaging" epic, Phase Dist-3 (user-request-2026-07-25, resequenced 2026-07-28); the installer, ROADMAP MUSI-0406 (owner, 2026-11-18); the MSI, ROADMAP MUSI-0407 (owner, 2026-11-18).
**Depends on:** 22 (portability groundwork - the config-path + symlink-or-playlist fallbacks this bundle relies on).
**References (does not extend):** 00, 23.
**Amends:** 09 (adds the PDF-less report state to the approve sequence), 10 (adds a single-file report to the atomic-pair scan) - each only when the PDF render fails; the two-file pair is unchanged wherever the PDF renders. See §12.
**Blocked by:** 22 (shipped 2026-07-28).
**Blocker for:** Spec 28's Windows half (self-update runs the installer, §4.7).

> **Layman:** produces one download for Windows - `AlbumBuilder-<version>-windows-x64.zip` - that you unzip and double-click to run Album Builder, with no Python and no install. It carries the same printable-PDF engine as Linux; if that engine ever fails, the app still writes the report as a web page instead of crashing. A second download, `AlbumBuilder-<version>-windows-x64-setup.exe`, installs the same app like any other Windows program, with a Start menu entry and an uninstaller, and lets it update itself. A third, `AlbumBuilder-<version>-windows-x64.msi`, installs it for everyone on the PC, the way IT departments install software; that copy tells you about a new version but does not install it.

## 1. Goal

After this ships, a Windows user can download `AlbumBuilder-<version>-windows-x64.zip`
from the project's GitHub Releases, unzip it, and double-click `AlbumBuilder.exe` -
with no system Python, no `pip install`, and no toolchain. The bundle carries the
Python runtime, PyQt6 (Qt libraries + platform/multimedia plugins), and WeasyPrint's
Windows native rendering stack, so both the HTML and the PDF report render exactly
as on Linux. If the PDF cannot be produced at runtime - the native stack fails to
load, or a specific report fails to render - report generation degrades to writing
the HTML report alone rather than aborting the approve. Cutting a version tag builds the zip on a Windows CI runner and attaches
it to the matching GitHub Release. This is the project's first Windows artifact.

The same build also produces an installer, `AlbumBuilder-<version>-windows-x64-setup.exe`
(§4.7). It installs the bundle for the current user, adds a Start menu entry and an
uninstaller, and marks the copy as installed so Spec 28's self-update applies to it.
The zip stays as the portable download, which never updates itself.

## 2. Problem

Album Builder ships as an AppImage (Spec 23) and a source `install.sh` - both
Linux-only. There is no artifact a Windows user can run:

1. **No Windows "download and run" story.** `install.sh` is bash and the AppImage
   is an ELF binary; neither runs on Windows. A Windows user has no path to the app
   short of building a Python environment by hand.
2. **The PDF engine is the hard part on Windows.** `services/report.py::render_pdf_from_html`
   lazy-imports WeasyPrint, which dlopens Pango/HarfBuzz/fontconfig at runtime
   (established for Linux in Spec 23 §4.2). On Windows those native libraries are
   not present by default and are the well-known friction point of packaging
   WeasyPrint; a naive PyInstaller build produces an `.exe` that launches but
   raises an opaque `OSError: cannot load library 'gobject-2.0-0'` the moment a
   user approves an album.
3. **A missing PDF engine currently crashes the approve.** `render_report`
   (`services/report.py`) calls `render_pdf_from_html` unconditionally at
   `report.py::render_report` before writing anything; any load failure raises out
   of `AlbumStore.approve` (`services/album_store.py::AlbumStore.approve`). There is
   no graceful path, so a packaging gap becomes a user-facing crash rather than a
   degraded-but-working report.
4. **Dist-1/Dist-2 stopped at the AppImage.** Spec 22 made the code portable
   (`settings.settings_dir()` via `platformdirs`; symlink-or-playlist export) and
   Spec 23 packaged it for Linux. Nothing yet produces a Windows binary.

## 3. Scope decisions (agreed with the user)

- **Packaging mode: PyInstaller one-folder, zipped - not one-file** (user,
  2026-07-28). A one-file `.exe` unpacks its whole payload to a temp directory on
  every launch, which is exactly where WeasyPrint's Pango/fontconfig path
  resolution is most fragile. A one-folder build zipped to
  `AlbumBuilder-<version>-windows-x64.zip` is the standard robust choice for a
  PyQt app with finicky native libraries: faster startup, easier to debug, and to
  the user still "unzip, double-click." True single-file is rejected for this first
  Windows release (§8); it can be revisited once the bundle is proven.
- **Build host: a GitHub `windows-2025` runner** (user, 2026-07-28; pinned from `windows-latest`, which GitHub moves without a commit, user 2026-11-05). PyInstaller
  cannot cross-compile - it freezes the interpreter of the OS it runs on - so a
  Windows `.exe` must be built on Windows. **This is the key difference from
  Spec 23:** the AppImage builds inside a pinned `ubuntu:22.04` container, so a
  local Linux build equals the CI release. There is no equivalent here - the Linux
  development machine cannot produce or run the Windows artifact at all, so
  `packaging/build-windows.ps1` is authored to run on the runner and is verified by
  CI plus the user's own Windows test (§3 verification), not by a local run. This
  is an accepted limitation of the target, not a defect.
- **PDF: bundle WeasyPrint for parity, with a graceful HTML-only fallback** (user,
  2026-07-28). The bundle aims for byte-identical report output to Linux (HTML +
  PDF). If the PDF cannot be produced at runtime (the stack fails to load, or a
  report fails to render), the app writes the HTML report alone and continues,
  rather than raising. On a correctly-built bundle the fallback never fires
  (INV-24-7). Rejected: switching the PDF engine (Qt WebEngine / xhtml2pdf) - §8.
- **The fallback is point-of-use, not OS-driven.** `render_report` attempts the PDF
  and, on ANY failure, writes the HTML alone - it does not branch on platform or
  consult a cached "is the engine present?" probe. This catches both a native-stack
  load failure and a single report that will not render, and a Linux source install
  missing the GTK stack degrades identically. Simpler than a platform switch, and a
  general robustness improvement Windows merely motivates.
- **Verification: CI smoke-test PLUS a manual run on the user's own Windows PC**
  (user, 2026-07-28). The workflow runs `AlbumBuilder.exe --version`/`--selftest`
  on the runner before publishing; the user then downloads and runs the zip on a
  real Windows machine before the phase is marked shipped. The Linux dev machine
  cannot substitute for either.
- **WhisperX/torch stays out of the bundle** (same as Dist-2). The build installs
  only `requirements.txt`; the heavy ML stack remains an optional `pip` extra.
- **GTK native stack sourced from MSYS2 on the runner** (default; the
  implementation may substitute `gvsbuild`). `windows-2025` ships MSYS2, so the
  build installs the `mingw-w64-x86_64` Pango/GObject/HarfBuzz/fontconfig packages
  and collects their DLL closure into the bundle. The exact DLL list is resolved at
  build time on the runner and proven by `--selftest` - this spec does **not**
  assert a Windows DLL inventory, because it cannot be verified from the Linux
  development machine (§5.1 grounding; contrast Spec 23 §4.2, whose five Linux
  sonames were verified against the installed library).
- **Code-signing deferred.** An unsigned `.exe` trips Windows SmartScreen
  ("Windows protected your PC" -> More info -> Run anyway). Buying and wiring a
  code-signing certificate is out of scope; the README documents the click-through
  (§8, §12). Roadmap-locked in the Phase Dist-3 bullet.
- **An installer, beside the zip** (owner, 2026-11-18, MUSI-0406). Windows
  self-update (Spec 28) runs the installer rather than swapping a running
  folder's files; the zip stays portable and does not update itself. The
  installer is Windows-only; Linux keeps the AppImage.
- **Installed copies keep albums in `Music\Album Builder`** when no
  `albums_folder` is set (owner, 2026-11-18), not in the folder the shortcut
  starts the app in. The zip keeps the working-folder fallback.
- **Per-user install** (design default; the owner did not choose between
  per-user and all-users): no admin prompt, under `%LOCALAPPDATA%\Programs`.
- **An MSI as well, beside the installer and the zip** (owner, 2026-11-18,
  MUSI-0407). It installs for every account on the PC, after one
  administrator approval. A copy it installs tells the user about a new
  release and opens the download page; it never installs one itself.
- **WiX Toolset 7 builds the MSI, and the build accepts its licence**
  (owner, 2026-11-18). That licence charges a fee only for
  revenue-generating use by a user with US$10,000 or more of annual
  revenue; Album Builder earns none.
- **Author's calls, cheap to change:** Inno Setup builds the installer (free,
  scriptable, widely used); its wizard offers English plus the six Inno
  translations matching the app's languages, so Afrikaans users see English.
- **One local build script is the single source of truth; CI invokes it** (same
  discipline as Dist-2's `build-appimage.sh` / `ci.yml`'s `local-CI.sh`).
  `packaging/build-windows.ps1` is the whole build; `windows.yml` calls it,
  smoke-tests, and uploads - it assembles nothing itself (INV-24-9).

## 4. Design

### 4.1 Build pipeline - `packaging/build-windows.ps1`

A single PowerShell script (PowerShell is the `windows-2025` default shell), run
on the runner by `windows.yml` (§4.5), producing
`dist/AlbumBuilder-<version>-windows-x64.zip`,
`dist/AlbumBuilder-<version>-windows-x64-setup.exe` and
`dist/AlbumBuilder-<version>-windows-x64.msi`. It cannot be run on the Linux
dev machine (§3). Ordered stages:

1. Read the version from the single runtime source,
   `album_builder.version.__version__` (INV-24-3), into `$Version`.
2. Create a clean virtual environment and `pip install` the `requirements.txt`
   deps (PyQt6 with Qt + platform + multimedia plugins, Jinja2, WeasyPrint, Pillow,
   mutagen, platformdirs) plus PyInstaller at a **pinned** version (INV-24-10 - the
   artifact runs unsigned on user machines, so the build's own tooling is a trust
   boundary).
3. Install the GTK native stack via MSYS2 (`pacman -S --noconfirm
   mingw-w64-x86_64-pango mingw-w64-x86_64-fontconfig` and their closure; the exact
   package set is resolved on the runner, §3).
4. Run PyInstaller in **one-folder** mode against a checked-in spec file
   (`packaging/album-builder.spec`) that:
   - has the `album_builder` package as the analysis root, entry `-m album_builder`;
   - collects PyQt6's Qt libraries + platform/multimedia plugins (PyInstaller's
     bundled PyQt6 hook);
   - adds the WeasyPrint DLL closure from the MSYS2 `mingw64/bin` directory as
     `binaries` (§4.2);
   - installs the runtime DLL-search hook (§4.3) as a `runtime_hooks` entry;
   - sets the app icon (the checked-in spec's `EXE(icon=...)`,
     `packaging/album-builder.ico`) and name
     `AlbumBuilder`;
   - copies **only** the `album_builder` package - never the repo checkout - so no
     `pyproject.toml` lands where `_running_from_source_tree()` probes (INV-24-4).
5. Compress `dist/AlbumBuilder/` (the one-folder output) to
   `dist/AlbumBuilder-<version>-windows-x64.zip`
   (`Compress-Archive`).
6. Download Inno Setup at a pinned version from its GitHub release, check the
   file's SHA-256 against the one the script holds (INV-24-10), install it into
   the stage folder, and compile `packaging/windows/album-builder.iss` against
   `dist/AlbumBuilder/` into the installer (§4.7).
7. Download the WiX Toolset package (`wix.<version>.nupkg` from nuget.org) at a
   pinned version, check its SHA-256 against the one the script holds
   (INV-24-10), unpack it into the stage folder, and run its `wix.dll` with the
   runner's `dotnet` to build `packaging/windows/album-builder.wxs` against
   `dist/AlbumBuilder/` into the MSI (§4.8).

The build installs only `requirements.txt`, so WhisperX/torch never enter the
bundle (INV-24-5).

### 4.2 WeasyPrint Windows native library bundling

WeasyPrint 69 dlopens the same functions on Windows as on Linux - GObject, Pango,
PangoFT2, HarfBuzz, fontconfig - as `.dll`s rather than `.so`s, plus their
transitive DLL closure (glib, gio, gmodule, freetype, fribidi, and the MSYS2
support DLLs those pull). WeasyPrint 69 does **not** load Cairo or GDK-PixBuf (it
renders PDF itself; established in Spec 23 §4.2).

The build (§4.1 stage 3-4) sources these from MSYS2's `mingw64/bin` and adds them
to the PyInstaller bundle as `binaries`. **The exact DLL set is resolved at build
time and proven present by `--selftest` (§4.4, INV-24-2), not enumerated here** -
the Linux development machine cannot introspect the Windows DLL closure, so a
hand-written list would be an unverified claim (§5.1). A bundled font
(DejaVu, shipped as a data file) plus a fontconfig configuration are included so
WeasyPrint has a discoverable font at runtime, mirroring the AppImage's §4.2 font
handling.

### 4.3 Runtime DLL resolution + point-of-use PDF fallback

Three runtime pieces, all in application code (the only app-code change in this
phase):

**(a) DLL search path.** A PyInstaller `runtime_hooks` script, run before any
`album_builder` import, calls `os.add_dll_directory(<bundle dir>)` (Python 3.8+) so
the bundled WeasyPrint DLLs (§4.2) are on the native search path. WeasyPrint's
`ffi.dlopen` loads by soname with the `LOAD_LIBRARY_SEARCH_DEFAULT_DIRS` flag
(verified in `weasyprint/text/ffi.py`, WeasyPrint 69.0), which searches exactly the
directories added that way. WeasyPrint's **own** `add_dll_directory` /
`WEASYPRINT_DLL_DIRECTORIES` block is guarded by `not hasattr(sys, 'frozen')` (same
file), so it is **inert inside a PyInstaller bundle** - the hook must add the
directory itself; setting `WEASYPRINT_DLL_DIRECTORIES` would do nothing here.
Outside a frozen bundle (`sys.frozen` unset) the hook is a no-op and WeasyPrint's
own block runs, so a source install is unaffected.

**(b) Point-of-use PDF fallback**, in `services/report.py::render_report`. Before
this change it rendered the PDF unconditionally (`render_pdf_from_html`, before any
file is written) and any failure raised out of `AlbumStore.approve`. The change
wraps the PDF render at its point of use:

```python
html_str = render_html(album, library, today=today, artist_view=artist_view)
try:
    pdf_bytes = render_pdf_from_html(html_str)
except Exception:                      # native stack won't load, OR this report won't render
    logger.warning("PDF unavailable; writing HTML-only report for %s", html_final.name)
    atomic_write_text(html_final, html_str)   # single-file atomic write, no pdf.tmp
    return html_final, None
# ... unchanged: write html.tmp + pdf.tmp, os.replace both (the Spec 10 atomic pair) ...
return html_final, pdf_final
```

- **PDF renders (the default; every correct bundle and every Linux install):**
  unchanged - both `.html` and `.pdf` written as the Spec 10 atomic pair; returns
  `(html_final, pdf_final)`.
- **PDF render raises:** the HTML is written alone via a **single** atomic write
  (`persistence/atomic_io.py::atomic_write_text`, no `pdf.tmp` ever created);
  returns `(html_final, None)`.

A point-of-use catch covers both a native-stack **load** failure and a single report
that will not **render**, so approve never crashes on a PDF problem (closing §2
problem 3), with no separate cached probe to keep correct - the real render is
self-verifying. The return type widens from `tuple[Path, Path]` to
`tuple[Path, Path | None]`; the sole production caller (`AlbumStore.approve`,
`album_store.py` lines 422-423) ignores the return, so this is source-compatible.
`has_complete_report` (a smoke-check helper with no production caller) is left
unchanged; the PDF-optional contract lives in `render_report` and the (c)
`scan_reports_dir` rule, not in it.

**(c) Atomic-pair scan.** `persistence/atomic_pair.py::scan_reports_dir` currently
treats a lone `.html` (one final present, the other absent - `has_html != has_pdf`,
Branch 3) as an interrupted pair and deletes it. A PDF-less report is exactly a lone
`.html`, so without a change `AlbumStore.rescan` would wipe it on the next launch.
The rule: a lone `.html` with **no** `.pdf` and **no** `pdf.tmp` sibling is a
complete single-file report (an interrupted pair always leaves a `pdf.tmp`, since
both tmps are written before either rename); it is kept, and `pairs_completed` -
whose docstring currently reads "both finals exist" - widens to "a settled report is
present (the pair OR a complete single-file HTML)", its docstring updated to match.
The new keep-branch must be evaluated **before** the Branch 3 half-pair delete, or
the lone `.html` is deleted before the rule sees it. This is a pure file-presence
rule on **every** platform - `atomic_pair.py` is the pure persistence layer and does
not consult engine state or platform.

### 4.4 Headless entry points - reused from Spec 23

`app.run()` already parses `--version`/`-V` and `--selftest` before constructing
`QApplication` (added by Spec 23 §4.4; `app.py::run`, `app.py::_selftest`). This
phase adds **no** new flags:

- `--version` proves the Python + PyQt6 import chain loads in the Windows bundle
  with no display.
- `--selftest` renders a trivial HTML to PDF via WeasyPrint and is the Windows
  liveness probe for the §4.2 DLL bundle - identical in role to its AppImage use
  (Spec 23 INV-23-2). Because `windows-2025` has no system GTK stack, a green
  `--selftest` on the runner proves the DLLs are genuinely bundled, not borrowed
  (the Windows analogue of Spec 23's clean-container run).
- `--selftest` also round-trips an atomic save (Spec 23 INV-23-11). On Windows
  that is the check MUSI-0379 lacked: the build crashed on its first save while
  both flags passed (INV-24-11).

`app._selftest` stays independent of `services/report.py` (it needs no album) - it
is the build's load-probe, run in CI (§4.5). The runtime fallback (§4.3b) is a
separate point-of-use catch; no shared probe function is introduced.

### 4.5 CI - `.github/workflows/windows.yml`

A new workflow, separate from `ci.yml` and `appimage.yml`:

```yaml
on:
  push:
    tags: ['v*']
  workflow_dispatch:

permissions:
  contents: write   # create/update the Release and upload the asset (INV-24-8)

jobs:
  windows:
    runs-on: windows-2025
```

Steps: checkout; run `packaging/build-windows.ps1`; then verification on the runner
(no clean-container equivalent exists on Windows runners, so the checks run against
the built folder directly):

- **Static checks over `dist/AlbumBuilder/`:** no `pyproject.toml` (INV-24-4); no
  `torch`/`whisperx` directory (INV-24-5); a static grep that stage 1 reads
  `version.py` not `pyproject.toml` (INV-24-3 source).
- **Dynamic smoke-test:** `dist/AlbumBuilder/AlbumBuilder.exe --version` prints the
  version and it equals the zip filename's `<version>` (INV-24-1, INV-24-3);
  `AlbumBuilder.exe --selftest` exits 0 (INV-24-2), run in a shell whose `PATH` does
  **not** carry the MSYS2 `mingw64\bin` the build installed, so a green `--selftest`
  proves the bundled DLLs load rather than borrowing the build's system GTK. The
  structural DLL-presence check (INV-24-2 (b)) runs alongside as the mask-proof
  half.
- **Installer smoke-test:** install the setup `.exe` silently into a temporary
  folder; `install-kind.txt` there reads `installer`; the installed `.exe`'s
  `--version` equals the setup file name's version and `--selftest` exits 0; the
  Start menu entry exists; the uninstaller removes the `.exe` and leaves
  `%LOCALAPPDATA%\album-builder` in place (INV-24-12).
- **MSI smoke-test:** install the `.msi` with `msiexec /i ... /qn`;
  `install-kind.txt` in `%ProgramFiles%\Album Builder` reads `msi`; the
  installed `.exe`'s `--version` equals the MSI file name's version and
  `--selftest` exits 0; the all-users Start menu entry exists; `msiexec /x`
  removes the `.exe` and leaves `%LOCALAPPDATA%\album-builder` in place
  (INV-24-15).
- On a `v*` tag, upload the zip, the installer and the MSI to the tag's Release
  (`softprops/action-gh-release@v2`, as `appimage.yml` does), creating it if absent
  (INV-24-8).

All of these are verification steps; the artifact is assembled entirely by
`build-windows.ps1` (INV-24-9). **The user then runs the downloaded zip on a real
Windows PC** before the phase is marked shipped (§3) - the manual leg the CI cannot
cover.

### 4.6 Desktop integration

Windows has no `.desktop` file. The `.exe` carries an embedded icon
(`packaging/album-builder.ico`, converted from `assets/album-builder.svg` at build
time or checked in). The zip creates no shortcut; the installer (§4.7) adds a
Start menu entry, an optional desktop shortcut and an uninstaller; the MSI
(§4.8) adds a Start menu entry for all users and an uninstall entry. None
registers file associations. Windows "now playing" / MPRIS integration is explicitly not part
of this phase (Spec 20 §out-of-scope already defers it).

The exe is built **console-subsystem** (`console=True` +
`hide_console="hide-early"` in `packaging/album-builder.spec`), *not* windowed.
This is not cosmetic: a windowed (`console=False`) PyInstaller exe has no working
stdout, so `--version`/`--selftest` raise `OSError` (EINVAL) instead of printing
and the INV-24-1/3 smoke test reads nothing. `hide_console` dismisses the console
window the bootloader owns *before* Python starts on a GUI double-click, so a
normal launch shows no lingering console; a launch from an existing terminal
reuses that terminal for the CLI flags. (Implementation fold-back - see the loop
log; a windowed build plus an in-app `AttachConsole` stream-reattach shim was
tried first and did not restore stdout under PowerShell output capture.)

### 4.7 The installer - `packaging/windows/album-builder.iss`

An Inno Setup script, compiled by stage 6 of §4.1 with `/D` defines for the
version, the bundle folder, the checkout and the output folder.

- **Where it installs.** `PrivilegesRequired=lowest` and
  `DefaultDirName={autopf}\Album Builder`, which Inno resolves to
  `%LOCALAPPDATA%\Programs\Album Builder`. No admin prompt. A fixed `AppId`
  makes each later installer an upgrade of the same copy.
- **What it installs.** The whole of `dist\AlbumBuilder\`, plus
  `packaging/windows/install-kind.txt`, which reads `installer`. That file beside
  `AlbumBuilder.exe` is what Spec 28 §4.2 reads to call the copy `WINDOWS`; the
  zip carries none. A Start menu entry; a desktop shortcut only when ticked.
- **Upgrades.** Installing over a copy first renames `{app}\_internal`, the
  bundle's libraries, to `_internal.old` and copies the program to
  `AlbumBuilder.exe.old`, so files an older version shipped do not linger. Both
  are deleted once the new version is in place, and put back if the install
  fails (INV-24-16). If they cannot be set aside, the libraries are deleted.
- **Uninstall** removes what it installed, plus `{app}\_internal` and
  `{app}\fontconfig-cache`. Settings (`%LOCALAPPDATA%\album-builder`, Spec 22) and
  albums live outside the install folder and stay.
- **Albums.** An installed copy with no `albums_folder` uses
  `Music\Album Builder` as its project root, so albums go in
  `Music\Album Builder\Albums` (`app.py::_resolve_project_root`). The zip keeps
  the working-folder fallback, so a portable user's albums do not move.
- **Quiet update mode**, run by Spec 28 §4.6 Windows:
  `setup.exe /SILENT /SUPPRESSMSGBOXES /NORESTART /UPDATE /WAITPID=<pid>`.
  `/SILENT`, `/SUPPRESSMSGBOXES` and `/NORESTART` are Inno Setup's own: a
  progress window, no questions, no reboot. `/WAITPID` makes `InitializeSetup`
  wait up to 120 seconds for that process (the app) to exit. `/UPDATE` makes a
  `[Run]` entry start the new version when the install ends; a silent install
  without it starts nothing (`skipifsilent`). The switch list lives in
  `updater.INSTALLER_UPDATE_SWITCHES`.
- **Trust.** The installer is unsigned, like the `.exe` (§3), so SmartScreen
  warns on a manual run. Self-update runs it only after Spec 28's signed checksum
  matches.

### 4.8 The MSI - `packaging/windows/album-builder.wxs`

A WiX Toolset 7 source, built by stage 7 of §4.1 with `-d` defines for the
version, the bundle folder and the checkout, and with `-arch x64` and
`-acceptEula wix7` (§3).

- **Where it installs.** `Scope="perMachine"`, into
  `%ProgramFiles%\Album Builder`, for every account on the PC. Windows asks for
  administrator approval once. A fixed `UpgradeCode` and `<MajorUpgrade>` make
  each later MSI remove the earlier copy whole and install over it; an older MSI
  over a newer copy is refused.
- **What it installs.** The whole of `dist\AlbumBuilder\`, plus
  `packaging/windows/install-kind-msi.txt` installed as `install-kind.txt`,
  which reads `msi`. Spec 28 §4.2 reads it to call the copy `WINDOWS_MSI`. A
  Start menu entry for all users. No desktop shortcut and no wizard pages
  (author's call, cheap to change): a double-click shows Windows' own progress
  window.
- **Uninstall** removes what it installed, plus `fontconfig-cache` inside the
  install folder, as §4.7's uninstall does. Settings and albums live in each
  user's profile and stay.
- **Albums.** As §4.7: with no `albums_folder`, `Music\Album Builder`
  (INV-24-14). A normal user cannot write to `%ProgramFiles%`.
- **Updates.** An MSI copy never installs an update. It says when one is out
  and opens the release page (Spec 28 §4.6).
- **Beside the installer.** Both may be installed on one PC. Each is its own
  copy with its own Start menu entry and uninstall entry; neither detects the
  other.
- **Trust.** Unsigned, like the `.exe` (§3).

## 5. Invariants

- **INV-24-1** - The built `.exe` launches headlessly and reports the app version.
  *Test:* `dist\AlbumBuilder\AlbumBuilder.exe --version` -> prints `__version__` and
  exits 0 (CI, `windows.yml`).
  *Breaks when:* a bundled Python or Qt DLL fails to load, so the import chain
  raises before the version print.
- **INV-24-2** - WeasyPrint renders inside the bundle (PDF parity). *Test:* two
  complementary checks, because `--selftest` alone is gameable - the build installs
  MSYS2 GTK into `C:\msys64\mingw64\bin` (§4.1 stage 3), so a probe run with that
  directory on `PATH` could load *system* DLLs and mask a missing bundle: (a)
  `AlbumBuilder.exe --selftest` -> exits 0 after a non-empty PDF, run in a shell
  whose `PATH` does **not** contain the MSYS2 `mingw64\bin` (so only the bundled
  DLLs can satisfy the load); AND (b) a structural presence check that the built
  `dist\AlbumBuilder\` contains the WeasyPrint DLL closure resolved at build time
  (the GObject/Pango DLLs, whose exact names the build records) - a check no `PATH`
  fallback can mask. *Breaks when:* a required WeasyPrint DLL or its transitive
  closure is missing from the bundle, or the §4.3 DLL-search hook does not point
  WeasyPrint at it.
- **INV-24-3** - The artifact version matches the runtime single source. *Test:*
  both - (a) the `--version` output equals the `<version>` field of the produced
  zip filename (catches a hardcoded/mismatched version), AND (b) stage 1 of
  `build-windows.ps1` reads `album_builder/version.py`, not `pyproject.toml` (a
  static grep; catches a wrong source even while `/bump` keeps the two in sync).
  *Breaks when:* the build hardcodes a version or reads a source other than
  `version.py`.
- **INV-24-4** - No writable state targets the bundle directory, because the bundle
  contains no `pyproject.toml` at the location `_running_from_source_tree()` probes
  (`app.py`), and no dev-mode env is set. *Test:* `dist\AlbumBuilder\` contains no
  `pyproject.toml` (CI check), so `app._running_from_source_tree()` returns False
  and settings/albums/tracks resolve to the user profile per Spec 22.
  *Breaks when:* the build copies the whole repo checkout instead of only the
  `album_builder` package directory.
- **INV-24-5** - The heavy ML stack is absent. *Test:* `dist\AlbumBuilder\` contains
  no `torch` or `whisperx` directory (CI check). *Breaks when:* `requirements.txt`
  gains `torch`/`whisperx`, or the build installs an extra that pulls them.
- **INV-24-6** - When a PDF render fails, the report degrades to HTML alone and
  stays stable across rescans. *Test:* unit - with `render_pdf_from_html`
  monkeypatched to raise, `render_report` writes the `.html`, creates no `.pdf` and
  no `pdf.tmp`, returns `(html, None)`, and does not raise; then `scan_reports_dir`
  over that directory returns the stem in `pairs_completed` (not `pairs_repaired`)
  and leaves the `.html` in place. *Breaks when:* `render_report` lets the PDF
  exception propagate (crashing approve), or `scan_reports_dir` deletes the lone
  `.html` as a half-pair (which would wipe the report on the next
  `AlbumStore.rescan`).
- **INV-24-7** - PDF parity is the default: when the PDF renders (every
  correctly-built bundle and every Linux install), `render_report` writes BOTH the
  `.html` and the `.pdf` as the Spec 10 atomic pair, exactly as before this phase.
  *Test:* unit - with `render_pdf_from_html` returning normally, `render_report`
  writes both finals and returns `(html, pdf)` with `pdf` non-None; the existing
  Spec 09 *render* tests pass unmodified (the success path is untouched). Two
  atomic-pair *recovery* tests (one Spec 10, one Spec 09) are updated for the
  redefined lone-`.html` state - see §7. *Breaks when:* the `try`/`except` swallows a successful render or writes
  HTML-only unconditionally, so a good build loses its PDF.
- **INV-24-8** - A version-tag push produces a Release asset. *Test:* `windows.yml`
  triggers on `push: tags: ['v*']`, declares `permissions: contents: write`, and
  has an upload step that targets (and creates if absent) the tag's Release;
  confirmed end-to-end by an actual tagged release (manual). *Breaks when:* the
  trigger, the `permissions` block, or the upload step is removed.
- **INV-24-9** - The shipped artifact is assembled only by the script a developer
  also invokes, not reimplemented in the workflow. *Test:* `windows.yml` invokes
  `packaging/build-windows.ps1` and has no stage that assembles the bundle - no
  `pyinstaller`, `pip install` into the bundle, DLL copy, or `Compress-Archive` of
  its own. *Breaks when:* the workflow inlines a build stage instead of delegating
  to the script - the drift the single-source rule (§3) exists to prevent.
- **INV-24-10** - The build's own tooling is pinned to an explicit version:
  PyInstaller (a pinned `pip` spec in the build script or a `requirements`-style
  pin) and the `softprops/action-gh-release` action (a version tag). The app's own
  `pip` dependencies stay floors-only per the dependency-currency policy, and the
  MSYS2 GTK packages are rolling (like Dist-2's un-pinned `apt` point releases,
  Spec 23 §9) - the guarantee is a working DLL set proven by `--selftest`, not a
  bit-reproducible build. Inno Setup (§4.7) and WiX (§4.8) are each pinned by
  version and by the SHA-256 of the download. *Test:* inspect the pin lines in `build-windows.ps1` /
  `windows.yml` - PyInstaller is fetched at a fixed version and no tooling line uses
  a floating `latest`/branch reference; TC-24-05
  `::test_build_pins_inno_setup_by_version_and_hash` checks the Inno pin and
  TC-24-07 `::test_build_pins_wix_by_version_and_hash` the WiX pin. *Breaks when:* a tooling input is fetched by
  a moving reference, so a changed upstream silently enters an artifact users run
  unsigned.
- **INV-24-11** - The bundle can save a file the way the app saves its data.
  *Test:* `AlbumBuilder.exe --selftest` exits 0 on `windows-2025`; its save half
  (Spec 23 INV-23-11) fails it when `atomic_write_text` raises. *Breaks when:* the
  atomic-write path raises on Windows, as MUSI-0379's `os.O_DIRECTORY` did.
- **INV-24-12** - The installer installs for the current user only, writes the
  `installer` marker, is named as Spec 28 downloads it, and its uninstaller keeps
  the user's settings. *Test:* TC-24-05 (`tests/packaging/test_TC_24_05_installer.py`)
  reads the script: `PrivilegesRequired=lowest`, a fixed `AppId`, the output name
  equal to `release_manifest.asset_name(..., "windows")`, the marker file reading
  `installer` and installed to `{app}`; and `windows.yml`'s installer smoke-test
  (§4.5) installs, runs and uninstalls it. *Breaks when:* the install needs admin,
  the marker is left out (the copy never updates), the output name drifts from
  Spec 28's, or uninstall deletes `%LOCALAPPDATA%\album-builder`.
- **INV-24-13** - The quiet update mode accepts exactly the switches the app
  passes. *Test:* TC-24-05 `::test_quiet_update_mode_matches_the_updater` -
  `updater.INSTALLER_UPDATE_SWITCHES` is Inno's three plus `/UPDATE`, and the script
  reads `/UPDATE` and `{param:WAITPID|0}`, waits on the process, and starts the app
  only under `IsUpdate`. The real run is Spec 28 INV-8's manual recipe. *Breaks
  when:* either side renames a switch, so an update installs and never restarts the
  app, or replaces files while the old copy still holds them.
- **INV-24-14** - An installed copy, from the installer or the MSI, with no
  `albums_folder` uses `Music\Album Builder` as its project root; the zip keeps
  the working folder.
  *Test:* TC-24-06
  (`tests/test_app.py::test_resolve_project_root_installed_windows_copy_uses_music`),
  for `WINDOWS` and `WINDOWS_MSI`.
  *Breaks when:* the rule keys on "frozen on Windows" alone, moving a portable
  user's albums, or is dropped, so an installed copy writes albums into its
  install folder.
- **INV-24-15** - The MSI installs for all users, writes the `msi` marker, is
  named as Spec 28 expects, keeps one `UpgradeCode` for good, and its uninstall
  keeps the user's settings. *Test:* TC-24-07
  (`tests/packaging/test_TC_24_07_msi.py`) reads the source:
  `Scope="perMachine"`, the fixed `UpgradeCode`, a `MajorUpgrade`, the marker
  file reading `msi` and installed as `install-kind.txt`, and the build's output
  name equal to `release_manifest.asset_name(..., "windows-msi")`; and
  `windows.yml`'s MSI smoke-test (§4.5) installs, runs and uninstalls it.
  *Breaks when:* the `UpgradeCode` changes (a later MSI installs a second copy
  beside the first), the marker is left out or reads `installer` (the copy tries
  to run the setup `.exe`), the output name drifts from Spec 28's, or uninstall
  deletes `%LOCALAPPDATA%\album-builder`.
- **INV-24-16** - An update that fails part-way leaves the old version whole, and
  the next install recovers from one that was cut off. *Test:* TC-24-05
  `::test_the_old_version_is_set_aside_not_deleted` reads the script. The proof is
  by hand on Windows: install a stand-in bundle, put a folder where
  `install-kind.txt` goes, and install a second version over it. Setup exits 5
  and the first version's program and libraries are all there (done 2026-12-24
  with Inno Setup 7.1.1; the script before this change left no `_internal`).
  *Breaks when:* `[InstallDelete]` removes `_internal` itself, or the old copy
  goes before `ssPostInstall`.

## 6. Failure modes

- **A WeasyPrint DLL is missed in the §4.2 closure.** `--selftest` fails in CI
  (INV-24-2) and the release build stops before upload - the artifact never ships
  with a broken PDF engine. On a user machine where a DLL somehow fails to load at
  runtime despite passing CI, the §4.3 fallback writes the HTML report instead of
  crashing (INV-24-6).
- **PyInstaller misses a hidden import.** The `.exe` fails at launch or on first use
  of the missing module; `--version`/`--selftest` catch the common cases (Qt import,
  WeasyPrint import) in CI before upload.
- **Windows SmartScreen blocks the unsigned `.exe`.** Expected, not a defect
  (code-signing deferred, §3). The user clicks "More info -> Run anyway"; documented
  in the README download note (§12).
- **The user's Windows is older than the floor.** The bundle targets Windows 10
  64-bit and up (WeasyPrint's own floor; the runner builds 64-bit). Windows 7/8 and
  32-bit are out of scope (§9); the app will not launch there.
- **No network on the runner.** The stage-2 `pip install` and stage-3 MSYS2 install
  need internet; without it the build fails early and loudly, before producing an
  artifact - never a shipped-broken zip.
- **A report fails to render even though the engine loaded.** The §4.3b point-of-use
  catch writes the HTML alone rather than crashing approve - the same degraded path a
  load failure takes. INV-24-7's unit test locks the render-succeeds path so the
  fallback cannot regress the normal two-file report; INV-24-6 locks the degraded
  path. Both run in the normal pytest suite, independent of a real Windows build.
- **The Inno Setup download fails or its hash differs.** Stage 6 of §4.1 stops
  the build before anything is uploaded.
- **The WiX download fails or its hash differs.** Stage 7 of §4.1 stops the
  build before anything is uploaded.
- **The MSI is run by a user without administrator rights.** Windows asks for
  an administrator's approval; refused, nothing is installed.
- **Both the installer and the MSI are installed.** Two copies, two Start menu
  entries named Album Builder. Each updates as its own kind does; uninstalling
  one leaves the other.
- **The app is still running when the update's wait ends.** Setup goes on; any
  file still held open meets Inno Setup's own in-use handling. Spec 28 §6 covers
  an install that then fails: the old copy stays, and the next start says so.
- **SmartScreen warns on the unsigned installer.** As for the `.exe` (§3).

## 7. Tests

Unit-testable in `tests/` (run in the normal suite, no Windows build needed):

- **TC-24-01** (`tests/services/test_TC_24_windows_bundle.py`) - `render_report`
  with `render_pdf_from_html` monkeypatched to raise writes the `.html` only, creates
  no `.pdf`/`pdf.tmp`, returns `(html, None)`, does not raise. Locks INV-24-6's
  render half.
- **TC-24-02** (same file) - `scan_reports_dir` over a directory holding only the
  `.html` (no `.pdf`, no `pdf.tmp`) returns the stem in `pairs_completed` and leaves
  the `.html` in place. Locks INV-24-6's stability half (the anti-wipe contract).
- **TC-24-03** (same file) - `render_report` with `render_pdf_from_html` returning
  normally (real WeasyPrint on Linux CI) writes both finals and returns `(html, pdf)`
  non-None; the existing Spec 09 render tests pass unmodified. Locks INV-24-7.
- **TC-24-04** (`tests/persistence/test_TC_24_04_atomic_write_without_o_directory.py`) -
  with `os.O_DIRECTORY` absent, as on Windows, `atomic_write_text` writes the file and
  raises nothing; the post-rename directory fsync is skipped. Found 2026-09-28: the
  v0.9.1 Windows bundle aborted on its first state save.

- **TC-24-05** (`tests/packaging/test_TC_24_05_installer.py`) - reads
  `packaging/windows/album-builder.iss`, `install-kind.txt`, `build-windows.ps1`,
  `windows.yml` and `release-sign.yml`: per-user install, fixed `AppId`, output
  name, marker, quiet-update switches, the Inno pin, and both workflows naming
  the installer. Locks INV-24-12, INV-24-13, INV-24-10's Inno half and the
  script half of INV-24-16.
- **TC-24-06** (`tests/test_app.py::test_resolve_project_root_installed_windows_copy_uses_music`) -
  with `install_kind()` returning `WINDOWS` or `WINDOWS_MSI`,
  `_resolve_project_root` gives `Music/Album Builder`; with `NONE`, the working
  folder. Locks INV-24-14.
- **TC-24-07** (`tests/packaging/test_TC_24_07_msi.py`) - reads
  `packaging/windows/album-builder.wxs`, `install-kind-msi.txt`,
  `build-windows.ps1`, `windows.yml` and `release-sign.yml`: all-users scope,
  fixed `UpgradeCode`, `MajorUpgrade`, marker, output name, the WiX pin and
  licence switch, and both workflows naming the MSI. Locks INV-24-15 and
  INV-24-10's WiX half.

**Two existing atomic-pair recovery tests are updated (a Step-8 fold-back, not new
coverage):** `test_TC_10_26_artist_only_on_disk_half_pair_is_repaired` and
`test_TC_09_30_artist_variant_recovery_independent_of_full` each asserted that a lone
`.html` with **no** `.tmp` is deleted as a half-pair. §4.3(c) redefines that exact
on-disk state as a complete single-file report, so their fixtures now carry the
`pdf.tmp` an interrupted pair always leaves - they still test genuine crash-recovery,
under the new contract. This is the only place the change touches a pre-existing
test; INV-24-7's original "all existing tests unmodified" wording was too strong
(caught when the suite ran).

Each fallback test is written to fail against pre-fix `render_report` (which renders
the PDF unconditionally and so raises when `render_pdf_from_html` is monkeypatched to
fail) before the §4.3b `try`/`except` is added - the test-first practice the project's test files follow
(each carries a `# Spec: TC-NN-MM` contract anchor per CLAUDE.md).

CI-only (exercised by `windows.yml`, not pytest - a real Windows build is too heavy
for the unit suite): INV-24-1/2 against the actual built `.exe`, INV-24-3 by
comparing `--version` to the zip filename plus the `version.py` grep, and INV-24-4/5
against the built folder are exercised on every workflow run. INV-24-9/10 are
static/cold-reader checks. INV-24-8 cannot be exercised without a real `v*` tag, so
it is verified statically (trigger + upload step inspected) and proven end-to-end by
an actual tagged release. See §11.

**Manual (the user, on real Windows):** download the published zip, unzip, run
`AlbumBuilder.exe`, approve an album, confirm a PDF + HTML report are produced. This
is the leg CI cannot cover (§3) and gates "shipped". For the installer, on the
Windows test machine: install from a test build, start it from the Start menu,
check albums land in `Music\Album Builder`, uninstall, and check settings remain.
The same for the MSI, installed by double-click with the administrator prompt,
plus one report approved, so the PDF engine runs from `%ProgramFiles%`.

## 8. Alternatives considered (and rejected)

- **True single-file `.exe` (PyInstaller `--onefile`).** One download, but unpacks
  the entire payload to a temp dir on every launch - the most fragile arrangement
  for WeasyPrint's Pango/fontconfig path resolution, slower startup, and more
  likely to trip antivirus heuristics. Rejected for the first release in favour of
  the robust one-folder zip (§3); revisitable once the bundle is proven.
- **Switch the PDF engine to Qt WebEngine (Chromium `printToPdf`).** Pixel-perfect
  and already-Qt, but adds ~130 MB of Chromium to every download on every platform
  and a large new dependency, reworking the whole report pipeline rather than just
  Windows. Rejected: disproportionate to producing a Windows PDF (user, 2026-07-28).
- **Switch the PDF engine to xhtml2pdf / ReportLab (pure Python).** Installs clean
  on Windows with no native DLLs, but supports only a limited CSS subset (no modern
  layout), degrading the report's appearance, and requires rewriting the render
  path. Rejected: keeps neither parity nor the existing template.
- **wkhtmltopdf (single bundled binary).** Good output, but the project is archived
  / unmaintained - fails global rule 5 (current, maintained deps). Rejected.
- **Build the `.exe` in a Wine container on Linux (local reproducibility).**
  PyInstaller under Wine is unsupported and produces unreliable binaries; it would
  trade a real Windows build for a fragile emulated one. Rejected - the runner build
  plus the user's manual test is the honest verification path (§3).
- **Build the MSI with msitools' `wixl` on Linux.** No licence to accept, but it
  reads only part of WiX's language and would need a second job fed the
  Windows bundle. Owner chose WiX 7 (2026-11-18).
- **WiX 5, the last release without the OSMF licence.** No longer updated, so a
  standing exception to the dependency-currency rule. Owner chose WiX 7
  (2026-11-18).
- **OS-branch the fallback (`if sys.platform == "win32"`).** Rejected in favour of
  the point-of-use catch (§3): a Linux install missing GTK should degrade too, and a
  `try`/`except` at the render site is simpler than a platform switch.

## 9. Out of scope

- **Windows code-signing / Authenticode certificate** - deferred; unsigned ships
  with a documented SmartScreen click-through. Tracked by the Distribution epic
  (post-Dist-5 hardening).
- **File associations** - neither installer registers any (§4.6).
- **An MSI copy installing its own updates** - owner, 2026-11-18: it does not
  (§4.8).
- **True single-file `.exe`** - §8; revisitable under the Distribution epic once the
  one-folder bundle is proven.
- **32-bit and Windows 7/8 support** - Windows 10 64-bit floor (§6).
- **Windows "now playing" / SMTC integration** - MPRIS is Linux-only; already
  deferred by Spec 20 §out-of-scope.
- **Flatpak/Flathub** - Phase Dist-4. **RPM/DEB via OBS** - Phase Dist-5.

## 10. Resource cost

- **New build-time tooling (not runtime deps):** PyInstaller, Inno Setup and
  WiX Toolset (pinned, INV-24-10; WiX runs on the runner's own `dotnet`) and the MSYS2 GTK packages, all on the runner only; no
  addition to `requirements.txt`.
- **New build host:** a `windows-2025` GitHub runner. No local prerequisite is
  added for Linux developers, who cannot build this artifact regardless (§3).
- **Artifact size budget:** target a few hundred MB (Qt + Python + the GTK DLL
  closure dominate). Keeping WhisperX/torch out (§3, INV-24-5) is the named cap on
  bundle growth, as in Dist-2.
- **New runtime state:** none. The bundle is read-only from the app's perspective;
  writable state (settings/albums/tracks) resolves to the Windows user profile via
  `platformdirs` (Spec 22), never into the bundle directory (INV-24-4).
- **Code added:** a `try`/`except` around the PDF render in `render_report`, one
  file-presence rule in `scan_reports_dir`, and a PyInstaller runtime-hook script
  that calls `os.add_dll_directory` (§4.3). No new probe function, no new module, no
  new class, no new runtime dependency.

## 11. What checks this

| Rule | What catches a breach |
|------|----------------------|
| INV-24-1 | `windows.yml` `--version` against the built `.exe` (CI-only; needs a Windows runner) |
| INV-24-2 | `windows.yml` `--selftest` on `windows-2025` (no system GTK, so a pass proves the bundle) + a DLL-presence check over `dist\AlbumBuilder\` (CI-only) |
| INV-24-3 | `windows.yml` filename-vs-`--version` assertion + a static grep that stage 1 reads `version.py` (CI-only) |
| INV-24-4 | `windows.yml` `pyproject.toml`-absence check over the built folder (CI-only) |
| INV-24-5 | `windows.yml` `torch`/`whisperx`-absence check over the built folder (CI-only) |
| INV-24-6 | `tests/services/test_TC_24_windows_bundle.py::test_TC_24_01_pdf_failure_writes_html_only` + `::test_TC_24_02_scan_keeps_lone_html` |
| INV-24-7 | `tests/services/test_TC_24_windows_bundle.py::test_TC_24_03_pdf_success_writes_pair` + the existing Spec 09 render suite |
| INV-24-8 | **nothing automated** - proven only by an actual tagged release; the workflow file is the static artifact a cold reader checks |
| INV-24-9 | **nothing mechanical** - the parity is structural (like `ci.yml` -> `local-CI.sh`); a cold reader confirms `windows.yml` only calls `build-windows.ps1` |
| INV-24-10 | **nothing mechanical** - a cold reader (or a future CI lint) confirms PyInstaller and the action carry fixed versions in `build-windows.ps1` / `windows.yml` |
| INV-24-11 | `windows.yml` `--selftest` on `windows-2025` (the save half, Spec 23 INV-23-11) + `tests/persistence/test_TC_24_04_atomic_write_without_o_directory.py` (TC-24-04) |
| INV-24-12 | `tests/packaging/test_TC_24_05_installer.py` (TC-24-05) + `windows.yml`'s installer smoke-test (CI-only) |
| INV-24-13 | Partial: `test_TC_24_05_installer.py::test_quiet_update_mode_matches_the_updater` checks both sides name the same switches; only Spec 28 INV-8's manual recipe runs a real update |
| INV-24-14 | `tests/test_app.py::test_resolve_project_root_installed_windows_copy_uses_music` (TC-24-06) |
| INV-24-15 | `tests/packaging/test_TC_24_07_msi.py` (TC-24-07) + `windows.yml`'s MSI smoke-test (CI-only) |
| INV-24-16 | Partial: `test_TC_24_05_installer.py::test_the_old_version_is_set_aside_not_deleted` reads the script; the real run is by hand on Windows |

The bolded `nothing` rows are the honest error budget (§0 of the format
standard): release-plumbing invariants with no per-run automated catcher, the
same class Spec 23 carried (its INV-23-8/9/10).

## 12. Cross-doc impact

> **Spec 25 (languages):** `packaging/album-builder.spec` lists `src/album_builder/translations/*.json` as data, and the bundled `DejaVuSans.ttf` must cover every catalog's characters (TC-25-12).

- **`ROADMAP.md`** - flip Phase Dist-3 to shipped when implemented; annotate the
  epic's Dist-3 bullet where §3 refines it (one-folder zip not one-file; the
  point-of-use HTML fallback; MSYS2-sourced GTK; the windows-2025-only build with
  no local reproducibility).
- **`README.md`** - add a Windows entry to the Download section: the zip link,
  unzip-and-run, the SmartScreen click-through, and the Windows 10 64-bit floor.
- **`CLAUDE.md`** - note `packaging/build-windows.ps1` and
  `.github/workflows/windows.yml` under the Distribution section (alongside the
  AppImage entry).
- **`docs/specs/00-app-overview.md`** - add Spec 24 to the spec index.
- **`docs/specs/09-approval-report.md`** - **amend:** the canonical approve sequence
  currently writes an `(html, pdf)` pair unconditionally. Add that when the PDF
  render fails (the WeasyPrint native stack will not load, or a specific report will
  not render) the whole pair sequence (`step:render-tmp` / `render-rename-html` /
  `render-rename-pdf`) is bypassed - the failure raises before any `.tmp` is written
  - and the HTML is written as a single-file atomic write with **no `pdf.tmp`
  created**; the two-file pair is unchanged wherever the PDF renders. Reference
  Spec 24 §4.3.
- **`docs/specs/10-persistence.md`** - **amend:** the atomic-pair scan currently
  treats a lone `.html` (one final, the other absent) as a half-pair to delete. Add
  the complete-single-file rule and the `pairs_completed` widening exactly as
  Spec 24 §4.3(c) states it (the crash-window rationale and branch ordering live
  there - do not restate them). Reference Spec 24 §4.3 / INV-24-6.
- **Spec 28** (installer amendment, 2026-11-18) - §4.6 Windows reads its quiet
  update flags from §4.7 here; its Status line and §9 "The installer itself" line
  point here now that the installer exists.
- **`README.md`** (installer amendment) - the Windows download section gains the
  installer and the Updates section gains Windows, in the release that ships it.
- **Spec 28** (MSI amendment, MUSI-0407) - a third install kind, `WINDOWS_MSI`,
  that checks and offers but never installs (its §4.2, §4.6).
- **`README.md`** (MSI amendment) - the Windows download section gains the MSI,
  in the release that ships it.
- **No other sibling-spec contract changes** - Spec 24 adds a Windows package around
  Spec 22's portable code and the Spec 23-added flags; it does not alter Specs
  08/22/23.

## 13. Cold-eyes loop log

Rows live in `../reviews/24-windows-bundle-loop-log.md`.
