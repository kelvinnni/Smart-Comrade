#!/usr/bin/env bash
# =============================================================================
# Smart Comrade — render the generated HTML report to PDF with headless Chrome.
#
#   ./scripts/render_report_pdf.sh [input.html] [output.pdf]
#
# Why this exists in addition to `generate_infra_report.py --pdf`: on Windows,
# launching Chrome as a child of the Python interpreter produces no output at
# all (the browser starts, never writes the PDF and never exits), while the same
# command launched from a shell works reliably. `--pdf` on Windows therefore
# delegates to this script.
#
# Details that matter:
#   • the user-data-dir is unique per run AND lives in a space-free directory
#     (/c/tmp when writable, system temp otherwise) — a profile inside the
#     repository, a reused profile, or a profile under a path containing spaces
#     (e.g. C:/Users/Erick Juma/...) makes Chrome's network service crash and
#     silently produces nothing;
#   • every path handed to Chrome uses forward slashes, because Chrome mangles a
#     Windows path containing backslashes in `--flag=value` form;
#   • headless Chrome does not exit after printing, so the PDF is polled for and
#     the browser is terminated once the file size is stable — on BOTH the
#     success and the failure path, otherwise stray chrome.exe processes pile up.
# =============================================================================
set -uo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
HTML="${1:-$ROOT/reports/smart_comrade_infrastructure_report.html}"
PDF="${2:-$ROOT/reports/Smart_Comrade_Infrastructure_Report.pdf}"
LOG="${PDF%.pdf}.chrome.log"

if [ ! -f "$HTML" ]; then
    echo "input HTML not found: $HTML" >&2
    echo "run: python scripts/generate_infra_report.py" >&2
    exit 2
fi

# --- locate a browser --------------------------------------------------------
CHROME="${CHROME_PATH:-}"
if [ -z "$CHROME" ]; then
    for candidate in \
        "/c/Program Files/Google/Chrome/Application/chrome.exe" \
        "/c/Program Files (x86)/Google/Chrome/Application/chrome.exe" \
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"; do
        [ -x "$candidate" ] && CHROME="$candidate" && break
    done
fi
if [ -z "$CHROME" ]; then
    for name in google-chrome google-chrome-stable chromium chromium-browser chrome; do
        if command -v "$name" >/dev/null 2>&1; then CHROME="$(command -v "$name")"; break; fi
    done
fi
if [ -z "$CHROME" ]; then
    echo "no Chrome/Chromium found — set CHROME_PATH" >&2
    exit 2
fi

# --- windows-style, forward-slash paths -------------------------------------
win_path() { ( cd "$(dirname "$1")" && printf '%s/%s' "$(pwd -W 2>/dev/null || pwd)" "$(basename "$1")" ); }

SRC="$(win_path "$HTML")"
DST="$(win_path "$PDF")"
URL="file:///${SRC// /%20}"

# Space-free profile base: /c/tmp works on this machine; fall back to mktemp.
PROFILE_BASE="${SC_CHROME_TMP:-/c/tmp}"
if [ -d "$PROFILE_BASE" ] && [ -w "$PROFILE_BASE" ]; then
    PROFILE_DIR="$PROFILE_BASE/sc-print-$$-$(date +%s)"
else
    PROFILE_DIR="$(mktemp -d 2>/dev/null || mktemp -d -t sc-chrome)"
fi
PROFILE="$(win_path "$PROFILE_DIR/profile")"
mkdir -p "$PROFILE_DIR/profile"

echo "chrome : $CHROME"
echo "source : $URL"
echo "target : $DST"

# Remove any previous output first. Without this the poll loop below sees the
# stale PDF already sitting at the target path, reads it as stable and >10 KB,
# kills Chrome and reports success — silently shipping the old document.
rm -f "$DST" || exit 1
if [ -e "$DST" ]; then
    echo "could not remove the previous output: $DST" >&2
    exit 1
fi

# --print-to-pdf with headless=new prints as soon as the (static) page is
# loaded; --virtual-time-budget is intentionally NOT used — on this page it
# makes the network service crash-loop and the PDF never appears.
"$CHROME" \
    --headless=new \
    --disable-gpu \
    --no-sandbox \
    --no-first-run \
    --no-default-browser-check \
    --disable-extensions \
    --disable-dev-shm-usage \
    --user-data-dir="$PROFILE" \
    --no-pdf-header-footer \
    --print-to-pdf="$DST" \
    "$URL" > "$LOG" 2>&1 &
CHROME_PID=$!

kill_chrome() {
    kill "$CHROME_PID" 2>/dev/null || true
    sleep 1
    taskkill //PID "$CHROME_PID" //T //F >/dev/null 2>&1 || true
    rm -rf "$PROFILE_DIR" 2>/dev/null || true
}

# --- poll until the file exists and stops growing ---------------------------
for _ in $(seq 1 75); do
    if [ -s "$PDF" ]; then
        size_a="$(stat -c %s "$PDF" 2>/dev/null || echo 0)"
        sleep 2
        size_b="$(stat -c %s "$PDF" 2>/dev/null || echo 0)"
        if [ "$size_a" = "$size_b" ] && [ "$size_b" -gt 10000 ]; then
            kill_chrome
            echo "rendered: $PDF ($size_b bytes)"
            exit 0
        fi
    fi
    sleep 2
done

kill_chrome
echo "rendering failed or produced an empty file" >&2
echo "chrome log: $LOG" >&2
tail -5 "$LOG" >&2 2>/dev/null || true
exit 1
