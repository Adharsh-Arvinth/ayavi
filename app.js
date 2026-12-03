(() => {
  const media = document.querySelector('[data-campaign]');
  const controls = media?.querySelector('.campaign-controls');
  if (!controls) return;
  const frames = [...media.querySelectorAll('[data-campaign-frame]')];
  const status = controls.querySelector('.campaign-position');
  const motion = matchMedia('(prefers-reduced-motion: no-preference)');
  let current = 0;
  let pending = 0;

  controls.hidden = false;
  controls.addEventListener('click', async event => {
    const button = event.target.closest('[data-campaign-step]');
    if (!button) return;
    const next = (pending + Number(button.dataset.campaignStep) + frames.length) % frames.length;
    pending = next;
    const frame = frames[next];
    const template = frame.querySelector('template');
    if (template) template.replaceWith(template.content);
    const image = frame.querySelector('img');
    image.loading = 'eager';
    try { await image.decode(); } catch { /* The frame keeps its native image fallback. */ }
    if (pending !== next || current === next) return;
    frames[current].hidden = true;
    frame.hidden = false;
    current = next;
    status.textContent = `${current + 1} / ${frames.length}`;
    if (motion.matches) frame.animate([{ opacity: .35, transform: 'scale(1.012)' }, { opacity: 1, transform: 'scale(1)' }],
      { duration: 430, easing: 'cubic-bezier(.23,1,.32,1)' });
  });
})();
