#!/usr/bin/env python3
"""Orchestrate the Orbit Space error-page and gallery generators."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any, Dict

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from generators.common import load_json, normalize_base_path, required_string, validate_same_structure  # noqa: E402
from generators.error_pages import generate_error_pages  # noqa: E402
from generators.gallery import generate_gallery  # noqa: E402

SUPPORTED_LANGUAGES = ("en", "de")


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate Orbit Space's static HTTP error pages and public gallery."
    )
    parser.add_argument(
        "--language", "--lang",
        default="en",
        choices=SUPPORTED_LANGUAGES,
        help="Language used for the static HTML fallback (default: en).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=PROJECT_ROOT / "public" / "errors",
        help="Output directory for generated error HTML pages (default: public/errors).",
    )
    parser.add_argument(
        "--base-path",
        metavar="PATH",
        default=None,
        help=(
            "Optional root-relative public URL prefix, e.g. '/orbit-error-pages/'. "
            "When omitted, the __ORBIT_ERROR_URL__ token is retained for Apache mod_substitute."
        ),
    )
    return parser.parse_args()


def validate_translation_sets() -> Dict[str, Dict[str, Any]]:
    """Validate key parity across languages and ensure no duplicate gallery pages exist."""
    loaded: Dict[str, Dict[str, Any]] = {}
    for language in SUPPORTED_LANGUAGES:
        error_path = PROJECT_ROOT / "public" / "translations" / f"error-{language}.json"
        gallery_path = PROJECT_ROOT / "public" / "translations" / f"gallery-{language}.json"
        error_data = load_json(error_path)
        gallery_data = load_json(gallery_path)
        if not isinstance(error_data.get("pages"), dict) or not error_data["pages"]:
            raise SystemExit(f"Missing or empty 'pages' object in {error_path}")
        if "pages" in gallery_data:
            raise SystemExit(
                f"Duplicate status-code translations found in {gallery_path}. "
                "Status text must only be maintained in error-<language>.json."
            )
        if not isinstance(gallery_data.get("gallery"), dict):
            raise SystemExit(f"Missing 'gallery' object in {gallery_path}")

        for key in (
            "site.header", "site.footer", "navigation.home",
            "controls.motionAria", "controls.motionLabel", "controls.languageNav",
            "controls.languageDE", "controls.languageEN",
        ):
            required_string(error_data, key, error_path)

        required_page_fields = (
            "eyebrow", "title", "description", "detail",
            "footer", "pageTitle", "codeLabel",
        )
        for code, page in error_data["pages"].items():
            if not isinstance(code, str) or len(code) != 3 or not code.isdigit() or not 400 <= int(code) <= 599:
                raise SystemExit(f"Invalid HTTP error status-code key in {error_path}: {code!r}")
            if not isinstance(page, dict):
                raise SystemExit(f"Translation entry for HTTP {code} must be an object in {error_path}")
            for field in required_page_fields:
                required_string(error_data, f"pages.{code}.{field}", error_path)

        required_gallery_fields = (
            "eyebrow", "title", "intro", "clientKicker", "clientTitle",
            "clientDescription", "serverKicker", "serverTitle", "serverDescription",
            "totalPages", "statusPages", "note", "overview", "footerMeta",
        )
        for field in required_gallery_fields:
            required_string(gallery_data, f"gallery.{field}", gallery_path)

        loaded[language] = {"error": error_data, "gallery": gallery_data}

    validate_same_structure(
        loaded["en"]["error"], loaded["de"]["error"],
        "error-en.json", "error-de.json"
    )
    validate_same_structure(
        loaded["en"]["gallery"], loaded["de"]["gallery"],
        "gallery-en.json", "gallery-de.json"
    )
    return loaded


def main() -> int:
    args = parse_arguments()
    base_path = None if args.base_path is None else normalize_base_path(args.base_path)
    validate_translation_sets()
    selected = args.language
    output_dir = args.output_dir
    if not output_dir.is_absolute():
        output_dir = PROJECT_ROOT / output_dir

    print("Generating Orbit error pages and gallery...")
    print(f"Language: {selected}")
    print(f"Base path: {base_path if base_path is not None else '(none)'}")
    print(f"Output directory: {output_dir}")

    # The error generator runs first. The gallery then discovers the HTML files
    # actually present in the generated output directory. Both receive the same
    # optional path so that every generated link and asset URL stays consistent.
    error_data, _codes = generate_error_pages(PROJECT_ROOT, selected, output_dir, base_path)
    generate_gallery(PROJECT_ROOT, selected, error_data, output_dir, base_path)

    print("Generation completed successfully.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("Generation interrupted.", file=sys.stderr)
        raise SystemExit(130)
