#!/usr/bin/env bash
# Album Builder - AppImage build (Spec 23 / Phase Dist-2).
#
# One script, run locally (`./packaging/build-appimage.sh`) or by CI
# (.github/workflows/appimage.yml calls it unchanged - INV-23-9). It builds the
# AppImage INSIDE a digest-pinned ubuntu:22.04 container so a local build on any
# host matches the CI release and the glibc floor is the container's, not the
# build host's (INV-23-7). Output: dist/AlbumBuilder-<version>-x86_64.AppImage.
set -euo pipefail

# --- Pinned build inputs (INV-23-10). Immutable refs, refreshed on the
# dependency-currency sweep - never `latest`/`HEAD`/a branch. -------------------
BASE_IMAGE="ubuntu:22.04@sha256:0d779ea97881505f5ef0039336ee85edba27519bdba968c284c86ee066a973c8"
PYTHON_APPIMAGE_TAG="python3.13"                                     # niess/python-appimage (per-minor tag); 3.13 == CI's tested interpreter
# The per-minor tag REPLACES its asset on each CPython patch release, so a pinned
# file name 404s (wget exit 8) the day upstream moves on - the v0.8.0 and v0.9.4
# AppImage builds failed that way. So the minor (3.13) stays pinned and the patch
# follows the tag: the outer half looks the current asset up and logs it
# (MUSI-0387, owner's decision 2026-10-08). Set PYTHON_APPIMAGE_ASSET to rebuild
# with an exact one.
PYTHON_APPIMAGE_ASSET_RE='^python3\.13\.([0-9]+)-cp313-cp313-manylinux2014_x86_64\.AppImage$'
APPIMAGETOOL_VERSION="1.9.1"                                         # AppImage/appimagetool latest stable
HARFBUZZ_VERSION="15.2.0"                                            # harfbuzz/harfbuzz latest stable; a new version needs its new checksum
HARFBUZZ_SHA256="e2ec49090744383cdbe7df808c1cedaafba06a97be8dc4211fe546ba585f12cb"

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"

# =============================================================================
# OUTER: not yet in the container -> re-run this script inside the pinned image.
# apt-get (stage 4) needs root, so the container runs as root; the output file is
# chowned back to the invoking user at the end (via HOST_UID/HOST_GID) so a local
# build does not leave a root-owned dist/ (Spec 23 Section 6).
# =============================================================================
if [ "${_ALBUM_BUILDER_IN_CONTAINER:-}" != "1" ]; then
    runtime=""
    for c in podman docker; do
        if command -v "$c" >/dev/null 2>&1; then runtime="$c"; break; fi
    done
    if [ -z "$runtime" ]; then
        echo "build-appimage: need Docker or Podman to run the pinned build container." >&2
        echo "  openSUSE: sudo zypper install podman   Debian/Ubuntu: sudo apt install podman" >&2
        exit 1
    fi
    if [ -z "${PYTHON_APPIMAGE_ASSET:-}" ]; then
        # GH_TOKEN / GITHUB_TOKEN when set: CI shares IPs, and the anonymous API
        # limit is per IP.
        token="${GH_TOKEN:-${GITHUB_TOKEN:-}}"
        auth=()
        [ -n "$token" ] && auth=(-H "Authorization: Bearer $token")
        PYTHON_APPIMAGE_ASSET="$(
            curl -fsSL "${auth[@]}" \
                "https://api.github.com/repos/niess/python-appimage/releases/tags/$PYTHON_APPIMAGE_TAG" |
            python3 -c '
import json, re, sys
pat = re.compile(sys.argv[1])
found = [(int(m.group(1)), a["name"]) for a in json.load(sys.stdin)["assets"]
         if (m := pat.match(a["name"]))]
if not found:
    sys.exit("build-appimage: no asset matches " + sys.argv[1])
