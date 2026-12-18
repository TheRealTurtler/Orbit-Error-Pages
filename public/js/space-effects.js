/*
 * Orbit Space — pointer parallax
 * Three decorative star layers move by a few pixels at different depths.
 * The work is event-driven (no permanent animation loop) and only runs on
 * fine-pointer devices when the switch is ON and reduced motion is not requested.
 */
(() => {
  'use strict';

  const layers = Array.from(document.querySelectorAll('[data-parallax-depth]'));
  const motionToggle = document.getElementById('motion-toggle');
  if (!layers.length) return;

  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  const finePointer = window.matchMedia('(hover: hover) and (pointer: fine)');
  const maxTravel = [5, 10, 16]; // Far, middle, near — deliberately subtle.
  let pendingFrame = 0;
  let pointerX = 0;
  let pointerY = 0;
  let listenersActive = false;

  function resetLayers() {
    if (pendingFrame) {
      window.cancelAnimationFrame(pendingFrame);
      pendingFrame = 0;
    }
    layers.forEach((layer) => {
      layer.style.transform = 'translate3d(0, 0, 0)';
    });
  }

  function isMotionAllowed() {
    return !reduceMotion.matches && finePointer.matches && Boolean(motionToggle?.checked);
  }

  function renderParallax() {
    pendingFrame = 0;
    if (!isMotionAllowed()) {
      resetLayers();
      return;
    }

    layers.forEach((layer, index) => {
      const depth = maxTravel[index] ?? maxTravel[maxTravel.length - 1];
      const translateX = (-pointerX * depth).toFixed(2);
      const translateY = (-pointerY * depth * 0.65).toFixed(2);
      layer.style.transform = `translate3d(${translateX}px, ${translateY}px, 0)`;
    });
  }

  function handlePointerMove(event) {
    if (!isMotionAllowed()) return;
    pointerX = (event.clientX / Math.max(window.innerWidth, 1)) * 2 - 1;
    pointerY = (event.clientY / Math.max(window.innerHeight, 1)) * 2 - 1;
    if (!pendingFrame) pendingFrame = window.requestAnimationFrame(renderParallax);
  }

  function handlePointerLeave() {
    pointerX = 0;
    pointerY = 0;
    if (!isMotionAllowed()) {
      resetLayers();
      return;
    }
    if (!pendingFrame) pendingFrame = window.requestAnimationFrame(renderParallax);
  }

  function syncMotionListeners() {
    const shouldListen = isMotionAllowed();

    if (shouldListen && !listenersActive) {
      window.addEventListener('pointermove', handlePointerMove, { passive: true });
      window.addEventListener('pointerleave', handlePointerLeave, { passive: true });
      window.addEventListener('blur', handlePointerLeave);
      listenersActive = true;
      return;
    }

    if (!shouldListen && listenersActive) {
      window.removeEventListener('pointermove', handlePointerMove);
      window.removeEventListener('pointerleave', handlePointerLeave);
      window.removeEventListener('blur', handlePointerLeave);
      listenersActive = false;
    }

    if (!shouldListen) resetLayers();
  }

  motionToggle?.addEventListener('change', syncMotionListeners);
  reduceMotion.addEventListener?.('change', syncMotionListeners);
  finePointer.addEventListener?.('change', syncMotionListeners);

  syncMotionListeners();
})();
