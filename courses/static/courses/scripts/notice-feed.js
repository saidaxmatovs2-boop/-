let cleanupFeed;
function startFeed() {
  cleanupFeed?.();
  const feed = document.querySelector('[data-feed]');
  if (!feed) return;
  const endpoint = new URL('/notices/', location.origin);
  const token = feed.querySelector('[name=csrfmiddlewaretoken]').value;
  const pending = new Set();
  let timer, active = true, sending = false, loading = false;
  const visible = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (entry.isIntersecting && entry.intersectionRatio >= .6 && !document.hidden) {
        pending.add(entry.target.dataset.notice);
        visible.unobserve(entry.target);
      }
    }
    schedule();
  },{threshold:[.6]});
  function schedule() {clearTimeout(timer);if(active && pending.size) timer=setTimeout(flush,200);}
  async function flush() {
    if (!active || sending || !pending.size) return;
    sending = true;
    const ids = [...pending];pending.clear();
    const body = new URLSearchParams({action:'seen'});
    ids.forEach(id=>body.append('ids',id));
    try {
      const response = await fetch(endpoint,{method:'POST',headers:{'X-CSRFToken':token},body});
      if(!response.ok) throw Error();
      const {unread} = await response.json();
      if(active){
        document.querySelectorAll('[data-unread]').forEach(el=>{el.textContent=unread;el.hidden=!unread;});
        ids.forEach(id=>{const card=feed.querySelector('[data-notice="'+id+'"]');if(card)card.dataset.seen='yes';});
      }
    }catch{ids.forEach(id=>pending.add(id));}
    finally{sending=false;if(active && pending.size)timer=setTimeout(flush,1500);}
  }
  const moreObserver = new IntersectionObserver(entries=>{
    if(entries.some(e=>e.isIntersecting)) more();
  },{rootMargin:'0px 0px 80px'});
  async function more() {
    const link=feed.querySelector('[data-more]');
    if (!link || loading) return;
    loading=true;
    try {
      const url=new URL(link.href);url.searchParams.set('fragment','1');
      const response=await fetch(url);
      if (!response.ok || response.redirected) return;
      const content=await response.text();
      if(!active)return;
      moreObserver.unobserve(link);link.insertAdjacentHTML('beforebegin',content);link.remove();observe();
    }catch{}finally{loading=false;}
  }
  function observe(){
    feed.querySelectorAll('[data-seen=no]').forEach(card=>visible.observe(card));
    const link=feed.querySelector('[data-more]');if(link)moreObserver.observe(link);
  }
  function foreground(){if(!document.hidden){visible.disconnect();observe();}}
  document.addEventListener('visibilitychange',foreground);
  observe();
  feed.onclick=e=>{if(e.target.closest('[data-more]')){e.preventDefault();more();}};
  feed.onchange=()=>{const button=feed.querySelector('[data-delete-selection]');if(button)button.disabled=!feed.querySelector('[name=ids]:checked');};
  cleanupFeed=()=>{active=false;clearTimeout(timer);visible.disconnect();moreObserver.disconnect();document.removeEventListener('visibilitychange',foreground);};
}
document.addEventListener('submit',e=>{
  const form=e.target;
  if(!form.dataset.confirm)return;
  if(!window.confirm(form.dataset.confirm)){e.preventDefault();return;}
  const input=document.createElement('input');input.type='hidden';input.name='confirm';input.value='yes';form.append(input);
});
document.addEventListener('DOMContentLoaded',startFeed);
document.addEventListener('htmx:afterSwap',startFeed);