print(max(found)[1])' "$PYTHON_APPIMAGE_ASSET_RE"
        )"
    fi
    echo "build-appimage: Python base $PYTHON_APPIMAGE_ASSET (tag $PYTHON_APPIMAGE_TAG)"
    mkdir -p "$REPO_ROOT/dist"
    # Chown the output back to the invoking user ONLY when the container runs as
    # real root (rootful, e.g. Docker on CI) - there the artifact would otherwise
    # be root-owned. Under ROOTLESS podman the userns already maps container-root
    # to the host user, so the file is correctly owned and a chown would push it
    # to an unusable subordinate uid. Detect rootless and skip the chown then.
    chown_output=1
    [ "$("$runtime" info --format '{{.Host.Security.Rootless}}' 2>/dev/null)" = "true" ] && chown_output=0
    echo "build-appimage: building inside $BASE_IMAGE via $runtime (rootless-skip-chown=$([ "$chown_output" = 0 ] && echo yes || echo no)) ..."
    # label=disable lets the container read the bind-mounted repo without a
    # recursive SELinux relabel of the host files (needed for rootless podman on
    # SELinux-labelled hosts; a harmless no-op on the CI runner).
    # Tell `quiet-machine queue` how far the build is (no-op without the tool): each
    # stage line after the first, and the last line, means one stage ended.
    tasks() { command -v quiet-machine >/dev/null && quiet-machine tasks "$1" || true; }
    tasks 6
    "$runtime" run --rm \
        --security-opt label=disable \
        -e _ALBUM_BUILDER_IN_CONTAINER=1 \
        -e CHOWN_OUTPUT="$chown_output" \
        -e HOST_UID="$(id -u)" \
        -e HOST_GID="$(id -g)" \
        -e PYTHON_APPIMAGE_TAG="$PYTHON_APPIMAGE_TAG" \
        -e PYTHON_APPIMAGE_ASSET="$PYTHON_APPIMAGE_ASSET" \
        -e APPIMAGETOOL_VERSION="$APPIMAGETOOL_VERSION" \
        -v "$REPO_ROOT:/src:ro" \
        -v "$REPO_ROOT/dist:/out:rw" \
        "$BASE_IMAGE" \
        bash /src/packaging/build-appimage.sh |
        while IFS= read -r line; do
            printf '%s\n' "$line"
            case "$line" in "stage "[2-6]:*|"done: "*) tasks +1 ;; esac
        done
    exit
fi

# =============================================================================
# INNER: everything below runs as root inside ubuntu:22.04.
# =============================================================================
export DEBIAN_FRONTEND=noninteractive
SRC=/src
BUILD="$(mktemp -d)"
APPDIR="$BUILD/AppDir"
trap 'rm -rf "$BUILD"' EXIT

# --- Stage 1: version, from the runtime single source version.py (INV-23-3). ---
VERSION="$(sed -n 's/^__version__ = "\(.*\)"$/\1/p' "$SRC/src/album_builder/version.py")"
if [ -z "$VERSION" ]; then
    echo "stage 1: could not read __version__ from src/album_builder/version.py" >&2
    exit 1
fi
echo "stage 1: version $VERSION"

# --- Prereqs: fetch tools + the WeasyPrint native stack + a font. --------------
apt-get update -qq
apt-get install -y -qq --no-install-recommends \
    ca-certificates wget file desktop-file-utils patchelf \
    libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz0b libfontconfig1 libglib2.0-0 \
    libva2 libva-drm2 \
    fonts-dejavu-core fonts-symbola \
    g++ meson ninja-build pkg-config xz-utils \
    libfreetype-dev libglib2.0-dev libgraphite2-dev >/dev/null

# --- Stage 2: python-appimage manylinux CPython -> relocatable AppDir. ----------
echo "stage 2: fetching $PYTHON_APPIMAGE_ASSET"
wget -q "https://github.com/niess/python-appimage/releases/download/${PYTHON_APPIMAGE_TAG}/${PYTHON_APPIMAGE_ASSET}" \
    -O "$BUILD/python.AppImage"
chmod +x "$BUILD/python.AppImage"
( cd "$BUILD" && ./python.AppImage --appimage-extract >/dev/null )
mv "$BUILD/squashfs-root" "$APPDIR"
# The interpreter is bin/python3.<minor> (e.g. python3.13), not a bare python3.
PYBIN=""
for _p in "$APPDIR"/opt/python*/bin/python3.*; do
    case "$_p" in *-config) continue ;; esac
    [ -x "$_p" ] && { PYBIN="$_p"; break; }
