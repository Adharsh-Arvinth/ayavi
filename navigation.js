for (const menu of document.querySelectorAll('.mobile-menu, .desktop-utilities')) {
  const trigger = menu.querySelector('summary');
  document.addEventListener('pointerdown', event => {
    if (menu.open && !menu.contains(event.target)) menu.open = false;
  });
  menu.addEventListener('keydown', event => {
    if (menu.open && event.key === 'Escape') {
      event.preventDefault();
      menu.open = false;
      trigger.focus();
    }
  });
  menu.addEventListener('click', event => {
    if (event.target.closest('a')) menu.open = false;
  });
}
