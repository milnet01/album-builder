"""Audio playback service - Spec 06.

Wraps QMediaPlayer + QAudioOutput. Emits domain-shaped signals (seconds as
float, normalised PlayerState enum) so widgets don't have to touch Qt's
two separate playback-state enums or the millisecond unit.
"""

from __future__ import annotations

import logging
import os
import time
from enum import Enum, auto
from pathlib import Path

from PyQt6.QtCore import QObject, QUrl, pyqtSignal
from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer

from album_builder.i18n import tr

logger = logging.getLogger(__name__)

# Window for de-duplicating identical error emits. Qt 6.11 backends can
# double-fire errorOccurred with the same (code, message) pair on the
# same underlying failure; collapsing the duplicate within 50 ms keeps
# a genuine second error (different code/message, or same one >50 ms
# later) surfacing to the toast layer. (Indie-review L3-M3.)
_ERROR_DEDUPE_WINDOW_S = 0.05

# Spec 26 §4.2: a saved resume point this close to the end restarts the song,
# so a nearly finished song does not resume and end at once.
_RESUME_END_MARGIN_S = 5.0

# Media statuses at which the backend keeps a setPosition (Spec 26 §6).
_LOADED_STATUSES = (
    QMediaPlayer.MediaStatus.LoadedMedia,
    QMediaPlayer.MediaStatus.BufferingMedia,
    QMediaPlayer.MediaStatus.BufferedMedia,
)


def _noop(*_args: object) -> None:
    pass


def _prime_notify_override_check(output: QAudioOutput) -> None:
    """Make PyQt decide now, on this thread, that `output` has no Python
    connectNotify / disconnectNotify (MUSI-0388).

    The first time Qt calls either on a PyQt-created object, PyQt takes the
    GIL to look for a Python override, then caches "none" for that object.
    QtMultimedia's backend can make that first call on its own thread while
    tearing down, holding Qt's connection lock - and if the main thread is
    inside QMediaPlayer.stop() at that moment, it holds the GIL and waits for
    that lock: a deadlock (caught by the test hang watchdog). One connect and
    disconnect here runs both checks while taking the GIL is safe.
    """
    output.volumeChanged.connect(_noop)
    output.volumeChanged.disconnect(_noop)


class PlayerState(Enum):
    STOPPED = auto()
    PLAYING = auto()
    PAUSED = auto()
    ERROR = auto()


