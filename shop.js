const filterPanel = document.querySelector('.filter-panel');
if (filterPanel) {
  const narrow = matchMedia('(max-width: 650px)');
  const updateFilterPanel = () => {
    filterPanel.open = !narrow.matches || filterPanel.dataset.active === 'true' || location.hash === '#q';
  };
  narrow.addEventListener('change', updateFilterPanel);
  updateFilterPanel();
}
