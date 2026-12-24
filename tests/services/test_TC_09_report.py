"""TC-09-* — Spec 09 Approval & Report tests.

Covers the Jinja2 + WeasyPrint render pipeline, atomic-pair semantics,
three-state composer column, version-string fallback, and lyrics caps.
WeasyPrint is real (no mock) so each test costs ~1 s; the full file
should run under 10 s on warm imports.
"""

from __future__ import annotations

import io
import re
import shutil
import subprocess
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from album_builder.services import report as report_module
from album_builder.services.report import (
    LYRICS_BODY_CAP_BYTES,
    _normalise_cover,
    _resolve_columns,
    _truncate_lyrics,
    render_html,
    render_pdf_from_html,
    render_report,
    version_string,
)


def _make_track(path, *, title="T", artist="A", composer=None, comment=None,
                lyrics_text=None, cover_data=None, cover_mime=None,
                duration_seconds=120.0, is_missing=False):
    return SimpleNamespace(
        path=path, title=title, artist=artist, album_artist=artist,
        composer=composer, comment=comment, lyrics_text=lyrics_text,
        cover_data=cover_data, cover_mime=cover_mime,
        duration_seconds=duration_seconds, is_missing=is_missing,
    )


class _FakeLibrary:
    def __init__(self, tracks):
        self._tracks = {Path(p): t for p, t in tracks.items()}

    def find(self, path):
        return self._tracks.get(Path(path))


def _make_album(track_paths, *, name="Memoirs of a Sinner", target_count=None,
                cover_override=None):
    tc = target_count if target_count is not None else max(1, len(track_paths))
    return SimpleNamespace(
        name=name,
        target_count=tc,
        track_paths=[str(p) for p in track_paths],
        cover_override=cover_override,
    )


def _seed_paths(tmp_path, n):
    out = []
    for i in range(n):
        p = tmp_path / f"src_{i}.mpeg"
        p.write_bytes(b"X" * 128)
        out.append(p)
    return out


# --- TC-09-01 minimal render exercises the full template ---


def test_TC_09_01_render_html_contains_every_field(tmp_path):
    # Spec: TC-09-01
    paths = _seed_paths(tmp_path, 2)
    library = _FakeLibrary({
        paths[0]: _make_track(paths[0], title="memoirs intro", composer="Charl Jordaan",
                               comment="Copyright 2026 CJ", lyrics_text="walking the line"),
        paths[1]: _make_track(paths[1], title="something more (calm)", composer="Charl Jordaan",
                               lyrics_text=None),
    })
    album = _make_album(paths, target_count=2)
    html = render_html(album, library, today=date(2026, 4, 30))
    assert "Memoirs of a Sinner" in html
    assert "memoirs intro" in html
    assert "something more (calm)" in html
    assert "All tracks composed by Charl Jordaan" in html
    assert "Copyright 2026 CJ" in html
    assert "walking the line" in html
    assert "No lyrics provided" in html  # second track empty
    assert "30 April 2026" in html
    assert "2 of 2 tracks" in html


# --- TC-09-02 version_string + ImportError fallback ---


def test_TC_09_02_version_string_normal():
    # Spec: TC-09-02 — version comes from the package
    v = version_string()
    assert v and v != "unknown"
    # PEP 440 prefix: at least two numeric components ("0.6", "1.10.2") —
    # tightens the loose `v != "unknown"` assertion against garbage strings.
    assert re.match(r"^\d+\.\d+", v), f"version not PEP-440-like: {v!r}"


def test_TC_09_02_version_string_import_error_falls_back():
    # Spec: TC-09-02 — ImportError path returns "unknown"
    import builtins
    real_import = builtins.__import__

    def fake(name, *a, **kw):
        if name == "album_builder.version":
            raise ImportError("simulated")
        return real_import(name, *a, **kw)

    with patch.object(builtins, "__import__", fake):
        # Force re-import inside version_string (not pre-imported by module body)
        assert version_string() == "unknown"


# --- TC-09-05 approve produces three artefacts non-zero size ---


