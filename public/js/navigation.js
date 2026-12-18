/*
 * Orbit Space — safe previous-page navigation
 * The static HTML link always points to the homepage. Only after this script
 * runs do we switch it to the previous page, and only for a same-origin referrer.
 */
(() => {
  'use strict';

  const link = document.querySelector('[data-navigation-link]');
  if (!link) return;

  const label = link.querySelector('.button-label');
  if (!label) return;

  let destination = 'home';
  let sameOriginReferrer = '';
  const homepageUrl = '/';

  try {
    if (document.referrer) {
      const referrerUrl = new URL(document.referrer);
      if (referrerUrl.origin === window.location.origin && window.history.length > 1) {
        sameOriginReferrer = referrerUrl.href;
        destination = 'back';
      }
    }
  } catch (_error) {
    // Invalid or unavailable referrer: keep the safe homepage destination.
  }

  function updateLabel() {
    const key = destination === 'back' ? 'navigation.back' : 'navigation.home';
    const fallback = destination === 'back' ? 'Back to previous page' : 'Go to homepage';
    const translated = window.OrbitLocalization?.t(key);
    label.dataset.i18n = key;
    label.textContent = translated || fallback;
    link.href = destination === 'back' ? sameOriginReferrer : homepageUrl;
  }

  if (destination === 'back') {
    link.addEventListener('click', (event) => {
      // Preserve modified clicks (new tab/window) as a normal same-origin link.
      if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      window.history.back();
    });
  }

  window.addEventListener('orbit:languagechange', updateLabel);
  updateLabel();
})();
