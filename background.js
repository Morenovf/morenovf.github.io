// Website background: a network of neurons firing at each other.
// Usage: <script src="/background.js" data-gap="720"></script>  (data-gap: width in px of the text column, where the network fades)
(() => {
  const self = document.currentScript, gap = +self.dataset.gap || 0, strength = +self.dataset.strength || 1;
  const still = matchMedia('(prefers-reduced-motion:reduce)').matches;
  const c = document.createElement('canvas'), g = c.getContext('2d');
  c.setAttribute('aria-hidden', 'true');
  c.style.cssText = 'position:fixed;inset:0;width:100%;height:100%;z-index:-1;pointer-events:none';
  document.documentElement.style.background = '#07070c';
  document.body.style.background = 'transparent';
  document.body.prepend(c);

  const PAL = [[255, 138, 102], [236, 127, 192], [178, 160, 240], [124, 200, 238], [240, 220, 192]];
  const color = t => { t = Math.max(0, Math.min(.999, t)) * 4; const i = t | 0, f = t - i; return PAL[i].map((v, k) => Math.round(v + (PAL[i + 1][k] - v) * f)).join() };
  const rand = (a, b) => a + Math.random() * (b - a);
  let W = 0, H = 0, D = 1, layers = [], pointer = null;

  // Each layer is its own network, repeated vertically so it follows the scroll seamlessly
  const makeLayer = (gridStep, parallax, glow, size) => {
    const height = H + 320, n = [], links = [];
    for (let i = Math.round(W * height / (gridStep * gridStep)); i--;) {
      let p, k = 0;
      do p = { x: rand(-60, W + 60), y: rand(0, height) }; while (k++ < 24 && n.some(o => Math.hypot(o.x - p.x, o.y - p.y) < gridStep * .62));
      n.push(Object.assign(p, { r: rand(1.1, 2.7) * size, f: rand(0, 7), v: rand(.12, .34), a: 0, u: [], c: color(p.x / W * .75 + rand(0, .25)) }));
    }
    const dy = (a, b) => { const d = b.y - a.y; return d - Math.round(d / height) * height };
    n.forEach((a, i) => n.map((b, j) => [Math.hypot(b.x - a.x, dy(a, b)), j]).filter(d => d[1] !== i && d[0] < gridStep * 1.9).sort((p, q) => p[0] - q[0]).slice(0, 3).forEach(([, j]) => {
      if (n[j].u.some(u => u.a === i || u.b === i)) return;
      const u = { a: i, b: j, k: rand(-.22, .22) }; links.push(u); a.u.push(u); n[j].u.push(u);
    }));
    return { n, links, height, parallax, glow, size, dy, signals: [] };
  };

  const fire = (l, i, hops) => {
    const p = l.n[i]; p.a = 1;
    if (!hops || l.signals.length > 60) return;
    [...p.u].sort(() => Math.random() - .5).slice(0, hops > 3 ? 3 : Math.random() < .35 ? 2 : 1).forEach(u => l.signals.push({ u, forward: u.a === i, t: 0, hops: hops - 1, v: rand(.75, 1.25) }));
  };

  const draw = (s, dt) => {
    g.setTransform(D, 0, 0, D, 0, 0); g.clearRect(0, 0, W, H); g.lineCap = 'round';
    for (const l of layers) {
      const sc = scrollY * l.parallax, env = y => ((y - sc) % l.height + l.height) % l.height - 160;
      for (const p of l.n) {
        p.X = p.x + Math.sin(s * p.v + p.f) * 13; p.Y = env(p.y + Math.cos(s * p.v * .8 + p.f * 2) * 13);
        if (pointer && l.size > 1) { const dx = p.X - pointer.x, d = Math.hypot(dx, p.Y - pointer.y); p.m = Math.max(0, 1 - d / 190) } else p.m = 0;
        p.a = Math.max(0, p.a - dt * 1.1);
      }
      // Curved connections, like dendrites
      g.lineWidth = 1.05 * l.size;
      const segment = u => {
        const a = l.n[u.a], b = l.n[u.b], x = b.X - a.X; let y = b.Y - a.Y; y -= Math.round(y / l.height) * l.height;
        return [a.X, a.Y, a.X + x / 2 - y * u.k, a.Y + y / 2 + x * u.k, a.X + x, a.Y + y];
      };
      for (const u of l.links) {
        const q = u.q = segment(u), a = l.n[u.a], b = l.n[u.b];
        if (Math.max(q[1], q[5]) < -40 || Math.min(q[1], q[5]) > H + 40) continue;
        g.strokeStyle = `rgba(${a.c},${(.36 + .45 * Math.max(a.a, b.a) + .4 * Math.max(a.m, b.m)) * l.glow})`;
        g.beginPath(); g.moveTo(q[0], q[1]); g.quadraticCurveTo(q[2], q[3], q[4], q[5]); g.stroke();
      }
      // Signals
      l.signals = l.signals.filter(z => {
        z.t += dt * z.v;
        const target = z.forward ? z.u.b : z.u.a;
        if (z.t >= 1) { fire(l, target, z.hops); return false }
        const q = z.u.q, col = l.n[target].c;
        for (let k = 0; k < 7; k++) {
          let t = z.t - k * .032; if (t < 0) break; if (!z.forward) t = 1 - t;
          const m = 1 - t, x = m * m * q[0] + 2 * m * t * q[2] + t * t * q[4], y = m * m * q[1] + 2 * m * t * q[3] + t * t * q[5];
          g.fillStyle = `rgba(${col},${(k ? .55 : 1) * (1 - k / 7) * l.glow})`; g.beginPath(); g.arc(x, y, (2.7 - k * .27) * l.size, 0, 7); g.fill();
        }
        return true;
      });
      // Neurons
      for (const p of l.n) {
        if (p.Y < -30 || p.Y > H + 30) continue;
        const e = Math.max(p.a, p.m * .7), R = p.r + e * 2;
        if (l.size > 1) { const z = R * 7 + 14, h = g.createRadialGradient(p.X, p.Y, 0, p.X, p.Y, z); h.addColorStop(0, `rgba(${p.c},${(.16 + .42 * e) * l.glow})`); h.addColorStop(1, `rgba(${p.c},0)`); g.fillStyle = h; g.fillRect(p.X - z, p.Y - z, z * 2, z * 2) }
        g.fillStyle = `rgba(${p.c},${(.72 + .28 * e) * l.glow})`; g.beginPath(); g.arc(p.X, p.Y, R, 0, 7); g.fill();
      }
    }
    // Dimmer behind the text
    if (gap) {
      const side = Math.max(0, (W - gap) / 2 / W), b = Math.min(.12, side), v = g.createLinearGradient(0, 0, W, 0), q = 'rgba(0,0,0,.62)', n = 'rgba(0,0,0,0)';
      if (side > .04) { v.addColorStop(0, n); v.addColorStop(side - b, n); v.addColorStop(side, q); v.addColorStop(1 - side, q); v.addColorStop(1 - side + b, n); v.addColorStop(1, n) } else { v.addColorStop(0, q); v.addColorStop(1, q) }
      g.globalCompositeOperation = 'destination-out'; g.fillStyle = v; g.fillRect(0, 0, W, H); g.globalCompositeOperation = 'source-over';
    }
  };

  const resize = () => {
    const w = innerWidth, h = innerHeight;
    if (w === W && Math.abs(h - H) < 140) return; // the mobile address bar does not rebuild the network
    W = w; H = h; D = Math.min(1.75, devicePixelRatio || 1); c.width = W * D; c.height = H * D;
    const p = W < 700 ? 96 : 118;
    layers = [makeLayer(p * .86, .05, .5 * strength, .7), makeLayer(p, .16, .9 * strength, 1.25)];
    if (still) { layers[1].n.forEach((o, i) => { if (i % 7 === 0) o.a = .8 }); draw(3, 0) }
  };
  const spark = (hops = 5) => {
    const l = layers[Math.random() < .3 ? 0 : 1], v = l.n.map((p, i) => i).filter(i => l.n[i].Y > 0 && l.n[i].Y < H && (!gap || W < 900 || Math.abs(l.n[i].X - W / 2) > gap / 2 - 40));
    if (v.length) fire(l, v[Math.random() * v.length | 0], hops);
  };
  const nearest = (x, y) => { const l = layers[1]; let m = 1e9, i = 0; l.n.forEach((p, k) => { const d = Math.hypot(p.X - x, p.Y - y); if (d < m) { m = d; i = k } }); return [l, i, m] };

  resize(); addEventListener('resize', resize);
  if (still) { addEventListener('scroll', () => draw(3, 0), { passive: true }); return }
  let last = 0, next = 0, previous = -1;
  addEventListener('pointermove', e => {
    if (e.pointerType === 'touch') return;
    pointer = { x: e.clientX, y: e.clientY };
    const [l, i, m] = nearest(pointer.x, pointer.y);
    if (m < 46 && i !== previous) { previous = i; fire(l, i, 3) }
  }, { passive: true });
  document.documentElement.addEventListener('pointerleave', () => pointer = null);
  addEventListener('pointerdown', e => { const [l, i] = nearest(e.clientX, e.clientY); fire(l, i, 6) }, { passive: true });
  window.fireNetwork = spark; // the music on the home page fires the network too
  const loop = ms => {
    const s = ms / 1000, dt = Math.min(.05, s - last); last = s;
    if (s > next) { spark(); next = s + rand(.2, .7) }
    draw(s, dt); requestAnimationFrame(loop);
  };
  requestAnimationFrame(loop);
})();
