"""QApplication setup and single-instance enforcement.

Single-instance behaviour (Spec 12):

- A ``QSharedMemory`` segment named :data:`SHARED_KEY` is the "is the app
  running?" lock. The first process to ``create()`` it wins.
- A ``QLocalServer`` listening on the same key handles "raise the existing
  window" messages from second-launch attempts. The second process opens a
  ``QLocalSocket``, writes ``raise\\n``, and exits.

Stale-segment recovery: if a previous process is killed by SIGKILL / OOM /
power loss, the kernel may leave the SHM segment behind on Linux/macOS. The
next launch would otherwise see ``create()`` permanently fail and there'd be
no self-service recovery. We mitigate by ``attach()``-ing first; if the
segment is orphaned, ``detach()`` drops the last reference and ``create()``
can take the lock cleanly. If a live process still owns it, ``attach()``
succeeds, ``detach()`` only drops *our* reference, and the subsequent
``create()`` correctly fails — so we hand off to the raise handshake.
"""

from __future__ import annotations

import os
import sys
from collections.abc import Callable
from pathlib import Path

from PyQt6.QtCore import QLibraryInfo, QLocale, QProcess, QSharedMemory, Qt, QTranslator
from PyQt6.QtGui import QIcon
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import QApplication, QMainWindow, QMessageBox, QWidget

from album_builder import i18n
from album_builder.i18n import tr
from album_builder.persistence import settings
from album_builder.persistence.state_io import load_state
from album_builder.services import updater
from album_builder.services.album_store import AlbumStore
from album_builder.services.library_watcher import LibraryWatcher
from album_builder.ui.main_window import MainWindow
from album_builder.ui.window_util import bring_to_front
from album_builder.version import __version__

# Convenience fallback for `_resolve_tracks_dir`: only used in dev mode (a
# `pyproject.toml` sibling to the package) so an installed end-user never
# sees the developer's path. Cross-user installs reach the `~/Music`
# fallback in `_resolve_tracks_dir` instead. (L8-info: Tier 3 cleanup —
# was a bare hardcoded absolute path.)
_DEV_TREE_TRACKS_DIR = Path(__file__).resolve().parent.parent.parent / "Tracks"
USER_MUSIC_DIR = Path.home() / "Music"
SHARED_KEY = "album-builder-single-instance-v1"
RAISE_MESSAGE = b"raise\n"
# 500 ms was too tight: a busy first instance (Whisper alignment running, big
# folder scan in progress) misses the connect window and the second launch
# silently exits 0 with no visible action. 2000 ms gives the user a beat;
# the cost is "user waits 2 s before realising they need to click again".
RAISE_TIMEOUT_MS = 2000
ICON_NAME = "album-builder"
DEV_ASSET_DIR = Path(__file__).parent.parent.parent / "assets"
DEV_MODE_ENV = "ALBUM_BUILDER_DEV_MODE"


def run() -> int:
    # Headless entry points (Spec 23 INV-23-1/2), parsed before QApplication so
    # they work with no display - the AppImage smoke tests rely on this.
    argv = sys.argv[1:]
    if "--version" in argv or "-V" in argv:
        print(__version__)
        return 0
    if "--selftest" in argv:
        return _selftest()

    app = QApplication(sys.argv)
    app.setApplicationName("Album Builder")
    app.setApplicationVersion(__version__)
    app.setDesktopFileName("album-builder")

    icon = resolve_app_icon()
    if icon is not None:
        app.setWindowIcon(icon)

    setup_language(
        app, settings.read_ui().language, system_code=QLocale.system().name().split("_")[0],
    )

    lock = acquire_single_instance_lock()
    if lock is None:
        signal_raise_existing_instance()
        return 0

    if not _albums_folder_ready(settings.read_albums_folder()):
        lock.detach()
        return 0
    tracks_dir = _resolve_tracks_dir()
    project_root = _resolve_project_root()
    state = load_state(project_root)
    library_watcher = LibraryWatcher(tracks_dir)
    store = AlbumStore(project_root / "Albums")
    window = MainWindow(store, library_watcher, state, project_root)
    server = start_raise_server(window, lock=lock, surface=window.active_surface)
    # Spec 30: the full window, or the mini player if the last session closed in it.
    window.show_initial()

    try:
        rc = app.exec()
    finally:
        # Always release the SHM segment + tear down the local server, even
        # on uncaught exceptions from app.exec(). Without this finally a
        # crash leaks the lock and the next launch hits the stale-segment
        # recovery path - works, but defensive scaffolding for an avoidable
        # leak.
        server.close()
        lock.detach()
    # Spec 28 §4.6: the new AppImage ("Restart now") or the Windows installer
    # starts only now, because a copy started while the lock was held would
    # exit at once, and the installer waits for this process to end.
    launch = updater.take_restart_request()
    if launch is not None:
        started, _pid = QProcess.startDetached(str(launch.program), list(launch.arguments))
        if not started:
            print(f"album-builder: could not start {launch.program}", file=sys.stderr)
    return rc


