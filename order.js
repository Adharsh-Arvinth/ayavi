const pieceSelect = document.querySelector('#inquiry-form select[name="piece"]');
if (pieceSelect) {
  const orderImage = document.querySelector('#order-image');
  const orderCaption = document.querySelector('#order-caption');
  function updatePiece() {
    const option = pieceSelect.selectedOptions[0];
    const preview = option.dataset.label ? option : pieceSelect.options[0];
    orderImage.src = `/assets/catalog/${preview.value}-01-800.webp`;
    orderImage.alt = preview.dataset.label;
    orderCaption.textContent = option.dataset.label || `Collection reference · ${preview.textContent}`;
  }
  updatePiece();
  pieceSelect.addEventListener('change', updatePiece);
}
