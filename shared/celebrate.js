/* 音と紙吹雪 */
let ac = null, mute = false;
export const setMute = m => { mute = m; };
/* 自分で押していない端末では音が止められるので、最初に触ったときに用意して使い回す */
const wake = () => { try { ac = ac || new (window.AudioContext || window.webkitAudioContext)(); if (ac.state !== 'running') ac.resume().catch(() => {}); } catch {} };
addEventListener('pointerdown', wake); addEventListener('keydown', wake);

export const tone = (f, at = 0, len = .2, type = 'triangle', vol = .15, to = f) => {
  if (!ac || mute || ac.state !== 'running') return;
  const t = ac.currentTime + at, o = ac.createOscillator(), g = ac.createGain();
  o.type = type; o.frequency.setValueAtTime(f, t); o.frequency.exponentialRampToValueAtTime(to, t + len);
  g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(.001, t + len);
  o.connect(g).connect(ac.destination); o.start(t); o.stop(t + len);
};
export const sad = () => { tone(330, 0, .3, 'triangle', .15, 260); tone(247, .3, .6, 'triangle', .15, 160); };

export const celebrate = colors => {
  [523, 659, 784, 1047, 784, 1047, 1319].forEach((f, i) => tone(f, i * .11, .3, 'square', .07));
  [523, 659, 784, 1047].forEach(f => tone(f, .85, 1.4, 'triangle', .1));
  if (matchMedia('(prefers-reduced-motion:reduce)').matches) return;
  document.getElementById('confetti')?.remove();
  const c = document.createElement('canvas'), x = c.getContext('2d'), R = Math.random;
  c.id = 'confetti'; c.width = innerWidth; c.height = innerHeight; document.body.append(c);
  const bits = Array.from({ length: 180 }, (_, i) => {
    const s = i % 2, v = 500 + R() * 700, q = (s ? 1.25 : .25) * Math.PI / 1 + (R() - .5) * .7;
    return { x: s ? c.width : 0, y: c.height * .8, vx: (s ? -1 : 1) * Math.abs(Math.cos(q)) * v * .6, vy: -Math.abs(Math.sin(q)) * v - 250, r: 5 + R() * 7, a: R() * 6, s: R() * 10 - 5, c: colors[R() * colors.length | 0] };
  });
  let last = performance.now(), age = 0;
  const step = n => {
    const d = Math.min(.04, (n - last) / 1000); last = n; age += d; x.clearRect(0, 0, c.width, c.height);
    for (const b of bits) {
      b.vy += 700 * d; b.vx *= 1 - .6 * d; b.x += b.vx * d; b.y += b.vy * d; b.a += b.s * d;
      x.save(); x.translate(b.x, b.y); x.rotate(b.a); x.fillStyle = b.c; x.fillRect(-b.r, -b.r / 2, b.r * 2, b.r * Math.abs(Math.cos(b.a * 2)) + 1); x.restore();
    }
    if (age < 5 && c.isConnected) requestAnimationFrame(step); else c.remove();
  };
  requestAnimationFrame(step);
};
