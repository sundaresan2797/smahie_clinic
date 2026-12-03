// Patient reviews: every card is the same size and a long review scrolls
// inside its card; the previous/next buttons move the row of cards. Without
// JavaScript every review is shown in full in a grid (see .no-js in sections.css).
import { $, $$, prefersReducedMotion } from './utils.js';

export function initReviews() {
  $$('[data-reviews]').forEach((section) => {
    const texts = $$('[data-review-text]', section).map(setUpText);
    const updateRow = setUpRow(section);
    const refresh = () => {
      texts.forEach((update) => update());
      updateRow();
    };
    let frame = 0;
    window.addEventListener('resize', () => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(refresh);
    });
    // Line lengths change once the web fonts arrive.
    if (document.fonts) document.fonts.ready.then(refresh);
  });
}

// A review longer than its card can be scrolled with the mouse wheel, touch
// or (once focused with Tab) the arrow keys. The last lines fade while there
// is more to read.
function setUpText(text) {
  const update = () => {
    const overflows = text.scrollHeight > text.clientHeight + 1;
    const atEnd = text.scrollTop + text.clientHeight >= text.scrollHeight - 4;
    text.classList.toggle('has-more', overflows && !atEnd);
    text.classList.toggle('has-above', overflows && text.scrollTop > 4);
    if (overflows) {
      text.tabIndex = 0;
      // Let the wheel scroll the review itself rather than the smooth page scroll.
      text.setAttribute('data-lenis-prevent', '');
    } else {
      text.removeAttribute('tabindex');
      text.removeAttribute('data-lenis-prevent');
    }
  };
  text.addEventListener('scroll', update, { passive: true });
  update();
  return update;
}

function setUpRow(section) {
  const track = $('[data-reviews-track]', section);
  const controls = $('[data-reviews-controls]', section);
  const prev = $('[data-reviews-prev]', section);
  const next = $('[data-reviews-next]', section);

  const update = () => {
    const max = track.scrollWidth - track.clientWidth;
    controls.hidden = max <= 1;
    prev.setAttribute('aria-disabled', String(track.scrollLeft <= 1));
    next.setAttribute('aria-disabled', String(track.scrollLeft >= max - 1));
  };

  // One card (plus the gap) at a time.
  const step = () => {
    const items = $$('.reviews__item', track);
    return items.length > 1 ? items[1].offsetLeft - items[0].offsetLeft : track.clientWidth;
  };
  // Where the last press is heading, so a quick second press moves on from
  // there instead of from part-way through the first scroll.
  let target = null;
  let settle = 0;
  const go = (button, direction) => {
    if (button.getAttribute('aria-disabled') === 'true') return;
    const max = track.scrollWidth - track.clientWidth;
    const size = step();
    const from = target ?? track.scrollLeft;
    target = Math.min(max, Math.max(0, (Math.round(from / size) + direction) * size));
    track.scrollTo({ left: target, behavior: prefersReducedMotion() ? 'auto' : 'smooth' });
  };

  prev.addEventListener('click', () => go(prev, -1));
  next.addEventListener('click', () => go(next, 1));
  track.addEventListener('scroll', () => {
    update();
    clearTimeout(settle);
    settle = setTimeout(() => { target = null; }, 150);
  }, { passive: true });
  update();
  return update;
}