done
[ -n "$PYBIN" ] && [ -x "$PYBIN" ] || { echo "stage 2: no interpreter in the extracted AppDir" >&2; exit 1; }

# --- Stage 3: install deps as wheels, then drop the pure-Python album_builder
# package into site-packages. We do NOT `pip install "$SRC"`: /src is read-only
# and a legacy setuptools build (no [build-system]) writes egg-info into it; the
# package is pure Python with no entry points, so a copy IS a complete install.
# Copying only the package - not the checkout - means no pyproject.toml lands
# beside it (INV-23-4). ---------------------------------------------------------
echo "stage 3: pip install deps + copy package"
"$PYBIN" -m pip install --no-warn-script-location -q --upgrade pip
"$PYBIN" -m pip install --no-warn-script-location -q -r "$SRC/requirements.txt"
SITE="$("$PYBIN" -c 'import site; print(site.getsitepackages()[0])')"
cp -a "$SRC/src/album_builder" "$SITE/"

# --- Stage 4: bundle WeasyPrint's native library closure + font (INV-23-2). -----
echo "stage 4: bundling native libraries"
# WeasyPrint makes a PDF with a large font, such as a Chinese one, far faster with
# libharfbuzz-subset, which ubuntu:22.04 does not have (MUSI-0431). It must match
# libharfbuzz, so build both, over Ubuntu's copy: then ldd and ldconfig can only
# find this one. FreeType, GLib and Graphite are on, as in Ubuntu's own build.
wget -q "https://github.com/harfbuzz/harfbuzz/releases/download/${HARFBUZZ_VERSION}/harfbuzz-${HARFBUZZ_VERSION}.tar.xz" \
    -O "$BUILD/harfbuzz.tar.xz"
echo "$HARFBUZZ_SHA256  $BUILD/harfbuzz.tar.xz" | sha256sum -c --quiet
mkdir "$BUILD/harfbuzz"
tar -xf "$BUILD/harfbuzz.tar.xz" -C "$BUILD/harfbuzz" --strip-components=1
if ! {
    meson setup "$BUILD/harfbuzz/build" "$BUILD/harfbuzz" \
        --prefix=/usr --libdir="lib/$(gcc -dumpmachine)" --buildtype=release \
        --auto-features=disabled -Dsubset=enabled \
        -Dfreetype=enabled -Dglib=enabled -Dgraphite2=enabled \
        -Dtests=disabled -Dutilities=disabled \
        -Draster=disabled -Dvector=disabled -Dgpu=disabled &&
    ninja -C "$BUILD/harfbuzz/build" install
} >"$BUILD/harfbuzz.log" 2>&1; then
    tail -40 "$BUILD/harfbuzz.log" >&2
    echo "stage 4: the HarfBuzz build failed" >&2
    exit 1
