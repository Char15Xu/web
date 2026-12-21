/* Navigation enhancement: the content and anchor links work without JS. */
(() => {
  const links = [...document.querySelectorAll('.site-nav a[href^="#"]')];
  const sections = links.map((link) => document.getElementById(link.hash.slice(1))).filter(Boolean);
  const header = document.querySelector('.site-header');
  let positions = [];
  let pending = false;
  let selectedId = sections.some((section) => `#${section.id}` === window.location.hash)
    ? window.location.hash.slice(1) : null;

  const measure = () => {
    const offset = (header?.offsetHeight || 0) + 24;
    document.documentElement.style.scrollPaddingTop = `${offset}px`;
    positions = sections.map((section) => ({ id: section.id, top: section.getBoundingClientRect().top + window.scrollY }));
    update();
  };

  const update = () => {
    pending = false;
    const offset = (header?.offsetHeight || 0) + 40;
    let active = sections[0]?.id;
    for (const section of positions) {
      if (section.top <= window.scrollY + offset) active = section.id;
    }
    if (!selectedId && window.scrollY > 0 && window.scrollY + window.innerHeight >= document.documentElement.scrollHeight - 2) {
      active = sections.at(-1)?.id || active;
    }
    // Explicit navigation wins when short/collapsed sections cannot reach the top.
    active = selectedId || active;
    for (const link of links) {
      if (link.hash === `#${active}`) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    }
  };

  const requestUpdate = () => {
    if (pending) return;
    pending = true;
    requestAnimationFrame(update);
  };
  const resumeScrollTracking = () => {
    selectedId = null;
    requestUpdate();
  };
  window.addEventListener('scroll', requestUpdate, { passive: true });
  // Native anchor scrolling emits scroll events too; only a user gesture releases
  // the clicked selection. No scrolling is intercepted or prevented.
  window.addEventListener('wheel', resumeScrollTracking, { passive: true });
  window.addEventListener('touchmove', resumeScrollTracking, { passive: true });
  window.addEventListener('pointerdown', (event) => {
    if (event.target === document.documentElement) resumeScrollTracking();
  }, { passive: true });
  window.addEventListener('keydown', (event) => {
    if (!['ArrowUp', 'ArrowDown', 'PageUp', 'PageDown', 'Home', 'End', ' '].includes(event.key)) return;
    if (event.target.closest?.('input, textarea, select, [contenteditable]')) return;
    if (event.key === ' ' && event.target.closest?.('button, summary')) return;
    resumeScrollTracking();
  });
  document.querySelectorAll('summary').forEach((summary) => summary.addEventListener('click', () => {
    selectedId = summary.closest('.content-section')?.id || null;
    requestUpdate();
  }));
  window.addEventListener('resize', measure);
  window.addEventListener('load', measure, { once: true });
  if ('ResizeObserver' in window) {
    const layoutObserver = new ResizeObserver(measure);
    layoutObserver.observe(document.querySelector('.site-content'));
    if (header) layoutObserver.observe(header);
  }
  const revealSection = (id) => {
    const disclosure = document.getElementById(id)?.querySelector('.section-disclosure');
    if (disclosure) {
      selectedId = id;
      disclosure.open = true;
    }
    measure();
  };
  links.forEach((link) => link.addEventListener('click', () => revealSection(link.hash.slice(1))));
  window.addEventListener('hashchange', () => revealSection(window.location.hash.slice(1)));
  document.querySelectorAll('details').forEach((disclosure) => disclosure.addEventListener('toggle', measure));
  // A URL hash must not override the initial collapsed presentation.
  const resetDefaultDisclosures = () => {
    document.querySelectorAll('[data-default-collapsed]').forEach((disclosure) => { disclosure.open = false; });
    measure();
  };
  window.addEventListener('pageshow', (event) => {
    if (!event.persisted) resetDefaultDisclosures();
  });
  resetDefaultDisclosures();
})();

