/*
 * Orbit Space — error-page localization
 *
 * Loads exactly one error dictionary (error-en.json or error-de.json) on page
 * load. The other language is fetched only after the visitor selects it.
 * English text in the generated HTML remains the no-JavaScript fallback.
 */
(() => {
  'use strict';

  const STORAGE_KEY = 'orbit-space-error-pages-language';
  const SUPPORTED_LANGUAGES = ['en', 'de'];
  const dictionaries = new Map();
  const requests = new Map();
  let currentLanguage = 'en';
  let selectionSequence = 0;

  // Resolve the translation directory from this script URL, not the current
  // document URL (which may be the original URL that caused an HTTP error).
  const scriptElement = document.currentScript
    || Array.from(document.scripts).find((script) => /error-localization\.js(?:[?#].*)?$/.test(script.src));
  const scriptUrl = scriptElement?.src
    || new URL('js/error-localization.js', document.baseURI).href;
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

  function loadDictionary(language) {
    if (!SUPPORTED_LANGUAGES.includes(language)) {
      return Promise.reject(new Error(`Unsupported language: ${language}`));
    }
    if (dictionaries.has(language)) return Promise.resolve(dictionaries.get(language));
    if (requests.has(language)) return requests.get(language);

    const fileName = `error-${language}.json`;
    const fileUrl = new URL(fileName, translationsUrl);
    const request = fetch(fileUrl, {
      headers: { Accept: 'application/json' },
      credentials: 'same-origin',
      cache: 'default'
    })
      .then((response) => {
        if (!response.ok) throw new Error(`Could not load ${fileName} (${response.status})`);
        return response.json();
      })
      .then((dictionary) => {
        if (!dictionary || typeof dictionary !== 'object' || Array.isArray(dictionary)) {
          throw new Error(`Invalid translation dictionary: ${fileName}`);
        }
        dictionaries.set(language, dictionary);
        return dictionary;
      })
      .catch((error) => {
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
    const value = getValue(dictionaries.get(currentLanguage), dottedKey);
    return typeof value === 'string' ? value : null;
  }

  function applyTranslations() {
    const dictionary = dictionaries.get(currentLanguage);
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
      await loadDictionary(language);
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

  async function initialize() {
    const preferredLanguage = readStoredLanguage() || detectBrowserLanguage();
    const loaded = await setLanguage(preferredLanguage, false);
    if (!loaded && preferredLanguage !== 'en') {
      await setLanguage('en', false);
    }
  }

  void initialize().catch((error) => {
    console.warn('[Orbit Space] Error-page localization could not be initialized.', error);
  });
})();
