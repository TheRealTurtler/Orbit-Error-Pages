"""Shared helpers for loading, validating, rendering and writing project files."""

from __future__ import annotations

import html
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional


PUBLIC_URL_TOKEN = "__ORBIT_ERROR_URL__"


def normalize_base_path(value: str) -> str:
    """Normalize a root-relative public path for static hosting."""
    if value == "":
        return "/"
    if not value.startswith("/") or value.startswith("//"):
        raise SystemExit(
            "Invalid --base-path: use a root-relative path such as '/orbit-error-pages/'."
        )
    if any(character in value for character in ("\\", "?", "#", "\x00")):
        raise SystemExit("Invalid --base-path: query strings, fragments and backslashes are not allowed.")
    if any(character.isspace() or ord(character) < 32 for character in value):
        raise SystemExit("Invalid --base-path: whitespace and control characters are not allowed.")

    # A trailing slash is optional at input, but always present in generated URLs.
    stripped = value.strip("/")
    if not stripped:
        return "/"

    segments = stripped.split("/")
    segment_pattern = re.compile(r"^[A-Za-z0-9._~-]+$")
    for segment in segments:
        if segment in (".", "..") or not segment_pattern.fullmatch(segment):
            raise SystemExit(
                "Invalid --base-path segment. Use simple URL path segments containing "
                "letters, numbers, dots, underscores or hyphens."
            )
    return "/" + "/".join(segments) + "/"


def apply_base_path(rendered: str, base_path: Optional[str], source: Path) -> str:
    """Keep the Apache token by default, or replace it for static sub-path hosting."""
    if PUBLIC_URL_TOKEN not in rendered:
        raise SystemExit(
            f"The generated HTML from {source} does not contain {PUBLIC_URL_TOKEN}."
        )
    if base_path is None:
        return rendered

    result = rendered.replace(PUBLIC_URL_TOKEN, base_path)
    if PUBLIC_URL_TOKEN in result:
        raise SystemExit(f"Unresolved public URL token in generated HTML from {source}.")
    return result


def load_json(path: Path) -> Dict[str, Any]:
    """Load a UTF-8 JSON object and provide a clear error for invalid input."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise SystemExit(f"Required JSON file not found: {path}") from error
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise SystemExit(f"Could not read valid JSON from {path}: {error}") from error

    if not isinstance(data, dict):
        raise SystemExit(f"Expected a JSON object at the top level: {path}")
    return data


def required_string(data: Dict[str, Any], dotted_key: str, source: Path) -> str:
    """Return a non-empty nested string or stop with a useful validation error."""
    value: Any = data
    for part in dotted_key.split("."):
        if not isinstance(value, dict) or part not in value:
            raise SystemExit(f"Missing translation key '{dotted_key}' in {source}")
        value = value[part]
    if not isinstance(value, str) or not value.strip():
        raise SystemExit(f"Translation key '{dotted_key}' must be a non-empty string in {source}")
    return value


def validate_same_structure(left: Any, right: Any, left_name: str, right_name: str, path: str = "") -> None:
    """Ensure language dictionaries expose exactly the same nested keys and value types."""
    if isinstance(left, dict) and isinstance(right, dict):
        left_keys = set(left)
        right_keys = set(right)
        if left_keys != right_keys:
            missing_right = sorted(left_keys - right_keys)
            missing_left = sorted(right_keys - left_keys)
            details = []
            if missing_right:
                details.append(f"missing in {right_name}: {', '.join(missing_right)}")
            if missing_left:
                details.append(f"missing in {left_name}: {', '.join(missing_left)}")
            raise SystemExit(f"Translation structure differs at '{path or '<root>'}': {'; '.join(details)}")
        for key in sorted(left_keys):
            next_path = f"{path}.{key}" if path else str(key)
            validate_same_structure(left[key], right[key], left_name, right_name, next_path)
        return

    if isinstance(left, dict) != isinstance(right, dict):
        raise SystemExit(f"Translation value types differ at '{path}' between {left_name} and {right_name}")

    if isinstance(left, list) != isinstance(right, list):
        raise SystemExit(f"Translation value types differ at '{path}' between {left_name} and {right_name}")

    if not isinstance(left, (dict, list)) and not isinstance(right, (dict, list)):
        if type(left) is not type(right):
            raise SystemExit(f"Translation value types differ at '{path}' between {left_name} and {right_name}")


def escape(value: Any) -> str:
    """Escape translated values for safe insertion into HTML text or attributes."""
    return html.escape(str(value), quote=True)


def render_template(template: str, values: Dict[str, Any], raw_values: Optional[Dict[str, str]] = None) -> str:
    """Replace {{TOKEN}} placeholders; raw_values are trusted generated HTML fragments."""
    raw_values = raw_values or {}
    combined = dict(values)
    combined.update(raw_values)

    token_pattern = re.compile(r"\{\{([A-Z][A-Z0-9_]*)\}\}")

    def replace(match) -> str:
        key = match.group(1)
        if key not in combined:
            raise SystemExit(f"Unknown template placeholder: {{{{{key}}}}}")
        if key in raw_values:
            return raw_values[key]
        return escape(values[key])

    rendered = token_pattern.sub(replace, template)
    leftovers = re.findall(r"\{\{.*?\}\}", rendered)
    if leftovers:
        raise SystemExit(f"Unresolved template placeholder(s): {', '.join(leftovers)}")
    return rendered


def write_text_atomic(destination: Path, content: str, mode: int = 0o644) -> None:
    """Write UTF-8 text via a temporary file to avoid leaving partial output."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary_name: Optional[str] = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=destination.parent,
            prefix=f".{destination.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary:
            temporary.write(content)
            temporary_name = temporary.name
        os.chmod(temporary_name, mode)
        os.replace(temporary_name, destination)
    finally:
        if temporary_name and os.path.exists(temporary_name):
            os.unlink(temporary_name)


def find_error_page_codes(directory: Path):
    """Discover generated 4xx/5xx HTML pages from their filenames."""
    if not directory.is_dir():
        raise SystemExit(f"Error-page output directory does not exist: {directory}")

    codes: List[str] = []
    for path in directory.glob("*.html"):
        if not re.fullmatch(r"\d{3}", path.stem):
            continue
        code_number = int(path.stem)
        if not 400 <= code_number <= 599:
            raise SystemExit(f"Unexpected non-error HTTP status page filename: {path.name}")
        codes.append(path.stem)
    return sorted(codes, key=int)
