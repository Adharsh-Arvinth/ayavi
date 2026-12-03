const enquiryVariant = document.querySelector('#piece-variant');
const sizeGuideLink = document.querySelector('[data-size-guide]');
const sizeGuideDialog = document.querySelector('#size-guide-dialog');
if (sizeGuideLink && typeof sizeGuideDialog?.showModal === 'function') {
  sizeGuideLink.setAttribute('aria-haspopup', 'dialog');
  sizeGuideLink.addEventListener('click', event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    sizeGuideDialog.showModal();
  });
  sizeGuideDialog.addEventListener('close', () => sizeGuideLink.focus());
}
if (enquiryVariant) {
  const quantity = document.querySelector('#piece-quantity');
  const updateQuantity = () => {
    const maximum = Number(enquiryVariant.selectedOptions[0].dataset.maxQuantity || 5);
    if (Number(quantity.value) > maximum) quantity.value = String(maximum);
    for (const option of quantity.options) option.disabled = Number(option.value) > maximum;
  };
  enquiryVariant.addEventListener('change', updateQuantity);
  updateQuantity();
}

(() => {
  const dialog = document.querySelector('.photo-dialog');
  if (!dialog || typeof dialog.showModal !== 'function') return;
  const image = dialog.querySelector('#viewer-photo');
  const title = dialog.querySelector('#photo-title');
  const count = dialog.querySelector('#photo-count');
  const original = dialog.querySelector('#viewer-source');
  const previous = dialog.querySelector('#previous-photo');
  const next = dialog.querySelector('#next-photo');
  const zoom = dialog.querySelector('#zoom-photo');
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
  const ease = getComputedStyle(document.documentElement).getPropertyValue('--ease').trim();
  let group;
  let index;
  let touchStart;

  function showPhoto(position) {
    const total = group.images.length;
    index = (position + total) % total;
    const [path, , , description] = group.images[index];
    image.src = '/' + path.replace(/^\//, '');
    image.alt = description || `${group.title} · photo ${index + 1}`;
    count.textContent = `${index + 1} of ${total}`;
    previous.hidden = next.hidden = total < 2;
    zoom.setAttribute('aria-pressed', 'false');
    image.classList.remove('is-zoomed');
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
        original.hidden = !group.source;
        if (group.source) original.href = group.source;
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
  zoom.addEventListener('click', () => {
    zoom.setAttribute('aria-pressed', String(image.classList.toggle('is-zoomed')));
  });
  image.addEventListener('pointerdown', event => {
    if (event.pointerType !== 'touch') return;
    touchStart = { x: event.clientX, y: event.clientY, id: event.pointerId };
  });
  image.addEventListener('pointercancel', () => { touchStart = undefined; });
  image.addEventListener('pointerup', event => {
    if (!touchStart || event.pointerId !== touchStart.id) return;
    const x = event.clientX - touchStart.x;
    const y = event.clientY - touchStart.y;
    touchStart = undefined;
    if (Math.abs(x) > 45 && Math.abs(x) > 1.5 * Math.abs(y)) showPhoto(index + (x < 0 ? 1 : -1));
  });
  dialog.querySelector('.viewer-close').addEventListener('click', () => dialog.close());
  dialog.addEventListener('keydown', event => {
    if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return;
    event.preventDefault();
    showPhoto(index + (event.key === 'ArrowLeft' ? -1 : 1));
  });
})();
