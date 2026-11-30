(() => {
  let box, input, timer, serial = 0, selected = -1;
  function close() {
    clearTimeout(timer);
    serial++;
    box?.remove();
    box = null;
    input?.setAttribute('aria-expanded','false');
    input?.removeAttribute('aria-activedescendant');
    selected = -1;
  }
  function place() {
    if (!box || !input?.isConnected) return close();
    const r = input.getBoundingClientRect();
    Object.assign(box.style,{left:r.left+'px',top:r.bottom+'px',width:r.width+'px',maxHeight:Math.max(80,Math.min(260,innerHeight-r.bottom-8))+'px'});
  }
  function choose(row) {
    const field = input;
    close();
    if (row.url) return location.assign(row.url);
    if (field.dataset.scope === 'candidates') {
      field.value = row.name + ' · ' + row.detail;
      field.form.elements.student.value = row.value;
      field.form.querySelector('[data-add-student]').disabled = false;
    } else {
      field.value = row.search || row.detail;
      field.form.requestSubmit();
    }
  }
  document.addEventListener('input', event => {
    const field = event.target;
    if (!field.matches('input[data-scope], #searchbar')) return;
    close(); input = field;
    const scope = field.dataset.scope || 'admin';
    if (scope === 'candidates') {
      field.form.elements.student.value = '';
      field.form.querySelector('[data-add-student]').disabled = true;
    }
    const q = field.value.trim();
    if (!q) return;
    const id = serial;
    timer = setTimeout(async () => {
      try {
        const url = new URL('/suggestions/',location.origin);
        url.search = new URLSearchParams({q,scope,course:field.dataset.course || '', model:location.pathname.split('/').slice(2,4).join('.')});
        const response = await fetch(url);
        if (!response.ok) return;
        const {items} = await response.json();
        if (id !== serial || !items.length || !field.isConnected) return;
        box = document.createElement('div'); box.className = 'search-menu'; box.id='active-search-menu';box.setAttribute('role','listbox');
        field.setAttribute('role','combobox');field.setAttribute('aria-controls',box.id);field.setAttribute('aria-expanded','true');
        items.forEach((row,index) => {
          const option = document.createElement('button'); option.type='button'; option.tabIndex=-1;
          option.id='suggestion-'+index;option.setAttribute('role','option');
          const icon=document.createElement('span');icon.className='initial';icon.textContent=(row.name || '?').slice(0,1);
          const caption=document.createElement('span');caption.textContent=row.name;
          const detail=document.createElement('small');detail.textContent=row.detail;
          caption.append(detail);option.append(icon,caption);option.onclick=()=>choose(row);box.append(option);
        });
        document.body.append(box);place();
      } catch { close(); }
    },160);
  });
  document.addEventListener('keydown', e => {
    if(e.key==='Escape'){close();document.querySelector('.account-menu')?.removeAttribute('open');return;}
    if (!box || e.target!==input) return;
    const options=[...box.children];
    if (e.key==='Tab') return close();
    if(e.key==='Enter' && selected>=0){e.preventDefault();options[selected].click();return;}
    if(!['ArrowDown','ArrowUp'].includes(e.key)) return;
    e.preventDefault();selected=(selected+(e.key==='ArrowDown'?1:-1)+options.length)%options.length;
    options.forEach((el,i)=>el.setAttribute('aria-selected',String(i===selected)));
    input.setAttribute('aria-activedescendant',options[selected].id);options[selected].scrollIntoView({block:'nearest'});
  });
  document.addEventListener('pointerdown',e=>{
    if(e.target!==input && !box?.contains(e.target)) close();
    if(!e.target.closest('.account-menu')) document.querySelector('.account-menu')?.removeAttribute('open');
  });
  document.addEventListener('htmx:afterSwap',()=>{close(); const next=document.querySelector('.account-panel input[name=next]');if(next) next.value=location.pathname+location.search;});
  window.addEventListener('resize',()=>{if(box)place()});
  document.addEventListener('scroll',event=>{if(box && !box.contains(event.target))place()},true);
})();

