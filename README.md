# Orbit Space — Apache Error Pages

A bilingual (English/German) collection of space-themed HTTP error pages for Apache 2.4. The pages are static HTML with one shared stylesheet and small local JavaScript files. No Docker, backend, CDN, web fonts, build framework, or third-party runtime dependency is required.

The project includes a public gallery, reusable HTML templates, JSON translations, and a Python-based generator. A small Bash wrapper checks for Python 3 and starts the generator.

## Features

- 49 generated HTTP error pages, including standard, legacy, and provider-specific codes.
- One shared HTML template for all individual error pages.
- A gallery generated from the actual files in `public/errors/`.
- No duplicated status-code descriptions: the gallery reads labels and titles from the error-page translation files.
- Separate English and German dictionaries for error pages and gallery interface copy.
- Only the selected language is requested on initial load. The other language is fetched only after a manual language switch.
- English static HTML fallback by default; use `--language de` to generate German fallback HTML.
- Safe same-origin previous-page navigation with a homepage fallback.
- Three-layer pointer parallax, occasional shooting stars, a background-effects switch, and `prefers-reduced-motion` support.
- `darkreader-lock` and `color-scheme: dark` metadata to prevent Dark Reader from applying a second dark theme.
- Static files only. No PHP, Python server, or runtime service is needed to serve the pages.
- Apache URL prefix is defined once and substituted at response time by `mod_substitute`.

## Project structure

```text
orbit-error-pages/
├── apache/
│   └── orbit-error-pages.conf
├── public/
│   ├── index.html                 # Generated public gallery
│   ├── errors/                    # Generated individual error pages
│   ├── css/
│   │   └── error-pages.css
│   ├── js/
│   │   ├── error-localization.js
│   │   ├── gallery-localization.js
│   │   ├── navigation.js
│   │   └── space-effects.js
│   └── translations/
│       ├── error-en.json
│       ├── error-de.json
│       ├── gallery-en.json
│       └── gallery-de.json
├── scripts/
│   ├── generate-error-pages.sh   # Thin Bash wrapper
│   ├── generate.py               # Generator entry point
│   └── generators/
│       ├── __init__.py
│       ├── common.py
│       ├── error_pages.py
│       └── gallery.py
├── templates/
│   ├── error.html
│   └── gallery.html
└── README.md
```

## Generate the pages and gallery

Requirements: Bash and Python 3. The generator uses Python's standard library only. No `pip`, `jq`, or third-party Python packages are needed.

From the repository root:

```bash
chmod +x scripts/generate-error-pages.sh

# Generate English static fallback pages (default)
./scripts/generate-error-pages.sh

# Generate German static fallback pages
./scripts/generate-error-pages.sh --language de
```

The Bash script is intentionally only a wrapper. All generation and validation logic is kept in `.py` files. It invokes Python with bytecode writing disabled, so running the generator does not create `__pycache__` directories in the repository.

Every run performs the following steps:

1. Validate the English and German translation structures.
2. Generate individual error pages from `templates/error.html` and the selected `error-<language>.json` file.
3. Remove stale three-digit generated HTML files that no longer have a corresponding translation entry. Other files are left untouched.
4. Scan the actual generated HTML files in `public/errors/`.
5. Generate `public/index.html` from `templates/gallery.html`, building the client and server sections from those discovered files.
6. Read each card's eyebrow and title directly from the selected error translation dictionary.

The gallery contains no hard-coded status-code list and no duplicated per-code translations. Its total, client, and server counts are generated from the actual output files.

### Generator options

```text
./scripts/generate-error-pages.sh [--language en|de] [--output-dir DIR]
```

`--language` selects the language used for the static HTML fallback. It defaults to `en`.

`--output-dir` changes the directory receiving generated error pages. The gallery is still written to `public/index.html` and is built from the files found in that output directory. For normal use, keep the default `public/errors/` directory.

## Translation files

All status-specific wording is maintained only in:

- `public/translations/error-en.json`
- `public/translations/error-de.json`

Each `pages` entry provides the full error-page copy and the shorter eyebrow/title used by the gallery. To add or remove a status page, update the `pages` object in both error dictionaries and run the generator.

Gallery-only interface text is maintained separately in:

- `public/translations/gallery-en.json`
- `public/translations/gallery-de.json`

These files contain only the `gallery` object. Do not add status-code descriptions to them; the generator and browser localization load those from the error dictionaries.

The language selection is shared between the gallery and error pages using the `orbit-space-error-pages-language` localStorage key. The initial selection uses the saved choice, then the browser language, then English.

## Apache installation (Debian / Raspberry Pi OS)

The intended repository location is `/var/www/orbit-error-pages`. Only the `public/` directory is published, at `/orbit-error/` by default.

Enable the modules used by the configuration:

```bash
sudo a2enmod alias authz_core env filter mime substitute
```

Create a symlink so Apache reads the version-controlled configuration directly from the repository:

```bash
sudo ln -s \
  /var/www/orbit-error-pages/apache/orbit-error-pages.conf \
  /etc/apache2/conf-available/orbit-error-pages.conf

sudo a2enconf orbit-error-pages
sudo apachectl configtest
sudo systemctl reload apache2
```

If the symlink already exists, do not create it again. The repository and Apache configuration must not be writable by the Apache worker account.

### Public URL prefix

The public URL prefix is defined once in `apache/orbit-error-pages.conf`:

```apache
Define ORBIT_ERROR_URL "/orbit-error/"
```

The HTML templates retain the `__ORBIT_ERROR_URL__` token. Apache replaces it in HTML responses using `mod_substitute`, so changing the public prefix does not require editing generated HTML or running the generator again.

### Genuine error responses

The configuration sets `filter-errordocs` for the generated error directory. This is required because Apache normally skips output filters for non-2xx error responses. Keep this setting in place so URL-token substitution also works when a real 404, 403, or other error invokes a local `ErrorDocument`.

Some Apache builds do not accept every registered HTTP status code in an `ErrorDocument` directive. In the supplied configuration, status 425 is commented out because some installed Apache versions reject it. Status 418 is also left unmapped by default. Provider-specific codes (509 and 520–526 / 530) are commented out and should only be enabled when the relevant proxy or hosting layer actually emits them.

Errors generated upstream by a CDN or reverse proxy may need to be customized at that upstream layer; Apache cannot replace an error page that never reaches it.

## Dark Reader and color scheme

Both HTML templates include:

```html
<meta name="color-scheme" content="dark">
<meta name="darkreader-lock">
```

The shared stylesheet also declares `color-scheme: dark`. This tells supporting browsers that the design is already dark and asks the Dark Reader extension not to apply a second automatic theme.

## Accessibility and motion

The background-effects switch controls the CSS animations and pointer parallax. The effects are disabled when the visitor's operating system requests reduced motion (`prefers-reduced-motion: reduce`). The switch remains a native HTML checkbox, so the background animations can still be paused when JavaScript is unavailable.

## License and AI assistance

No license is included. Add a repository license before redistributing this project.

This project was created with AI assistance, including design exploration, code, translations, and documentation. AI-generated output can contain mistakes; review the source, verify translations, and test the Apache configuration and browser behavior in your own environment before using it in production.