def _albums_folder_ready(folder: Path | None) -> bool:
    """False when the user chose to quit because `folder` is not there.

    AlbumStore makes a missing folder. With its drive unplugged that would
    start a second, empty library, or fail before any window shows."""
    while folder is not None and not os.path.isdir(folder):
        answer = _ask_about_missing_albums(folder)
        if answer == "quit":
            return False
        if answer == "create":
            try:
                folder.mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                QMessageBox.warning(
                    None, "Album Builder",
                    tr("The folder could not be made: {error}", error=exc),
                )
    return True


def _ask_about_missing_albums(folder: Path) -> str:
    """"retry", "create" or "quit"."""
    box = QMessageBox(
        QMessageBox.Icon.Warning, "Album Builder",
        tr(
            "Your albums folder was not found:\n{folder}\n\nIf it is on a drive that is "
            "not plugged in, plug it in and try again.",
            folder=folder,
        ),
    )
    box.setTextFormat(Qt.TextFormat.PlainText)
    retry = box.addButton(tr("Try again"), QMessageBox.ButtonRole.AcceptRole)
    create = box.addButton(tr("Start with an empty folder"), QMessageBox.ButtonRole.ActionRole)
    leave = box.addButton(tr("Quit"), QMessageBox.ButtonRole.RejectRole)
    box.setDefaultButton(retry)
    box.setEscapeButton(leave)
    box.exec()
    return {retry: "retry", create: "create"}.get(box.clickedButton(), "quit")


def setup_language(app: QApplication, setting: str, *, system_code: str) -> str:
    """Resolve and activate the UI language before any window is built
    (Spec 25, Public API `app.py`). Returns the resolved code.

    Installs Qt's own `qtbase_<code>` catalog when one ships (none for `af`;
    `pt` is `pt_BR`), and mirrors the layout for right-to-left languages.
    """
    code = i18n.resolve(setting, system_code)
    i18n.set_language(code)
    qt_name = "qtbase_pt_BR" if code == "pt" else f"qtbase_{code}"
    translator = QTranslator(app)
    if code != "en" and translator.load(
        qt_name, QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath),
    ):
        app.installTranslator(translator)
        # Keep a reference so tests (and a future re-run) can remove it.
        app._album_builder_translators = [
            *getattr(app, "_album_builder_translators", []), translator,
        ]
    if code in i18n.RTL:
        app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    return code


def _selftest() -> int:
    """Liveness probe for a packaged build (Spec 23 INV-23-2, INV-23-11).

    First saves and reads back a small file through `atomic_write_text`, the
    path every album, settings and lyrics save takes - MUSI-0379's Windows
    crash was on that path, and no release check saved anything. Then renders
    a trivial HTML to PDF using the same Pango/HarfBuzz/fontconfig libraries
    report generation needs, but without an album - so a packaged build can
    prove its native libraries load with no display and no data. Returns 0
    when both work, 1 on any failure. This is a probe, not report generation:
    it deliberately does not touch `services/report.py`.
    """
    import tempfile

    from album_builder.persistence.atomic_io import atomic_write_text

    probe = "Album Builder self-test\n"
    try:
        with tempfile.TemporaryDirectory() as tmp:
            saved = Path(tmp) / "selftest.txt"
            atomic_write_text(saved, probe)
            if saved.read_text(encoding="utf-8") != probe:
                print("selftest: save failed: the file read back different", file=sys.stderr)
                return 1
    except Exception as exc:
        print(f"selftest: save failed: {exc}", file=sys.stderr)
        return 1

    # Spec 28: every update check reads certifi's CA file. A bundle missing it
    # would fail each daily check silently.
    import certifi

    if not Path(certifi.where()).is_file():
        print(f"selftest: certificate file missing: {certifi.where()}", file=sys.stderr)
        return 1

    try:
        from weasyprint import HTML
    except Exception as exc:  # import-time native-library failure
        print(f"selftest: WeasyPrint import failed: {exc}", file=sys.stderr)
        return 1
    try:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "selftest.pdf"
            HTML(string="<p>Album Builder self-test</p>").write_pdf(str(out))
            if out.exists() and out.stat().st_size > 0:
                print("selftest: ok")
                return 0
        print("selftest: rendered an empty PDF", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"selftest: render failed: {exc}", file=sys.stderr)
        return 1