class Player(QObject):
    """Single-instance audio playback coordinator.

    Signals are declared with ``pyqtSignal(payload_type)`` and the trailing
    ``# Type:`` comment documents the payload semantics for IDE and review
    use - same idiom as ``AlbumStore`` (Phase 2).
    """

    # Spec 06 §Outputs.
    position_changed = pyqtSignal(float)     # Type: seconds
    duration_changed = pyqtSignal(float)     # Type: seconds
    state_changed = pyqtSignal(object)       # Type: PlayerState
    error = pyqtSignal(str)                  # Type: human-readable message
    buffering_changed = pyqtSignal(bool)     # Type: True on BufferingMedia
    # Natural end-of-track pulse (L3-H2). STOPPED alone is ambiguous —
    # consumers needing to distinguish user-stop from end-of-media
    # subscribe here.
    ended = pyqtSignal()
    # Spec 18: the state owner announces its own volume/mute change so a
    # second TransportBar stays coherent (two live surfaces on one Player).
    volume_changed = pyqtSignal(int)         # Type: clamped 0-100 percent
    muted_changed = pyqtSignal(bool)         # Type: new mute state
    # Spec 20: discontinuous-jump pulse (a user scrub, not natural progress),
    # carrying the clamped landing position in seconds. Its sole Phase G
    # consumer is the MPRIS `Seeked` relay; distinct from the continuous
    # `position_changed` (which MPRIS clients poll, not react to).
    seeked = pyqtSignal(float)               # Type: seconds (clamped landing)
    # Spec 29: every set_source call, the same path included, so a repeat-one
    # replay starts a new listen. None for a clear.
    source_changed = pyqtSignal(object)      # Type: Path | None

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._player = QMediaPlayer(self)
        self._output = QAudioOutput(self)
        _prime_notify_override_check(self._output)
        self._player.setAudioOutput(self._output)
        self._source: Path | None = None
        # Last value sent on buffering_changed, so it emits only on a flip.
        self._buffering = False
        self._duration_seconds = 0.0
        # Spec 26 resume point: where the first play of this source starts.
        # None once play has started with the media loaded, or with no source.
        self._resume: float | None = None
        # True when seek() moved the point; such a point skips the near-end
        # restart rule (the user chose it).
        self._resume_seeked = False
        # True once the duration reported belongs to the current source, so
        # the near-end rule never judges a point against the previous song.
        self._duration_known = False
        self._state = PlayerState.STOPPED
        # Spec 21: user volume (0-100) is the source of truth; the applied
        # QAudioOutput level is the composite user_volume/100 * replaygain_factor.
        # _user_volume inits to 100 (the QAudioOutput default) so the first
        # set_volume(audio.volume) at construction applies.
        self._user_volume = 100
        self._replaygain_factor = 1.0
        # Track whether we've seen the first decode error this session so
        # the codec-missing dialog only surfaces once (Spec 06 TC-06-07).
        self._codec_dialog_shown = False
        # Last (error_code, message) emitted, for the L3-M3 dedupe window.
        self._last_error: tuple[object, str] | None = None
        self._last_error_t = 0.0

        self._player.positionChanged.connect(self._on_position_changed)
        self._player.durationChanged.connect(self._on_duration_changed)
        self._player.playbackStateChanged.connect(self._on_playback_state)
        self._player.mediaStatusChanged.connect(self._on_media_status)
        self._player.errorOccurred.connect(self._on_error)

    # ---- Public API -------------------------------------------------

    def set_source(self, path: Path | None, *, start_seconds: float = 0.0) -> None:
        """Load `path` as the active source, or clear if `None` (L3-M1).

        Qt's spelling for "clear the source" is `setSource(QUrl())`; we
        forward that here so callers don't have to know the QtMultimedia
        idiom. Passing None used to raise `TypeError` from `Path(None)` —
        a footgun for any controller pattern that nulls the source on
        track-clear.

        Spec 26: a path holds a resume point at `start_seconds` (0.0 by
        default); the first play of this source starts there."""
        self._source = Path(path) if path is not None else None
        self._resume = max(0.0, float(start_seconds)) if path is not None else None
        self._resume_seeked = False
        self._duration_known = False
        # Reset error state: a fresh source is the controller's signal
        # that the previous failure has been acknowledged.
        if self._state == PlayerState.ERROR:
            self._state = PlayerState.STOPPED
            self.state_changed.emit(self._state)
        # Stop before swap so the previous track's playbackState transitions
        # cleanly to Stopped instead of fighting the loader.
        self._player.stop()
        if self._source is None:
            self._player.setSource(QUrl())
        else:
            self._player.setSource(QUrl.fromLocalFile(str(self._source)))
        self.source_changed.emit(self._source)

    def source(self) -> Path | None:
        return self._source

    def resume_point(self) -> float | None:
        """The held resume point in seconds, or None (Spec 26 §4.2)."""
        if self._resume is None:
            return None
        if (
            not self._resume_seeked
            and self._duration_known
            and self._duration_seconds > 0
            and self._resume > self._duration_seconds - _RESUME_END_MARGIN_S
        ):
            return 0.0
        return self._resume

    def play(self) -> None:
        # Spec 26 §6: apply the resume point again here in case the backend
        # dropped the one set at LoadedMedia.
        self._apply_resume_point()
        self._player.play()

    def pause(self) -> None:
        self._player.pause()

    def toggle(self) -> None:
        if self._state == PlayerState.PLAYING:
            self.pause()
        else:
            self.play()

    def stop(self) -> None:
        self._player.stop()

    def seek(self, seconds: float) -> None:
        """Seek to `seconds`, clamping to `[0, duration - 1.0]`.

        The 1-second tail margin keeps drag-scrubbing past the end from
        firing EndOfMedia + auto-stop in the middle of a user gesture.
        Side effect: tracks shorter than 1.0s clamp the upper bound to a
        negative number, which `max(0.0, ...)` then floors at 0 — for very
        short tracks every seek lands at the start. Tier 3 (L3-M2) judged
        this acceptable because real album tracks are seconds at minimum;
        the interactive scrubbing UX is what this method optimises for."""
        if self._duration_seconds > 0:
            seconds = min(seconds, self._duration_seconds - 1.0)
        seconds = max(0.0, seconds)
        if self._resume is not None:
            # Spec 26: a seek before the first play moves the resume point.
            self._resume = seconds
            self._resume_seeked = True
        self._player.setPosition(int(seconds * 1000))
        # Spec 20: pulse the clamped landing so the MPRIS Seeked signal fires
        # on discontinuous jumps. Emitted unconditionally on a seek() call
        # (including a no-op re-seek) - harmless because seek() is only called
        # on discrete user gestures, never continuously.
        self.seeked.emit(seconds)

    def position(self) -> float:
        # Spec 26: before the first play the resume point is the position, even
        # while the backend still reports 0 during loading.
        point = self.resume_point()
        if point is not None:
            return point
        return self._player.position() / 1000.0

    def duration(self) -> float:
        return self._duration_seconds

    def state(self) -> PlayerState:
        return self._state

    def _set_state_for_test(self, state: PlayerState) -> None:
        """Test-only seam: pin the reported state without driving real Qt
        playback. A real QMediaPlayer transitions asynchronously and may not
        reach PLAYING within a test's event-loop window; tests that exercise
        dispatch logic keyed on `state()` use this to set the reported state
        deterministically. It mirrors the old direct `_state` writes those
        tests used, but as a single named chokepoint so a rename of the
        private field can't silently invalidate them. Production never calls
        this; no signal is emitted (the direct writes it replaces emitted none
        either)."""
        self._state = state

    def _set_duration_for_test(self, seconds: float) -> None:
        """Test-only seam: pin the reported duration without a real decode.
        A real QMediaPlayer reports duration asynchronously (durationChanged
        fires after set_source), so a test that needs seek()'s upper clamp
        (`seconds > dur - 1.0`, Spec 20 TC-20-04) exercised deterministically
        sets it here rather than poking the private field. Parallels
        `_set_state_for_test`; production never calls it; emits no signal."""
        self._duration_seconds = float(seconds)
        self._duration_known = True

    def _apply_resume_point(self) -> None:
        """Hand a held, non-zero resume point to the backend; it keeps a
        setPosition only once the media has loaded (Spec 26 §6)."""
        point = self.resume_point()
        if point and self._player.mediaStatus() in _LOADED_STATUSES:
            self._player.setPosition(int(point * 1000))

    def _drop_resume_point_if_started(self) -> None:
        """Spec 26: the point is spent once play has started on loaded media,
        not at the play() call."""
        if (
            self._resume is not None
            and self._state == PlayerState.PLAYING
            and self._player.mediaStatus() in _LOADED_STATUSES
        ):
            self._resume = None
            self._resume_seeked = False

    def set_volume(self, vol: int) -> None:
        # Spec 18 INV-18-1 / Spec 21: the two volume sliders echo back into
        # set_volume; the guard's early-return relies on self.volume() (== the
        # user volume) already reflecting v on the re-entrant call, else the guard
        # misses and re-emits (infinite loop). Load-bearing order: assign
        # _user_volume BEFORE the emit (the guard hinges on it, not on _output).
        # Emit on real change only.
        v = max(0, min(100, int(vol)))
        if v == self.volume():
            return
        self._user_volume = v
        self._apply_output_volume()
        self.volume_changed.emit(v)

    def volume(self) -> int:
        # Spec 21: the USER volume, not a read-back of the output level (which
        # folds in the ReplayGain factor). This is what the sliders, the Spec 18
        # volume_changed payload, and the MPRIS Volume property all read.
        return self._user_volume

    def set_replaygain_factor(self, factor: float) -> None:
        # Spec 21: multiply an internal loudness-normalization factor into the
        # output level. Emits NO volume_changed (INV-21-2) - the user volume is
        # unchanged; only the internal scaling is, so the slider must not move.
        f = float(factor)
        if f == self._replaygain_factor:
            return
        self._replaygain_factor = f
        self._apply_output_volume()

    def _apply_output_volume(self) -> None:
        # Spec 21 INV-21-3: composite clamped to [0,1] in-app so no >1.0 level
        # reaches the device (no clipping); attenuation always fully applies.
        composite = self._user_volume / 100.0 * self._replaygain_factor
        self._output.setVolume(max(0.0, min(1.0, composite)))

    def set_muted(self, m: bool) -> None:
        # Change-guarded for idempotency only: the subscriber (_sync_mute_glyph)
        # re-reads muted() and never re-invokes set_muted, so there is no echo
        # to break; apply before emit for consistency with set_volume.
        m = bool(m)
        if m == self.muted():
            return
        self._output.setMuted(m)
        self.muted_changed.emit(m)

    def muted(self) -> bool:
        return self._output.isMuted()

    def codec_dialog_shown(self) -> bool:
        return self._codec_dialog_shown

    def mark_codec_dialog_shown(self) -> None:
        self._codec_dialog_shown = True

    # ---- Qt signal handlers -----------------------------------------

    def _on_position_changed(self, ms: int) -> None:
        self.position_changed.emit(ms / 1000.0)

    def _on_duration_changed(self, ms: int) -> None:
        self._duration_seconds = ms / 1000.0
        if ms > 0:
            self._duration_known = True
        self.duration_changed.emit(self._duration_seconds)

    def _on_playback_state(self, qstate: QMediaPlayer.PlaybackState) -> None:
        # Map Qt's PlaybackState -> our PlayerState. Don't override an ERROR
        # state with a STOPPED transition that follows naturally from the
        # error path; the controller is the only place that clears errors
        # (by calling set_source again).
        prior = self._state
        match qstate:
            case QMediaPlayer.PlaybackState.PlayingState:
                self._state = PlayerState.PLAYING
            case QMediaPlayer.PlaybackState.PausedState:
                self._state = PlayerState.PAUSED
            case QMediaPlayer.PlaybackState.StoppedState:
                if prior != PlayerState.ERROR:
                    self._state = PlayerState.STOPPED
            case _:
                # Forward-compat: a future Qt version that adds a new
                # PlaybackState (e.g. BufferingState) shouldn't silently
                # drop into a wrong _state. Hold prior; the buffering /
                # error pulse comes via _on_media_status / _on_error.
                pass
        self._drop_resume_point_if_started()
        if self._state != prior:
            self.state_changed.emit(self._state)

    def _on_media_status(self, status: QMediaPlayer.MediaStatus) -> None:
        is_buffering = status == QMediaPlayer.MediaStatus.BufferingMedia
        if is_buffering != self._buffering:
            self._buffering = is_buffering
            self.buffering_changed.emit(is_buffering)

        if status == QMediaPlayer.MediaStatus.LoadedMedia:
            # Spec 26 §4.2: the backend's positionChanged moves the scrubber
            # and lyrics line to where play will start.
            self._apply_resume_point()
        self._drop_resume_point_if_started()

        # Qt 6.11's FFmpeg backend frequently delivers "decoder cannot open
        # this file" via InvalidMedia without a corresponding errorOccurred,
        # so a corrupt MP3 produced silence: no toast, no dialog, no ERROR
        # state — user clicked play and nothing happened. Translate it into
        # the same ERROR + error.emit path as a real errorOccurred, with a
        # synthetic decode-failure message naming the source file. L3-H1.
        if status == QMediaPlayer.MediaStatus.InvalidMedia:
            prior = self._state
            self._state = PlayerState.ERROR
            path_str = str(self._source) if self._source else "<no source>"
            logger.warning("Player invalid media: Could not decode %s", path_str)
            # Already ERROR means errorOccurred reported this source's
            # failure first (a missing file fires both); a second toast
            # for the same failure is noise. MUSI-0397.
            if prior != PlayerState.ERROR:
                self._emit_error(
                    QMediaPlayer.Error.FormatError,
                    tr("Could not decode {path}", path=path_str),
                )
            if self._state != prior:
                self.state_changed.emit(self._state)

        # L3-H2: surface natural end-of-track as a separate signal so
        # downstream consumers (lyrics tracker, autoplay UX) can tell it
        # apart from a user-stop. The state transition itself comes via
        # _on_playback_state -> StoppedState; ended is the orthogonal pulse.
        if status == QMediaPlayer.MediaStatus.EndOfMedia:
            self.ended.emit()

    def _on_error(self, error: QMediaPlayer.Error, message: str) -> None:
        if error == QMediaPlayer.Error.NoError:
            return
        prior = self._state
        self._state = PlayerState.ERROR
        msg = message or str(error)
        logger.warning("Player error: %s (%s)", msg, error)
        # Qt's message for a missing file ("Could not open file") names no
        # path; Spec 06 §Errors promises one that does. MUSI-0397.
        # os.path, not Path.exists: that raises when a network drive has dropped.
        if self._source is not None and not os.path.exists(self._source):
            msg = tr("Track file not found: {path}", path=str(self._source))
        self._emit_error(error, msg)
        if self._state != prior:
            self.state_changed.emit(self._state)

    def _emit_error(self, error_code: object, message: str) -> None:
        """Emit `error` with a (code, message) dedupe window so a backend
        that double-fires errorOccurred doesn't double-toast (L3-M3)."""
        now = time.monotonic()
        signature = (error_code, message)
        if (
            self._last_error == signature
            and (now - self._last_error_t) < _ERROR_DEDUPE_WINDOW_S
        ):
            return
        self._last_error = signature
        self._last_error_t = now
        self.error.emit(message)