fi
ldconfig
mkdir -p "$APPDIR/usr/lib"
# The libraries WeasyPrint loads by name (INV-23-2).
weasy_libs_required="libgobject-2.0.so.0 libpango-1.0.so.0 libpangoft2-1.0.so.0 \
libharfbuzz.so.0 libharfbuzz-subset.so.0 libfontconfig.so.1"
# glib companions that Qt (bundled in the PyQt6 wheel) links but the WeasyPrint
# libraries' ldd closure does not pull - and which are not host/driver libs, so
# they belong in the bundle (e.g. libgthread, else `import PyQt6.QtCore` fails).
qt_glib_required="libgthread-2.0.so.0 libgio-2.0.so.0 libgmodule-2.0.so.0"
# libQt6Multimedia links these; a desktop without video acceleration lacks them,
# and then the app cannot start.
qt_va_required="libva.so.2 libva-drm.so.2"
# Copy each named soname plus its ldd closure, minus the driver/core libraries
# that must come from the host (libGL is driver-coupled; libc/ld are the base).
copy_with_closure() {
    local soname="$1" src
    # Take the first match but read to the end: an awk `exit` closes the pipe
    # early, ldconfig dies of SIGPIPE, and pipefail stops the build (exit 141).
    src="$(ldconfig -p | awk -v n="$soname" '$1==n && !found {print $NF; found=1}')"
    if [ -z "$src" ]; then
        echo "stage 4: $soname not found after apt-get" >&2; exit 1
    fi
    cp -uL "$src" "$APPDIR/usr/lib/"
    ldd "$src" | awk '/=> \//{print $3}' | while read -r dep; do
        case "$(basename "$dep")" in
            libc.so.*|libm.so.*|libdl.so.*|libpthread.so.*|librt.so.*|\
            ld-linux*.so.*|libGL.so.*|libEGL.so.*|libGLdispatch.so.*|libdrm.so.*) continue ;;
        esac
        cp -uL "$dep" "$APPDIR/usr/lib/"
    done
}
for lib in $weasy_libs_required $qt_glib_required $qt_va_required; do copy_with_closure "$lib"; done
# Font + a fontconfig config TEMPLATE. The bundled font dir is only known at
# runtime (the AppImage extracts to a random path), so the template carries
# @APPDIR@/@CACHE@ placeholders that AppRun substitutes at launch (§4.3) - an
# absolute path baked here would point at the host's (empty) /usr/share/fonts.
mkdir -p "$APPDIR/usr/share/fonts" "$APPDIR/etc/fonts"
# Symbola draws the button icons DejaVu Sans lacks (MUSI-0428). The computer's own
# fonts draw the scripts neither has, such as Chinese (MUSI-0430). DejaVu Sans and
# Symbola come first, so the icons and the report look the same on every computer.
# Bitmap fonts are skipped because Thai can pick one; colour fonts are skipped
# because their emoji replace the icons.
cp -uL /usr/share/fonts/truetype/dejavu/DejaVuSans.ttf \
    /usr/share/fonts/truetype/ancient-scripts/Symbola_hint.ttf "$APPDIR/usr/share/fonts/"
cat > "$APPDIR/etc/fonts/fonts.conf" <<'FONTS'
<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "fonts.dtd">
<fontconfig>
  <dir>@APPDIR@/usr/share/fonts</dir>
  <dir>/usr/share/fonts</dir>
  <dir>/usr/local/share/fonts</dir>
  <dir prefix="xdg">fonts</dir>
  <dir>~/.fonts</dir>
  <cachedir>@CACHE@/album-builder-fontconfig</cachedir>
  <selectfont>
    <rejectfont>
      <pattern><patelt name="scalable"><bool>false</bool></patelt></pattern>
      <pattern><patelt name="color"><bool>true</bool></patelt></pattern>
    </rejectfont>
  </selectfont>
  <match target="pattern">
    <edit name="family" mode="prepend_first" binding="strong">
      <string>DejaVu Sans</string>
      <string>Symbola</string>
    </edit>
  </match>
</fontconfig>
FONTS
# Symbola has a stray Japanese and a stray Chinese letter. Drop them, or a title
# would mix its drawing of those two with the computer's font for the rest.
"$PYBIN" - "$APPDIR/usr/share/fonts/Symbola_hint.ttf" <<'TRIM'
import sys

from fontTools.ttLib import TTFont

font = TTFont(sys.argv[1])
for table in font["cmap"].tables:
    for char in list(table.cmap):
        if 0x3040 <= char <= 0x30FF or 0x4E00 <= char <= 0x9FFF:
            del table.cmap[char]
font.save(sys.argv[1])
TRIM
# Stop the build when an icon has no bundled font: it would show as an empty box.
"$PYBIN" - "$APPDIR/usr/share/fonts" <<'ICONS'
import sys
from pathlib import Path

from fontTools.ttLib import TTFont

from album_builder.glyphs import Glyphs

covered = set()
for font in Path(sys.argv[1]).glob("*.ttf"):
    covered |= TTFont(font).getBestCmap().keys()
missing = [
    name for name, icon in vars(Glyphs).items()
    if not name.startswith("_") and any(ord(char) not in covered for char in icon)
]
if missing:
    sys.exit("stage 4: no bundled font draws these icons: " + ", ".join(missing))
ICONS

