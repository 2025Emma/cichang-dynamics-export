#!/usr/bin/env bash
# Batch scrape cichang dynamics: save text and image URLs for every page.
# Cross-platform equivalent of batch_scrape_with_images.ps1; no PowerShell required.
#
# Usage:
#   bash batch_scrape_with_images.sh \
#     --session cichang_export \
#     --output-dir /path/to/output \
#     --max-pages 50
#
# Prerequisites: agent-browser on PATH, an active logged-in browser session,
# and click_next.js / check_page.js / extract_images.js in the same directory.

set -uo pipefail

SESSION_NAME="cichang_export"
OUTPUT_DIR="$PWD"
MAX_PAGES=50
WAIT_SECONDS=4

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

usage() {
  cat <<'EOF'
Usage: batch_scrape_with_images.sh [options]
  -s, --session NAME     agent-browser session name (default: cichang_export)
  -o, --output-dir DIR   directory for page_*.txt and page_images_*.json (default: cwd)
  -m, --max-pages N      maximum pages to scrape (default: 50)
  -w, --wait SECONDS     wait after each page click (default: 4)
  -h, --help             show this help
EOF
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    -s|--session)    SESSION_NAME="$2"; shift 2 ;;
    -o|--output-dir) OUTPUT_DIR="$2"; shift 2 ;;
    -m|--max-pages)  MAX_PAGES="$2"; shift 2 ;;
    -w|--wait)       WAIT_SECONDS="$2"; shift 2 ;;
    -h|--help)       usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage >&2; exit 2 ;;
  esac
done

CLICK_JS="$SCRIPT_DIR/click_next.js"
CHECK_JS="$SCRIPT_DIR/check_page.js"
EXTRACT_JS="$SCRIPT_DIR/extract_images.js"
for f in "$CLICK_JS" "$CHECK_JS" "$EXTRACT_JS"; do
  if [ ! -f "$f" ]; then
    echo "Missing required script: $f" >&2
    exit 2
  fi
done

mkdir -p "$OUTPUT_DIR"

# macOS base64 wraps lines by default; strip newlines for agent-browser eval -b.
b64file() { base64 < "$1" | tr -d '\n'; }

CLICK_B64="$(b64file "$CLICK_JS")"
CHECK_B64="$(b64file "$CHECK_JS")"
EXT_B64="$(b64file "$EXTRACT_JS")"

ab() { agent-browser --session "$SESSION_NAME" "$@"; }

save_page() {
  local n="$1" pad txt img size first
  pad="$(printf '%03d' "$n")"
  txt="$OUTPUT_DIR/page_${pad}.txt"
  img="$OUTPUT_DIR/page_images_${pad}.json"

  if ! ab get text body > "$txt"; then
    echo "  WARN: failed to get text on page $pad" >&2
  fi
  if ! ab eval -b "$EXT_B64" > "$img"; then
    echo "  WARN: failed to extract images on page $pad" >&2
  fi

  if [ -f "$txt" ]; then
    size="$(wc -c < "$txt" | tr -d ' ')"
    first="$(head -n 1 "$txt" | cut -c1-40)"
    echo "  page $pad: text=${size}B, first='${first}'"
    if [ "$size" -lt 100 ]; then
      echo "  WARN: page $pad text is suspiciously short (<100B); check manually" >&2
    fi
  fi
  echo "  page $pad images -> $img"
}

echo "=== Cichang batch scrape (shell) ==="
echo "Session : $SESSION_NAME"
echo "Output  : $OUTPUT_DIR"
echo "MaxPages: $MAX_PAGES"
echo "Wait    : ${WAIT_SECONDS}s"

echo "--- Saving page 1 ---"
save_page 1

i=2
while [ "$i" -le "$MAX_PAGES" ]; do
  echo "--- Page $i ---"
  click_result="$(ab eval -b "$CLICK_B64" 2>&1)"
  echo "  click: $click_result"
  case "$click_result" in
    *clicked*) ;;
    *)
      echo "  Click did not confirm navigation (disabled / not found / error). Stopping."
      break
      ;;
  esac

  sleep "$WAIT_SECONDS"
  page_info="$(ab eval -b "$CHECK_B64" 2>&1)"
  echo "  indicator: $page_info"

  save_page "$i"
  i=$((i + 1))
done

saved="$(ls "$OUTPUT_DIR"/page_*.txt 2>/dev/null | wc -l | tr -d ' ')"
echo "=== Done. Text pages saved: $saved ==="