@pytest.mark.slow
def test_TC_09_05_render_report_writes_pair(tmp_path):
    # Spec: TC-09-05 — both files exist and are non-zero
    paths = _seed_paths(tmp_path, 1)
    library = _FakeLibrary({paths[0]: _make_track(paths[0], title="solo")})
    album = _make_album(paths, target_count=1)
    reports = tmp_path / "reports"
    html, pdf = render_report(album, library, reports_dir=reports, today=date(2026, 4, 30))
    assert html.exists() and html.stat().st_size > 0
    assert pdf.exists() and pdf.stat().st_size > 0
    assert html.suffix == ".html"
    assert pdf.suffix == ".pdf"


# --- TC-09-06 three-state composer column ---


def test_TC_09_06_composer_all_share():
    # Spec: TC-09-06 — all share → drop column + above-table line
    tracks = [{"composer": "C"}, {"composer": "C"}, {"composer": "C"},
              {"artist": None, "composer": "C"}]
    cols = _resolve_columns(tracks)
    assert cols["show_composer"] is False
    assert cols["all_composer"] == "C"


def test_TC_09_06_composer_mixed():
    # Spec: TC-09-06 — some have, some don't → keep column, em-dash for missing
    tracks = [{"composer": "C"}, {"composer": None}, {"composer": "C"}]
    cols = _resolve_columns(tracks)
    assert cols["show_composer"] is True
    assert cols["all_composer"] is None


def test_TC_09_06_composer_none():
    # Spec: TC-09-06 — none have → drop column + no above-table line
    tracks = [{"composer": None}, {"composer": None}]
    cols = _resolve_columns(tracks)
    assert cols["show_composer"] is False
    assert cols["all_composer"] is None


# --- TC-09-08 cover resize threshold ---


def test_TC_09_08_small_cover_passes_through():
    # Spec: TC-09-08 — small + within dimensions → unchanged
    try:
        from PIL import Image
    except ImportError:
        pytest.skip("Pillow not installed")
    buf = io.BytesIO()
    Image.new("RGB", (300, 300), color="red").save(buf, format="JPEG")
    raw = buf.getvalue()
    out = _normalise_cover(raw)
    assert out == raw  # unchanged


def test_TC_09_08_oversize_dimensions_resized():
    # Spec: TC-09-08 — > 800x800 triggers resize regardless of file size
    try:
        from PIL import Image
    except ImportError:
        pytest.skip("Pillow not installed")
    buf = io.BytesIO()
    Image.new("RGB", (1200, 1200), color="blue").save(buf, format="JPEG")
    raw = buf.getvalue()
    out = _normalise_cover(raw)
    assert out != raw
    with Image.open(io.BytesIO(out)) as im:
        assert max(im.size) <= 800


# --- TC-09-09 + TC-09-09a + TC-09-09b lyrics rendering ---


def test_TC_09_09_no_lyrics_placeholder(tmp_path):
    # Spec: TC-09-09 — empty lyrics → "No lyrics provided"
    paths = _seed_paths(tmp_path, 1)
    library = _FakeLibrary({paths[0]: _make_track(paths[0], lyrics_text=None)})
    album = _make_album(paths)
    html = render_html(album, library, today=date(2026, 4, 30))
    assert "No lyrics provided" in html


def test_TC_09_09a_full_lyrics_rendered(tmp_path):
    # Spec: TC-09-09a — full lyrics body appears verbatim
    body = "verse one\nverse two\nverse three"
    paths = _seed_paths(tmp_path, 1)
    library = _FakeLibrary({paths[0]: _make_track(paths[0], lyrics_text=body)})
    album = _make_album(paths)
    html = render_html(album, library, today=date(2026, 4, 30))
    assert "verse one" in html
    assert "verse three" in html


def test_TC_09_09b_truncates_oversize_lyrics():
    # Spec: TC-09-09b — > 32 KB capped + suffix
    body = "x" * (LYRICS_BODY_CAP_BYTES + 100)
    out, truncated = _truncate_lyrics(body)
    assert truncated is True
    assert "(... truncated)" in out
    assert len(out.encode("utf-8")) <= LYRICS_BODY_CAP_BYTES + len("\n(... truncated)") + 4


def test_TC_09_09b_under_cap_passes_through():
    # Spec: TC-09-09b — under cap returns input unchanged
    body = "small"
    out, truncated = _truncate_lyrics(body)
    assert out == "small"
    assert truncated is False


# --- TC-09-10 atomic pair ---


