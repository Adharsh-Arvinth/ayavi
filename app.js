const motion = matchMedia('(hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference)');
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
const ease = getComputedStyle(document.documentElement).getPropertyValue('--ease').trim();

if (document.querySelector('#gallery')) {
  const gallery = document.querySelector('#gallery');
  // Reveal each row as it enters the viewport, then leave the cards at rest.
  const lookbookEntrance = new IntersectionObserver(entries => {
    let visibleIndex = 0;
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      lookbookEntrance.unobserve(entry.target);
      if (reducedMotion.matches) continue;
      entry.target.animate([
        { opacity: .3, transform: 'translateY(16px)' },
        { opacity: 1, transform: 'translateY(0)' },
      ], { duration: 490, delay: (visibleIndex++ % 3) * 65, easing: ease, fill: 'backwards' });
    }
  }, { threshold: .16 });
  for (const card of gallery.children) lookbookEntrance.observe(card);
}

if (document.querySelectorAll('.showcase-slide').length > 1) {
  const showcase = document.querySelector('.hero-showcase');
  const slides = [...showcase.querySelectorAll('.showcase-slide')];
  const controls = showcase.querySelector('.showcase-controls');
  const stage = showcase.querySelector('.perspective');
  const position = controls.querySelector('.showcase-position');
  const play = controls.querySelector('.showcase-play');
  let featured = 0;
  let rotationTimer;
  let inView = false;
  let playing = !reducedMotion.matches;

  function updateControls(manual = false) {
    position.setAttribute('aria-live', manual ? 'polite' : 'off');
    position.textContent = `${featured + 1} of ${slides.length}`;
    play.textContent = playing ? 'Pause' : 'Play';
    play.hidden = reducedMotion.matches;
  }

  function scheduleRotation() {
    clearTimeout(rotationTimer);
    if (!playing || reducedMotion.matches || !inView || document.hidden || stage.matches(':focus-within') ||
        (motion.matches && stage.matches(':hover'))) return;
    rotationTimer = setTimeout(() => showDesign(1), 5200);
  }

  function showDesign(step, manual = false) {
    finishShowcaseMotion();
    const outgoing = slides[featured];
    outgoing.classList.remove('is-current');
    outgoing.inert = true;
    featured = (featured + step + slides.length) % slides.length;
    const incoming = slides[featured];
    incoming.inert = false;
    incoming.classList.add('is-current');

    if (!reducedMotion.matches) {
      outgoing.classList.add('is-exiting');
      outgoing.animate([{ opacity: 1 }, { opacity: 0, transform: `translateX(${-step * 12}px)` }],
        { duration: 280, easing: ease }).onfinish = () => outgoing.classList.remove('is-exiting');
      incoming.animate([{ opacity: 0, transform: `translateX(${step * 18}px)` }, { opacity: 1, transform: 'none' }],
        { duration: 400, easing: ease });
    }
    if (manual || featured === slides.length - 1) playing = false;
    updateControls(manual);
    scheduleRotation();
  }

  function finishShowcaseMotion() {
    for (const slide of slides) {
      slide.getAnimations().forEach(animation => animation.cancel());
      slide.classList.remove('is-exiting');
    }
  }

  controls.hidden = false;
  updateControls();
  for (const button of controls.querySelectorAll('[data-showcase-step]')) {
    button.addEventListener('click', () => showDesign(Number(button.dataset.showcaseStep), true));
  }
  play.addEventListener('click', () => {
    playing = !playing;
    updateControls(true);
    scheduleRotation();
  });
  stage.addEventListener('pointerenter', scheduleRotation);
  stage.addEventListener('pointerleave', scheduleRotation);
  stage.addEventListener('focusin', scheduleRotation);
  stage.addEventListener('focusout', () => queueMicrotask(scheduleRotation));
  document.addEventListener('visibilitychange', scheduleRotation);
  reducedMotion.addEventListener('change', () => {
    if (reducedMotion.matches) {
      playing = false;
      finishShowcaseMotion();
    }
    updateControls();
    scheduleRotation();
  });
  new IntersectionObserver(([entry]) => {
    inView = entry.isIntersecting;
    scheduleRotation();
  }, { threshold: 0.25 }).observe(showcase);
}
