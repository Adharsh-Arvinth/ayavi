const copy = document.querySelector('#copy-enquiry');
if (copy) {
  const message = document.querySelector('#prepared-message');
  const status = document.querySelector('#copy-status');
  copy.hidden = false;
  copy.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(message.value);
      status.textContent = 'Message copied.';
    } catch {
      message.focus();
      message.select();
      status.textContent = 'Your message is selected. Use your device’s Copy action.';
    }
  });
}
