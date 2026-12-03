// Click-to-load Google map. Nothing is requested from Google until the visitor
// selects "Show map", so ordinary page views stay free of third-party cookies.
import { $$ } from './utils.js';

export function initMaps() {
  $$('[data-map-load]').forEach((button) => {
    button.addEventListener('click', () => {
      const panel = button.closest('[data-map-panel]');
      if (!panel || panel.querySelector('iframe')) return;
      const frame = document.createElement('iframe');
      frame.className = 'location-panel__iframe';
      frame.src = button.dataset.mapSrc;
      frame.title = button.dataset.mapTitle || 'Map';
      frame.referrerPolicy = 'no-referrer-when-downgrade';
      frame.allowFullscreen = true;
      panel.append(frame);
      panel.classList.add('is-map-loaded');
      // The button is now hidden, so move focus to the map rather than losing it.
      frame.focus({ preventScroll: true });
    }, { once: true });
  });
}