def resolve_app_icon(theme_name: str = ICON_NAME, dev_svg: Path | None = None) -> QIcon | None:
    """Pick the application icon from a single source of truth.

    Primary: ``QIcon.fromTheme(theme_name)`` — the same theme name the
    ``.desktop`` file's ``Icon=`` field uses, resolved through the freedesktop
    icon spec (which honours ``XDG_DATA_DIRS``). Post-install.sh this finds
    ``~/.local/share/icons/hicolor/scalable/apps/album-builder.svg``.

    Fallback: a path under :data:`DEV_ASSET_DIR` for running from the source
    tree before ``install.sh`` has copied the icon into the hicolor tree.
    Returns ``None`` (not an empty QIcon) when nothing matches, so the caller
    can decide whether to set anything at all.
    """
    icon = QIcon.fromTheme(theme_name)
    if not icon.isNull():
        return icon
    fallback = dev_svg if dev_svg is not None else DEV_ASSET_DIR / f"{theme_name}.svg"
    if fallback.exists():
        return QIcon(str(fallback))
    return None


def acquire_single_instance_lock() -> QSharedMemory | None:
    """Return a ``QSharedMemory`` we own, or ``None`` if another live
    instance holds it. See module docstring for the recovery rationale.

    Distinguishes "another instance owns it" (returns None silently; caller
    does the raise handshake) from "kernel SHM is exhausted / EACCES / other
    failure" (returns None but logs to stderr so the user has something to
    debug from). The two paths look identical to the caller because the
    raise handshake is harmless when there's no peer.

    L7-M1 (v1 acceptance): the attach/detach/create dance has a microsecond-
    wide TOCTOU window during owner shutdown. If two new instances both run
    this function while the previous owner is mid-shutdown, both can see a
    stale segment via ``attach()``, both can ``detach()`` (use-count: 2->1
    then 1->0), and both ``create()`` calls can succeed against an empty
    namespace -- briefly producing two "owners". Closing the race fully
    requires an OS-level coordinator (``fcntl.flock`` on a file in
    ``$XDG_RUNTIME_DIR``) layered above the SHM segment. We accept the race
    as v1 because the trigger requires two human double-clicks landing
    within the same OS scheduler tick on a single-user desktop with no
    automation pressure -- the realistic blast radius is "second window
    appears momentarily and gets discarded by the user", not data loss
    (Spec 10 atomic-write writes serialise via ``os.replace`` regardless
    of which instance issues them). Promote to flock-based coordination if
    a daemon / autostart / kiosk deployment ever lands.
    """
    lock = QSharedMemory(SHARED_KEY)
    if lock.attach():
        lock.detach()
    if lock.create(1):
        return lock
    err = lock.error()
    if err != QSharedMemory.SharedMemoryError.AlreadyExists:
        print(
            f"album-builder: shared-memory init failed: {lock.errorString()} "
            f"(error={err}). The single-instance lock could not be acquired; "
            f"the app may launch multiple copies.",
            file=sys.stderr,
        )
    return None


def signal_raise_existing_instance() -> None:
    """Ask the running instance (whoever owns the lock) to raise its window.

    Best-effort: logs to stderr if the server isn't listening yet or the
    connection times out so the user has something to act on - the alternative
    is a silent "click did nothing" which looks like the app froze. The user
    can always click the taskbar icon as a fallback."""
    socket = QLocalSocket()
    socket.connectToServer(SHARED_KEY)
    if not socket.waitForConnected(RAISE_TIMEOUT_MS):
        print(
            "album-builder: another instance holds the lock but the raise "
            "handshake timed out. The window may be on a different desktop "
            "or the previous instance is busy. Use the taskbar to focus it.",
            file=sys.stderr,
        )
        return
    socket.write(RAISE_MESSAGE)
    socket.flush()
    socket.waitForBytesWritten(RAISE_TIMEOUT_MS)
    socket.disconnectFromServer()


def start_raise_server(
    window: QMainWindow,
    *,
    lock: QSharedMemory | None = None,
    surface: Callable[[], QWidget] | None = None,
) -> QLocalServer:
    """Start a ``QLocalServer`` that brings ``window`` to the foreground when
    a peer sends :data:`RAISE_MESSAGE` - or, given ``surface``, the window it
    names at that moment (Spec 30: the mini player when it is in use).
    Returns the server so callers can keep it alive for the application
    lifetime.

    PRECONDITION: only the SHM-lock holder reaches this function — the
    unconditional ``removeServer(SHARED_KEY)`` below would otherwise nuke
    a live peer's listening socket. L8-H3: enforce the precondition with
    an explicit ``lock`` parameter + assert rather than relying on caller
    discipline that an out-of-tree refactor could silently break."""
    assert lock is not None, (
        "start_raise_server: only the SHM-lock holder may listen on "
        "SHARED_KEY; pass the QSharedMemory lock returned by "
        "acquire_single_instance_lock() to enforce the precondition."
    )
    QLocalServer.removeServer(SHARED_KEY)
    server = QLocalServer()
    server.listen(SHARED_KEY)
    target = surface or (lambda: window)
    server.newConnection.connect(lambda: _accept_raise(server, target))
    return server


