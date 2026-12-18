#!/usr/bin/env bash
# Generate one standalone HTML error page per entry in translation file.
# The shared URL token is intentionally left for Apache's mod_substitute filter.

set -Eeuo pipefail

# Check the runtime before doing any work, and fail with an actionable message.
if ! command -v python3 >/dev/null 2>&1; then
  printf '%s\n' \
    "Error: Python 3 is required to generate the error pages, but 'python3' was not found." \
    "Install Python 3 (for example: sudo apt install python3) and run this script again." >&2
  exit 1
fi

if ! python3 -c 'import html, json, pathlib, tempfile' >/dev/null 2>&1; then
  echo "Error: Python 3 is present, but required standard-library modules are unavailable." >&2
  exit 1
fi

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd -- "${SCRIPT_DIR}/.." && pwd)"

TEMPLATE_FILE="${PROJECT_ROOT}/templates/error.html"
OUTPUT_DIR="${PROJECT_ROOT}/public/errors"

# Default language used for generated HTML pages.
DEFAULT_LANGUAGE="en"

usage() {
  cat <<'USAGE'
Usage: ./scripts/generate-error-pages.sh [options]

Options:
  --language CODE      Default language for generated pages (default: en)
                       Example: en, de, en-US
  --output-dir DIR     Output directory. Default: public/errors/
  -h, --help           Show this help.

Requirements:
  Bash and Python 3. The generator uses Python's standard library only.

The script does not need to know the public URL. Apache replaces the
__ORBIT_ERROR_URL__ token at request time using ORBIT_ERROR_URL in the
Apache configuration.
USAGE
}

while (($#)); do
  case "$1" in
    --language|--lang)
      [[ $# -ge 2 ]] || {
        echo "Missing language code for $1" >&2
        exit 2
      }
      DEFAULT_LANGUAGE="$2"
      shift 2
      ;;
    --output-dir)
      [[ $# -ge 2 ]] || {
        echo "Missing value for --output-dir" >&2
        exit 2
      }
      OUTPUT_DIR="$2"
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

# Validate the language code to prevent invalid paths.
if [[ ! "$DEFAULT_LANGUAGE" =~ ^[A-Za-z]{2,3}([_-][A-Za-z0-9]{2,8})*$ ]]; then
  echo "Error: Invalid language code: ${DEFAULT_LANGUAGE}" >&2
  exit 2
fi

# Load the selected translation file.
TRANSLATION_FILE="${PROJECT_ROOT}/public/translations/${DEFAULT_LANGUAGE}.json"

[[ -f "$TEMPLATE_FILE" ]] || {
  echo "Template not found: $TEMPLATE_FILE" >&2
  exit 1
}

[[ -f "$TRANSLATION_FILE" ]] || {
  echo "Translation file not found: $TRANSLATION_FILE" >&2
  exit 1
}

# Python's standard library handles JSON parsing and HTML escaping safely.
# Bash remains the user-facing runner; no jq or third-party Python packages are needed.
python3 - "$TEMPLATE_FILE" "$TRANSLATION_FILE" "$OUTPUT_DIR" <<'PY'
import html
import json
import os
import re
import sys
import tempfile
from pathlib import Path


template_path = Path(sys.argv[1])
translation_path = Path(sys.argv[2])
output_dir = Path(sys.argv[3])

print(f"Template: {template_path}")
print(f"Translation: {translation_path}")

try:
    template = template_path.read_text(encoding="utf-8")
    translations = json.loads(translation_path.read_text(encoding="utf-8"))
except (OSError, UnicodeError, json.JSONDecodeError) as error:
    raise SystemExit(f"Error reading template or English translations: {error}")

# The URL prefix is deliberately not resolved here. Apache replaces this token
# in HTML responses, so changing the Alias only requires editing one Apache Define.
url_token = "__ORBIT_ERROR_URL__"
if url_token not in template:
    raise SystemExit(f"The template must contain the Apache URL token {url_token!r}.")


def required_string(data, dotted_key):
    value = data
    for part in dotted_key.split("."):
        if not isinstance(value, dict) or part not in value:
            raise SystemExit(f"Missing translation key: {dotted_key}")
        value = value[part]
    if not isinstance(value, str) or not value.strip():
        raise SystemExit(f"Translation key must contain a non-empty string: {dotted_key}")
    return value


pages = translations.get("pages")
if not isinstance(pages, dict) or not pages:
    raise SystemExit("The English translation file must contain a non-empty 'pages' object.")

common_keys = [
    "site.header",
    "site.footer",
    "navigation.home",
    "controls.motionAria",
    "controls.motionLabel",
    "controls.languageNav",
    "controls.languageDE",
    "controls.languageEN",
]
common_values = {key: required_string(translations, key) for key in common_keys}

required_page_fields = [
    "eyebrow",
    "title",
    "description",
    "detail",
    "footer",
    "pageTitle",
    "codeLabel",
]

codes = sorted(pages.keys(), key=lambda item: int(item) if str(item).isdigit() else 10000)
for code in codes:
    if not re.fullmatch(r"\d{3}", str(code)):
        raise SystemExit(f"Invalid HTTP status-code key in translations/en.json: {code!r}")
    for field in required_page_fields:
        required_string(pages[code], field)

output_dir.mkdir(parents=True, exist_ok=True)

for code in codes:
    page = pages[code]
    values = {
        "ERROR_CODE": str(code),
        "SITE_HEADER": common_values["site.header"],
        "SITE_FOOTER": common_values["site.footer"],
        "MOTION_ARIA": common_values["controls.motionAria"],
        "MOTION_LABEL": common_values["controls.motionLabel"],
        "LANGUAGE_NAV": common_values["controls.languageNav"],
        "LANGUAGE_DE": common_values["controls.languageDE"],
        "LANGUAGE_EN": common_values["controls.languageEN"],
        "NAV_HOME": common_values["navigation.home"],
        "PAGE_TITLE": page["pageTitle"],
        "EYEBROW": page["eyebrow"],
        "CODE_LABEL": page["codeLabel"],
        "TITLE": page["title"],
        "DESCRIPTION": page["description"],
        "DETAIL": page["detail"],
        "PAGE_FOOTER": page["footer"],
    }

    def substitute(match):
        token = match.group(1)
        if token not in values:
            raise SystemExit(f"Unknown template placeholder: {{{{{token}}}}}")
        # Escape translation text for safe placement in text nodes and attributes.
        return html.escape(str(values[token]), quote=True)

    rendered = re.sub(r"\{\{([A-Z_]+)\}\}", substitute, template)
    leftovers = re.findall(r"\{\{.*?\}\}", rendered)
    if leftovers:
        raise SystemExit(
            f"Unresolved template placeholder(s) for HTTP {code}: {', '.join(leftovers)}"
        )

    destination = output_dir / f"{code}.html"
    temporary_name = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=output_dir,
            prefix=f".{code}.",
            suffix=".tmp",
            delete=False,
        ) as temporary:
            temporary.write(rendered)
            temporary_name = temporary.name
        os.chmod(temporary_name, 0o644)
        os.replace(temporary_name, destination)
    finally:
        if temporary_name and os.path.exists(temporary_name):
            os.unlink(temporary_name)

print(f"Generated {len(codes)} error pages in: {output_dir}")
PY