@pytest.mark.slow
def test_TC_09_10_pair_files_both_complete_before_rename(tmp_path, monkeypatch):
    # Spec: TC-09-10 — both .tmp written before either rename;
    # if second os.replace raises, scan removes orphan + tmp.
    paths = _seed_paths(tmp_path, 1)
    library = _FakeLibrary({paths[0]: _make_track(paths[0])})
    album = _make_album(paths)
    reports = tmp_path / "reports"

    real_replace = report_module.os.replace
    calls = {"n": 0}

    def fake_replace(src, dst):
        calls["n"] += 1
        if calls["n"] == 2:
            raise OSError("simulated PDF rename failure")
        return real_replace(src, dst)

    monkeypatch.setattr(report_module.os, "replace", fake_replace)
    with pytest.raises(OSError):
        render_report(album, library, reports_dir=reports, today=date(2026, 4, 30))
    # Spec 10 §Atomic pair "Between rename-A and rename-B" recovery:
    # delete BOTH members. In-process matches load-time scan contract.
    htmls = list(reports.glob("*.html"))
    pdfs = list(reports.glob("*.pdf"))
    tmps = list(reports.glob("*.tmp"))
    assert htmls == []
    assert pdfs == []
    assert tmps == []


# --- TC-09-12 verify-paths gates side-effects (smoke at the integration layer) ---


def test_TC_09_12_render_continues_with_missing_track(tmp_path):
    # Spec: TC-09-12 (downstream) — render is library-driven and skips missing
    # tracks gracefully; the strict-mode gate happens in `regenerate_album_exports`.
    paths = _seed_paths(tmp_path, 2)
    library = _FakeLibrary({paths[0]: _make_track(paths[0], title="present")})
    album = _make_album(paths)
    html = render_html(album, library, today=date(2026, 4, 30))
    assert "present" in html


# --- TC-09-17 single-file portability ---


def test_TC_09_17_html_is_single_file_portable(tmp_path):
    # Spec: TC-09-17 — no external <link>; cover bytes inline as data: URI.
    try:
        from PIL import Image
    except ImportError:
        pytest.skip("Pillow not installed")
    buf = io.BytesIO()
    Image.new("RGB", (100, 100), color="green").save(buf, format="JPEG")
    cover = buf.getvalue()
    paths = _seed_paths(tmp_path, 1)
    library = _FakeLibrary({
        paths[0]: _make_track(paths[0], cover_data=cover, cover_mime="image/jpeg"),
    })
    album = _make_album(paths)
    html = render_html(album, library, today=date(2026, 4, 30))
    assert "data:image/jpeg;base64," in html
    assert "<link" not in html.lower()


# --- TC-09-21 cover-page footer placement ---


def test_TC_09_21_footer_contains_version(tmp_path):
    # Spec: TC-09-21 — footer placement (not just substring presence)
    paths = _seed_paths(tmp_path, 1)
    library = _FakeLibrary({paths[0]: _make_track(paths[0])})
    album = _make_album(paths)
    html = render_html(album, library, today=date(2026, 4, 30))
    # Find <footer ...>...</footer>
    m = re.search(r"<footer[^>]*>(.*?)</footer>", html, flags=re.S)
    assert m is not None
    footer = m.group(1)
    assert "Generated by Album Builder" in footer
    assert "v" in footer  # version string present


# --- TC-09-22 page-break CSS ---


def test_TC_09_22_per_track_page_break_css(tmp_path):
    # Spec: TC-09-22 — break-inside avoid on .track-card
    paths = _seed_paths(tmp_path, 1)
    library = _FakeLibrary({paths[0]: _make_track(paths[0])})
    album = _make_album(paths)
    html = render_html(album, library, today=date(2026, 4, 30))
    assert "break-inside: avoid" in html or "page-break-inside: avoid" in html


# --- TC-09-24 long-line word wrap ---


def test_TC_09_24_long_line_wrap_css(tmp_path):
    # Spec: TC-09-24 — overflow-wrap: anywhere on lyrics block
    paths = _seed_paths(tmp_path, 1)
    library = _FakeLibrary({paths[0]: _make_track(paths[0], lyrics_text="x" * 600)})
    album = _make_album(paths)
    html = render_html(album, library, today=date(2026, 4, 30))
    assert "overflow-wrap: anywhere" in html


# --- TC-09-27/28/29/30 artist-view variant ---


