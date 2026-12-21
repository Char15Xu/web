import '../vendor/lottie-light-5.13.0.min.js';

const still = k => ({ a: 0, k });
const rotation = {
  a: 1,
  k: [
    { t: 0, s: [-45], e: [0], o: { x: .2, y: 0 }, i: { x: .2, y: 1 } },
    { t: 16, s: [0] },
  ],
};

// Redraw the same eight rays as the fallback icon for a single 45° turn.
function sunData() {
  const rays = Array.from({ length: 8 }, (_, index) => {
    const angle = index * Math.PI / 4;
    const points = [8, 10].map(r => [r * Math.cos(angle), r * Math.sin(angle)]);
    const handles = [[0, 0], [0, 0]];
    return { ty: 'sh', ks: still({ v: points, i: handles, o: handles, c: false }) };
  });
  return {
    v: '5.13.0', fr: 60, ip: 0, op: 17, w: 24, h: 24, assets: [],
    layers: [{
      ind: 1, ty: 4, sr: 1, ip: 0, op: 17, st: 0,
      ks: {
        o: still(100), r: structuredClone(rotation), p: still([12, 12, 0]),
        a: still([0, 0, 0]), s: still([100, 100, 100]),
      },
      shapes: [
        { ty: 'el', d: 1, p: still([0, 0]), s: still([8, 8]) },
        ...rays,
        { ty: 'st', c: still([1, 1, 1, 1]), o: still(100), w: still(1.6), lc: 2, lj: 2 },
      ],
    }],
  };
}

export function animateSun(button) {
  const icon = button.querySelector('.theme-toggle__light');
  if (!icon.getClientRects().length || icon.querySelector('.sun-motion')) return;
  const layer = document.createElement('span');
  layer.className = 'sun-motion';
  layer.setAttribute('aria-hidden', 'true');
  const player = window.lottie.loadAnimation({
    container: layer, animationData: sunData(), renderer: 'svg', loop: false,
  });
  icon.append(layer);
  player.addEventListener('complete', () => {
    layer.remove();
    player.destroy();
  });
}
