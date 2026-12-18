"""Generate the public gallery from the actual generated error-page files."""

from pathlib import Path
from typing import Any, Dict

from .common import escape, find_error_page_codes, load_json, render_template, required_string, write_text_atomic

GALLERY_FIELDS = (
    "eyebrow",
    "title",
    "intro",
    "clientKicker",
    "clientTitle",
    "clientDescription",
    "serverKicker",
    "serverTitle",
    "serverDescription",
    "totalPages",
    "statusPages",
    "note",
    "overview",
    "footerMeta",
)


def make_card(code: str, page: Dict[str, Any]) -> str:
    eyebrow = escape(page["eyebrow"])
    title = escape(page["title"])
    return f'''          <a class="error-card" href="__ORBIT_ERROR_URL__errors/{code}.html">
            <span class="error-card-top">
              <span class="error-card-protocol">HTTP</span>
              <span class="error-card-code">{code}</span>
              <span class="error-card-arrow" aria-hidden="true">↗</span>
            </span>
            <span class="error-card-eyebrow" data-i18n="pages.{code}.eyebrow">{eyebrow}</span>
            <span class="error-card-title" data-i18n="pages.{code}.title">{title}</span>
          </a>'''


def generate_gallery(
    project_root: Path,
    language: str,
    error_translations: Dict[str, Any],
    error_output_dir: Path,
) -> Path:
    template_path = project_root / "templates" / "gallery.html"
    gallery_translation_path = project_root / "public" / "translations" / f"gallery-{language}.json"
    output_path = project_root / "public" / "index.html"

    if not template_path.is_file():
        raise SystemExit(f"Gallery template not found: {template_path}")

    template = template_path.read_text(encoding="utf-8")
    gallery_translations = load_json(gallery_translation_path)
    gallery = gallery_translations.get("gallery")
    if not isinstance(gallery, dict):
        raise SystemExit(f"The gallery translation file must contain a 'gallery' object: {gallery_translation_path}")

    # The gallery dictionary must contain interface copy only. Status descriptions
    # are read from error-<language>.json to avoid maintaining them twice.
    if "pages" in gallery_translations:
        raise SystemExit(
            f"Duplicate status-code translations are not allowed in {gallery_translation_path}; "
            "keep all status text in error-<language>.json."
        )

    gallery_values = {field: required_string(gallery_translations, f"gallery.{field}", gallery_translation_path)
                      for field in GALLERY_FIELDS}
    error_pages = error_translations.get("pages")
    if not isinstance(error_pages, dict):
        raise SystemExit("The selected error translation file has no 'pages' object.")

    codes = find_error_page_codes(error_output_dir)

    if not codes:
        raise SystemExit(f"No generated HTTP error pages were found in {error_output_dir}")

    missing = [code for code in codes if code not in error_pages]
    if missing:
        raise SystemExit(
            f"Missing status-code translations in error-{language}.json for generated files: {', '.join(missing)}"
        )

    client_codes = [code for code in codes if 400 <= int(code) <= 499]
    server_codes = [code for code in codes if 500 <= int(code) <= 599]

    def validate_card_translation(code: str) -> None:
        page = error_pages[code]
        if not isinstance(page, dict):
            raise SystemExit(f"Translation entry for HTTP {code} must be an object.")
        required_string(error_translations, f"pages.{code}.eyebrow", project_root / "public" / "translations" / f"error-{language}.json")
        required_string(error_translations, f"pages.{code}.title", project_root / "public" / "translations" / f"error-{language}.json")

    for code in codes:
        validate_card_translation(code)

    client_cards = "\n".join(make_card(code, error_pages[code]) for code in client_codes)
    server_cards = "\n".join(make_card(code, error_pages[code]) for code in server_codes)

    error_common = error_translations
    values = {
        "LANGUAGE": language,
        "SITE_HEADER": required_string(error_common, "site.header", project_root / "public" / "translations" / f"error-{language}.json"),
        "SITE_FOOTER": required_string(error_common, "site.footer", project_root / "public" / "translations" / f"error-{language}.json"),
        "MOTION_ARIA": required_string(error_common, "controls.motionAria", project_root / "public" / "translations" / f"error-{language}.json"),
        "MOTION_LABEL": required_string(error_common, "controls.motionLabel", project_root / "public" / "translations" / f"error-{language}.json"),
        "LANGUAGE_NAV": required_string(error_common, "controls.languageNav", project_root / "public" / "translations" / f"error-{language}.json"),
        "LANGUAGE_DE": required_string(error_common, "controls.languageDE", project_root / "public" / "translations" / f"error-{language}.json"),
        "LANGUAGE_EN": required_string(error_common, "controls.languageEN", project_root / "public" / "translations" / f"error-{language}.json"),
        "GALLERY_DESCRIPTION": gallery_values["intro"],
        "GALLERY_TITLE": gallery_values["title"],
        "GALLERY_EYEBROW": gallery_values["eyebrow"],
        "GALLERY_INTRO": gallery_values["intro"],
        "GALLERY_OVERVIEW": gallery_values["overview"],
        "TOTAL_COUNT": str(len(codes)),
        "TOTAL_PAGES_LABEL": gallery_values["totalPages"],
        "CLIENT_KICKER": gallery_values["clientKicker"],
        "CLIENT_TITLE": gallery_values["clientTitle"],
        "CLIENT_DESCRIPTION": gallery_values["clientDescription"],
        "CLIENT_COUNT": str(len(client_codes)),
        "STATUS_PAGES_LABEL": gallery_values["statusPages"],
        "SERVER_KICKER": gallery_values["serverKicker"],
        "SERVER_TITLE": gallery_values["serverTitle"],
        "SERVER_DESCRIPTION": gallery_values["serverDescription"],
        "SERVER_COUNT": str(len(server_codes)),
        "GALLERY_NOTE": gallery_values["note"],
        "GALLERY_FOOTER_META": gallery_values["footerMeta"],
    }
    rendered = render_template(template, values, {
        "CLIENT_CARDS": client_cards,
        "SERVER_CARDS": server_cards,
    })
    if "__ORBIT_ERROR_URL__" not in rendered:
        raise SystemExit("The gallery template must retain the __ORBIT_ERROR_URL__ Apache token.")

    write_text_atomic(output_path, rendered)
    print(
        f"Generated gallery: {output_path} ({len(codes)} total, "
        f"{len(client_codes)} client, {len(server_codes)} server; language {language})"
    )
    return output_path