def test_TC_09_27_artist_view_filename_suffix(tmp_path):
    # Spec: TC-09-27 — _filename_for(..., artist_view=True) appends " - artist"
    # between the date stem and the extension; the bare form is suffix-less.
    paths = _seed_paths(tmp_path, 1)
    album = _make_album(paths, name="Memoirs")
    today = date(2026, 4, 30)

    full_html, full_pdf = report_module._filename_for(album, today)
    art_html, art_pdf = report_module._filename_for(album, today, artist_view=True)

    assert full_html == "Memoirs - 2026-04-30.html"
    assert full_pdf == "Memoirs - 2026-04-30.pdf"
    assert art_html == "Memoirs - 2026-04-30 - artist.html"
    assert art_pdf == "Memoirs - 2026-04-30 - artist.pdf"


def test_TC_09_28_artist_view_strips_cover_status_and_per_track(tmp_path):
    # Spec: TC-09-28 — render_html(..., artist_view=True) omits cover-art,
    # status row, and per-track section. Track listing + footer remain.
    paths = _seed_paths(tmp_path, 2)
    library = _FakeLibrary({
        p: _make_track(p, title=f"Track {i}", lyrics_text=f"line {i}")
        for i, p in enumerate(paths)
    })
    album = _make_album(paths, name="Memoirs")
    today = date(2026, 4, 30)

    full = render_html(album, library, today=today)
    artist = render_html(album, library, today=today, artist_view=True)

    # Full variant has all three blocks (target element opens, not bare
    # class names, since the `.cover-art` CSS rule lives in the <style>
    # block in both variants).
    assert ('<img class="cover-art"' in full) or ('<div class="cover-art"' in full)
    assert '<div class="status-row">' in full
    assert '<section class="per-track">' in full

    # Artist variant strips all three elements (CSS rules can remain).
    assert '<img class="cover-art"' not in artist
    assert '<div class="cover-art"' not in artist
    assert '<div class="status-row">' not in artist
    assert '<section class="per-track">' not in artist

    # Shared elements remain in both: listing table + footer.
    assert '<table class="tracks">' in artist
    assert 'class="report-footer"' in artist
    assert "Track 0" in artist and "Track 1" in artist


@pytest.mark.slow
def test_TC_09_29_render_report_writes_both_variants(tmp_path):
    # Spec: TC-09-29 — render_report for full + artist_view produces four
    # non-zero files in reports/.
    paths = _seed_paths(tmp_path, 1)
    library = _FakeLibrary({paths[0]: _make_track(paths[0])})
    album = _make_album(paths, name="Memoirs")
    reports = tmp_path / "reports"

    today = date(2026, 4, 30)
    full_html, full_pdf = render_report(album, library, reports_dir=reports, today=today)
    art_html, art_pdf = render_report(
        album, library, reports_dir=reports, today=today, artist_view=True,
    )

    children = sorted(p.name for p in reports.iterdir() if p.is_file())
    assert children == [
        "Memoirs - 2026-04-30 - artist.html",
        "Memoirs - 2026-04-30 - artist.pdf",
        "Memoirs - 2026-04-30.html",
        "Memoirs - 2026-04-30.pdf",
    ]
    for p in (full_html, full_pdf, art_html, art_pdf):
        assert p.stat().st_size > 0


