(() => {
  const media = document.querySelector('[data-campaign]');
  const toggle = document.querySelector('.campaign-motion');
  if (!media || !toggle || !('IntersectionObserver' in window) || !Element.prototype.animate) return;
  const frames = [...media.querySelectorAll('[data-campaign-frame]')];
  const hero = media.closest('.campaign-hero');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const listeners = new AbortController();
  const options = { signal: listeners.signal };
  const failures = new Set();
  const period = 5000;
  const lead = 750;
  const easing = getComputedStyle(media).getPropertyValue('--ease-settle').trim();
  let current = 0;
  let visible = false;
  let paused = false;
  let timer;
  let sequence = 0;
  let transition;

  const mayPlay = () => visible && !document.hidden && !paused && !reduced.matches &&
    !hero.querySelector('a:focus-visible') && failures.size < frames.length - 1;

  function refresh() {
    clearTimeout(timer);
    if (!mayPlay()) {
      sequence++;
      transition?.cancel();
      return;
    }
    if (!transition) schedule(performance.now() + period);
  }

  function schedule(deadline) {
    clearTimeout(timer);
    const ticket = ++sequence;
    timer = setTimeout(() => prepare(deadline, ticket), Math.max(0, deadline - performance.now() - lead));
  }

  async function prepare(deadline, ticket) {
    if (ticket !== sequence || !mayPlay()) return;
    let target = (current + 1) % frames.length;
    while (failures.has(target)) target = (target + 1) % frames.length;
    const frame = frames[target];
    const template = frame.querySelector('template');
    if (template) template.replaceWith(template.content);
    const image = frame.querySelector('.campaign-portrait img');
    const companion = frame.querySelector('.campaign-companion img');
    image.loading = 'eager';
    if (companion) companion.loading = 'eager';
    try {
      await image.decode();
      if (companion) await companion.decode().catch(() => companion.closest('picture').remove());
    } catch {
      failures.add(target);
      if (ticket === sequence && mayPlay()) prepare(deadline, ticket);
      return;
    }
    if (ticket !== sequence || !mayPlay()) return;
    timer = setTimeout(() => advance(target, ticket), Math.max(0, deadline - performance.now()));
  }

  async function advance(target, ticket) {
    if (ticket !== sequence || !mayPlay()) return;
    const frame = frames[target];
    const outgoing = frames[current];
    const nextDeadline = performance.now() + period;
    frame.classList.add('campaign-entering');
    frame.hidden = false;
    transition = frame.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 1100, easing });
    const companionSettle = frame.querySelector('.campaign-companion')?.animate(
      [{ transform: 'translateY(8px)' }, { transform: 'translateY(0)' }], { duration: 1100, easing }
    );
    try {
      await transition.finished;
      outgoing.hidden = true;
      outgoing.setAttribute('aria-hidden', 'true');
      frame.removeAttribute('aria-hidden');
      current = target;
    } catch {
      frame.hidden = true;
    } finally {
      companionSettle?.cancel();
      transition = undefined;
      frame.classList.remove('campaign-entering');
      if (mayPlay()) schedule(ticket === sequence ? nextDeadline : performance.now() + period);
    }
  }

  function describe() {
    toggle.hidden = reduced.matches;
    toggle.textContent = paused ? 'Resume campaign motion' : 'Pause campaign motion';
  }

  toggle.addEventListener('click', () => {
    paused = !paused;
    describe();
    refresh();
  }, options);
  const observer = new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    refresh();
  }, { threshold: .15 });
  observer.observe(media);
  hero.addEventListener('focusin', refresh, options);
  hero.addEventListener('focusout', () => queueMicrotask(refresh), options);
  document.addEventListener('visibilitychange', refresh, options);
  reduced.addEventListener('change', () => { describe(); refresh(); }, options);
  window.addEventListener('pagehide', event => {
    visible = false;
    refresh();
    if (!event.persisted) {
      observer.disconnect();
      listeners.abort();
    }
  }, options);
  window.addEventListener('pageshow', event => {
    if (event.persisted) {
      observer.unobserve(media);
      observer.observe(media);
    }
  }, options);
  describe();
})();
