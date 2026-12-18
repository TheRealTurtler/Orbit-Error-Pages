[![Deploy gallery to GitHub Pages](https://github.com/TheRealTurtler/Orbit-Error-Pages/actions/workflows/deploy-pages.yml/badge.svg?branch=main)](https://github.com/TheRealTurtler/Orbit-Error-Pages/actions/workflows/deploy-pages.yml)

# Orbit Space — Apache Error Pages

A bilingual collection of space-themed HTTP error pages for Apache HTTP Server 2.4. The project provides a consistent set of static HTML error pages, a public gallery, lightweight browser-side localization, and a Python-based generator.

The pages share one stylesheet, use local JavaScript and JSON files, and require no Docker, backend service, CDN, web font, or third-party runtime library.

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
<p align="center"><em>Gallery for error-pages</em></p>

## Supported status codes

The project currently includes **49 generated error pages**.

### Client errors — 29 pages (400–499)

`400–418`, `421–426`, `428`, `429`, `431`, `451`

### Server errors — 20 pages (500–599)

`500–511`, `520–526`, `530`

All included pages are generated as static HTML files. The Apache configuration enables 38 `ErrorDocument` mappings by default. The following included pages are intentionally not mapped by default:

- **418 and 425:** left disabled for legacy/compatibility reasons.
- **509 and 520–526 / 530:** provider- or proxy-specific codes. Enable these only if the corresponding upstream service actually returns them.

The available pages and the active Apache mappings are separate concerns: a page can be opened directly even when its `ErrorDocument` mapping is commented out. Check the comments in `apache/orbit-error-pages.conf` before enabling optional mappings, then run `apachectl configtest`.

## Installation

The documented deployment target is Debian or Raspberry Pi OS with Apache 2.4. The repository is intended to live outside the web root at `/var/www/orbit-error-pages`. Only the `public/` directory is exposed by Apache.

### 1. Place the repository

Clone the repository into the intended location (replace `REPOSITORY_URL` with the Git URL):

```bash
sudo git clone https://github.com/TheRealTurtler/Orbit-Error-Pages.git /var/www/orbit-error-pages
cd /var/www/orbit-error-pages
```

If the repository is already present, update it using your normal Git workflow instead.

### 2. Prepare read-only access for Apache

Apache needs permission to traverse the repository path and read files under `public/`, but it must not be able to modify the repository. The Apache configuration denies direct access to the repository root and publishes only `public/`.

On Raspberry Pi OS, the Apache worker normally uses the `www-data` group. Adapt the owner (`pi` below) to your deployment account:

```bash
sudo chown -R pi:www-data /var/www/orbit-error-pages
sudo chmod 0710 /var/www/orbit-error-pages
sudo find /var/www/orbit-error-pages/public -type d -exec chmod 0750 {} +
sudo find /var/www/orbit-error-pages/public -type f -exec chmod 0640 {} +
```

Keep the repository and Apache configuration non-writable by the Apache worker account.

### 3. Enable the Apache modules

The supplied configuration uses these Apache modules:

```bash
sudo a2enmod alias authz_core env filter mime substitute
```

### 4. Link and enable the Apache configuration

The configuration is version-controlled inside the repository. A symlink lets Apache use that file directly, so updates to the repository also update the configuration source.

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

For a genuine error response, the body should contain the styled error page and its resource URLs should have the configured `/orbit-error/` prefix. The HTTP response must still carry the original error status (for example, 404).

### 6. OPTIONAL - Generate the HTML pages and gallery

This step is only necessary if you want to change or re-generate the default error pages already present in this repository.

The generator creates the individual error pages and then builds the gallery from the pages it finds in the output directory.

```bash
chmod +x scripts/generate-error-pages.sh

# Generate English static fallback HTML (default)
./scripts/generate-error-pages.sh

# Or generate German static fallback HTML
./scripts/generate-error-pages.sh --language de
```

The generated files are written to `public/errors/` and `public/index.html`.

## Dependencies

### Build-time requirements

- **Bash** — runs the command-line wrapper.
- **Python 3** — performs JSON validation and HTML generation.

### Server-side requirements

- **Apache HTTP Server 2.4**.
- Apache modules: `alias`, `authz_core`, `env`, `filter`, `mime`, and `substitute`.

### Browser-side requirements

- A modern browser with JavaScript enabled for language switching, browser-language detection, previous-page navigation, and interactive background effects.
- The pages themselves are static HTML/CSS/JavaScript/JSON. No server-side language or always-running application service is required.

With JavaScript disabled or translation files unavailable, the generated HTML remains readable in the selected generation language and the homepage navigation link remains available. Interactive language switching and the enhanced back-navigation behavior require JavaScript.

## Technical overview

### Project structure

```text
orbit-error-pages/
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

`generate-error-pages.sh` is a thin Bash wrapper. It checks that `python3` is available and then runs `scripts/generate.py`. All generation logic is implemented in Python.

The generator:

1. Validates the English and German translation files and checks that their key structures match.
2. Generates one standalone HTML file per entry in the selected `error-<language>.json` file, using `templates/error.html`.
3. Removes stale three-digit generated HTML files that no longer have a corresponding translation entry. Other files are left untouched.
4. Scans the actual generated HTML files in `public/errors/` (or the selected output directory).
5. Builds the client- and server-error card lists from the discovered files and their matching status-code translations.
6. Generates `public/index.html` from `templates/gallery.html`.

The gallery does not maintain its own status-code list or duplicate the status-specific wording.

### Translation model

Status-specific text is maintained in only two files:

- `public/translations/error-en.json`
- `public/translations/error-de.json`

These files contain the full error-page copy and the shorter eyebrow/title used in the gallery.

Gallery interface text is maintained separately:

- `public/translations/gallery-en.json`
- `public/translations/gallery-de.json`

The gallery translation files contain gallery UI copy only. Do not add status-code descriptions to them; the generator and browser localization read those from the error dictionaries.

### Browser localization

- Individual error pages load `error-localization.js` and only the selected `error-<language>.json` dictionary.
- The gallery loads `gallery-localization.js`, which fetches the selected `error-<language>.json` and `gallery-<language>.json` dictionaries. The error dictionary is needed for the status-code titles shown on the gallery cards.
- The other language is fetched only after the visitor manually switches language.
- A saved language choice takes precedence, followed by the browser language, with English as the fallback.
- The shared localStorage key is `orbit-space-error-pages-language`.

The `--language` generator option controls the language embedded in the static HTML. It is the fallback language when JavaScript is unavailable. The browser localization can still replace the text with the visitor's selected language when JavaScript is enabled.

### Apache URL prefix and error responses

The public URL prefix is defined once in `apache/orbit-error-pages.conf`:

```apache
Define ORBIT_ERROR_URL "/orbit-error/"
```

The templates retain the `__ORBIT_ERROR_URL__` token in their resource and gallery-card URLs. Apache's `mod_substitute` replaces this token in HTML responses. Changing the public prefix therefore does not require editing generated HTML or running the generator again.

The configuration also sets `filter-errordocs` for the generated error directory. This is important: Apache normally skips output filters for non-2xx error responses. Keep this setting so URL-token replacement also happens when a genuine 404, 403, or other local `ErrorDocument` is returned.

Apache may reject some status codes in `ErrorDocument` directives depending on its version/build. The supplied configuration keeps selected mappings commented out for compatibility or because they are provider-specific. Errors generated by a CDN or reverse proxy before the request reaches Apache must be customized at that upstream layer.

### Appearance and motion

The design features a dark, space-inspired background with a subtle three-layer parallax effect that reacts to cursor movement. Occasional shooting stars and comets add motion.

Background effects can be enabled or disabled using the built-in toggle. They are enabled by default, but can be disabled by removing the `checked` attribute from the toggle in both HTML templates.

The project respects `prefers-reduced-motion` and disables animations and parallax when requested by the user's system settings.

Both templates declare `color-scheme: dark` and include the `darkreader-lock` meta tag to prevent browsers and the Dark Reader extension from applying unwanted color transformations.

## Customization and maintenance

### Add or remove a status page

1. Add the status-code entry to both `error-en.json` and `error-de.json` using the existing structure.
2. Run the generator:

   ```bash
   ./scripts/generate-error-pages.sh --language en
   ```

3. The generator creates the page, discovers it, and adds it to the correct gallery section automatically.
4. If Apache should serve it automatically, add an appropriate `ErrorDocument` directive to `apache/orbit-error-pages.conf`. Check that your Apache build accepts the code first.

To remove a page, remove its entry from both error dictionaries and run the generator again. The corresponding generated three-digit HTML file is removed automatically, and the gallery is rebuilt without it.

### Change the public URL prefix

Edit only `ORBIT_ERROR_URL` in `apache/orbit-error-pages.conf`, then validate and reload Apache:

```bash
sudo apachectl configtest && sudo systemctl reload apache2
```

No HTML edits or regeneration are required for a URL-prefix change.

### Update the design

- Edit `public/css/error-pages.css` for shared visual changes.
- Edit `templates/error.html` for the structure of all individual error pages.
- Edit `templates/gallery.html` for the gallery layout.
- Edit the relevant JSON file for text changes.
- Run the generator after changing either HTML template or the error translation structure.

## License

This project is licensed under the [MIT License](LICENSE).

You are free to use, modify, distribute, and include this project in commercial projects, subject to the terms of the MIT License.

## AI Assistance

This project was created with the assistance of AI tools. The generated code and documentation were reviewed and refined during development.