@pytest.mark.slow
def test_TC_09_30_artist_variant_recovery_independent_of_full(tmp_path):
    # Spec: TC-09-30 — cross-references Spec 10 TC-10-25. Approve-time
    # render with both variants on disk, then simulate a Phase-2 mid-crash on
    # the artist pair (full pair complete) and assert the load-time scan
    # repairs only the artist pair.
    from album_builder.persistence.atomic_pair import scan_reports_dir

    paths = _seed_paths(tmp_path, 1)
    library = _FakeLibrary({paths[0]: _make_track(paths[0])})
    album = _make_album(paths, name="Memoirs")
    reports = tmp_path / "reports"

    # Full pair: complete on disk.
    today = date(2026, 4, 30)
    full_html, full_pdf = render_report(album, library, reports_dir=reports, today=today)
    # Artist pair: a GENUINE Phase-2 mid-crash - the html final PLUS the leftover
    # pdf.tmp an interrupted pair always leaves (the pdf rename never ran). Since
    # Spec 24, a lone artist html with NO tmp is instead a complete single-file
    # report and is kept (TC-24-02), so the crash fixture must carry the pdf.tmp.
    (reports / "Memoirs - 2026-04-30 - artist.html").write_text("orphan")
    (reports / "Memoirs - 2026-04-30 - artist.pdf.12345.abcdef01.tmp").write_bytes(b"%PDF-tmp")

    stats = scan_reports_dir(reports, sanitised_name="Memoirs")

    # Full pair: byte-identical, untouched.
    assert full_html.exists() and full_pdf.exists()
    # Artist pair: orphan html + its leftover tmp removed.
    assert not (reports / "Memoirs - 2026-04-30 - artist.html").exists()
    assert not (reports / "Memoirs - 2026-04-30 - artist.pdf.12345.abcdef01.tmp").exists()
    # Stats: 1 complete (full) + 1 repaired (artist orphan).
    assert stats["pairs_completed"] == 1
    assert stats["pairs_repaired"] == 1


# --- TC-09-31 embedded fonts are readable ---

_BAD_FONT_LINE = "Embedded font file may be invalid"


def _pdffonts_stderr(pdf: Path) -> str:
    result = subprocess.run(
        ["pdffonts", str(pdf)], capture_output=True, text=True, check=True,
    )
    return result.stderr


def _cantarell_is_variable() -> bool:
    if shutil.which("fc-match") is None:
        return False
    found = subprocess.run(
        ["fc-match", "--format=%{file}", "Cantarell"], capture_output=True, text=True,
    )
    return Path(found.stdout).name == "Cantarell-VF.otf"


def _render_multiscript_report(tmp_path) -> Path:
    paths = _seed_paths(tmp_path, 3)
    library = _FakeLibrary({
        paths[0]: _make_track(paths[0], title="Green Hours", artist="The Quiet Orchard"),
        paths[1]: _make_track(paths[1], title="\u0645\u0631\u062d\u0628\u0627",
                              lyrics_text="\u0645\u0631\u062d\u0628\u0627 \u0628\u0643"),
        paths[2]: _make_track(paths[2], title="\u05e9\u05dc\u05d5\u05dd",
                              lyrics_text="\u05e9\u05dc\u05d5\u05dd \u05e2\u05d5\u05dc\u05dd"),
    })
    album = _make_album(paths, name="Fonts")
    _html, pdf = render_report(
        album, library, reports_dir=tmp_path / "reports", today=date(2026, 10, 15),
    )
    assert pdf is not None
    return pdf


@pytest.mark.slow
@pytest.mark.skipif(shutil.which("pdffonts") is None, reason="pdffonts not installed")
def test_TC_09_31_embedded_fonts_are_readable(tmp_path):
    # Spec: TC-09-31
    stderr = _pdffonts_stderr(_render_multiscript_report(tmp_path))
    assert _BAD_FONT_LINE not in stderr, stderr


@pytest.mark.slow
@pytest.mark.skipif(shutil.which("pdffonts") is None, reason="pdffonts not installed")
@pytest.mark.skipif(not _cantarell_is_variable(), reason="Cantarell is not the variable font")
def test_TC_09_31_check_catches_cantarell(tmp_path, monkeypatch):
    # Spec: TC-09-31 - the check above can fail: force Cantarell to the front.
    real_render_html = report_module.render_html

    def _cantarell_first(*args, **kwargs):
        return real_render_html(*args, **kwargs).replace(
            "font-family: ", 'font-family: "Cantarell", ', 1,
        )

    monkeypatch.setattr(report_module, "render_html", _cantarell_first)
    stderr = _pdffonts_stderr(_render_multiscript_report(tmp_path))
    assert _BAD_FONT_LINE in stderr


