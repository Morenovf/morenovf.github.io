// Fondo de la web: una red de neuronas que se disparan entre sí.
// Uso: <script src="/fondo.js" data-hueco="720" defer></script>  (data-hueco: ancho en px de la columna de texto, donde la red se atenúa)
(() => {
  const yo = document.currentScript, hueco = +yo.dataset.hueco || 0, fuerza = +yo.dataset.fuerza || 1;
  const quieto = matchMedia('(prefers-reduced-motion:reduce)').matches;
  const c = document.createElement('canvas'), g = c.getContext('2d');
  c.setAttribute('aria-hidden', 'true');
  c.style.cssText = 'position:fixed;inset:0;width:100%;height:100%;z-index:-1;pointer-events:none';
  document.documentElement.style.background = '#07070c';
  document.body.style.background = 'transparent';
  document.body.prepend(c);

  const PAL = [[255, 138, 102], [236, 127, 192], [178, 160, 240], [124, 200, 238], [240, 220, 192]];
  const color = t => { t = Math.max(0, Math.min(.999, t)) * 4; const i = t | 0, f = t - i; return PAL[i].map((v, k) => Math.round(v + (PAL[i + 1][k] - v) * f)).join() };
  const az = (a, b) => a + Math.random() * (b - a);
  let W = 0, H = 0, D = 1, capas = [], raton = null;

  // Cada capa es una red propia que se repite en vertical, para acompañar el scroll sin cortes
  const capa = (paso, avance, brillo, tam) => {
    const alto = H + 320, n = [], uniones = [];
    for (let i = Math.round(W * alto / (paso * paso)); i--;) {
      let p, k = 0;
      do p = { x: az(-60, W + 60), y: az(0, alto) }; while (k++ < 24 && n.some(o => Math.hypot(o.x - p.x, o.y - p.y) < paso * .62));
      n.push(Object.assign(p, { r: az(1.1, 2.7) * tam, f: az(0, 7), v: az(.12, .34), a: 0, u: [], c: color(p.x / W * .75 + az(0, .25)) }));
    }
    const dy = (a, b) => { const d = b.y - a.y; return d - Math.round(d / alto) * alto };
    n.forEach((a, i) => n.map((b, j) => [Math.hypot(b.x - a.x, dy(a, b)), j]).filter(d => d[1] !== i && d[0] < paso * 1.9).sort((p, q) => p[0] - q[0]).slice(0, 3).forEach(([, j]) => {
      if (n[j].u.some(u => u.a === i || u.b === i)) return;
      const u = { a: i, b: j, k: az(-.22, .22) }; uniones.push(u); a.u.push(u); n[j].u.push(u);
    }));
    return { n, uniones, alto, avance, brillo, tam, dy, senales: [] };
  };

  const disparar = (l, i, saltos) => {
    const p = l.n[i]; p.a = 1;
    if (!saltos || l.senales.length > 60) return;
    [...p.u].sort(() => Math.random() - .5).slice(0, saltos > 3 ? 3 : Math.random() < .35 ? 2 : 1).forEach(u => l.senales.push({ u, ida: u.a === i, t: 0, saltos: saltos - 1, v: az(.75, 1.25) }));
  };

  const pintar = (s, dt) => {
    g.setTransform(D, 0, 0, D, 0, 0); g.clearRect(0, 0, W, H); g.lineCap = 'round';
    for (const l of capas) {
      const sc = scrollY * l.avance, env = y => ((y - sc) % l.alto + l.alto) % l.alto - 160;
      for (const p of l.n) {
        p.X = p.x + Math.sin(s * p.v + p.f) * 13; p.Y = env(p.y + Math.cos(s * p.v * .8 + p.f * 2) * 13);
        if (raton && l.tam > 1) { const dx = p.X - raton.x, d = Math.hypot(dx, p.Y - raton.y); p.m = Math.max(0, 1 - d / 190) } else p.m = 0;
        p.a = Math.max(0, p.a - dt * 1.1);
      }
      // Conexiones curvas, como dendritas
      g.lineWidth = 1.05 * l.tam;
      const tramo = u => {
        const a = l.n[u.a], b = l.n[u.b], x = b.X - a.X; let y = b.Y - a.Y; y -= Math.round(y / l.alto) * l.alto;
        return [a.X, a.Y, a.X + x / 2 - y * u.k, a.Y + y / 2 + x * u.k, a.X + x, a.Y + y];
      };
      for (const u of l.uniones) {
        const q = u.q = tramo(u), a = l.n[u.a], b = l.n[u.b];
        if (Math.max(q[1], q[5]) < -40 || Math.min(q[1], q[5]) > H + 40) continue;
        g.strokeStyle = `rgba(${a.c},${(.36 + .45 * Math.max(a.a, b.a) + .4 * Math.max(a.m, b.m)) * l.brillo})`;
        g.beginPath(); g.moveTo(q[0], q[1]); g.quadraticCurveTo(q[2], q[3], q[4], q[5]); g.stroke();
      }
      // Señales
      l.senales = l.senales.filter(z => {
        z.t += dt * z.v;
        const llega = z.ida ? z.u.b : z.u.a;
        if (z.t >= 1) { disparar(l, llega, z.saltos); return false }
        const q = z.u.q, col = l.n[llega].c;
        for (let k = 0; k < 7; k++) {
          let t = z.t - k * .032; if (t < 0) break; if (!z.ida) t = 1 - t;
          const m = 1 - t, x = m * m * q[0] + 2 * m * t * q[2] + t * t * q[4], y = m * m * q[1] + 2 * m * t * q[3] + t * t * q[5];
          g.fillStyle = `rgba(${col},${(k ? .55 : 1) * (1 - k / 7) * l.brillo})`; g.beginPath(); g.arc(x, y, (2.7 - k * .27) * l.tam, 0, 7); g.fill();
        }
        return true;
      });
      // Neuronas
      for (const p of l.n) {
        if (p.Y < -30 || p.Y > H + 30) continue;
        const e = Math.max(p.a, p.m * .7), R = p.r + e * 2;
        if (l.tam > 1) { const z = R * 7 + 14, h = g.createRadialGradient(p.X, p.Y, 0, p.X, p.Y, z); h.addColorStop(0, `rgba(${p.c},${(.16 + .42 * e) * l.brillo})`); h.addColorStop(1, `rgba(${p.c},0)`); g.fillStyle = h; g.fillRect(p.X - z, p.Y - z, z * 2, z * 2) }
        g.fillStyle = `rgba(${p.c},${(.72 + .28 * e) * l.brillo})`; g.beginPath(); g.arc(p.X, p.Y, R, 0, 7); g.fill();
      }
    }
    // Menos intensidad detrás del texto
    if (hueco) {
      const lado = Math.max(0, (W - hueco) / 2 / W), b = Math.min(.12, lado), v = g.createLinearGradient(0, 0, W, 0), q = 'rgba(0,0,0,.62)', n = 'rgba(0,0,0,0)';
      if (lado > .04) { v.addColorStop(0, n); v.addColorStop(lado - b, n); v.addColorStop(lado, q); v.addColorStop(1 - lado, q); v.addColorStop(1 - lado + b, n); v.addColorStop(1, n) } else { v.addColorStop(0, q); v.addColorStop(1, q) }
      g.globalCompositeOperation = 'destination-out'; g.fillStyle = v; g.fillRect(0, 0, W, H); g.globalCompositeOperation = 'source-over';
    }
  };

  const medir = () => {
    const w = innerWidth, h = innerHeight;
    if (w === W && Math.abs(h - H) < 140) return; // la barra del móvil no rehace la red
    W = w; H = h; D = Math.min(1.75, devicePixelRatio || 1); c.width = W * D; c.height = H * D;
    const p = W < 700 ? 96 : 118;
    capas = [capa(p * .86, .05, .5 * fuerza, .7), capa(p, .16, .9 * fuerza, 1.25)];
    if (quieto) { capas[1].n.forEach((o, i) => { if (i % 7 === 0) o.a = .8 }); pintar(3, 0) }
  };
  const chispa = (saltos = 5) => {
    const l = capas[Math.random() < .3 ? 0 : 1], v = l.n.map((p, i) => i).filter(i => l.n[i].Y > 0 && l.n[i].Y < H && (!hueco || W < 900 || Math.abs(l.n[i].X - W / 2) > hueco / 2 - 40));
    if (v.length) disparar(l, v[Math.random() * v.length | 0], saltos);
  };
  const cerca = (x, y) => { const l = capas[1]; let m = 1e9, i = 0; l.n.forEach((p, k) => { const d = Math.hypot(p.X - x, p.Y - y); if (d < m) { m = d; i = k } }); return [l, i, m] };

  medir(); addEventListener('resize', medir);
  if (quieto) { addEventListener('scroll', () => pintar(3, 0), { passive: true }); return }
  let ult = 0, prox = 0, previo = -1;
  addEventListener('pointermove', e => {
    if (e.pointerType === 'touch') return;
    raton = { x: e.clientX, y: e.clientY };
    const [l, i, m] = cerca(raton.x, raton.y);
    if (m < 46 && i !== previo) { previo = i; disparar(l, i, 3) }
  }, { passive: true });
  document.documentElement.addEventListener('pointerleave', () => raton = null);
  addEventListener('pointerdown', e => { const [l, i] = cerca(e.clientX, e.clientY); disparar(l, i, 6) }, { passive: true });
  window.fondo = chispa; // la música de la portada también dispara la red
  const bucle = ms => {
    const s = ms / 1000, dt = Math.min(.05, s - ult); ult = s;
    if (s > prox) { chispa(); prox = s + az(.2, .7) }
    pintar(s, dt); requestAnimationFrame(bucle);
  };
  requestAnimationFrame(bucle);
})();
