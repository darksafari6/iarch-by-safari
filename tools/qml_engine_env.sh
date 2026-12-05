#!/usr/bin/env bash
# Copyright (C) 2026 Safari — GPL-3.0-or-later
#
# Purpose
#   Install a headless Qt QML engine into a throwaway prefix so the shell's
#   offscreen tests can run on a machine that has no Qt, no display and no root.
#   `tests/test_shell_qml_engine.py` and `tests/test_shell_library_perf.py` skip
#   with a stated reason when nothing is found; this script is how a CI image or a
#   sandbox finds something.
#
# Inputs
#   A Python with pip. Optional: `--prefix DIR` (default /tmp/iarch-qml), `--shim`
#   to build and place the loader stubs described below.
#
# Outputs
#   A prefix holding PySide6, and on stdout the two environment lines to export:
#       IARCH_QML_PYTHONPATH
#       IARCH_QML_SHIM_DIR   (only with --shim)
#
# Why a pinned version
#   Qt 6.5.3 is the newest PySide6 wheel this repository has verified to run
#   headless here. A newer wheel links libraries a minimal container does not have
#   (libxkbcommon, libGL, a real libdbus) and aborts at import with "could not load
#   the Qt platform plugin". Pinning is not a preference; it is what works.
#
# Why --shim exists
#   Those libraries are still needed as *link targets*, even though nothing in an
#   offscreen test uses them. The shim builds empty shared objects that export the
#   exact symbol versions Qt asks for, so the loader resolves them and Qt reports
#   the feature as unavailable instead of aborting. It is a test-only accommodation
#   and is never installed for a user: a real Qt install has the real libraries.
set -euo pipefail

prefix=/tmp/iarch-qml
shim=0
while [[ $# -gt 0 ]]; do
    case "$1" in
        --prefix) prefix=${2:?--prefix needs a directory}; shift 2 ;;
        --shim) shim=1; shift ;;
        -h|--help) sed -n '3,30p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0 ;;
        *) printf 'unknown option: %s\n' "$1" >&2; exit 2 ;;
    esac
done

python=${PYTHON:-python3}
command -v "$python" >/dev/null || { printf 'Error: %s is not on PATH.\n' "$python" >&2; exit 127; }
command -v gcc >/dev/null || { printf 'Error: gcc is required to build the loader stubs (--shim).\n' >&2; exit 127; }

PYSIDE_VERSION=6.5.3
SHIBOKEN_VERSION=6.5.3

mkdir -p "$prefix"
"$python" -m pip install --quiet --no-deps --target "$prefix" \
    "shiboken6==$SHIBOKEN_VERSION" "PySide6-Essentials==$PYSIDE_VERSION"

if ! "$python" -c 'import PySide6' >/dev/null 2>&1; then
    # The wheel may be importable already on a normal desktop; only build stubs
    # when it is not, because a real library must never be shadowed.
    shim=1
fi

printf 'export IARCH_QML_PYTHONPATH=%s\n' "$prefix"
# pyside6-qmllint lives beside the package, not on PATH by default.
printf 'export PATH=%s/bin:$PATH  # for pyside6-qmllint\n' "$prefix"
[[ $shim == 1 ]] || exit 0

mkdir -p "$prefix/shim"
# Every undefined symbol libQt6DBus/libQt6Gui/libQt6Network ask for, exported under
# the version tag they request, so the dynamic linker is satisfied and Qt can
# decide at run time that the backend is unavailable.
build_stub() {
    local lib=$1 out=$2 prefix_match=$3 tag=$4
    local source=/tmp/.iarch-stub-$$-$out
    nm -D --undefined-only --with-symbol-versions "$prefix/PySide6/Qt/lib/$lib" 2>/dev/null \
        | awk '/ U /{print $2}' | grep -E "^$prefix_match" | sort -u > "$source.syms" || true
    [[ -s $source.syms ]] || { printf 'skip %s: no symbols\n' "$out"; return 0; }
    {
        printf '#include <stddef.h>\n'
        while read -r symbol; do printf 'void %s(void);\n' "${symbol%%@*}"; done < "$source.syms"
        while read -r symbol; do printf 'void %s(void) { }\n' "${symbol%%@*}"; done < "$source.syms"
    } > "$source.c"
    {
        printf '%s {\n' "$tag"
        while read -r symbol; do printf '  %s;\n' "${symbol%%@*}"; done < "$source.syms"
        printf '};\n'
    } > "$source.map"
    gcc -shared -fPIC -Wl,-soname,"$out" -Wl,--version-script="$source.map" \
        -o "$prefix/shim/$out" "$source.c"
    rm -f "$source".*
}

build_stub libQt6DBus.so.6     libdbus-1.so.3     '^dbus_' LIBDBUS_1_3
build_stub libQt6Gui.so.6      libxkbcommon.so.0  '^xkb_'  V_0.5.0
build_stub libQt6Gui.so.6      libEGL.so.1        '^egl'   EGL_1.5
build_stub libQt6Gui.so.6      libGL.so.1         '^gl[A-Z]' GL_1.0
printf 'export IARCH_QML_SHIM_DIR=%s/shim\n' "$prefix"
