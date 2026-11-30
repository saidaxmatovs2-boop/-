function fullLabel(event) {
  const node = event.target.closest('a, button, summary, th, td, h2, h3, label');
  if (node && !node.title && node.scrollWidth > node.clientWidth + 1)
    node.title = node.textContent.trim();
}
document.addEventListener('pointerover', fullLabel);
document.addEventListener('focusin', fullLabel);
document.addEventListener('input', event => {
  if (!event.target.matches('[data-filter-students]')) return;
  const words = event.target.value.trim().toLocaleLowerCase().split(/\s+/);
  const select = event.target.form.elements.student;
  for (const option of select.options) {
    const visible = !option.value || words.every(word => option.text.toLocaleLowerCase().includes(word));
    option.hidden = !visible;
    if (!visible && option.selected) select.value = '';
  }
});
