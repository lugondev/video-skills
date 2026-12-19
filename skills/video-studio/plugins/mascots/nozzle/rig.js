/* Nozzle: a floating 3D-printer hotend. Also the starter that `studio.py new mascot` copies.
   Contract: register({ POSES, mount(svg, opts) -> { duration, seek(t) } }); seek must be a pure function of t. */
(function () {
  const L = '#18222c', LW = 9, S = Math.sin, n = v => +v.toFixed(2), clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v)), mix = (a, b, k) => a + (b - a) * k;
  const back = x => { x = clamp(x); return 1 + 2.5 * Math.pow(x - 1, 3) + 1.5 * Math.pow(x - 1, 2); };
  const rnd = i => { const s = S(i * 91.7 + 3.1) * 43758.5; return s - Math.floor(s); };
  // l/r = hand [x, y, degrees]; numbers blend, the rest switches
  const BASE = { lx:215, ly:640, la:20, rx:785, ry:640, ra:-20, rot:0, y:0, smile:1, open:0, w:1, gx:0, gy:0 };
  const mk = o => ({ ...BASE, lk:'fist', rk:'fist', eyes:'open', mark:null, loop:null, ...o });
  const up = x => Math.max(0, x), hop = (l, a = .1, d = .55) => S(clamp((l - a) / d) * Math.PI);
  const POSES = {
    idle: mk({}),
    wave: mk({ rx:850, ry:330, ra:0, rk:'open', open:.8, loop: l => ({ ra: 24 * S(l * 10), rx: 22 * S(l * 10) }) }),
    point: mk({ rx:880, ry:470, ra:80, rk:'point', open:.6, gx:.8, loop: l => ({ rx: 16 * S(l * 8) }) }),
    pointUp: mk({ rx:840, ry:300, ra:0, rk:'point', open:.5, gy:-.6, loop: l => ({ ry: 12 * S(l * 7) }) }),
    thumbsUp: mk({ rx:810, ry:470, ra:0, rk:'thumb', eyes:'wink', open:.5 }),
    success: mk({ rx:810, ry:450, ra:0, rk:'thumb', lx:190, ly:450, la:0, lk:'thumb', eyes:'happy', open:.8, mark:'spark' }),
    celebrate: mk({ lx:150, ly:260, la:-15, rx:850, ry:260, ra:15, eyes:'happy', open:1.1, mark:'confetti', loop: l => ({ y: -80 * Math.abs(S(l * 6)), rot: 6 * S(l * 6) }) }),
    laugh: mk({ eyes:'happy', open:1.1, lx:330, ly:690, loop: l => ({ y: 9 * S(l * 19), rot: 3 * S(l * 5) }) }),
    surprised: mk({ eyes:'wide', open:1, w:.4, smile:0, lx:170, ly:430, la:-15, rx:830, ry:430, ra:15, lk:'open', rk:'open', mark:'!', loop: l => ({ rot: 3 * S(l * 45) * Math.exp(-l * 5) }) }),
    think: mk({ rx:610, ry:700, ra:-20, rk:'point', gx:.5, gy:-.8, smile:.2, rot:-5, mark:'?' }),
    idea: mk({ rx:840, ry:300, ra:0, rk:'point', open:.9, eyes:'wide', mark:'!' }),
    fail: mk({ eyes:'sad', smile:-1, lx:240, ly:260, la:40, lk:'open', rot:7, y:25, mark:'drip', loop: l => ({ la: 10 * S(l * 9) }) }),
    sad: mk({ eyes:'sad', smile:-1, rot:6, y:45, ly:740, ry:740, gy:.7 }),
    angry: mk({ eyes:'angry', smile:-.8, loop: l => ({ rot: 1.5 * S(l * 34) }) }),
    shrug: mk({ lx:150, ly:560, la:-70, rx:850, ry:560, ra:70, lk:'open', rk:'open', smile:-.2, rot:-5, mark:'?' }),
    // added 2026-12-19
    nod: mk({ smile:.8, open:.15, gy:.2, loop: l => ({ y: 12 * up(S(l * 7)), gy: .45 * up(S(l * 7)), rot: 1.5 * up(S(l * 7)) }) }),
    shakeHead: mk({ rx:830, ry:380, ra:0, rk:'point', smile:-.35, w:.7, loop: l => ({ gx: .75 * S(l * 11), rot: 3 * S(l * 11), ra: 16 * S(l * 11) }) }),
    listen: mk({ smile:.5, rot:5, gx:.7, gy:-.1, ly:690, ry:690, loop: l => ({ y: 5 * up(S(l * 2.4)), rot: 1.5 * S(l * 1.2) }) }),
    present: mk({ rx:905, ry:540, ra:72, rk:'open', open:.4, gx:.95, gy:-.1, lx:235, ly:660, loop: l => ({ ry: 10 * S(l * 3), ra: 6 * S(l * 3 - .4) }) }),
    explain: mk({ lx:220, ly:540, la:-30, lk:'open', rx:780, ry:540, ra:30, rk:'open', open:.35, loop: l => ({ ly: 32 * S(l * 3.4), la: 10 * S(l * 3.4 - .5), ry: 32 * S(l * 3.4 + 1.7), ra: 10 * S(l * 3.4 + 1.2), rot: 1.5 * S(l * 1.7) }) }),
    jump: mk({ lx:165, ly:300, la:-15, lk:'open', rx:835, ry:300, ra:15, rk:'open', eyes:'happy', open:.9, loop: l => ({ y: -190 * hop(l), ly: -30 * hop(l), ry: -30 * hop(l) }) }),
    dance: mk({ lx:190, ly:420, la:-20, rx:810, ry:420, ra:20, eyes:'happy', open:.7, mark:'notes', loop: l => ({ y: -34 * Math.abs(S(l * 5)), rot: 9 * S(l * 5), ly: 70 * S(l * 5), ry: -70 * S(l * 5), la: 20 * S(l * 5), ra: 20 * S(l * 5) }) }),
    scared: mk({ eyes:'wide', smile:-.6, open:.55, w:.45, lx:250, ly:400, la:-10, lk:'open', rx:750, ry:400, ra:10, rk:'open', gx:-.3, y:15, mark:'shiver', loop: l => ({ rot: 1.5 * S(l * 58), y: 3 * S(l * 47) }) }),
    sleepy: mk({ eyes:'closed', smile:.2, open:.12, w:.5, rot:6, y:35, ly:750, ry:750, gy:.4, mark:'zzz', loop: l => ({ y: 8 * S(l * 1.25), rot: 1.5 * S(l * 1.25) }) }),
    love: mk({ eyes:'heart', smile:1, open:.4, lx:400, ly:770, la:20, rx:600, ry:770, ra:-20, mark:'hearts', loop: l => ({ rot: 4 * S(l * 2.4), y: -8 * Math.abs(S(l * 2.4)) }) }),
    facepalm: mk({ rx:600, ry:420, ra:-35, rk:'open', eyes:'sad', smile:-.6, open:.1, w:.6, rot:7, y:18, gy:.5, lx:250, ly:720, loop: l => ({ rot: 1.5 * S(l * 2.5), rx: 8 * S(l * 2.5) }) }),
    bow: mk({ eyes:'happy', smile:.9, open:.2, y:70, rot:0, gy:.9, lx:420, ly:790, la:15, rx:580, ry:790, ra:-15 }),
    talk: mk({ rx:830, ry:560, ra:60, rk:'open', open:.35, loop: l => ({ ry: 34 * S(l * 3.1), ra: 12 * S(l * 3.1), rot: 2 * S(l * 2.3) }) }),
  };
  const NUM = Object.keys(BASE);
  const tint = (h, k) => '#' + [1, 3, 5].map(i => { const v = parseInt(h.slice(i, i + 2), 16); return Math.round(k < 0 ? v * (1 + k) : v + (255 - v) * k).toString(16).padStart(2, '0'); }).join('');
  let K; // palette of the instance being drawn. options.colors: accent, body, eyes, brass
  const palette = o => { const c = { accent: '#ff8a3d', body: '#e9eff4', eyes: '#5fe3ff', brass: '#e3b341', ...o }; return { ...c, accentL: tint(c.accent, .25), bodyD: tint(c.body, -.12) }; };
  const P = (d, f, w = LW, s = L, x = '') => `<path d="${d}" fill="${f}" stroke="${s}" stroke-width="${w}" stroke-linejoin="round" stroke-linecap="round" ${x}/>`;
  const R = (x, y, w, h, r, f, sw = LW) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${f}" stroke="${L}" stroke-width="${sw}"/>`;
  function hand(x, y, a, kind, m) {
    const f = (d, w = 40) => P(d, 'none', w + 16) + P(d, 'none', w, K.accent);
    const g = { open: f('M-44 -10L-66 -62') + f('M-14 -30L-22 -96') + f('M18 -30L26 -94') + f('M44 4L84 -32'), point: f('M-8 -20L-8 -118'), thumb: f('M-14 -20L-20 -98'), fist: '' }[kind];
    return `<g transform="translate(${n(x)} ${n(y)}) rotate(${n(a)}) scale(${m} 1)">${g}<circle r="56" fill="${K.accent}" stroke="${L}" stroke-width="${LW}"/><circle r="51" cx="-5" cy="-6" fill="${K.accentL}" opacity=".7"/>${P('M-36 46Q0 64 36 46L32 70Q0 84 -32 70Z', '#2f4354')}${kind === 'open' ? '' : P('M4 -22Q34 -24 40 -4M4 2Q32 2 38 20', 'none', 7)}</g>`;
  }
  function face(q, eyes, b) {
    let g = ''; const c = K.eyes, gx = q.gx * 16, gy = q.gy * 16;
    for (const [x, s] of [[410, -1], [590, 1]]) {
      const X = x + gx, Y = 430 + gy;
      if (eyes === 'closed') g += P(`M${X - 36} ${Y + 4}Q${X} ${Y + 30} ${X + 36} ${Y + 4}`, 'none', 16, c);
      else if (eyes === 'heart') { const k = 1 + .08 * S(b * 3 + X); g += P(`M${X} ${n(Y + 44 * k)}C${n(X - 70 * k)} ${n(Y + 4)} ${n(X - 60 * k)} ${n(Y - 50 * k)} ${n(X - 18 * k)} ${n(Y - 48 * k)}C${n(X - 6)} ${n(Y - 47 * k)} ${X} ${n(Y - 36 * k)} ${X} ${n(Y - 28 * k)}C${X} ${n(Y - 36 * k)} ${n(X + 6)} ${n(Y - 47 * k)} ${n(X + 18 * k)} ${n(Y - 48 * k)}C${n(X + 60 * k)} ${n(Y - 50 * k)} ${n(X + 70 * k)} ${n(Y + 4)} ${X} ${n(Y + 44 * k)}Z`, '#ff5f7e', 0); }
      else if (eyes === 'happy' || (eyes === 'wink' && s > 0)) g += P(`M${X - 36} ${Y + 14}Q${X} ${Y - 46} ${X + 36} ${Y + 14}`, 'none', 18, c);
      else { const h = (eyes === 'wide' ? 56 : 44) * (1 - b * .92), t = eyes === 'sad' ? s * 22 : eyes === 'angry' ? -s * 22 : 0;
        g += `<rect x="${X - 30}" y="${n(Y - h)}" width="60" height="${n(2 * h)}" rx="30" fill="${c}"/><circle cx="${X - 9}" cy="${n(Y - h * .4)}" r="${n(9 * (1 - b))}" fill="#fff"/>` + (t ? P(`M${X - 50} ${Y - 30 - t}L${X + 50} ${Y - 30 + t}L${X + 50} ${Y - 84}H${X - 50}Z`, '#14202b', 0) : ''); }
    }
    const w = 74 * q.w, y = 520 + gy, s = q.smile * 22, o = 62 * q.open;
    return g + (o > 3 ? P(`M${500 + gx - w} ${y}Q${500 + gx} ${n(y + s * .6)} ${500 + gx + w} ${y}Q${500 + gx + w * .8} ${n(y + o * 1.15)} ${500 + gx} ${n(y + o * 1.15)}Q${500 + gx - w * .8} ${n(y + o * 1.15)} ${500 + gx - w} ${y}Z`, '#ff6b6b', 9, c) : P(`M${500 + gx - w * .7} ${n(y + 8 - s * .4)}Q${500 + gx} ${n(y + 8 + s * 1.5)} ${500 + gx + w * .7} ${n(y + 8 - s * .4)}`, 'none', 15, c));
  }
  function mark(k, s, l) {
    if (!k || s < .01) return '';
    if (k === '!' || k === '?') return `<text x="855" y="190" style="font-family:var(--vs-font-head,Arial,sans-serif)" font-weight="900" font-size="190" text-anchor="middle" fill="#ffd23f" stroke="${L}" stroke-width="16" paint-order="stroke" transform="translate(855 130) scale(${n(s)}) translate(-855 -130) rotate(${n(10 + 5 * S(l * 5))} 855 130)">${k}</text>`;
    if (k === 'spark') return [[180,250,46],[830,220,56],[110,330,28]].map(([x, y, r], i) => P(`M0 ${-r}Q8 -8 ${r} 0Q8 8 0 ${r}Q-8 8 ${-r} 0Q-8 -8 0 ${-r}Z`, '#ffd23f', 7, L, `transform="translate(${x} ${y}) scale(${n(s * (.8 + .25 * S(l * 5 + i * 2)))})"`)).join('');
    if (k === 'zzz') return [0, .33, .66].map((p, i) => { const u = (l * .45 + p) % 1, a = (u < .8 ? Math.min(1, u * 6) : (1 - u) * 5) * s * (.6 + .22 * i); return a < .01 ? '' : `<text x="0" y="0" style="font-family:var(--vs-font-head,Arial,sans-serif)" font-weight="900" font-size="100" text-anchor="middle" fill="${K.eyes}" stroke="${L}" stroke-width="12" paint-order="stroke" transform="translate(${n(800 + u * 110 + 18 * S(u * 6))} ${n(170 - u * 200)}) scale(${n(a)}) rotate(-12)">z</text>`; }).join('');
    if (k === 'hearts') return [[850,170,1,0],[950,60,.7,.4],[760,40,.55,.75]].map(([x, y, z, p]) => { const u = (l * .55 + p) % 1, a = s * z * (u < .75 ? 1 : (1 - u) * 4); return a < .01 ? '' : P('M0 30C-60 -6 -52 -60 -14 -58C-4 -57 0 -48 0 -40C0 -48 4 -57 14 -58C52 -60 60 -6 0 30Z', '#ff5f7e', 8, L, `stroke-linejoin="round" transform="translate(${n(x + 16 * S(u * 7 + p * 9))} ${n(y - u * 120)}) scale(${n(a)})"`); }).join('');
    if (k === 'notes') return [[860,130,0],[980,10,.5],[740,0,.25]].map(([x, y, p], i) => { const u = (l * .6 + p) % 1, a = s * (u < .8 ? 1 : (1 - u) * 5); return a < .01 ? '' : `<g transform="translate(${n(x + 28 * S(u * 8 + i))} ${n(y - u * 110)}) scale(${n(a)}) rotate(${n(10 * S(l * 6 + i))})">` + P(i % 2 ? 'M-22 30V-50L38 -64V16' : 'M-10 30V-56Q22 -40 30 -16', 'none', 10, L) + `<ellipse cx="-38" cy="30" rx="24" ry="18" fill="${i % 2 ? K.eyes : K.accent}" stroke="${L}" stroke-width="8" transform="rotate(-20 -38 30)"/>` + (i % 2 ? `<ellipse cx="22" cy="16" rx="24" ry="18" fill="${K.eyes}" stroke="${L}" stroke-width="8" transform="rotate(-20 22 16)"/>` : '') + '</g>'; }).join('');
    if (k === 'shiver') return [[200, -1], [800, 1]].map(([x, d]) => P(`M${x} 330q${d * 30} 30 0 60t0 60M${x + d * 40} 300q${d * 30} 30 0 60t0 60`, 'none', 8, L, `opacity="${n(s * (.55 + .45 * S(l * 30)))}"`)).join('');
    if (k === 'drip') return P(`M500 845q-40 30 0 55t0 50q-50 40 20 ${n(30 + 6 * S(l * 3))}`, 'none', 26) + P(`M500 845q-40 30 0 55t0 50q-50 40 20 ${n(30 + 6 * S(l * 3))}`, 'none', 13, K.accent);
    let g = ''; for (let i = 0; i < 40; i++) { const t = l - rnd(i) * .5; if (t < 0) continue; const x = 500 + (rnd(i + 50) - .5) * 1100 * (1 - Math.exp(-2 * t)), y = 400 - (700 + rnd(i + 9) * 600) * t + 900 * t * t; if (y < 1000) g += `<rect x="${n(x)}" y="${n(y)}" width="20" height="13" rx="3" fill="${[K.accent, '#ffd23f', K.eyes, '#7ddc6a'][i % 4]}" transform="rotate(${n(t * 300 + i * 40)} ${n(x)} ${n(y)})" opacity="${n(s)}"/>`; } return g;
  }
  const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;');
  const bubble = (txt, s) => { if (s < .01) return ''; const a = String(txt).split('\n'), w = Math.max(...a.map(x => x.length)) * 30 + 100, h = a.length * 58 + 60, x = Math.max(60, 780 - w / 2), y = 60 - h; return `<g transform="translate(700 80) scale(${n(s)}) translate(-700 -80)">${P(`M640 ${y + h - 8}L690 ${y + h + 60}L730 ${y + h - 8}`, '#fff')}${R(x, y, w, h, 46, '#fff')}${P(`M650 ${y + h - 9}L690 ${y + h + 45}L722 ${y + h - 9}Z`, '#fff', 0)}${a.map((v, i) => `<text x="${n(x + w / 2)}" y="${y + 72 + i * 58}" text-anchor="middle" style="font-family:var(--vs-font-body,Arial,sans-serif)" font-weight="800" font-size="50" fill="#111">${esc(v)}</text>`).join('')}</g>`; };

  function mount(svg, opt) {
    const mo = { energy: 1, speed: 1, bounce: 1, ...(opt.motion || {}) }, TR = .42 / mo.speed;
    const back = x => { x = clamp(x); const s = 1.5 * mo.bounce; return 1 + (s + 1) * Math.pow(x - 1, 3) + s * Math.pow(x - 1, 2); };
    const pal = palette(opt.colors || {}); svg.setAttribute('viewBox', '-90 -320 1180 1350'); let last = 'idle';
    const cues = [...opt.cues].sort((a, b) => a.at - b.at).map(c => { const mv = c.do === 'enter' || c.do === 'exit', p = mv ? c.pose || (c.do === 'enter' ? 'idle' : last) : c.do; last = p; return { ...c, move: mv && c.do, p: { ...POSES[p], ...(c.set || {}) } }; });
    if (!cues.length || cues[0].at > 0) cues.unshift({ at: 0, p: POSES.idle });
    const val = (i, t) => i ? Object.fromEntries(NUM.map(k => [k, mix(cues[i].from[k], cues[i].p[k], back((t - cues[i].at) / TR))])) : cues[0].p;
    cues.forEach((c, i) => { if (i) c.from = val(i - 1, c.at); });
    const M = opt.mouth, trk = (a, t) => { const x = t * M.fps, i = Math.floor(x); return t < 0 ? 0 : mix(a[i] || 0, a[i + 1] || 0, x - i); };
    const api = { duration: cues[cues.length - 1].at + 2, seek(t) {
      K = pal; let i = 0; while (i + 1 < cues.length && cues[i + 1].at <= t) i++;
      const c = cues[i], pr = cues[i - 1], l = t - c.at, e = i ? clamp(l / TR) : 1, q = { ...val(i, t) };
      const add = (u, w) => { if (u && u.p.loop && w > 0) { const o = u.p.loop(t - u.at); for (const k in o) q[k] += o[k] * w * mo.energy; } }; add(c, e); add(pr, 1 - e);
      let x = 0, y = 0, hide = false; const ent = cues.find(u => u.move === 'enter'); if (ent && t < ent.at) hide = true;
      if (c.move) { const k = clamp(l / .55), o = c.move === 'enter' ? 1 - back(k) : k * k, d = { left: [-1300, 0], right: [1300, 0] }[c.side] || [0, 1300]; x = d[0] * o; y = d[1] * o; if (c.move === 'exit' && k >= 1) hide = true; }
      if (hide) { svg.innerHTML = ''; return api; }
      if (M) { const mt = t - (M.at || 0), on = trk(M.on, mt); q.open = mix(q.open, trk(M.open, mt), on); q.w = mix(q.w, .45 + .6 * trk(M.wide, mt), on); }
      q.gx = clamp(q.gx + (opt.look || 0), -1, 1); const bt = ((t + .6) % 3.1) / .17, b = bt < 1 ? S(bt * Math.PI) : 0, hover = 12 * S(t * 2.4), sw = e < .35 && pr ? pr.p : c.p;
      const bob = (k) => 10 * S(t * 2.4 + k);
      svg.innerHTML = `<g transform="translate(${n(x)} ${n(y)})">` + (opt.shadow === false ? '' : `<ellipse cx="500" cy="985" rx="${n(190 + hover + q.y * .4)}" ry="24" fill="#000" opacity=".16"/>`)
        + `<g transform="translate(0 ${n(q.y + hover)}) rotate(${n(q.rot + S(t * 1.7))} 500 560)">`
        + P('M500 70C500 20 560 10 560 -40', 'none', 34) + P('M500 70C500 20 560 10 560 -40', 'none', 18, K.accent)
        + R(410, 60, 180, 190, 14, '#8fa2b3') + R(330, 92, 340, 40, 20, '#cfdae3') + R(330, 150, 340, 40, 20, '#cfdae3') + R(330, 208, 340, 40, 20, '#cfdae3')
        + R(270, 264, 460, 386, 84, K.body) + P('M290 560Q300 630 356 640H646Q700 630 712 560Q600 610 500 610T290 560Z', K.bodyD, 0) + R(308, 306, 384, 296, 58, '#14202b') + P('M346 350Q356 330 392 328', 'none', 12, '#3c5366')
        + face(q, sw.eyes, b) + R(370, 650, 260, 86, 16, K.accent) + P('M392 672H470', 'none', 10, '#ffc193') + P('M430 736H570V770L528 826H472L430 770Z', K.brass) + P('M448 752H500', 'none', 9, '#fbe39a') + '</g>'
        + hand(q.lx, q.ly + bob(1) + q.y * .5, q.la, sw.lk, -1) + hand(q.rx, q.ry + bob(2) + q.y * .5, q.ra, sw.rk, 1)
        + mark(c.p.mark, back((l - .1) / .35), l) + (pr && pr.p.mark !== c.p.mark ? mark(pr.p.mark, 1 - clamp(l / .18), t - pr.at) : '') + (c.say ? bubble(c.say, back((l - .1) / .35)) : '') + (pr && pr.say ? bubble(pr.say, 1 - clamp(l / .15)) : '') + '</g>';
      return api;
    } };
    return api.seek(0);
  }
  window.VideoMascot.register('nozzle', { POSES, mount });
})();