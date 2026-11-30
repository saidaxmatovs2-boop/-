document.addEventListener('DOMContentLoaded', () => {
  const descriptions = {addlink:'Создать новую запись',changelink:'Открыть список и выбрать запись для изменения',deletelink:'Перейти к подтверждению удаления',historylink:'Посмотреть историю изменений'};
  for (const element of document.querySelectorAll('a, input[type=submit], button')) {
    if (element.title) continue;
    const action = Object.keys(descriptions).find(name => element.classList.contains(name));
    const label = element.textContent.trim() || element.value;
    if (action) element.title = descriptions[action];
    else if (label) element.title = element.tagName === 'A' ? 'Открыть: ' + label : label;
  }
});
