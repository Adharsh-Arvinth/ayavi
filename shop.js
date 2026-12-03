(() => {
  let results = document.querySelector('#shop-results');
  if (!results?.querySelector('.shop-chips')) return;
  const feedback = document.querySelector('#shop-update');
  let pending;
  let current = location.href;
  if (location.hash === '#q') results.querySelector('.filter-panel').open = true;

  function prepareViews() {
    for (const track of results.querySelectorAll('.catalog-views')) {
      const alternate = track.querySelector('template');
      if (!alternate) continue;
      const activate = () => {
        if (alternate.isConnected) alternate.replaceWith(alternate.content);
      };
      track.addEventListener('pointerenter', event => { if (event.pointerType === 'mouse') activate(); });
      track.addEventListener('scroll', activate, { once: true, passive: true });
    }
  }

  prepareViews();

  async function update(url, fromHistory = false, restoreFocus = false) {
    pending?.abort();
    const request = new AbortController();
    pending = request;
    results.setAttribute('aria-busy', 'true');
    feedback.textContent = 'Updating designs';
    try {
      const response = await fetch(url, { signal: request.signal });
      if (!response.ok) throw new Error('Unable to update designs');
      const next = new DOMParser().parseFromString(await response.text(), 'text/html').querySelector('#shop-results');
      if (!next) throw new Error('Missing product results');
      if (request.signal.aborted) return;
      const hadFocus = restoreFocus && results.contains(document.activeElement);
      results.replaceWith(next);
      results = next;
      prepareViews();
      if (!fromHistory && location.href !== url) history.pushState(null, '', url);
      current = location.href;
      feedback.textContent = results.querySelector('.catalog-count').textContent;
      if (hadFocus) results.querySelector('.shop-chips [aria-current]')?.focus({ preventScroll: true });
    } catch (error) {
      if (request.signal.aborted) return;
      location.assign(url);
    }
  }

  document.addEventListener('click', event => {
    const link = event.target.closest('a[data-shop-filter]');
    if (!link || !results.contains(link) || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    update(link.href, false, true);
  });
  window.addEventListener('popstate', () => {
    if (location.href !== current) update(location.href, true);
  });
})();
