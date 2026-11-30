function setupShelves() {
  document.querySelectorAll('[data-shelf]:not([data-ready])').forEach(shelf => {
    const track = shelf.querySelector('.shelf-track');
    const cards = [...track.querySelectorAll('article')];
    if (!cards.length) return;
    shelf.dataset.ready = 'true';
    const controls = shelf.querySelector('.shelf-controls');
    const [back, next] = controls.querySelectorAll('button');
    function refresh() {
      controls.hidden = track.scrollWidth <= track.clientWidth + 2;
      back.disabled = track.scrollLeft < 2;
      next.disabled = track.scrollLeft + track.clientWidth >= track.scrollWidth - 2;
    }
    function move(direction) {
      const step = (cards[1]?.offsetLeft - cards[0].offsetLeft) || track.clientWidth;
      track.scrollBy({left: step * direction, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth'});
    }
    back.onclick = () => move(-1);
    next.onclick = () => move(1);
    track.addEventListener('scroll', refresh, {passive:true});
    new ResizeObserver(refresh).observe(track);
    refresh();
  });
}
document.addEventListener('DOMContentLoaded', setupShelves);
document.addEventListener('htmx:afterSwap', setupShelves);