def _first_page_brightness(pdf_bytes: bytes, tmp_path: Path) -> tuple[int, int]:
    """(median, top-left corner) grey level of page 1; the corner is page margin."""
    from PIL import Image

    pdf = tmp_path / "page.pdf"
    pdf.write_bytes(pdf_bytes)
    subprocess.run(
        ["pdftoppm", "-r", "30", "-f", "1", "-l", "1", "-png", "-singlefile",
         str(pdf), str(tmp_path / "page")],
        check=True,
    )
    with Image.open(tmp_path / "page.png") as img:
        page = img.convert("L")
        corner = page.getpixel((1, 1))
        grey = sorted(page.getdata())
    return grey[len(grey) // 2], corner


@pytest.mark.slow
@pytest.mark.skipif(shutil.which("pdftoppm") is None, reason="pdftoppm not installed")
def test_TC_09_32_print_is_light_screen_is_dark(tmp_path):
    # Spec: TC-09-32
    from weasyprint import HTML

    paths = _seed_paths(tmp_path, 2)
    library = _FakeLibrary({
        p: _make_track(p, title=f"Song {i}", lyrics_text="a line\nanother line")
        for i, p in enumerate(paths)
    })
    html = render_html(_make_album(paths, name="Paper"), library, today=date(2026, 11, 4))
    printed, printed_margin = _first_page_brightness(render_pdf_from_html(html), tmp_path)
    screen, _ = _first_page_brightness(
        HTML(string=html, media_type="screen").write_pdf(), tmp_path,
    )
    assert printed >= 230, f"printed page median brightness {printed}"
    assert printed_margin >= 230, f"printed page margin brightness {printed_margin}"
    assert screen <= 40, f"screen page median brightness {screen}"


def test_TC_09_28_artist_view_skips_cover_and_lyrics_work(tmp_path, monkeypatch):
    # Spec: TC-09-28 — the artist view never shows covers or lyrics, so it
    # does not decode covers or trim lyrics (MUSI-0399, review AP2.6).
    paths = _seed_paths(tmp_path, 2)
    library = _FakeLibrary({
        p: _make_track(p, lyrics_text="la", cover_data=b"\xff\xd8x") for p in paths
    })
    album = _make_album(paths)
    calls = []
    monkeypatch.setattr(report_module, "_normalise_cover", lambda b: calls.append(b))
    monkeypatch.setattr(
        report_module, "_truncate_lyrics", lambda t: calls.append(t) or (t, False),
    )
    render_html(album, library, artist_view=True)
    assert calls == []
    render_html(album, library)
    assert calls  # the full report still does the work


def test_TC_09_report_skips_missing_tracks(tmp_path):
    # Spec: TC-09-28 — a track marked missing is left out of the report, as
    # the M3U and freshness check leave it out (review AP1.2).
    paths = _seed_paths(tmp_path, 2)
    library = _FakeLibrary({
        paths[0]: _make_track(paths[0], title="Here"),
        paths[1]: _make_track(paths[1], title="Gone", is_missing=True),
    })
    html = render_html(_make_album(paths), library)
    assert "Here" in html
    assert "Gone" not in html


# ---- TC-09-33: text from song files is never markup -------------------------


def _report_html(title: str, **fields) -> str:
    path = Path("/music/a.mp3")
    track = _make_track(path, title=title, **fields)
    return render_html(_make_album([path]), _FakeLibrary({path: track}))


def test_tags_and_lyrics_are_shown_as_typed() -> None:
    # Spec: TC-09-33
    html = _report_html("<b>x</b> & y", comment="<script>1</script>", lyrics_text="<Chorus>")
    assert "&lt;b&gt;x&lt;/b&gt; &amp; y" in html
    assert "<script>1" not in html and "&lt;Chorus&gt;" in html
    assert "&amp;lt;" not in html  # escaped once, not twice


def test_a_pdf_never_takes_in_a_file_from_the_computer(tmp_path) -> None:
    # Spec: TC-09-33. A <link rel=attachment> once put any file in the PDF.
    from weasyprint import HTML

    secret = tmp_path / "secret.txt"
    secret.write_text("PRIVATE-MARKER", encoding="utf-8")
    real_write = HTML.write_pdf
    link = f'<link rel="attachment" href="{secret.as_uri()}">'
    with patch.object(HTML, "write_pdf", lambda self: real_write(self, uncompressed_pdf=True)):
        assert b"PRIVATE-MARKER" not in render_pdf_from_html(f"<p>Song{link}</p>")
        assert b"PRIVATE-MARKER" not in render_pdf_from_html(_report_html(f"Song{link}"))


def test_a_name_that_is_not_text_does_not_stop_the_report() -> None:
    # Spec: TC-09-33
    _report_html(f"caf{chr(0xDCE9)}").encode("utf-8")
