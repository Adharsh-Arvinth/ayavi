(() => {
  const dialog = document.querySelector('.photo-dialog');
  if (!dialog || typeof dialog.showModal !== 'function') return;
  const image = dialog.querySelector('#viewer-photo');
  const title = dialog.querySelector('#photo-title');
  const count = dialog.querySelector('#photo-count');
  const original = dialog.querySelector('#viewer-source');
  const previous = dialog.querySelector('#previous-photo');
  const next = dialog.querySelector('#next-photo');
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
  const ease = getComputedStyle(document.documentElement).getPropertyValue('--ease').trim();
  let group;
  let index;

  function showPhoto(position) {
    const total = group.images.length;
    index = (position + total) % total;
    const [path, , , description] = group.images[index];
    image.src = '/' + path.replace(/^\//, '');
    image.alt = description || `${group.title} · photo ${index + 1}`;
    count.textContent = `${index + 1} of ${total}`;
    previous.hidden = next.hidden = total < 2;
  }

  for (const container of document.querySelectorAll('[data-photo-group]')) {
    const photos = JSON.parse(container.dataset.photoGroup);
    for (const link of container.querySelectorAll('[data-photo-index]')) {
      link.setAttribute('aria-haspopup', 'dialog');
      link.addEventListener('click', event => {
        if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        dialog.getAnimations().forEach(animation => animation.cancel());
        group = photos;
        title.textContent = group.title;
        original.href = group.source;
        showPhoto(Number(link.dataset.photoIndex));
        dialog.showModal();
        if (event.detail > 0 && !reducedMotion.matches) {
          dialog.animate([
            { opacity: 0, transform: 'translateY(10px) scale(.975)' },
            { opacity: 1, transform: 'translateY(0) scale(1)' },
          ], { duration: 260, easing: ease });
        }
      });
    }
  }

  previous.addEventListener('click', () => showPhoto(index - 1));
  next.addEventListener('click', () => showPhoto(index + 1));
  dialog.querySelector('.viewer-close').addEventListener('click', () => dialog.close());
  dialog.addEventListener('keydown', event => {
    if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return;
    event.preventDefault();
    showPhoto(index + (event.key === 'ArrowLeft' ? -1 : 1));
  });
})();
