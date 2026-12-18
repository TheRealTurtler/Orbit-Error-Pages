/*
 * Orbit Space — gallery localization
 *
 * The gallery needs two dictionaries for the selected language:
 *   - gallery-<language>.json for gallery-specific interface copy
 *   - error-<language>.json for the shared header, controls and HTTP status text
 * No dictionary for the other language is fetched until the visitor switches.
 */
(() => {
  'use strict';

  const STORAGE_KEY = 'orbit-space-error-pages-language';
  const SUPPORTED_LANGUAGES = ['en', 'de'];
  const dictionaries = new Map();
  const requests = new Map();
  let currentLanguage = 'en';
  let selectionSequence = 0;

  // Resolve paths from this script URL, never from the browser's current URL.
  const scriptElement = document.currentScript
    || Array.from(document.scripts).find((script) => /gallery-localization\.js(?:[?#].*)?$/.test(script.src));
  const scriptUrl = scriptElement?.src
    || new URL('js/gallery-localization.js', document.baseURI).href;
  const translationsUrl = new URL('../translations/', scriptUrl);

  function readStoredLanguage() {
    try {
      const stored = window.localStorage.getItem(STORAGE_KEY);
      return SUPPORTED_LANGUAGES.includes(stored) ? stored : null;
    } catch (_error) {
      return null;
    }
  }

  function detectBrowserLanguage() {
    const candidates = Array.isArray(navigator.languages) && navigator.languages.length
      ? navigator.languages
      : [navigator.language || ''];

    for (const candidate of candidates) {
      const language = String(candidate).toLowerCase().split(/[-_]/)[0];
      if (SUPPORTED_LANGUAGES.includes(language)) return language;
    }
    return 'en';
  }

  function fetchDictionary(fileName) {
    const fileUrl = new URL(fileName, translationsUrl);
    return fetch(fileUrl, {
      headers: { Accept: 'application/json' },
      credentials: 'same-origin',
      cache: 'default'
    }).then((response) => {
      if (!response.ok) throw new Error(`Could not load ${fileName} (${response.status})`);
      return response.json();
    }).then((dictionary) => {
      if (!dictionary || typeof dictionary !== 'object' || Array.isArray(dictionary)) {
        throw new Error(`Invalid translation dictionary: ${fileName}`);
      }
      return dictionary;
    });
  }

  function loadLanguage(language) {
    if (!SUPPORTED_LANGUAGES.includes(language)) {
      return Promise.reject(new Error(`Unsupported language: ${language}`));
    }
    if (dictionaries.has(language)) return Promise.resolve(dictionaries.get(language));
    if (requests.has(language)) return requests.get(language);

    // Both files belong to the current language; the other language is not loaded.
    const request = Promise.all([
      fetchDictionary(`error-${language}.json`),
      fetchDictionary(`gallery-${language}.json`)
    ]).then(([error, gallery]) => {
      if (!error.pages || !gallery.gallery) {
        throw new Error(`Incomplete ${language} translation dictionaries`);
      }
      const combined = { error, gallery };
      dictionaries.set(language, combined);
      return combined;
    }).catch((error) => {
      requests.delete(language);
      throw error;
    });

    requests.set(language, request);
    return request;
  }

  function getValue(dictionary, dottedKey) {
    return dottedKey.split('.').reduce((value, part) => {
      return value && Object.prototype.hasOwnProperty.call(value, part)
        ? value[part]
        : undefined;
    }, dictionary);
  }

  function translate(dottedKey) {
    const bundle = dictionaries.get(currentLanguage);
    if (!bundle) return null;

    const dictionary = dottedKey.startsWith('gallery.')
      ? bundle.gallery
      : bundle.error;
    const value = getValue(dictionary, dottedKey);
    return typeof value === 'string' ? value : null;
  }

  function updateGalleryCounts() {
    const total = document.querySelector('[data-gallery-total-count]');
    if (total) total.textContent = String(document.querySelectorAll('.error-card').length);

    const client = document.querySelector('[data-section-count="client"]');
    if (client) {
      client.textContent = String(document.querySelectorAll('#client-errors .error-card').length);
    }

    const server = document.querySelector('[data-section-count="server"]');
    if (server) {
      server.textContent = String(document.querySelectorAll('#server-errors .error-card').length);
    }
  }

  function applyTranslations() {
    const bundle = dictionaries.get(currentLanguage);
    if (!bundle) return;

    document.documentElement.lang = currentLanguage;

    document.querySelectorAll('[data-i18n]').forEach((element) => {
      const value = translate(element.dataset.i18n);
      if (value !== null) element.textContent = value;
    });

    document.querySelectorAll('[data-i18n-aria-label]').forEach((element) => {
      const value = translate(element.dataset.i18nAriaLabel);
      if (value !== null) element.setAttribute('aria-label', value);
    });

    document.querySelectorAll('[data-i18n-content]').forEach((element) => {
      const value = translate(element.dataset.i18nContent);
      if (value !== null) element.setAttribute('content', value);
    });

    updateGalleryCounts();

    const languageSwitch = document.querySelector('.language-switch');
    if (languageSwitch) languageSwitch.hidden = false;

    document.querySelectorAll('[data-language]').forEach((button) => {
      button.setAttribute('aria-pressed', String(button.dataset.language === currentLanguage));
    });

    window.dispatchEvent(new CustomEvent('orbit:languagechange', {
      detail: { language: currentLanguage }
    }));
  }

  async function setLanguage(language, persist = true) {
    if (!SUPPORTED_LANGUAGES.includes(language)) return false;
    const sequence = ++selectionSequence;

    try {
      await loadLanguage(language);
    } catch (error) {
      console.warn(`[Orbit Space] ${error.message}`);
      return false;
    }

    if (sequence !== selectionSequence) return false;
    currentLanguage = language;

    if (persist) {
      try {
        window.localStorage.setItem(STORAGE_KEY, language);
      } catch (_error) {
        // The current page still changes language if storage is unavailable.
      }
    }

    applyTranslations();
    return true;
  }

  window.OrbitLocalization = {
    get language() { return currentLanguage; },
    t: translate,
    setLanguage
  };

  document.querySelectorAll('[data-language]').forEach((button) => {
    button.addEventListener('click', () => {
      void setLanguage(button.dataset.language);
    });
  });

  // Counts are generated into index.html, then verified against the actual cards.
  updateGalleryCounts();

  async function initialize() {
    const preferredLanguage = readStoredLanguage() || detectBrowserLanguage();
    const loaded = await setLanguage(preferredLanguage, false);
    if (!loaded && preferredLanguage !== 'en') {
      await setLanguage('en', false);
    }
  }

  void initialize().catch((error) => {
    console.warn('[Orbit Space] Gallery localization could not be initialized.', error);
  });
})();
