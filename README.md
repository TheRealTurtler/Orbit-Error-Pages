# Orbit Space — Apache Error Pages

A bilingual (English/German) collection of space-themed HTTP error pages for Apache. The pages are static HTML with one shared stylesheet and small local JavaScript files. No Docker, backend, CDN, web fonts, or third-party runtime dependencies are required.

The individual error pages are generated from one HTML template and a selected error translation file. The gallery and error pages use separate localization modules and separate translation dictionaries, so each page loads only the text it needs.

## Features

- 49 standalone error pages (standard HTTP status codes plus selected legacy and provider-specific codes).
- English HTML fallback by default; optional German fallback generation.
- Separate English/German dictionaries for error pages and the public gallery.
- Shared, commented CSS stylesheet.
- Optional pointer parallax with three star layers.
- Occasional comets / shooting stars.
- Background-effects switch and reduced-motion support.
- Safe same-origin previous-page navigation with a homepage fallback.
- Static files only; Apache serves HTML, CSS, JavaScript, and JSON directly.
- AI-assisted project creation. The design, wording, code, and documentation were created with AI assistance and should be reviewed before production use.

## Project layout

```text
orbit-error-pages/
├── apache/
│   └── orbit-error-pages.conf
├── public/
│   ├── index.html
│   ├── errors/                    # Generated HTML pages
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
│   └── generate-error-pages.sh
└── templates/
    └── error.html
```

Only `public/` should be exposed by the web server. Keep `templates/`, `scripts/`, `apache/`, and repository metadata outside the public web space.

## Localization behavior

The error pages and gallery are deliberately independent:

- Error pages load only `error-en.json` or `error-de.json` through `error-localization.js`.
- The public gallery loads only `gallery-en.json` or `gallery-de.json` through `gallery-localization.js`.
- Both modules use the same localStorage key (`orbit-space-error-pages-language`) so the visitor's language choice is shared between the gallery and error pages.
- On initial load, the saved choice takes priority, followed by the browser language. English is the fallback.
- Only the selected language file is requested initially. The other language is fetched only if the visitor switches language.
- The static HTML remains fully readable in English when JavaScript or a translation file is unavailable.

The gallery's total, client, and server page counts are calculated from the actual `.error-card` elements, not hard-coded in JavaScript or the translation files.

## Generate or regenerate error pages

Requirements: Bash and Python 3. The generator checks for `python3` and the required standard-library modules before doing any work. No `jq`, `pip`, or third-party Python packages are needed.

From the repository root:

```bash
chmod +x scripts/generate-error-pages.sh

# Generate English HTML fallback pages (default)
./scripts/generate-error-pages.sh

# Generate German HTML fallback pages
./scripts/generate-error-pages.sh --language de
```

The generator reads:

- `templates/error.html` — shared HTML structure.
- `public/translations/error-en.json` or `error-de.json` — fallback strings and the list of status codes to generate.

It writes one file per key in `pages` to `public/errors/`, for example `public/errors/404.html`. Existing generated files are overwritten atomically. The script does not delete unrelated files from the output directory.

The generator does not need to know the public URL. The template retains the `__ORBIT_ERROR_URL__` token, and Apache replaces it when serving HTML responses. Changing the public URL therefore does not require regenerating the pages.

### Add another error page

1. Add a new three-digit key under `pages` in both `public/translations/error-en.json` and `public/translations/error-de.json`.
2. Provide these fields in each language: `eyebrow`, `title`, `description`, `detail`, `footer`, `pageTitle`, and `codeLabel`.
3. Add the card caption (`eyebrow` and `title`) to the corresponding `pages` entry in `gallery-en.json` and `gallery-de.json` if the new page should appear in the public gallery.
4. Run `./scripts/generate-error-pages.sh`.
5. Add an `ErrorDocument` mapping in the Apache configuration only if your Apache version accepts that status code.

## Apache installation (Debian / Raspberry Pi OS)

The intended repository location is `/var/www/orbit-error-pages`.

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

The configuration publishes only `/var/www/orbit-error-pages/public/` at `/orbit-error/`. It denies access to the repository root and permits only GET and HEAD requests to public files.

The `__ORBIT_ERROR_URL__` placeholder is replaced by `mod_substitute`. The `filter-errordocs` environment flag is set for the generated error directory so the substitution filter also runs on genuine non-2xx ErrorDocument responses, not only direct HTTP 200 requests.

If the symlink already exists, do not create it again. Update the repository with Git, regenerate the pages if needed, and run `apachectl configtest` before reloading Apache after configuration changes.

### Permissions

Apache should have read-only access to `public/`. It must not be able to modify the repository or the Apache configuration. On a standard Debian/Raspberry Pi OS Apache installation, the worker account is usually `www-data`; verify this on your system before applying ownership or group permissions.

## Apache compatibility note

Some Apache builds do not accept every registered HTTP status code in an `ErrorDocument` directive. In the supplied configuration, status 425 is intentionally commented out because it is not recognized by some installed Apache versions. The HTML page remains available directly. Status 418 is also left unmapped by default. Provider-specific codes (509 and 520–526 / 530) are commented out and should only be enabled when the relevant proxy or hosting layer actually emits them.

Errors generated upstream by a CDN or reverse proxy may need to be customized at that upstream layer; Apache cannot replace an error page that never reaches it.

## License and AI assistance

Choose and add a repository license before redistributing this project. The project was created with AI assistance, including code and text generation. Review the output, check local Apache compatibility, and test it in your own environment before relying on it in production.
