(() => {
  const svg = document.querySelector('.tide');
  if (!svg) return;
  const list = svg.parentElement.querySelector('.movements');
  const links = Array.from(list?.children || []);
  const phase = (Number(svg.dataset.phase) * 2.399963) % (2 * Math.PI);
  const { sin, cos, round } = Math;
  const ns = 'http://www.w3.org/2000/svg';
  const bands = [];
  const mobile = matchMedia('(max-width: 54rem)');

  // Only redraw when the actual line breaks change. One path holds many strands.
  function draw() {
    bands.forEach(band => band.remove());
    bands.length = 0;
    const height = list?.offsetHeight || 280;
    const edges = links.length ? [...links.map(link => link.offsetTop), height] : [60, 110, 160, 210];
    const inset = list ? .28 : .06;
    svg.setAttribute('viewBox', [0, -height * inset, 900, height * (1 + 2 * inset)].join(' '));
    const density = mobile.matches ? 24 : 46;
    const weight = 46 / density;
    for (const [i, y] of edges.entries()) {
      const t = i / (edges.length - 1);
      const shift = sin(phase + 2.3 * t);
      const band = document.createElementNS(ns, 'g');
      const warm = Math.abs(t - .52 + .16 * sin(phase)) < .2;
      band.setAttribute('stroke', warm ? 'url(#gold)' : 'url(#pearl)');
      const strands = ['', '', ''];
      function curve(u) {
        const w = (u - .43) * 83;
        // Constrain the middle arc to the gap between two links, including wrapped ones.
        const points = [
          -100 + 65 * sin(3.5 * t) + w, y - 123 + 235 * t - 1.5 * w,
          12 + 106 * t - w, y + 112 - 176 * t + .56 * w + 30 * shift,
          64, y + 8 + 12 * shift + .18 * w,
          218, y + 2 + 6 * shift + .17 * w,
          372, y - 4 + .16 * w,
          485 + 40 * shift, y - 22 + 18 * t + .47 * w,
          625, y - 11 + 9 * t - 6 * shift + .52 * w,
          765 - 40 * shift, y - 9 + 18 * t + .57 * w,
          863, y - 55 + 100 * t + w,
          965, y + 15 + 78 * t + w + 16 * shift,
        ].map(round);
        return 'M' + points[0] + ' ' + points[1] + 'C' + points.slice(2).join(' ');
      }
      for (let j = 0; j < density; j++) {
        const u = j / density;
        const level = Math.abs(u - .43) < .074 ? 2 : cos(49 * u + phase) > .8 ? 1 : 0;
        strands[level] += curve(u);
      }
      function stroke(d, opacity, width) {
        const path = document.createElementNS(ns, 'path');
        path.setAttribute('d', d);
        path.setAttribute('stroke-opacity', opacity);
        path.setAttribute('stroke-width', width);
        band.append(path);
      }
      stroke(strands[0], .066, weight * .84);
      stroke(strands[1], .117, weight);
      stroke(strands[2], .155, weight);
      const ridge = curve(.43);
      stroke(ridge, .03, 17);
      stroke(ridge, .053, 6);
      stroke(ridge, .56, 1.28);
      bands.push(band);
    }
    svg.append(...bands);
  }

  function focus(index) {
    svg.classList.toggle('lit', index >= 0);
    bands.forEach((band, i) => band.classList.toggle('near', i === index || i === index + 1));
  }
  links.forEach((link, i) => {
    link.addEventListener('focus', () => focus(i));
    link.addEventListener('blur', () => focus(-1));
    link.addEventListener('pointerenter', () => focus(i));
    link.addEventListener('pointerleave', () => focus(-1));
  });
  if (list && window.ResizeObserver) new ResizeObserver(draw).observe(list);
  else draw();
})();
