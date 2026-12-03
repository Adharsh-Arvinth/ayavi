(() => {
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

  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
  const photoEase = 'cubic-bezier(.23,1,.32,1)';

  function enhanceProductGallery(gallery) {
    const track = gallery.querySelector('[data-piece-track]');
    const slides = [...track.querySelectorAll('.piece-slide')];
    if (slides.length < 2) return;

    const controls = gallery.querySelector('.piece-gallery-tools');
    const strip = gallery.querySelector('.piece-thumbnails');
    const thumbnails = [...strip.querySelectorAll('button')];
    const dots = [...gallery.querySelectorAll('.piece-gallery-dots i')];
    const previous = controls.querySelector('[data-piece-step="-1"]');
    const next = controls.querySelector('[data-piece-step="1"]');
    const counter = controls.querySelector('.piece-gallery-count');
    const end = slides.length - 1;
    let selected = 0;
    let scrollTimer;
    let drag;
    let blockClick = false;

    function loadPhoto(slide) {
      const template = slide.querySelector('template');
      if (template) template.replaceWith(template.content);
    }

    function sync(index) {
      selected = Math.max(0, Math.min(index, end));
      const position = `${selected + 1} / ${slides.length}`;
      if (counter.textContent !== position) counter.textContent = position;
      previous.setAttribute('aria-disabled', String(selected === 0));
      next.setAttribute('aria-disabled', String(selected === end));
      for (const [index, slide] of slides.entries()) {
        slide.tabIndex = index === selected ? 0 : -1;
        dots[index].classList.toggle('current', index === selected);
        if (index === selected) thumbnails[index].setAttribute('aria-current', 'true');
        else thumbnails[index].removeAttribute('aria-current');
      }
      const thumbnail = thumbnails[selected];
      if (thumbnail.offsetLeft < strip.scrollLeft || thumbnail.offsetLeft + thumbnail.offsetWidth > strip.scrollLeft + strip.clientWidth) {
        strip.scrollTo({ left: thumbnail.offsetLeft - (strip.clientWidth - thumbnail.offsetWidth) / 2 });
      }
    }

    function goTo(index, { instant = false, decorate = false, focus = false } = {}) {
      const target = Math.max(0, Math.min(index, end));
      const direction = Math.sign(target - selected);
      loadPhoto(slides[target]);
      sync(target);
      track.scrollTo({ left: slides[target].parentElement.offsetLeft, behavior: instant || reducedMotion.matches ? 'instant' : 'smooth' });
      if (decorate && direction && !reducedMotion.matches) {
        const picture = slides[target].querySelector('picture');
        picture.animate([
          { opacity: .8, translate: `${direction * 9}px 0`, filter: 'blur(1px)' },
          { opacity: 1, translate: '0 0', filter: 'blur(0)' },
        ], { duration: 360, easing: photoEase });
      }
      if (focus) slides[target].focus({ preventScroll: true });
    }

    function syncScroll() {
      if (!drag && track.clientWidth) sync(Math.round(track.scrollLeft / track.clientWidth));
    }

    controls.hidden = strip.hidden = false;
    track.tabIndex = 0;
    sync(0);
    previous.addEventListener('click', () => goTo(selected - 1, { decorate: true }));
    next.addEventListener('click', () => goTo(selected + 1, { decorate: true }));
    thumbnails.forEach((button, index) => button.addEventListener('click', () => goTo(index, { decorate: true })));
    gallery.addEventListener('keydown', event => {
      if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
      event.preventDefault();
      const target = event.key === 'Home' ? 0 : event.key === 'End' ? end : selected + (event.key === 'ArrowLeft' ? -1 : 1);
      goTo(target, { decorate: true, focus: event.target.classList.contains('piece-slide') });
    });
    track.addEventListener('scroll', () => {
      clearTimeout(scrollTimer);
      scrollTimer = setTimeout(syncScroll, 130);
    }, { passive: true });
    track.addEventListener('scrollend', syncScroll);
    if ('IntersectionObserver' in window) {
      const nearby = new IntersectionObserver(entries => {
        for (const entry of entries) if (entry.isIntersecting) {
          loadPhoto(entry.target);
          nearby.unobserve(entry.target);
        }
      }, { root: track, rootMargin: '0px 75%' });
      slides.slice(1).forEach(slide => nearby.observe(slide));
    } else slides.forEach(loadPhoto);
    if ('ResizeObserver' in window) {
      const observer = new ResizeObserver(() => goTo(selected, { instant: true }));
      observer.observe(track);
    }

    track.addEventListener('pointerdown', event => {
      blockClick = false;
      if (event.pointerType !== 'mouse' || event.button !== 0) return;
      drag = { id: event.pointerId, start: event.clientX, offset: track.scrollLeft, time: event.timeStamp, active: false };
    });
    track.addEventListener('pointermove', event => {
      if (!drag || drag.id !== event.pointerId) return;
      const dx = event.clientX - drag.start;
      if (!drag.active) {
        if (Math.abs(dx) < 7) return;
        drag.active = true;
        track.setPointerCapture(event.pointerId);
        track.classList.add('is-dragging');
      }
      track.scrollLeft = drag.offset - dx;
    });
    function releaseDrag(event) {
      if (!drag || event.pointerId !== drag.id) return;
      const gesture = drag;
      drag = undefined;
      if (!gesture.active) return;
      blockClick = true;
      let target = Math.round(track.scrollLeft / track.clientWidth);
      const dx = event.clientX - gesture.start;
      if (Math.abs(dx) > 34 && Math.abs(dx) / Math.max(1, event.timeStamp - gesture.time) > .35) {
        const start = Math.round(gesture.offset / track.clientWidth);
        if (target === start) target -= Math.sign(dx);
      }
      track.classList.remove('is-dragging');
      goTo(target);
    }
    window.addEventListener('pointerup', releaseDrag);
    track.addEventListener('pointercancel', releaseDrag);
    track.addEventListener('click', event => {
      if (blockClick && event.detail) {
        event.preventDefault();
        event.stopImmediatePropagation();
      }
      blockClick = false;
    }, true);
    gallery.addEventListener('photo-viewer-select', event => goTo(event.detail, { instant: true }));
    return () => slides[selected];
  }

  const productGallery = document.querySelector('.piece-gallery');
  const currentProductSlide = productGallery && enhanceProductGallery(productGallery);

  function enhanceEditorial(page) {
    const revealTargets = page.querySelectorAll('[data-piece-reveal]');
    if (!CSS.supports('animation-timeline', 'view()') && 'IntersectionObserver' in window) {
      const observer = new IntersectionObserver(entries => {
        for (const entry of entries) if (entry.isIntersecting) {
          if (!reducedMotion.matches) entry.target.classList.add('piece-reveal-entered');
          observer.unobserve(entry.target);
        }
      }, { threshold: .15 });
      revealTargets.forEach(target => observer.observe(target));
    }

    const layout = page.querySelector('.piece-layout');
    const progress = page.querySelector('.piece-reading-progress');
    const desktop = matchMedia('(min-width: 801px)');
    let pending = false;
    function updateProgress() {
      pending = false;
      if (!progress || reducedMotion.matches || !desktop.matches) return;
      const rect = layout.getBoundingClientRect();
      const travel = Math.max(1, rect.height - innerHeight + 14);
      progress.style.setProperty('--piece-progress', Math.min(1, Math.max(0, (14 - rect.top) / travel)));
    }
    function scheduleProgress() {
      if (pending || !desktop.matches) return;
      pending = true;
      requestAnimationFrame(updateProgress);
    }
    window.addEventListener('scroll', scheduleProgress, { passive: true });
    window.addEventListener('resize', scheduleProgress);
    updateProgress();

    if (!matchMedia('(hover: hover) and (pointer: fine)').matches) return;
    for (const mount of page.querySelectorAll('[data-piece-tilt]')) {
      mount.addEventListener('pointermove', event => {
        if (reducedMotion.matches || event.buttons) return;
        const rect = mount.parentElement.getBoundingClientRect();
        const x = (event.clientX - rect.left) / rect.width - .5;
        const y = (event.clientY - rect.top) / rect.height - .5;
        mount.style.setProperty('--piece-rx', `${-y * 4}deg`);
        mount.style.setProperty('--piece-ry', `${x * 4}deg`);
        mount.style.setProperty('--piece-photo-x', `${x * 6}px`);
        mount.style.setProperty('--piece-photo-y', `${y * 6}px`);
      });
      mount.addEventListener('pointerleave', () => {
        for (const property of ['--piece-rx', '--piece-ry', '--piece-photo-x', '--piece-photo-y']) mount.style.removeProperty(property);
      });
    }
  }
  const productPage = document.querySelector('.piece-page');
  if (productPage) enhanceEditorial(productPage);

  function enhancePhotoViewer() {
    const dialog = document.querySelector('.photo-dialog');
    if (!dialog || typeof dialog.showModal !== 'function') return;
    const frame = dialog.querySelector('.viewer-frame');
    const image = dialog.querySelector('#viewer-photo');
    const title = dialog.querySelector('#photo-title');
    const count = dialog.querySelector('#photo-count');
    const original = dialog.querySelector('#viewer-source');
    const previous = dialog.querySelector('#previous-photo');
    const next = dialog.querySelector('#next-photo');
    const zoom = dialog.querySelector('#zoom-photo');
    const close = dialog.querySelector('.viewer-close');
    const pointers = new Map();
    let group;
    let opener;
    let index;
    let scale = 1;
    let panX = 0;
    let panY = 0;
    let gesture;
    let lastTap;

    function transform(target, x = 0, y = 0) {
      scale = Math.max(1, Math.min(4, target));
      const width = frame.clientWidth;
      const height = frame.clientHeight;
      const fitted = image.naturalWidth ? Math.min(width / image.naturalWidth, height / image.naturalHeight) : 0;
      const boundX = Math.max(0, (image.naturalWidth * fitted * scale - width) / 2);
      const boundY = Math.max(0, (image.naturalHeight * fitted * scale - height) / 2);
      panX = scale === 1 ? 0 : Math.max(-boundX, Math.min(boundX, x));
      panY = scale === 1 ? 0 : Math.max(-boundY, Math.min(boundY, y));
      image.style.setProperty('--photo-x', `${panX}px`);
      image.style.setProperty('--photo-y', `${panY}px`);
      image.style.setProperty('--photo-scale', scale);
      zoom.setAttribute('aria-pressed', String(scale > 1));
    }

    function showPhoto(position) {
      const total = group.images.length;
      index = (position + total) % total;
      const [path, , , description] = group.images[index];
      image.src = '/' + path.replace(/^\//, '');
      image.alt = description || group.title;
      count.textContent = `${index + 1} of ${total}`;
      previous.hidden = next.hidden = total < 2;
      transform(1);
      lastTap = undefined;
      if (productGallery && opener?.closest('.piece-gallery') === productGallery) {
        productGallery.dispatchEvent(new CustomEvent('photo-viewer-select', { detail: index }));
      }
    }

    for (const container of document.querySelectorAll('[data-photo-group]')) {
      const photos = JSON.parse(container.dataset.photoGroup);
      for (const link of container.querySelectorAll('[data-photo-index]')) {
        link.setAttribute('aria-haspopup', 'dialog');
        link.addEventListener('click', event => {
          if (event.defaultPrevented || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
          event.preventDefault();
          opener = link;
          group = photos;
          title.textContent = group.title;
          original.hidden = !group.source;
          if (group.source) original.href = group.source;
          showPhoto(Number(link.dataset.photoIndex));
          dialog.showModal();
          close.focus();
          if (event.detail > 0 && !reducedMotion.matches) {
            dialog.animate([{ opacity: 0, translate: '0 8px' }, { opacity: 1, translate: '0 0' }], { duration: 250, easing: photoEase });
          }
        });
      }
    }

    const spread = () => {
      const [first, second] = pointers.values();
      return Math.hypot(first.x - second.x, first.y - second.y);
    };
    previous.addEventListener('click', () => showPhoto(index - 1));
    next.addEventListener('click', () => showPhoto(index + 1));
    zoom.addEventListener('click', () => transform(scale > 1 ? 1 : 2.5));
    frame.addEventListener('dblclick', event => {
      if (event.sourceCapabilities?.firesTouchEvents) return;
      transform(scale > 1 ? 1 : 2.5);
    });

    frame.addEventListener('pointerdown', event => {
      if (pointers.size >= 2 || event.button !== 0) return;
      pointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
      if (event.isTrusted) frame.setPointerCapture(event.pointerId);
      if (pointers.size === 2) {
        gesture = { span: spread(), scale };
        return;
      }
      gesture = { x: event.clientX, y: event.clientY, panX, panY };
    });
    frame.addEventListener('pointermove', event => {
      if (!pointers.has(event.pointerId) || !gesture) return;
      pointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
      if (pointers.size === 2 && gesture.span) transform(gesture.scale * spread() / gesture.span, panX, panY);
      else if (scale > 1 && gesture.x !== undefined) {
        transform(scale, gesture.panX + event.clientX - gesture.x, gesture.panY + event.clientY - gesture.y);
      }
    });
    frame.addEventListener('pointerup', event => {
      if (!pointers.delete(event.pointerId) || !gesture) return;
      const { x, y } = gesture;
      if (pointers.size || x === undefined) {
        const [remaining] = pointers.values();
        gesture = remaining && { ...remaining, panX, panY, afterPinch: true };
        return;
      }
      const dx = event.clientX - x;
      const dy = event.clientY - y;
      const afterPinch = gesture.afterPinch;
      gesture = undefined;
      if (afterPinch || event.pointerType !== 'touch') return;
      if (scale === 1 && Math.abs(dx) > 45 && Math.abs(dx) > 1.5 * Math.abs(dy)) {
        showPhoto(index + (dx < 0 ? 1 : -1));
      } else if (Math.hypot(dx, dy) < 12) {
        if (lastTap && event.timeStamp - lastTap.time < 320 && Math.hypot(x - lastTap.x, y - lastTap.y) < 30) {
          transform(scale > 1 ? 1 : 2.5);
          lastTap = undefined;
        } else lastTap = { time: event.timeStamp, x, y };
      }
    });
    frame.addEventListener('pointercancel', () => {
      pointers.clear();
      gesture = undefined;
    });
    close.addEventListener('click', () => dialog.close());
    dialog.addEventListener('close', () => {
      pointers.clear();
      gesture = undefined;
      const active = document.activeElement;
      if (active === opener || active === document.body || dialog.contains(active)) {
        const target = opener?.closest('.piece-gallery') ? currentProductSlide?.() || opener : opener;
        target?.focus({ preventScroll: true });
      }
    });
    dialog.addEventListener('keydown', event => {
      if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return;
      event.preventDefault();
      showPhoto(index + (event.key === 'ArrowLeft' ? -1 : 1));
    });
  }
  enhancePhotoViewer();
})();
