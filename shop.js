const filterPanel = document.querySelector('.filter-panel');
if (filterPanel && location.hash === '#q') {
  filterPanel.open = true;
}
