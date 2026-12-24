"""TC-07-21 - quitting while lyrics are being timed (Spec 07)."""

from __future__ import annotations

import os
import subprocess
import sys

SCRIPT = """
import sys, time
from pathlib import Path
from PyQt6.QtCore import QCoreApplication
from album_builder import app
from album_builder.domain.track import Track
from album_builder.persistence.settings import AlignmentSettings
from album_builder.services import alignment_worker
from album_builder.services.alignment_service import AlignmentService
import threading

inside = threading.Event()

class SlowWhisper:
    def load_model(self, *args, **kwargs):
        inside.set()
        time.sleep(60)

alignment_worker._load_whisperx = SlowWhisper
qt = QCoreApplication([])
service = AlignmentService(AlignmentSettings())
for name in ("one.mp3", "two.mp3"):
    service._waiting.append((Path(name), "words"))
service._start_worker(*service._waiting.popleft())
assert inside.wait(20)
service.shutdown(wait_ms=50)
assert service.thread_running() and not service._waiting
sys.exit(app._end(3, busy=service.thread_running()))
"""


def test_the_app_ends_at_once_with_its_own_exit_code(tmp_path) -> None:
    # Spec: TC-07-21. Destroying the running thread aborted the process.
    done = subprocess.run(
        [sys.executable, "-c", SCRIPT], cwd=tmp_path, capture_output=True, text=True, timeout=50,
        env={**os.environ, "PYTHONPATH": os.pathsep.join(sys.path)},
    )
    assert done.returncode == 3, done.stderr
