# Orbit Space — Apache Error Pages

A bilingual (English/German) collection of space-themed HTTP error pages for Apache. The pages are static HTML with one shared stylesheet and small local JavaScript files. No Docker, backend, CDN, web fonts, or third-party runtime dependencies are required.

The individual error pages are generated from one HTML template and the English translation file. This keeps the markup consistent and avoids editing dozens of HTML files by hand.

## Features

- 49 standalone error pages (standard HTTP status codes plus selected legacy and provider-specific codes).
- English HTML fallback content; German and English localization through JSON dictionaries.
- Shared, commented CSS stylesheet.
- Optional pointer parallax with three star layers.
- Existing occasional comets / shooting stars.
- Background-effects switch and reduced-motion support.
- Safe same-origin previous-page navigation with a homepage fallback.
- Static files only; Apache serves the HTML, CSS, JavaScript, and JSON directly.
- AI-assisted project creation. The design, wording, code, and documentation were created with assistance from an AI system and should be reviewed before production use.

## Project layout

```text
orbit-error-pages/
├── apache/
│   └── orbit-error-pages.conf
├── public/
│   ├── index.html
│   ├── errors/                 # Generated HTML pages
│   ├── css/error-pages.css
│   ├── js/
│   │   ├── localization.js
│   │   ├── navigation.js
│   │   └── space-effects.js
│   └── translations/
│       ├── en.json
│       └── de.json
├── scripts/
│   └── generate-error-pages.sh
└── template/
    └── error.html
```

Only `public/` should be exposed by the web server. Keep `template/`, `scripts/`, `apache/`, and the repository metadata outside the public web space.

## Generate or regenerate error pages

Requirements: Bash and Python 3. The generator checks for `python3` at startup and exits with an installation hint if it is unavailable. It uses only Python's standard library; no `jq`, `pip`, or third-party packages are needed.

From the repository root:

```bash
chmod +x scripts/generate-error-pages.sh
./scripts/generate-error-pages.sh
```

The generator reads:

- `template/error.html` — shared HTML structure.
- `public/translations/en.json` — English fallback strings and the list of status codes to generate.

It writes one file per key in `pages` to `public/errors/`, for example `public/errors/404.html`. Existing generated files are overwritten atomically. The script does not delete unrelated files from the output directory.

### Public URL prefix and Apache placeholder

The template uses the literal token `__ORBIT_ERROR_URL__` for its CSS and JavaScript URLs. The generator deliberately leaves this token untouched and does not need to know the public URL.

Apache replaces the token when it serves an HTML error page. Set the public URL prefix once in `apache/orbit-error-pages.conf`:

```apache
Define ORBIT_ERROR_URL "/orbit-error/"
```

The same variable is used by the `Alias` and all `ErrorDocument` directives. If you change the prefix, edit this one `Define`, run `apachectl configtest`, and reload Apache. You do not need to regenerate the HTML pages.

The response-time replacement uses `mod_filter` and `mod_substitute`. On Debian / Raspberry Pi OS, enable them with:

```bash
sudo a2enmod filter substitute
```

The replacement is limited to HTML files in `public/errors/`; JSON, CSS, JavaScript, and the public gallery are served without substitution.

### Add another error page

1. Add a new three-digit key under `pages` in both `public/translations/en.json` and `public/translations/de.json`.
2. Provide these fields in each language: `eyebrow`, `title`, `description`, `detail`, `footer`, `pageTitle`, and `codeLabel`.
3. Run `./scripts/generate-error-pages.sh`.
4. Add an `ErrorDocument` mapping in the Apache configuration only if your Apache version accepts that status code.

The generated HTML always uses English as its no-JavaScript fallback. `localization.js` can then replace all marked text from the selected language JSON file.

## Apache installation (Debian / Raspberry Pi OS)

The intended repository location is `/var/www/orbit-error-pages`.

Create a symlink so Apache reads the version-controlled configuration directly from the repository:

```bash
sudo a2enmod filter substitute

sudo ln -s \
  /var/www/orbit-error-pages/apache/orbit-error-pages.conf \
  /etc/apache2/conf-available/orbit-error-pages.conf

sudo a2enconf orbit-error-pages
sudo apachectl configtest
sudo systemctl reload apache2
```

The configuration publishes only `/var/www/orbit-error-pages/public/` at the URL prefix set by `ORBIT_ERROR_URL` (default: `/orbit-error/`). It denies access to the repository root and permits only GET and HEAD requests to public files. It also replaces `__ORBIT_ERROR_URL__` in generated error-page HTML at request time; enable `mod_filter` and `mod_substitute` as shown above.

If the symlink already exists, do not create it again. Update the repository with Git, regenerate the pages if needed, and run `apachectl configtest` before reloading Apache after configuration changes.

### Permissions

Apache should have read-only access to `public/`. It must not be able to modify the repository or the Apache configuration. On a standard Debian/Raspberry Pi OS Apache installation, the worker account is usually `www-data`; verify this on your system before applying ownership or group permissions.

## Important Apache compatibility note

Some Apache builds do not accept every registered HTTP status code in an `ErrorDocument` directive. In the supplied configuration, status 425 is intentionally commented out because it is not recognized by some installed Apache versions. The HTML page remains available directly. Status 418 is also left unmapped by default. Provider-specific codes (509 and 520–526 / 530) are commented out and should only be enabled when the relevant proxy or hosting layer actually emits them.

Errors generated upstream by a CDN or reverse proxy may need to be customized at that upstream layer; Apache cannot replace an error page that never reaches it.

## License and AI assistance

Choose and add a repository license before redistributing this project. The project was created with AI assistance, including code and text generation. Review the output, check local Apache compatibility, and test it in your own environment before relying on it in production.
