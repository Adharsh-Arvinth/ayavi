if (document.querySelector("#inquiry-form")) {
  const form = document.querySelector('#inquiry-form');
  const pieceSelect = form.elements.piece;
  const orderImage = document.querySelector('#order-image');
  const orderCaption = document.querySelector('#order-caption');
  function updatePiece() {
    const piece = collection[pieceSelect.value];
    const preview = piece ?? collection.DgUCJYjkyoT;
    orderImage.src = `assets/instagram/${preview.image}`;
    orderImage.alt = `${preview.name} · ${preview.fabric}`;
    orderCaption.textContent = piece ? orderImage.alt : `Collection reference · ${preview.name}`;
  }

  const fromLookbook = new URLSearchParams(location.search).get('design');
  if (Object.hasOwn(collection, fromLookbook)) pieceSelect.value = fromLookbook;
  updatePiece();
  pieceSelect.addEventListener("change", updatePiece);
}
