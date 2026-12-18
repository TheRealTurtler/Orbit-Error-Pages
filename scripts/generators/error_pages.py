"""Generate standalone HTTP error pages from the shared HTML template."""

from pathlib import Path
from typing import Any, Dict, List, Tuple

from .common import load_json, render_template, required_string, write_text_atomic

PAGE_FIELDS = (
    "eyebrow",
    "title",
    "description",
    "detail",
    "footer",
    "pageTitle",
    "codeLabel",
)
COMMON_FIELDS = (
    "site.header",
    "site.footer",
    "navigation.home",
    "controls.motionAria",
    "controls.motionLabel",
    "controls.languageNav",
    "controls.languageDE",
    "controls.languageEN",
)


def generate_error_pages(project_root: Path, language: str, output_dir: Path) -> Tuple[Dict[str, Any], List[str]]:
    template_path = project_root / "templates" / "error.html"
    translation_path = project_root / "public" / "translations" / f"error-{language}.json"

    if not template_path.is_file():
        raise SystemExit(f"Error-page template not found: {template_path}")

    template = template_path.read_text(encoding="utf-8")
    translations = load_json(translation_path)
    pages = translations.get("pages")
    if not isinstance(pages, dict) or not pages:
        raise SystemExit(f"The translation file must contain a non-empty 'pages' object: {translation_path}")

    common = {key: required_string(translations, key, translation_path) for key in COMMON_FIELDS}
    codes = sorted(pages, key=lambda value: int(value) if str(value).isdigit() else 10000)

    for code in codes:
        if not isinstance(code, str) or len(code) != 3 or not code.isdigit() or not 400 <= int(code) <= 599:
            raise SystemExit(f"Invalid HTTP error status-code key in {translation_path}: {code!r}")
        page = pages[code]
        if not isinstance(page, dict):
            raise SystemExit(f"Translation entry for HTTP {code} must be an object in {translation_path}")
        for field in PAGE_FIELDS:
            required_string(page, field, translation_path)

    # Remove stale generated status pages only; leave any non-numeric/custom files untouched.
    output_dir.mkdir(parents=True, exist_ok=True)
    valid_codes = set(codes)
    for existing in output_dir.glob("*.html"):
        if existing.stem.isdigit() and len(existing.stem) == 3 and existing.stem not in valid_codes:
            existing.unlink()

    for code in codes:
        page = pages[code]
        values = {
            "LANGUAGE": language,
            "ERROR_CODE": code,
            "SITE_HEADER": common["site.header"],
            "SITE_FOOTER": common["site.footer"],
            "MOTION_ARIA": common["controls.motionAria"],
            "MOTION_LABEL": common["controls.motionLabel"],
            "LANGUAGE_NAV": common["controls.languageNav"],
            "LANGUAGE_DE": common["controls.languageDE"],
            "LANGUAGE_EN": common["controls.languageEN"],
            "NAV_HOME": common["navigation.home"],
            "PAGE_TITLE": page["pageTitle"],
            "EYEBROW": page["eyebrow"],
            "CODE_LABEL": page["codeLabel"],
            "TITLE": page["title"],
            "DESCRIPTION": page["description"],
            "DETAIL": page["detail"],
            "PAGE_FOOTER": page["footer"],
        }
        rendered = render_template(template, values)
        if "__ORBIT_ERROR_URL__" not in rendered:
            raise SystemExit("The error template must retain the __ORBIT_ERROR_URL__ Apache token.")
        write_text_atomic(output_dir / f"{code}.html", rendered)

    print(f"Generated {len(codes)} error pages ({language}) from {template_path} + {translation_path}")
    return translations, codes
