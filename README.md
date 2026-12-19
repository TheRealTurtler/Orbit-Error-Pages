[![Deploy gallery to GitHub Pages](https://github.com/TheRealTurtler/Orbit-Error-Pages/actions/workflows/deploy-pages.yml/badge.svg?branch=main)](https://github.com/TheRealTurtler/Orbit-Error-Pages/actions/workflows/deploy-pages.yml)

# Orbit Space — Apache Error Pages

A bilingual collection of space-themed HTTP error pages for Apache HTTP Server 2.4. Orbit includes a generated gallery, 49 individual error pages, lightweight browser-side localization, and a Python-based generator.

The pages share one stylesheet and use local JavaScript and JSON files. No Docker, backend service, CDN, web font, or third-party runtime library is required.

## Preview

Explore the live demo of Orbit Error Pages:

[**→ View Live Demo ←**](https://therealturtler.github.io/Orbit-Error-Pages/)

## Screenshots

<p align="center">
  <img src="docs/screenshots/error-404.png" alt="Orbit Space HTTP 404 error page" width="48%">
  <img src="docs/screenshots/error-503.png" alt="Orbit Space HTTP 503 error page" width="48%">
</p>

<p align="center"><em>HTTP 404 and HTTP 503 error pages</em></p>

<p align="center">
  <img src="docs/screenshots/gallery.png" alt="Orbit Space error-page gallery" width="85%">
</p>

<p align="center"><em>Orbit Space error-page gallery</em></p>

## Supported status codes

The project currently provides **49 generated error pages**.

### Client errors — 29 pages (400–499)

`400–418`, `421–426`, `428`, `429`, `431`, `451`

### Server errors — 20 pages (500–599)

`500–511`, `520–526`, `530`

All pages are generated as static HTML files. The supplied Apache configuration enables **37 `ErrorDocument` mappings** by default. Some included pages are intentionally not mapped automatically:

- **418 and 510:** historical or rarely used status codes.
- **425:** left disabled for compatibility with Apache builds that do not accept it as an `ErrorDocument` target.
- **509 and 520–526 / 530:** provider- or proxy-specific status codes. Enable these only when the corresponding upstream service actually returns them.

A page can be opened directly even when its Apache `ErrorDocument` mapping is disabled. Review the comments in `apache/orbit-error-pages.conf` before enabling optional mappings, then run `apachectl configtest`.

## Installation

The documented deployment target is Debian or Raspberry Pi OS with Apache HTTP Server 2.4. The repository is intended to live outside the web root at `/var/www/orbit-error-pages`. Only the `public/` directory is exposed by Apache.

### 1. Clone the repository

```bash
sudo git clone https://github.com/TheRealTurtler/Orbit-Error-Pages.git /var/www/orbit-error-pages
cd /var/www/orbit-error-pages
```

If the repository is already present, update it using your normal Git workflow instead.

### 2. Set read-only access for Apache

Apache needs permission to traverse the repository path and read files under `public/`, but it must not be able to modify the repository. The Apache configuration denies direct access to the repository root and publishes only `public/`.

On Raspberry Pi OS, the Apache worker normally uses the `www-data` group. Replace `pi` below with your deployment account:

```bash
sudo chown -R pi:www-data /var/www/orbit-error-pages
sudo chmod 0710 /var/www/orbit-error-pages
sudo find /var/www/orbit-error-pages/public -type d -exec chmod 0750 {} +
sudo find /var/www/orbit-error-pages/public -type f -exec chmod 0640 {} +
```

Keep the repository and Apache configuration non-writable by the Apache worker account.

### 3. Enable the required Apache modules

The supplied configuration uses the following modules:

```bash
sudo a2enmod alias authz_core env filter mime setenvif substitute
```

`setenvif` is used for the global reverse-proxy exclusion. `filter` and `substitute` handle replacement of the public URL token in HTML responses. `env` is also required for applying output filters to genuine error responses.

### 4. Link and enable the Apache configuration

The Apache configuration is version-controlled inside the repository. A symlink lets Apache use that file directly, so updates to the repository also update the configuration source.

Create the symlink once:

```bash
sudo ln -s \
  /var/www/orbit-error-pages/apache/orbit-error-pages.conf \
  /etc/apache2/conf-available/orbit-error-pages.conf
```

Enable the configuration and validate it:

```bash
sudo a2enconf orbit-error-pages
sudo apachectl configtest
sudo systemctl reload apache2
```

If the symlink already exists, do not create it again. After changing the Apache configuration, always run `apachectl configtest` before reloading Apache.

### 5. Verify the installation

Replace `www.example.com` with your hostname or domain:

```bash
# Gallery — should return 200
curl -i https://www.example.com/orbit-error/

# Direct error-page file — should return 200
curl -i https://www.example.com/orbit-error/errors/404.html

# A genuine missing URL — the response should remain HTTP 404
curl -i https://www.example.com/this-page-does-not-exist
```

For a genuine error response, the body should contain the styled error page and its resource URLs should use the configured `/orbit-error/` prefix. The HTTP response must retain the original error status (for example, 404).

### 6. Generate the pages and gallery (optional)

The repository includes generated HTML files, so generation is only needed after changing templates or translations, adding/removing a status code, or choosing a different static fallback language.

The Bash script is a thin wrapper. It checks for Python 3 and then invokes the Python generator, which creates the individual error pages and builds the gallery from the generated pages.

```bash
chmod +x scripts/generate-error-pages.sh

# Generate English static fallback HTML (default)
./scripts/generate-error-pages.sh

# Generate German static fallback HTML
./scripts/generate-error-pages.sh --language de
```

The generated files are written to `public/errors/` and `public/index.html`.

### 7. Optional: use a custom base path

By default, the generator leaves the `__ORBIT_ERROR_URL__` placeholder in generated HTML. Apache replaces it at request time using `ORBIT_ERROR_URL` in the Apache configuration. This is the recommended mode for the Apache installation described above.

For static hosting that cannot perform server-side substitution, pass `--base-path` to replace the token during generation:

```bash
# Example: GitHub Pages project site
./scripts/generate-error-pages.sh --language en --base-path /Orbit-Error-Pages/

# Example: hosting at the domain root
./scripts/generate-error-pages.sh --language en --base-path /
```

The base path must begin and end with `/`. When supplied, the generator writes the resolved path into generated HTML. When omitted, the Apache placeholder is preserved. Do not use a concrete `--base-path` for the Apache deployment unless you intentionally want to bake that path into the generated files.

## Dependencies

### Build-time requirements

- **Bash** — runs the command-line wrapper.
- **Python 3** — validates JSON and generates the HTML pages and gallery. Only the Python standard library is used; no `pip` packages are required.

### Server-side requirements

- **Apache HTTP Server 2.4**.
- Apache modules: `alias`, `authz_core`, `env`, `filter`, `mime`, `setenvif`, and `substitute`.

### Browser-side requirements

- A modern browser. JavaScript is used for language switching, browser-language detection, enhanced previous-page navigation, and interactive background effects.
- The pages are static HTML/CSS/JavaScript/JSON. No server-side language or always-running application service is required.

With JavaScript disabled or translation files unavailable, the generated HTML remains readable in the selected generation language and the homepage navigation link remains available. Interactive language switching and enhanced back-navigation require JavaScript.

## Technical overview

### Project structure

```text
orbit-error-pages/
├── .github/
│   └── workflows/
│       └── deploy-pages.yml
├── apache/
│   └── orbit-error-pages.conf
├── templates/
│   ├── error.html
│   └── gallery.html
├── scripts/
│   ├── generate-error-pages.sh
│   ├── generate.py
│   └── generators/
│       ├── __init__.py
│       ├── common.py
│       ├── error_pages.py
│       └── gallery.py
└── public/
    ├── index.html                 # Generated gallery
    ├── errors/                    # Generated error pages
    ├── css/
    │   └── error-pages.css
    ├── js/
    │   ├── error-localization.js
    │   ├── gallery-localization.js
    │   ├── navigation.js
    │   └── space-effects.js
    └── translations/
        ├── error-en.json
        ├── error-de.json
        ├── gallery-en.json
        └── gallery-de.json
```

### Generation workflow

`scripts/generate-error-pages.sh` is a small Bash wrapper. It checks that `python3` is available and then runs `scripts/generate.py`. All generation and validation logic is implemented in Python.

The generator:

1. Validates the English and German error dictionaries and checks that their key structures match.
2. Generates one static HTML file per entry in the selected `error-<language>.json` file, using `templates/error.html`.
3. Removes stale generated three-digit HTML files that no longer have a corresponding translation entry. Other files are left untouched.
4. Scans the actual generated HTML files in `public/errors/`.
5. Builds the client- and server-error card lists from the discovered files and their matching status-code translations.
6. Generates `public/index.html` from `templates/gallery.html`.

The gallery does not maintain its own status-code list or duplicate status-specific wording. The error dictionaries are the single source of truth for status-specific text; the generated HTML files determine which pages are currently available to display.

### Translation model

Status-specific text is maintained in only two files:

- `public/translations/error-en.json`
- `public/translations/error-de.json`

These files contain all error-page text and the shorter labels used by the gallery cards.

Gallery interface text is maintained separately:

- `public/translations/gallery-en.json`
- `public/translations/gallery-de.json`

The gallery dictionaries contain gallery UI copy only. Do not add status-code descriptions to them; the generator and browser localization read those from the error dictionaries.

### Browser localization

- Individual error pages load `error-localization.js` and only the selected `error-<language>.json` dictionary.
- The gallery loads `gallery-localization.js`, which fetches the selected `gallery-<language>.json` and `error-<language>.json` dictionaries. The error dictionary supplies the status-code titles displayed on gallery cards.
- The other language is fetched only after the visitor manually switches language.
- A saved language choice takes precedence, followed by the browser language, with English as the fallback.
- Both localization scripts share the localStorage key `orbit-space-error-pages-language`.

The `--language` generator option controls the language embedded in static HTML. It is the fallback language when JavaScript is unavailable. Browser localization can replace the text with the visitor's preferred or saved language when JavaScript is enabled.

### Apache URL prefix, error responses, and reverse proxies

The public URL prefix is defined once in `apache/orbit-error-pages.conf`:

```apache
Define ORBIT_ERROR_URL "/orbit-error/"
```

The templates retain the `__ORBIT_ERROR_URL__` token in resource and gallery-card URLs. Apache's `mod_substitute` replaces this token in HTML responses. Changing the public prefix therefore does not require editing generated HTML or running the generator again.

The configuration also sets `filter-errordocs` for the generated error directory. This is important because Apache normally skips output filters for non-2xx error responses. Keep this setting so URL-token replacement also happens when a genuine 404, 403, 503, or other local `ErrorDocument` is returned.

The global reverse-proxy exclusion reserves the configured Orbit URL prefix across virtual hosts:

```apache
SetEnvIf Request_URI "^${ORBIT_ERROR_URL}" no-proxy=1
```

This prevents ordinary `mod_proxy` reverse-proxy rules from forwarding `/orbit-error/` requests to application backends, including stopped containers. It requires `mod_setenvif` and Apache 2.4.26 or later. If a virtual host uses `mod_rewrite` with the `[P]` flag, review that rule separately and add an explicit exclusion if needed.

Apache may reject some status codes in `ErrorDocument` directives depending on its version/build. The supplied configuration keeps selected mappings commented out for compatibility or because they are provider-specific. Errors generated by a CDN or reverse proxy before the request reaches Apache must be customized at that upstream layer.

### GitHub Pages deployment

The repository includes `.github/workflows/deploy-pages.yml`. Once GitHub Pages is enabled for the repository with **Settings → Pages → Source → GitHub Actions**, pushes to the configured branch trigger the workflow.

The workflow runs the generator with the repository's GitHub Pages base path, then publishes the complete `public/` directory. This includes the gallery, all generated error pages, CSS, JavaScript, and translations. It also places a copy of the generated 404 page at the publication root as the GitHub Pages custom 404 document.

The gallery and all individual error pages are directly accessible on GitHub Pages. GitHub Pages itself does not provide Apache-style handling for every HTTP status code; its special static-site error-page behavior is for 404 responses. The other status pages remain available as directly linked preview pages.

Live demo: <https://therealturtler.github.io/Orbit-Error-Pages/>

### Appearance and motion

The design features a dark, space-inspired background with a subtle three-layer parallax effect that reacts to cursor movement. Occasional shooting stars and comets add motion. Background effects can be enabled or disabled with the built-in toggle and are enabled by default; remove the `checked` attribute from the toggle in both templates to disable them by default. The project respects `prefers-reduced-motion` and disables animations and parallax when requested by the user's system settings.

Both templates declare `color-scheme: dark` and include the `darkreader-lock` meta tag to prevent browsers and the Dark Reader extension from applying unwanted color transformations.

## Customization and maintenance

### Add or remove a status page

1. Add the status-code entry to both `error-en.json` and `error-de.json`, following the existing structure.
2. Run the generator:

   ```bash
   ./scripts/generate-error-pages.sh --language en
   ```

3. The generator creates the page, discovers it, and adds it to the correct gallery section automatically.
4. If Apache should serve it automatically, add an appropriate `ErrorDocument` directive to `apache/orbit-error-pages.conf`. Check that your Apache build accepts the code first.

To remove a page, remove its entry from both error dictionaries and run the generator again. The corresponding generated three-digit HTML file is removed automatically, and the gallery is rebuilt without it.

### Change the Apache URL prefix

Edit only `ORBIT_ERROR_URL` in `apache/orbit-error-pages.conf`, then validate and reload Apache:

```bash
sudo apachectl configtest && sudo systemctl reload apache2
```

No HTML edits or regeneration are required for an Apache URL-prefix change.

### Generate for a different hosting path

For hosting without Apache's `mod_substitute`, pass `--base-path` to the generator:

```bash
./scripts/generate-error-pages.sh --language en --base-path /your-project-name/
```

This replaces the URL token in generated HTML. The GitHub Pages workflow does this automatically for the repository site path.

### Update the design

- Edit `public/css/error-pages.css` for shared visual changes.
- Edit `templates/error.html` for the structure of all individual error pages.
- Edit `templates/gallery.html` for the gallery layout.
- Edit `error-*.json` for error-page and status-card text.
- Edit `gallery-*.json` for gallery interface text.
- Run the generator after changing either HTML template or the error translation structure.

Generated files in `public/errors/` and `public/index.html` should not be edited manually; they are overwritten by the generator.

## License

This project is licensed under the [MIT License](LICENSE).

You are free to use, modify, distribute, and include this project in commercial projects, subject to the terms of the MIT License.

## AI Assistance

This project was created with the assistance of AI tools. The generated code and documentation were reviewed and refined during development.
