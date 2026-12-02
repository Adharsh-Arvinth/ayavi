const motion = matchMedia('(hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference)');
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
const ease = getComputedStyle(document.documentElement).getPropertyValue('--ease').trim();

if (document.querySelector('.hero-showcase .perspective')) {
  const scene = document.querySelector('.hero-showcase .perspective');
  const stack = document.querySelector('.stack');
  let frame = 0;
  scene.addEventListener('pointermove', event => {
    if (!motion.matches || event.pointerType === 'touch') return;
    const bounds = scene.getBoundingClientRect();
    const x = (event.clientX - bounds.left) / bounds.width - 0.5;
    const y = (event.clientY - bounds.top) / bounds.height - 0.5;
    cancelAnimationFrame(frame);
    frame = requestAnimationFrame(() => {
      stack.style.setProperty('--rx', `${-y * 18}deg`);
      stack.style.setProperty('--ry', `${x * 26}deg`);
    });
  });
  function resetTilt() {
    cancelAnimationFrame(frame);
    stack.style.removeProperty('--rx');
    stack.style.removeProperty('--ry');
  }
  scene.addEventListener('pointerleave', resetTilt);
  motion.addEventListener('change', resetTilt);

}

if (document.querySelector('#gallery')) {
  const gallery = document.querySelector('#gallery');
  for (const alternate of gallery.querySelectorAll('.gallery-alternate')) {
    const markLoaded = () => alternate.parentElement.classList.add('has-alternate');
    if (alternate.complete && alternate.naturalWidth) markLoaded();
    else alternate.addEventListener('load', markLoaded, { once: true });
  }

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

  let galleryFrame = 0;
  gallery.addEventListener('pointermove', event => {
    if (!motion.matches || event.pointerType === 'touch') return;
    const card = event.target.closest('.gallery-photo');
    if (!card) return;
    const bounds = card.parentElement.getBoundingClientRect();
    const x = (event.clientX - bounds.left) / bounds.width - 0.5;
    const y = (event.clientY - bounds.top) / card.offsetHeight - 0.5;
    cancelAnimationFrame(galleryFrame);
    galleryFrame = requestAnimationFrame(() => {
      card.style.setProperty('--card-x', `${-y * 10}deg`);
      card.style.setProperty('--card-y', `${x * 13}deg`);
    });
  });

}

if (document.querySelectorAll('.showcase-slide').length > 1) {
  const showcase = document.querySelector('.hero-showcase');
  const slides = [...showcase.querySelectorAll('.showcase-slide')];
  let featured = 0;
  let rotationTimer;
  let inView = false;

  function scheduleRotation() {
    clearTimeout(rotationTimer);
    if (featured >= slides.length - 1 || reducedMotion.matches || !inView ||
        document.hidden || showcase.matches(':focus-within')) return;
    rotationTimer = setTimeout(showNextDesign, 1900);
  }

  function showNextDesign() {
    finishShowcaseMotion();
    const outgoing = slides[featured];
    outgoing.classList.remove('is-current');
    outgoing.inert = true;
    const incoming = slides[++featured];
    incoming.inert = false;
    incoming.classList.add('is-current');

    outgoing.classList.add('is-exiting');
    outgoing.animate([
      { transform: 'translate3d(0,0,0) rotateY(0deg)', opacity: 1 },
      { transform: 'translate3d(-28px,6px,-80px) rotateY(-36deg)', opacity: 0 },
    ], { duration: 540, easing: ease }).onfinish = () => outgoing.classList.remove('is-exiting');
    incoming.animate([
      { transform: 'translate3d(36px,12px,-94px) rotateY(39deg)', opacity: .15 },
      { transform: 'translate3d(0,0,0) rotateY(0deg)', opacity: 1 },
    ], { duration: 820, easing: ease });
    scheduleRotation();
  }

  function finishShowcaseMotion() {
    for (const slide of slides) {
      slide.getAnimations().forEach(animation => animation.cancel());
      slide.classList.remove('is-exiting');
    }
  }

  showcase.addEventListener('focusin', scheduleRotation);
  showcase.addEventListener('focusout', () => queueMicrotask(scheduleRotation));
  document.addEventListener('visibilitychange', scheduleRotation);
  reducedMotion.addEventListener('change', () => {
    if (reducedMotion.matches) finishShowcaseMotion();
    scheduleRotation();
  });
  new IntersectionObserver(([entry]) => {
    inView = entry.isIntersecting;
    scheduleRotation();
  }, { threshold: 0.25 }).observe(showcase);
}
