/*
 * Orbit Space — localization
 * - Loads the complete English and German dictionaries from /translations/.
 * - English is already present in the static HTML and remains the fallback.
 * - A saved choice wins; otherwise the browser's preferred language is used.
 * - If JSON or JavaScript fails, the page remains fully readable in English.
 */
(() => {
  'use strict';

  const STORAGE_KEY = 'orbit-space-error-pages-language';
  const supportedLanguages = ['en', 'de'];
  const scriptUrl = document.currentScript?.src || `${window.location.origin}/js/localization.js`;
  const translationsUrl = new URL('../translations/', scriptUrl);
  const dictionaries = Object.create(null);
  let currentLanguage = 'en';

  function readStoredLanguage() {
    try {
      const saved = window.localStorage.getItem(STORAGE_KEY);
      return supportedLanguages.includes(saved) ? saved : null;
    } catch (_error) {
      return null;
    }
  }

  function detectBrowserLanguage() {
    const candidates = Array.isArray(navigator.languages) && navigator.languages.length
      ? navigator.languages
      : [navigator.language || ''];

    for (const candidate of candidates) {
      const normalized = String(candidate).toLowerCase().split('-')[0];
      if (supportedLanguages.includes(normalized)) return normalized;
    }
    return 'en';
  }

  async function loadDictionary(language) {
    const response = await fetch(new URL(`${language}.json`, translationsUrl), {
      headers: { Accept: 'application/json' },
      credentials: 'same-origin'
    });
    if (!response.ok) throw new Error(`Could not load ${language}.json (${response.status})`);
    return response.json();
  }

  function getValue(dictionary, path) {
    return path.split('.').reduce((value, part) => {
      return value && Object.prototype.hasOwnProperty.call(value, part) ? value[part] : undefined;
    }, dictionary);
  }

  function translate(path) {
    const value = getValue(dictionaries[currentLanguage], path);
    return typeof value === 'string' ? value : null;
  }

  function applyTranslations() {
    const dictionary = dictionaries[currentLanguage];
    if (!dictionary) return;

    document.documentElement.lang = currentLanguage;

    document.querySelectorAll('[data-i18n]').forEach((element) => {
      const value = translate(element.dataset.i18n);
      if (value !== null) element.textContent = value;
    });

    document.querySelectorAll('[data-i18n-aria-label]').forEach((element) => {
      const value = translate(element.dataset.i18nAriaLabel);
      if (value !== null) element.setAttribute('aria-label', value);
    });

    const languageSwitch = document.querySelector('.language-switch');
    if (languageSwitch) languageSwitch.hidden = !(dictionaries.en && dictionaries.de);

    document.querySelectorAll('[data-language]').forEach((button) => {
      button.setAttribute('aria-pressed', String(button.dataset.language === currentLanguage));
    });

    window.dispatchEvent(new CustomEvent('orbit:languagechange', {
      detail: { language: currentLanguage }
    }));
  }

  function setLanguage(language, persist = true) {
    if (!supportedLanguages.includes(language) || !dictionaries[language]) return;
    currentLanguage = language;
    if (persist) {
      try {
        window.localStorage.setItem(STORAGE_KEY, language);
      } catch (_error) {
        // Private browsing or strict storage policies: the selection still works for this page.
      }
    }
    applyTranslations();
  }

  // Expose a tiny read-only translation interface for navigation.js.
  window.OrbitLocalization = {
    get language() { return currentLanguage; },
    t: translate,
    setLanguage
  };

  document.querySelectorAll('[data-language]').forEach((button) => {
    button.addEventListener('click', () => setLanguage(button.dataset.language));
  });

  (async () => {
    const [englishResult, germanResult] = await Promise.allSettled([
      loadDictionary('en'),
      loadDictionary('de')
    ]);

    if (englishResult.status === 'fulfilled') dictionaries.en = englishResult.value;
    if (germanResult.status === 'fulfilled') dictionaries.de = germanResult.value;

    // If even the translations fail, do not modify the English HTML fallback.
    if (!dictionaries.en && !dictionaries.de) return;

    const preferred = readStoredLanguage() || detectBrowserLanguage();
    // Never force German on an English visitor just because en.json failed.
    // If the preferred dictionary is unavailable, try English; otherwise keep
    // the complete English text already present in the static HTML.
    const selected = dictionaries[preferred] ? preferred : 'en';
    if (dictionaries[selected]) setLanguage(selected, false);
  })().catch(() => {
    // Any unexpected localization error leaves the static English page intact.
  });
})();
