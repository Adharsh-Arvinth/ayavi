(() => {
  const variantList = document.querySelector('[data-variants]');
  document.querySelector('[data-add-variant]')?.addEventListener('click', () => {
    const row = document.querySelector('#variant-template').content.cloneNode(true);
    const focus = row.querySelector('input');
    variantList.append(row);
    focus.focus();
  });
  variantList?.addEventListener('click', event => {
    if (event.target.matches('[data-remove-variant]')) event.target.closest('.variant-row').remove();
  });
  const gallery = document.querySelector('[data-gallery]');
  const picker = document.querySelector('#gallery-choice');
  document.querySelector('[data-add-media]')?.addEventListener('click', () => {
    const chosen = picker.selectedOptions[0];
    if (!chosen.value || [...gallery.children].some(item => item.dataset.id === chosen.value)) return;
    const row = document.querySelector('#gallery-template').content.firstElementChild.cloneNode(true);
    row.dataset.id = chosen.value;
    row.querySelector('input').value = chosen.value;
    row.querySelector('span').textContent = chosen.textContent;
    const img = row.querySelector('img');
    if (chosen.dataset.mime.startsWith('image/')) img.src = '/catalog-media/' + encodeURIComponent(chosen.value);
    else img.remove();
    gallery.append(row);
    picker.value = '';
  });
  gallery?.addEventListener('click', event => {
    const action = event.target.dataset.moveMedia;
    if (!action) return;
    const row = event.target.closest('li');
    if (action === 'remove') row.remove();
    if (action === 'primary') gallery.prepend(row);
    if (action === 'up' && row.previousElementSibling) row.previousElementSibling.before(row);
    if (action === 'down' && row.nextElementSibling) row.nextElementSibling.after(row);
  });
  const upload = document.querySelector('[data-upload]');
  const preview = document.querySelector('[data-upload-preview]');
  let urls = [];
  upload?.addEventListener('change', () => {
    urls.forEach(URL.revokeObjectURL);
    urls = [];
    const tiles = [...upload.files].filter(file => file.type.startsWith('image/')).slice(0, 10).map(file => {
      const image = new Image(84, 84);
      image.alt = file.name;
      image.src = URL.createObjectURL(file);
      urls.push(image.src);
      return image;
    });
    preview.replaceChildren(...tiles);
  });
})();
