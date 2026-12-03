const pieceSelect = document.querySelector('#inquiry-form select[name="piece"]');
if (pieceSelect) {
  const preview = document.querySelector('.order-image');
  const caption = document.querySelector('#order-caption');
  const cards = [...document.querySelectorAll('[data-order-design]')];
  pieceSelect.addEventListener('change', () => {
    const custom = pieceSelect.value === 'custom';
    const card = custom ? cards.find(item => item.querySelector('picture')) :
      cards.find(item => item.dataset.orderDesign === pieceSelect.value);
    const picture = card?.querySelector('picture')?.cloneNode(true);
    preview.querySelector('picture')?.remove();
    preview.hidden = !picture;
    if (!picture) return;
    for (const asset of picture.querySelectorAll('[sizes]')) asset.sizes = preview.dataset.imageSizes;
    preview.prepend(picture);
    caption.textContent = (custom ? 'Collection reference · ' : '') + card.querySelector('strong').textContent;
  });
}
