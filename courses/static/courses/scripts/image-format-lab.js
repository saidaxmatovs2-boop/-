function prepareLab() {
  const lab = document.querySelector('[data-lab]');
  if (!lab || lab.dataset.ready) return;
  lab.dataset.ready = 'true';
  for (const sample of lab.querySelectorAll('[data-format]')) {
    const format = sample.dataset.format;
    const canvas = document.createElement('canvas');
    canvas.width = 240;
    canvas.height = 150;
    const pen = canvas.getContext('2d');
    if (format === 'jpeg') {
      pen.fillStyle = 'white';
      pen.fillRect(0, 0, 240, 150);
    }
    for (const [x, color, tilt] of [[47, '#195448', -0.13], [117, '#efc960', 0.13]]) {
      pen.save();
      pen.translate(x, 34);
      pen.rotate(tilt);
      pen.fillStyle = color;
      pen.fillRect(0, 0, 70, 86);
      pen.restore();
    }
    const url = canvas.toDataURL('image/' + format);
    sample.src = url;
    lab.querySelector('[data-download="' + format + '"]').href = url;
  }
  lab.querySelector('select').addEventListener('change', event => {
    lab.querySelector('.samples').style.setProperty('--surface', event.target.value);
  });
}
document.addEventListener('DOMContentLoaded', prepareLab);
document.addEventListener('htmx:afterSettle', prepareLab);