# --- Stage 5: AppRun, .desktop, icon. ------------------------------------------
echo "stage 5: launcher + desktop integration"
cat > "$APPDIR/AppRun" <<'APPRUN'
#!/bin/sh
# Exec'd directly by the AppImage runtime (no shell), so the shebang is
# mandatory - without it execve fails ENOEXEC (Spec 23 INV-23-1).
HERE="$(dirname "$(readlink -f "$0")")"
export APPDIR="${APPDIR:-$HERE}"
export LD_LIBRARY_PATH="$APPDIR/usr/lib:$LD_LIBRARY_PATH"
# Substitute the runtime AppDir path into the fontconfig template (§4.2) so
# fontconfig finds the bundled font wherever the AppImage extracted to.
_fc="$(mktemp)"
sed -e "s|@APPDIR@|$APPDIR|g" -e "s|@CACHE@|${XDG_CACHE_HOME:-$HOME/.cache}|g" \
    "$APPDIR/etc/fonts/fonts.conf" > "$_fc"
export FONTCONFIG_FILE="$_fc"
# Resolve the bundled interpreter WITHOUT a quoted glob (a glob does not expand
# in double quotes). The binary is bin/python3.<minor> (e.g. python3.13).
PYTHON=
for _py in "$APPDIR"/opt/python*/bin/python3.*; do
    case "$_py" in *-config) continue ;; esac
    [ -x "$_py" ] && { PYTHON="$_py"; break; }
done
[ -n "$PYTHON" ] && [ -x "$PYTHON" ] || { echo "AppRun: bundled interpreter missing under $APPDIR/opt" >&2; exit 1; }
# -I keeps the user's own Python packages from replacing the bundled ones: it
# skips the home folder, PYTHONPATH and the current folder (MUSI-0432).
exec "$PYTHON" -I -m album_builder "$@"
APPRUN
chmod +x "$APPDIR/AppRun"

sed 's|@@LAUNCHER@@|AppRun|g' "$SRC/packaging/album-builder.desktop.in" \
    > "$APPDIR/album-builder.desktop"
mkdir -p "$APPDIR/usr/share/applications"
cp "$APPDIR/album-builder.desktop" "$APPDIR/usr/share/applications/"
desktop-file-validate "$APPDIR/album-builder.desktop"

cp "$SRC/assets/album-builder.svg" "$APPDIR/album-builder.svg"
mkdir -p "$APPDIR/usr/share/icons/hicolor/scalable/apps"
cp "$SRC/assets/album-builder.svg" "$APPDIR/usr/share/icons/hicolor/scalable/apps/"

# --- Stage 6: package with appimagetool (itself an AppImage; no FUSE in the
# container, so run it extracted - INV-23-9 keeps all of this in the script). ---
echo "stage 6: appimagetool"
wget -q "https://github.com/AppImage/appimagetool/releases/download/${APPIMAGETOOL_VERSION}/appimagetool-x86_64.AppImage" \
    -O "$BUILD/appimagetool.AppImage"
chmod +x "$BUILD/appimagetool.AppImage"
( cd "$BUILD" && ./appimagetool.AppImage --appimage-extract >/dev/null )
OUT="/out/AlbumBuilder-${VERSION}-x86_64.AppImage"
# Spec 28 §4.7: embed update information, so outside AppImage updaters find
# the newest release, and write the .zsync file they read beside the AppImage.
UPDATE_INFO="gh-releases-zsync|milnet01|album-builder|latest|AlbumBuilder-*x86_64.AppImage.zsync"
( cd /out && ARCH=x86_64 "$BUILD/squashfs-root/AppRun" -u "$UPDATE_INFO" "$APPDIR" "$OUT" )
test -s "$OUT.zsync" || { echo "appimagetool wrote no $OUT.zsync" >&2; exit 1; }

# Hand the artifact back to the invoking user when the container ran as real root
# (rootful, e.g. Docker); under rootless podman it is already user-owned, so a
# chown would break it (Spec 23 Section 6).
[ "${CHOWN_OUTPUT:-1}" = "1" ] && chown "${HOST_UID:-0}:${HOST_GID:-0}" "$OUT" "$OUT.zsync"
echo "done: $OUT"