def _accept_raise(server: QLocalServer, target: Callable[[], QWidget]) -> None:
    sock = server.nextPendingConnection()
    if sock is None:
        return

    # The message can arrive in more than one read; judge it once the newline
    # lands, or once the peer has sent more than a raise message could be.
    buffer = bytearray()

    def on_ready_read() -> None:
        buffer.extend(sock.readAll().data())
        if b"\n" not in buffer and len(buffer) < len(RAISE_MESSAGE):
            return
        if buffer.strip() == RAISE_MESSAGE.strip():
            bring_to_front(target())
        sock.disconnectFromServer()

    sock.readyRead.connect(on_ready_read)
    sock.disconnected.connect(sock.deleteLater)


def _resolve_project_root() -> Path:
    """Return the project root that hosts the Albums/ folder and state.json.

    Priority order (Spec 10 §settings.json schema):

    1. Parent of ``albums_folder`` from ``$XDG_CONFIG_HOME/album-builder/settings.json``
       — the location the user configured. Used in production.
    2. The repository root if running from a source checkout (``pyproject.toml``
       sibling to the package OR ``ALBUM_BUILDER_DEV_MODE=1``) — the dev convention.
    3. ``~/Music/Album Builder`` for a copy the Windows installer or MSI put
       in place (Spec 24 §4.7, §4.8), whose shortcut starts it in its install
       folder.
    4. ``Path.cwd()`` with a stderr warning — last-resort fallback. Without this,
       an installed launcher inheriting the Plasma session CWD silently writes
       Albums/ + state.json into ``~/`` (L8-C1 from the 2026-04-30 indie-review).
    """
    configured = settings.read_albums_folder()
    if configured is not None:
        return configured.parent
    if _in_dev_mode():
        return Path(__file__).resolve().parent.parent.parent
    if updater.install_kind() in (updater.InstallKind.WINDOWS, updater.InstallKind.WINDOWS_MSI):
        return USER_MUSIC_DIR / "Album Builder"
    print(
        "album-builder: no albums_folder configured in settings.json; using "
        f"{Path.cwd()} for Albums/ and state.json. Set albums_folder in "
        f"{settings.settings_path()} to pin a stable project location.",
        file=sys.stderr,
    )
    return Path.cwd()


def _running_from_source_tree() -> bool:
    """Heuristic: a `pyproject.toml` sibling to the package's parent dir
    means we're running from the source checkout, not from an installed
    site-packages location. Used to gate the _DEV_TREE_TRACKS_DIR fallback
    so an installed user doesn't silently pick the developer's path."""
    candidate = Path(__file__).resolve().parent.parent.parent / "pyproject.toml"
    return candidate.exists()


def _in_dev_mode() -> bool:
    """Running from the dev tree: ``ALBUM_BUILDER_DEV_MODE=1`` or a source
    checkout. One test, so the Albums/ and Tracks/ fallbacks always agree."""
    return os.environ.get(DEV_MODE_ENV) == "1" or _running_from_source_tree()


def _resolve_tracks_dir() -> Path:
    """Pick the tracks folder the library should scan.

    Priority order (Spec 12 + Spec 01):
    1. ``tracks_folder`` from ``$XDG_CONFIG_HOME/album-builder/settings.json``
       — the value the user configured. Used in production.
    2. ``<dev tree>/Tracks`` if it exists AND we're running from the dev
       tree — convenience for running without a settings file. Gated so an
       installed user can never see the dev path. Trigger: either
       ``ALBUM_BUILDER_DEV_MODE`` is set or a ``pyproject.toml`` sits next
       to the running script.
    3. ``./Tracks`` relative to the CWD — last-resort fallback, dev mode
       only, so an installed user launched from any folder never scans it.
    4. ``~/Music`` — installed-user default; `Library.scan` returns an empty
       library if it doesn't exist, which is the right UX for a fresh install.
    """
    configured = settings.read_tracks_folder()
    if configured is not None:
        return configured
    dev_mode = _in_dev_mode()
    if dev_mode and _DEV_TREE_TRACKS_DIR.exists():
        print(
            f"album-builder: no settings.json found; using dev-tree path "
            f"{_DEV_TREE_TRACKS_DIR}. Configure {settings.settings_path()} to "
            f"point at your own tracks folder.",
            file=sys.stderr,
        )
        return _DEV_TREE_TRACKS_DIR
    cwd_tracks = Path.cwd() / "Tracks"
    if dev_mode and cwd_tracks.exists():
        return cwd_tracks
    return USER_MUSIC_DIR