/* Name animation is independent of navigation; the accessible name stays stable. */
(() => {
  const first = document.querySelector('.name-first');
  const surname = document.querySelector('.name-surname');
  if (!first || !surname) return;
  const link = first.closest('.site-name-link');
  const motion = window.matchMedia('(prefers-reduced-motion: reduce)');
  const names = ['Charles', 'Tianyang', '天阳', '天陽', '🌌☀️'];
  let timer;
  let index = 0;
  let count = 0;
  let phase = 'intro';

  const schedule = (delay) => {
    clearTimeout(timer);
    if (!document.hidden && !motion.matches) timer = setTimeout(tick, delay);
  };
  const tick = () => {
    if (phase === 'intro') {
      const initial = `${names[0]} Xu`;
      first.textContent = initial.slice(0, ++count);
      if (count < initial.length) return schedule(120);
      first.textContent = names[0];
      surname.textContent = ' Xu';
      count = names[0].length;
      phase = 'delete';
      return schedule(2000);
    }
    const letters = typeof Intl.Segmenter === 'function'
      ? Array.from(new Intl.Segmenter(undefined, { granularity: 'grapheme' }).segment(names[index]), part => part.segment)
      : Array.from(names[index]);
    count += phase === 'delete' ? -1 : 1;
    first.textContent = letters.slice(0, count).join('');
    if (phase === 'delete' && count === 0) {
      index = (index + 1) % names.length;
      phase = 'type';
      return schedule(350);
    }
    if (phase === 'type' && count === letters.length) {
      phase = 'delete';
      return schedule(2000);
    }
    schedule(phase === 'delete' ? 80 : 140);
  };
  const reset = () => {
    clearTimeout(timer);
    index = 0;
    count = 0;
    phase = 'intro';
    link.classList.toggle('is-typing', !motion.matches);
    first.textContent = motion.matches ? names[0] : '';
    surname.textContent = motion.matches ? ' Xu' : '';
    schedule(300);
  };
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) clearTimeout(timer);
    else schedule(300);
  });
  motion.addEventListener('change', reset);
  reset();
})();

/* About Me progress: rotate whole words, with a gentle vertical crossfade. */
(() => {
  const progress = document.querySelector('.page-ending');
  const label = progress?.querySelector('.status-word');
  if (!label) return;
  const words = ['Thinking', 'Working', 'Debugging', 'Eating', 'Reading', 'Walking', 'Pondering', 'Learning', 'Creating', 'Listening', 'Watching', 'Connecting', 'Playing', 'Resting'];
  const motion = window.matchMedia('(prefers-reduced-motion: reduce)');
  let inView = !('IntersectionObserver' in window);
  let index = 0;
  let timer;
  let animation;
  let generation = 0;
  const schedule = () => { timer = setTimeout(rotate, 3000); };
  const rotate = async () => {
    const current = generation;
    if (label.animate) {
      animation = label.animate([{ opacity: 1, transform: 'translateY(0)' }, { opacity: 0, transform: 'translateY(-4px)' }], { duration: 180, easing: 'ease-in', fill: 'forwards' });
      try { await animation.finished; } catch { return; }
      if (current !== generation) return;
    }
    index = (index + 1) % words.length;
    label.textContent = words[index];
    animation?.cancel();
    if (label.animate) {
      animation = label.animate([{ opacity: 0, transform: 'translateY(4px)' }, { opacity: 1, transform: 'translateY(0)' }], { duration: 220, easing: 'ease-out' });
      try { await animation.finished; } catch { return; }
      if (current !== generation) return;
    }
    schedule();
  };
  const sync = () => {
    generation++;
    clearTimeout(timer);
    animation?.cancel();
    const running = inView && !document.hidden && !motion.matches;
    progress.classList.toggle('is-running', running);
    if (motion.matches) index = 0;
    label.textContent = words[index];
    if (running) schedule();
  };
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(([entry]) => {
      inView = entry.isIntersecting;
      sync();
    }).observe(progress);
  }
  document.addEventListener('visibilitychange', sync);
  motion.addEventListener('change', sync);
  sync();
})();
