"""Spec 23 (AppImage distribution) - headless entry points and desktop entry.

Covers the unit-testable arg paths of INV-23-1/2/11 and the desktop-template half
of INV-23-6. The real-bundle checks (INV-23-1/2 against a built AppImage,
INV-23-4/5 against the extracted AppDir, and INV-23-6 against the bundled
`.desktop`) live in `.github/workflows/appimage.yml`, not here: a real AppImage
build is far too heavy for the unit suite (Spec 23 §7).
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

from album_builder import app as app_module
from album_builder.persistence import atomic_io
from album_builder.version import __version__

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DESKTOP_TEMPLATE = PROJECT_ROOT / "packaging" / "album-builder.desktop.in"


def _forbid_qapplication(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make constructing a QApplication fail the test.

    The headless flags must return before any QApplication is created (Spec 23
    Section 4.4); this is also what makes each test fail against pre-change
    `run()`, which constructed QApplication as its first statement.
    """

    def _boom(*_args: object, **_kwargs: object) -> None:
        raise AssertionError(
            "QApplication was constructed; the headless flag should have returned first"
        )

    monkeypatch.setattr(app_module, "QApplication", _boom)


def test_version_flag(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    # Spec: TC-23-01
    _forbid_qapplication(monkeypatch)
    monkeypatch.setattr(app_module.sys, "argv", ["album-builder", "--version"])
    assert app_module.run() == 0
    assert capsys.readouterr().out.strip() == __version__


def test_version_short_flag(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # Spec: TC-23-01
    _forbid_qapplication(monkeypatch)
    monkeypatch.setattr(app_module.sys, "argv", ["album-builder", "-V"])
    assert app_module.run() == 0
    assert capsys.readouterr().out.strip() == __version__


@pytest.mark.slow
def test_selftest(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    # Spec: TC-23-02
    _forbid_qapplication(monkeypatch)
    monkeypatch.setattr(app_module.sys, "argv", ["album-builder", "--selftest"])
    assert app_module.run() == 0
    assert "ok" in capsys.readouterr().out


def test_selftest_fails_when_save_fails(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # Spec: TC-23-04
    _forbid_qapplication(monkeypatch)

    def _fsync_dir_as_on_windows(_directory: Path) -> None:
        # MUSI-0379: the error that escaped the save on Windows.
        raise AttributeError("module 'os' has no attribute 'O_DIRECTORY'")

    monkeypatch.setattr(atomic_io, "_fsync_dir", _fsync_dir_as_on_windows)
    monkeypatch.setattr(app_module.sys, "argv", ["album-builder", "--selftest"])
    assert app_module.run() == 1
    assert "selftest: save failed" in capsys.readouterr().err


@pytest.mark.skipif(
    shutil.which("desktop-file-validate") is None,
    reason="desktop-file-validate not installed",
)
def test_desktop_valid(tmp_path: Path) -> None:
    # Spec: TC-23-03
    rendered = DESKTOP_TEMPLATE.read_text(encoding="utf-8").replace("@@LAUNCHER@@", "AppRun")
    desktop = tmp_path / "album-builder.desktop"
    desktop.write_text(rendered, encoding="utf-8")
    result = subprocess.run(
        ["desktop-file-validate", str(desktop)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_python_base_follows_the_minor_not_a_pinned_patch() -> None:
    # Spec: INV-23-10 (MUSI-0387). niess/python-appimage's `python3.13` tag
    # REPLACES its asset on every CPython bug-fix release, so a file name pinned
    # to one patch (python3.13.15-...) 404s the day upstream moves on. That broke
    # the v0.8.0 and v0.9.4 AppImage builds. The script must look the current
    # asset up under the pinned tag instead of naming a patch.
    import re

    script = (PROJECT_ROOT / "packaging" / "build-appimage.sh").read_text(encoding="utf-8")
    code = "\n".join(line for line in script.splitlines() if not line.lstrip().startswith("#"))
    assert 'PYTHON_APPIMAGE_TAG="python3.13"' in code
    assert not re.search(r"python3\.13\.\d+-cp313", code), "a patch-level asset is pinned"
    assert "api.github.com/repos/niess/python-appimage/releases/tags/" in code


def test_release_upload_includes_the_zsync_file() -> None:
    # Spec: TC-28-12. Outside AppImage updaters read the .zsync file the
    # update information names, so the release must publish it with the
    # AppImage. The readelf half runs in appimage.yml on the real build.
    import yaml

    workflow = yaml.safe_load(
        (PROJECT_ROOT / ".github" / "workflows" / "appimage.yml").read_text(encoding="utf-8")
    )
    upload = next(
        s for s in workflow["jobs"]["appimage"]["steps"]
        if "action-gh-release" in s.get("uses", "")
    )
    files = upload["with"]["files"].split()
    assert "dist/AlbumBuilder-*-x86_64.AppImage.zsync" in files
    assert "dist/AlbumBuilder-*-x86_64.AppImage" in files
    script = (PROJECT_ROOT / "packaging" / "build-appimage.sh").read_text(encoding="utf-8")
    assert '-u "$UPDATE_INFO"' in script
    assert (
        'UPDATE_INFO="gh-releases-zsync|milnet01|album-builder|latest|'
        'AlbumBuilder-*x86_64.AppImage.zsync"'
    ) in script


def test_bundles_the_video_libraries_qt_multimedia_links() -> None:
    # Spec: INV-23-1. libQt6Multimedia links libva, which a clean desktop may
    # lack; the v1.3.0 AppImage could not start there. libdrm must stay the
    # host's, or its graphics driver breaks.
    script = (PROJECT_ROOT / "packaging" / "build-appimage.sh").read_text(encoding="utf-8")
    assert 'qt_va_required="libva.so.2 libva-drm.so.2"' in script
    assert "$qt_glib_required $qt_va_required; do" in script
    assert "|libdrm.so.*) continue" in script


def test_bundled_fonts_draw_every_icon(tmp_path: Path) -> None:
    # Spec: INV-23-2 (MUSI-0428). DejaVu Sans alone lacks most button icons, so
    # they showed as empty boxes. Runs the build script's own icon check on a
    # folder with DejaVu Sans only: it must refuse.
    import sys

    font_file = subprocess.run(
        ["fc-match", "-f", "%{file}", "DejaVu Sans"], capture_output=True, text=True, check=False
    ).stdout if shutil.which("fc-match") else ""
    if Path(font_file).name != "DejaVuSans.ttf":
        pytest.skip("DejaVu Sans is not installed")
    shutil.copy(font_file, tmp_path)
    script = (PROJECT_ROOT / "packaging" / "build-appimage.sh").read_text(encoding="utf-8")
    assert "fonts-dejavu-core fonts-symbola" in script
    assert "ancient-scripts/Symbola_hint.ttf" in script
    check = script.split("<<'ICONS'\n")[1].split("\nICONS\n")[0]
    result = subprocess.run(
        [sys.executable, "-", str(tmp_path)], input=check,
        capture_output=True, text=True, check=False,
        env={"PYTHONPATH": str(PROJECT_ROOT / "src")},
    )
    assert result.returncode == 1
    assert "SHUFFLE" in result.stderr and "PLAY," not in result.stderr


def _build_script_block(name: str) -> str:
    script = (PROJECT_ROOT / "packaging" / "build-appimage.sh").read_text(encoding="utf-8")
    return script.split(f"<<'{name}'\n")[1].split(f"\n{name}\n")[0] + "\n"


def test_font_config_adds_the_computers_fonts(tmp_path: Path) -> None:
    # Spec: INV-23-2 (MUSI-0430). The bundled fonts have no Chinese, Japanese,
    # Korean or Thai, so those showed as boxes until the computer's own fonts
    # were added. The bundled DejaVu Sans must still win for everything it draws.
    if not (shutil.which("fc-match") and shutil.which("fc-list")):
        pytest.skip("fontconfig tools are not installed")
    dejavu = Path(subprocess.run(
        ["fc-match", "-f", "%{file}", "DejaVu Sans"], capture_output=True, text=True, check=True
    ).stdout)
    if dejavu.name != "DejaVuSans.ttf":
        pytest.skip("DejaVu Sans is not installed")
    bundled = tmp_path / "app" / "usr" / "share" / "fonts"
    own = tmp_path / "data" / "fonts"
    for folder in (bundled, own):
        folder.mkdir(parents=True)
        shutil.copy(dejavu, folder)
    config = _build_script_block("FONTS")
    for folder in ("/usr/share/fonts", "/usr/local/share/fonts", "~/.fonts"):
        assert f"<dir>{folder}</dir>" in config
    config = config.replace("@APPDIR@", str(tmp_path / "app"))
    config = config.replace("@CACHE@", str(tmp_path / "cache"))
    (tmp_path / "fonts.conf").write_text(config, encoding="utf-8")

    def fontconfig(*command: str) -> str:
        return subprocess.run(
            command, capture_output=True, text=True, check=True,
            env={
                "PATH": os.environ["PATH"],
                "HOME": str(tmp_path),
                "XDG_DATA_HOME": str(tmp_path / "data"),
                "FONTCONFIG_FILE": str(tmp_path / "fonts.conf"),
            },
        ).stdout

    assert str(own) in fontconfig("fc-list", ":", "file")
    for family in ("sans-serif", "Noto Sans", "Cantarell"):
        assert fontconfig("fc-match", "-f", "%{family[0]}", family) == "DejaVu Sans"
    # Old bitmap fonts draw Thai badly, and colour emoji would replace the icons.
    assert fontconfig("fc-list", ":scalable=false", "file") == ""
    assert fontconfig("fc-list", ":color=true", "file") == ""


def test_icon_font_leaves_chinese_and_japanese_to_real_fonts(tmp_path: Path) -> None:
    # Spec: INV-23-2 (MUSI-0430). Symbola draws two common characters, so a title
    # mixed two fonts. Runs the build script's own trim on a tiny font.
    import sys

    from fontTools.fontBuilder import FontBuilder
    from fontTools.ttLib import TTFont
    from fontTools.ttLib.tables._g_l_y_f import Glyph

    chars = {0x306E: "no", 0x4E2D: "middle", 0x1F500: "shuffle"}
    names = [".notdef", *chars.values()]
    builder = FontBuilder(1000, isTTF=True)
    builder.setupGlyphOrder(names)
    builder.setupCharacterMap(chars)
    builder.setupGlyf({name: Glyph() for name in names})
    builder.setupHorizontalMetrics({name: (500, 0) for name in names})
    builder.setupHorizontalHeader()
    builder.setupPost()
    font_file = tmp_path / "Symbola_hint.ttf"
    builder.save(font_file)
    subprocess.run(
        [sys.executable, "-", str(font_file)], input=_build_script_block("TRIM"),
        text=True, check=True,
    )
    assert set(TTFont(font_file).getBestCmap()) == {0x1F500}


def test_bundles_a_pinned_harfbuzz_with_its_subset_library() -> None:
    # Spec: INV-23-2, INV-23-10 (MUSI-0431). Without libharfbuzz-subset a PDF
    # with Chinese text took about 14 s. ubuntu:22.04 has no such package, so the
    # script builds a pinned HarfBuzz and must stop if the library is missing.
    import re

    import yaml

    script = (PROJECT_ROOT / "packaging" / "build-appimage.sh").read_text(encoding="utf-8")
    assert re.search(r'^HARFBUZZ_VERSION="\d+\.\d+\.\d+"', script, re.M)
    assert re.search(r'^HARFBUZZ_SHA256="[0-9a-f]{64}"', script, re.M)
    assert "sha256sum -c" in script
    required = re.search(r'^weasy_libs_required="([^"]*)"', script, re.M)
    assert required and "libharfbuzz-subset.so.0" in required.group(1)
    workflow = yaml.safe_load(
        (PROJECT_ROOT / ".github" / "workflows" / "appimage.yml").read_text(encoding="utf-8")
    )
    verify = next(
        s for s in workflow["jobs"]["appimage"]["steps"]
        if s.get("name", "").startswith("Verify the extracted bundle")
    )
    assert "libharfbuzz-subset.so.0" in verify["run"].split("for so in")[1].split("; do")[0]


def test_apprun_ignores_the_users_own_python_packages(tmp_path: Path) -> None:
    # Spec: Spec 23 Section 4.3 (MUSI-0432). A package in the home folder, on
    # PYTHONPATH or in the current folder replaced the bundled one. Runs the build
    # script's own AppRun on a stand-in bundle that holds its own `helper`.
    import sys
    import venv

    appdir, planted = tmp_path / "app", tmp_path / "planted"
    bundle = appdir / "opt" / "python3"
    venv.create(bundle, symlinks=True)
    packages = next(bundle.glob("lib/python3.*/site-packages"))
    (packages / "helper.py").write_text("ORIGIN = 'bundled'\n", encoding="utf-8")
    (packages / "album_builder").mkdir()
    (packages / "album_builder" / "__main__.py").write_text(
        "import sys, helper\nprint(helper.ORIGIN, sys.flags.no_user_site, *sys.argv[1:])\n",
        encoding="utf-8",
    )
    planted.mkdir()
    (planted / "helper.py").write_text("ORIGIN = 'planted'\n", encoding="utf-8")
    (appdir / "etc" / "fonts").mkdir(parents=True)
    (appdir / "etc" / "fonts" / "fonts.conf").write_text("", encoding="utf-8")
    apprun = appdir / "AppRun"
    apprun.write_text(_build_script_block("APPRUN"), encoding="utf-8")
    apprun.chmod(0o755)
    env = {"PATH": os.environ["PATH"], "HOME": str(tmp_path), "TMPDIR": str(tmp_path)}
    # One way in at a time, so each is shown to be shut.
    for cwd, extra in ((planted, {}), (tmp_path, {"PYTHONPATH": str(planted)})):
        result = subprocess.run(
            [str(apprun), "--version"], cwd=cwd, env=env | extra,
            capture_output=True, text=True, check=False,
        )
        assert result.stdout.split() == ["bundled", "1", "--version"], (sys.version, result)
