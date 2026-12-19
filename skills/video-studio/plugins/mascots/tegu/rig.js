/* Tegu Maker, drawn from the user's character sheet. Every frame is a pure function of time: seek(t).
   Options: wear: ['glasses'|'goggles'|'belt'], shadow: false, viewBox. Cue extras: say: 'text\nline 2', side: 'left|right|bottom' (enter/exit), set: {pose overrides}. */
(function (root) {
  const C0 = { line:'#1c2a12', g:'#72bf44', gd:'#4b9a38', spot:'#428a3b', hi:'#98d766', cream:'#fce6b2', creamD:'#dfc08f',
    or:'#f58b33', crest:'#ea5b26', crestL:'#8f2d14', crest2:'#f99a35', crest3:'#fdb94a', mouth:'#55262b', tongue:'#f08078', blush:'#f9b277', shadow:'#8fa3b4' };
  let C = C0; // palette of the instance being drawn
  const tint = (h, k) => '#' + [1, 3, 5].map(i => { const v = parseInt(h.slice(i, i + 2), 16); return Math.round(k < 0 ? v * (1 + k) : v + (255 - v) * k).toString(16).padStart(2, '0'); }).join('');
  const blend = (a, b, k) => '#' + [1, 3, 5].map(i => Math.round(parseInt(a.slice(i, i + 2), 16) * (1 - k) + parseInt(b.slice(i, i + 2), 16) * k).toString(16).padStart(2, '0')).join('');
  /* options.colors: skin, belly, crest, stripes, spots, line ("#rrggbb"); shades follow */
  const palette = o => ({ ...C0, ...(o.line && { line: o.line }), ...(o.skin && { g: o.skin, gd: tint(o.skin, -.3), hi: tint(o.skin, .3), spot: tint(o.skin, -.4) }), ...(o.belly && { cream: o.belly, creamD: tint(o.belly, -.14) }),
    ...(o.crest && { crest: o.crest, crestL: tint(o.crest, -.45), crest2: blend(o.crest, '#ffc53d', .5), crest3: blend(o.crest, '#ffc53d', .8) }), ...(o.stripes && { or: o.stripes }), ...(o.spots && { spot: o.spots }) });
  const LW = 8, D = Math.PI / 180, n = v => +v.toFixed(2);
  const lerp = (a, b, k) => a + (b - a) * k, clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
  const smooth = x => { x = clamp(x); return x * x * (3 - 2 * x); };
  const back = x => { x = clamp(x); const s = 1.5; return 1 + (s + 1) * Math.pow(x - 1, 3) + s * Math.pow(x - 1, 2); };
  const rnd = i => { const s = Math.sin(i * 127.1 + 11.7) * 43758.5453; return s - Math.floor(s); };

  function curve(p, closed) {
    const m = p.length, g = i => closed ? p[(i + m) % m] : p[clamp(i, 0, m - 1)];
    let d = `M${n(p[0][0])} ${n(p[0][1])}`;
    for (let i = 0; i < (closed ? m : m - 1); i++) {
      const a = g(i - 1), b = g(i), c = g(i + 1), e = g(i + 2);
      d += `C${n(b[0] + (c[0] - a[0]) / 6)} ${n(b[1] + (c[1] - a[1]) / 6)} ${n(c[0] - (e[0] - b[0]) / 6)} ${n(c[1] - (e[1] - b[1]) / 6)} ${n(c[0])} ${n(c[1])}`;
    }
    return d + (closed ? 'Z' : '');
  }
  const P = (d, fill, sw = 0, st = C.line, x = '') => `<path d="${d}" fill="${fill}"${sw ? ` stroke="${st}" stroke-width="${sw}"` : ''} ${x}/>`;
  const E = (x, y, rx, ry, f, rot = 0, ex = '') => `<ellipse cx="${n(x)}" cy="${n(y)}" rx="${n(rx)}" ry="${n(ry)}" fill="${f}"${rot ? ` transform="rotate(${n(rot)} ${n(x)} ${n(y)})"` : ''} ${ex}/>`;

  /* union of tapered capsules: outline, shade, light */
  function caps(list, grow, dx = 0, dy = 0) {
    let d = '';
    for (const [x1, y1, r1, x2, y2, r2] of list) {
      const a = r1 + grow, b = r2 + grow; if (a <= 0 || b <= 0) continue;
      for (const [x, y, r] of [[x1, y1, a], [x2, y2, b]]) d += `M${n(x + dx - r)} ${n(y + dy)}a${n(r)} ${n(r)} 0 1 1 ${n(2 * r)} 0a${n(r)} ${n(r)} 0 1 1 ${n(-2 * r)} 0Z`;
      const L = Math.hypot(x2 - x1, y2 - y1); if (L < 1 || L <= Math.abs(a - b)) continue;
      const th = Math.atan2(y2 - y1, x2 - x1), ph = Math.acos((a - b) / L);
      const q = [[x1, y1, a, th - ph], [x2, y2, b, th - ph], [x2, y2, b, th + ph], [x1, y1, a, th + ph]].map(([x, y, r, w]) => `${n(x + dx + r * Math.cos(w))} ${n(y + dy + r * Math.sin(w))}`);
      d += `M${q.join('L')}Z`;
    }
    return d;
  }
  const flesh = (list, outlineList) => P(caps(outlineList || list, LW / 2 + 1), C.line) + P(caps(list, -LW / 2 + 1), C.gd) + P(caps(list, -LW / 2 - 4, -3.5, -5), C.g);

  /* hands: main = joined to the arm silhouette, over = separately outlined fingers. x = along the forearm, -y = thumb side */
  const HANDS = {
    open:  { main: [[22,0,42,38,0,40],[45,-18,18,104,-50,15],[55,2,18,122,-6,15],[48,22,18,106,40,15],[18,-20,18,24,-84,14]] },
    point: { main: [[22,0,43,38,2,40],[48,-18,18,142,-34,15]], over: [[[50,34,14,70,34,14]],[[54,10,15,78,8,15]],[[20,-14,16,54,-14,15]]] },
    fist:  { main: [[22,0,43,36,0,41]], over: [[[50,28,14,64,27,13]],[[54,4,15,70,3,14]],[[50,-20,14,64,-20,13]]] },
    relax: { main: [[20,0,40,36,0,36],[40,-16,17,80,-18,14],[44,2,17,88,4,14],[38,18,16,78,26,14],[12,-22,16,40,-46,13]] },
    thumb: { main: [[22,2,43,36,2,41],[20,-20,20,26,-88,16]], over: [[[48,34,13,66,34,13]],[[52,12,14,74,12,14]],[[48,-10,14,70,-11,14]]] },
    palm:  { main: [[14,4,38,34,8,32],[40,10,17,104,-8,14],[30,18,18,90,14,14],[6,-8,17,52,-30,13]] },
  };
  function arm(S, a1, a2, ah, kind, flip) {
    const L1 = 138, L2 = 128, E1 = [S[0] + L1 * Math.cos(a1 * D), S[1] + L1 * Math.sin(a1 * D)], W = [E1[0] + L2 * Math.cos(a2 * D), E1[1] + L2 * Math.sin(a2 * D)];
    const c = Math.cos(ah * D), s = Math.sin(ah * D);
    const HS = 1.14; const tr = v => { const [x1, y1, r1, x2, y2, r2] = v.map((z, i) => z * HS + (i % 3 === 2 && z < 20 ? 2.5 : 0)); const f = (x, y) => [W[0] + x * c - y * flip * s, W[1] + x * s + y * flip * c]; return [...f(x1, y1), r1, ...f(x2, y2), r2]; };
    const h = HANDS[kind], main = h.main.map(tr), limb = [[...S, 62, ...E1, 56], [...E1, 56, ...W, 40]];
    const st = [lerp(S[0], E1[0], .16), lerp(S[1], E1[1], .16)], sh = [lerp(S[0], E1[0], .3), lerp(S[1], E1[1], .3)];
    let g = flesh([...limb, ...main], [[st[0], st[1], 60, ...E1, 56], limb[1], ...main]) + P(caps([[...S, 61, ...sh, 52]], 0), C.g);
    const at = (u, v, A, B, q) => { const x = lerp(A[0], B[0], u), y = lerp(A[1], B[1], u), w = q * D; return [x - v * Math.sin(w), y + v * Math.cos(w)]; };
    for (const [u, v, rx, ry] of [[.35, -24, 20, 13], [.62, -30, 15, 10], [.5, -4, 9, 7]]) { const p = at(u, v * -flip, S, E1, a1); g += E(p[0], p[1], rx, ry, C.spot, a1); }
    const p = at(.25, 34 * flip, E1, W, a2); g += E(p[0], p[1], 20, 8, C.or, a2, 'opacity=".9"');
    for (const o of h.over || []) g += flesh(o.map(tr));
    return { svg: g, W, palm: [W[0] + 45 * c, W[1] + 45 * s] };
  }

  function tail(wag, bend, t) {
    const sp = [[430,900,84],[300,903,86],[190,868,78],[126,775,64],[122,672,53],[150,575,41],[130,508,26],[86,472,12],[52,466,2]];
    const out = [sp[0]]; let acc = 0;
    for (let i = 1; i < sp.length; i++) {
      acc += (bend + wag * Math.sin(t - i * .55)) * (.35 + i * .13);
      const a = Math.atan2(sp[i][1] - sp[i - 1][1], sp[i][0] - sp[i - 1][0]) + acc * D, L = Math.hypot(sp[i][0] - sp[i - 1][0], sp[i][1] - sp[i - 1][1]);
      out.push([out[i - 1][0] + L * Math.cos(a), out[i - 1][1] + L * Math.sin(a), sp[i][2]]);
    }
    const N = out.length, at = u => { const x = clamp(u, 0, N - 1.001), i = Math.floor(x), f = x - i, g = k => out[clamp(k, 0, N - 1)], q = k => { const a = g(i - 1)[k], b = g(i)[k], c = g(i + 1)[k], e = g(i + 2)[k]; return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - e) * f * f + (3 * b - a - 3 * c + e) * f * f * f); }; return [q(0), q(1), Math.max(1.5, q(2))]; };
    const pt = (u, v) => { const a = at(u - .05), b = at(u + .05), o = at(u), L = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [o[0] - (b[1] - a[1]) / L * v * o[2], o[1] + (b[0] - a[0]) / L * v * o[2]]; };
    const strip = (a, b, v0, v1, m = 8) => { const p = []; for (let i = 0; i <= m; i++) p.push(pt(lerp(a, b, i / m), v0)); for (let i = m; i >= 0; i--) p.push(pt(lerp(a, b, i / m), v1)); return p; };
    const poly = p => 'M' + p.map(q => `${n(q[0])} ${n(q[1])}`).join('L') + 'Z';
    const body = strip(0, N - 1, 1, -1, 34); let g = P(poly(body), C.gd, LW, C.line, 'stroke-linejoin="round"');
    g += P(poly(strip(0, N - 1.1, .93, -.52, 34)), C.g) + P(poly(strip(0, 2.9, -.62, -.95, 14)), C.creamD);
    for (const [u, w] of [[1.45,.16],[2.15,.17],[2.95,.16],[3.75,.15],[4.6,.14]]) {
      g += P(curve([pt(u - w, .92), pt(u + w, .92), pt(u + w * .9, .3), pt(u + w * .2, -.28), pt(u - w * .8, -.1), pt(u - w, .4)], true), C.or);
      if (u < 4.5) g += P(poly(strip(u + .27, u + .52, .5, -.12, 3)), C.spot);
    }
    return g;
  }

  const LIP = [[468,360],[530,383],[600,397],[680,389],[745,379],[800,383],[835,366],[850,345]];
  const lipPts = s => LIP.map(([x, y]) => { const k = (x - 655) / 190; return [x, y + (1 - s) / 2 * (96 * k * k - 34)]; });
  const lipY = (L, x) => { for (let i = 1; i < L.length; i++) if (x <= L[i][0]) { const k = smooth((x - L[i - 1][0]) / (L[i][0] - L[i - 1][0])); return lerp(L[i - 1][1], L[i][1], k); } return L[L.length - 1][1]; };
  const HEAD = 'M328 345C328 290 350 240 388 212C405 200 418 198 430 190C450 165 480 155 512 156C530 157 545 162 556 161C600 156 650 158 704 168C716 156 740 150 764 154C800 160 820 195 824 240C828 270 838 284 856 300C880 322 886 350 876 382C862 425 810 470 745 500C690 522 600 526 540 510C470 496 400 470 360 425C338 400 328 375 328 345Z';

  function eye(id, cx, cy, rx, ry, q, side, mode) {
    if (mode === 'happy' || (mode === 'wink' && side > 0)) {
      return E(cx, cy + 6, rx + 3, ry + 1, C.g) + P(`M${cx - rx} ${cy + 22}Q${cx} ${cy - ry * .95} ${cx + rx} ${cy + 22}`, 'none', 11, C.line, 'stroke-linecap="round"');
    }
    const s = q.ex, X = rx * s, Y = ry * s, px = cx - side * rx * -.16 * (side < 0 ? 1 : 1) * (side < 0 ? 1 : -1) * -1 + q.gx * rx * .3, py = cy + ry * .24 + q.gy * ry * .26;
    const prx = rx * .67 * q.ps, pry = ry * .72 * q.ps, top = cy - Y, ly = top + clamp(q.lid) * 2 * Y, a = q.la * rx * .55 * -side;
    let g = E(cx, cy, X, Y, C.cream) + `<g clip-path="url(#${id})">` + E(cx, cy + Y * .12, X, Y, '#fff2d0') + E(px, py, prx, pry, '#2b180d') + E(px, py + pry * .45, prx * .7, pry * .42, '#4a2c17')
      + E(px - rx * .14, py - pry * .48, rx * .22, rx * .22, '#fff') + E(px + prx * .4, py + pry * .42, rx * .08, rx * .08, '#fff', 0, 'opacity=".7"');
    if (q.lid > .02 || Math.abs(q.la) > .05) g += P(`M${cx - X - 20} ${top - 60}H${cx + X + 20}V${n(ly - a)}Q${cx} ${n(ly + (q.lid > .8 ? 16 : -6))} ${cx - X - 20} ${n(ly + a)}Z`, C.g, 9);
    if (q.lb > .02) g += P(`M${cx - X - 20} ${cy + Y + 40}H${cx + X + 20}V${n(cy + Y - q.lb * Y + 10)}Q${cx} ${n(cy + Y - q.lb * Y * 1.5 - 8)} ${cx - X - 20} ${n(cy + Y - q.lb * Y + 10)}Z`, C.g, 7);
    g += '</g>' + (q.lid > .93 ? '' : `<ellipse cx="${cx}" cy="${cy}" rx="${n(X)}" ry="${n(Y)}" fill="none" stroke="${C.line}" stroke-width="7"/>`);
    if (q.lid <= .6) g += P(`M${n(cx - X * 1.02)} ${n(cy - Y * .25)}Q${n(cx - X * .75)} ${n(cy - Y * 1.04)} ${cx} ${n(cy - Y * 1.03)}Q${n(cx + X * .75)} ${n(cy - Y * 1.04)} ${n(cx + X * 1.02)} ${n(cy - Y * .25)}`, 'none', 11, C.line, 'stroke-linecap="round"');
    return g;
  }

  function head(u, q, crestSway, mode, wear) {
    const L = lipPts(q.smile), lip = curve(L), cr = v => `rotate(${n(v)} 520 260)`;
    let g = `<g transform="${cr(crestSway)}">` + P('M690 172C670 120 610 75 537 62C556 85 560 100 555 115C520 90 460 82 407 86C435 105 440 125 433 142C400 125 360 125 318 128C345 155 360 175 362 205C320 215 280 240 262 278C290 272 310 275 322 282C300 305 282 335 275 368C292 362 305 365 316 372C305 395 304 415 312 432C322 425 332 418 345 408L430 380L600 260Z', C.crest, LW - 1, C.crestL, 'stroke-linejoin="round"')
      + P('M672 176C650 135 618 110 584 94C596 118 586 140 566 144C530 118 490 112 458 112C474 135 464 158 442 166C415 152 388 150 364 152C390 178 388 208 368 228C340 236 318 248 302 264C326 264 340 272 346 284C330 306 318 326 310 346L350 350L470 260Z', C.crest2)
      + P('M640 176C625 152 606 136 596 130C598 152 584 162 562 164C535 145 510 138 490 138C498 158 480 178 452 184C430 176 415 174 400 176C412 200 400 226 378 244L420 260L600 220Z', C.crest3) + '</g>';
    g += P(HEAD, C.gd) + `<g clip-path="url(#${u}h)">` + P('M352 345C350 285 372 235 420 200C455 168 490 162 520 164L704 176L770 160C806 170 814 200 816 245C820 280 835 292 848 306C876 330 872 360 866 382L700 480L470 470C400 440 356 405 352 345Z', C.g)
      + P('M440 208Q478 166 535 174', 'none', 8, C.hi, 'stroke-linecap="round" opacity=".8"') + P('M728 172Q770 160 796 190', 'none', 7, C.hi, 'stroke-linecap="round" opacity=".8"');
    g += E(612,188,15,9,C.spot,10) + E(640,215,13,10,C.spot,25) + E(686,188,13,9,C.spot) + E(693,215,6,5,C.spot) + E(374,290,21,30,C.spot,12) + E(420,284,20,14,C.spot,-6) + E(356,390,14,24,C.spot,-18) + E(344,346,13,24,C.or,10) + E(418,327,29,14,C.blush,-3) + E(836,307,15,12,C.blush,20);
    // cream jaw follows the lip line
    const lp = L.map(p => p.join(' ')).join('L');
    g += P(`${lip}L905 372L890 440L740 540L540 545L440 500C392 462 384 400 412 372C428 ${n(L[0][1] - 6)} 450 ${n(L[0][1] - 5)} ${L[0].join(' ')}Z`, C.cream)
      + P('M430 462C520 505 700 512 800 448L860 420L760 540L460 540Z', C.creamD, 0, '', 'opacity=".75"') + '</g>';
    // mouth
    const o = clamp(q.open, 0, 1.3), hw = 150 * q.mw, cx = 634, x0 = Math.max(486, cx - hw), x1 = Math.min(782, cx + hw * .97);
    if (o > .03) {
      const top = []; for (let i = 0; i <= 12; i++) { const x = lerp(x0, x1, i / 12); top.push([x, lipY(L, x)]); }
      const yb = lipY(L, cx) + 84 * o + 4, r = top[12], l = top[0], w = x1 - x0;
      const d = curve(top) + `C${n(r[0] - w * .03)} ${n(lerp(r[1], yb, .55))} ${n(r[0] - w * .12)} ${n(yb)} ${n(cx + w * .07)} ${n(yb)}C${n(cx - w * .12)} ${n(yb)} ${n(l[0] + w * .13)} ${n(lerp(l[1], yb, .75))} ${n(l[0])} ${n(l[1])}Z`;
      g += `<clipPath id="${u}m"><path d="${d}"/></clipPath>` + P(d, C.mouth) + `<g clip-path="url(#${u}m)">` + E(cx + 8, yb + 8 * o, w * .34, 52 * o, C.tongue, 4) + P(`M${cx + 2} ${n(yb - 40 * o)}q14 4 18 18`, 'none', 4, '#b9504f', 'stroke-linecap="round"') + '</g>' + P(d, 'none', LW - 1, C.line, 'stroke-linejoin="round"');
    }
    g += P(lip, 'none', LW, C.line, 'stroke-linecap="round"');
    const c0 = L[0], c1 = L[L.length - 1];
    if (q.smile > 0) g += P(`M${c0[0] - 14} ${n(c0[1] + 6)}Q${c0[0] + 4} ${n(c0[1] - 8)} ${c0[0] + 28} ${n(c0[1] + 2)}`, 'none', LW - 1, C.line, `stroke-linecap="round" opacity="${n(clamp(q.smile * 2))}"`) + P(`M${c1[0] - 14} ${n(c1[1] + 2)}Q${c1[0] - 2} ${n(c1[1] - 4)} ${c1[0] + 8} ${n(c1[1] + 4)}`, 'none', LW - 2, C.line, 'stroke-linecap="round"');
    // snout
    g += P('M664 309C688 288 742 286 772 300C786 306 794 314 797 324', 'none', 5, C.line, 'stroke-linecap="round" opacity=".85"') + P('M676 306C700 295 735 294 758 302', 'none', 6, C.hi, 'stroke-linecap="round" opacity=".7"') + E(679,338,11,7.5,C.line,35) + E(769,332,8,8.5,C.line,20);
    g += eye(u + 'a', 517, 268, 59, 61, q, -1, mode) + eye(u + 'b', 780, 262, 34, 51, q, 1, mode);
    g += P(HEAD, 'none', LW, C.line) + P('M556 162C575 168 590 180 599 196', 'none', LW - 1, C.line, 'stroke-linecap="round"') + P('M432 189C428 200 426 210 426 221', 'none', LW - 2, C.line, 'stroke-linecap="round"') + P('M704 168C699 174 697 180 697 187', 'none', LW - 2, C.line, 'stroke-linecap="round"');
    for (const w of wear) if (WEAR[w]) g += WEAR[w]();
    return g;
  }

  /* wearables from the character sheet */
  const WEAR = {
    glasses: () => P('M458 258L360 292', 'none', 15, '#23262b', 'stroke-linecap="round"') + P('M440 222C480 206 560 206 592 220C604 250 596 312 574 330C540 344 482 342 462 326C444 300 436 250 440 222Z', '#dff3ff', 15, '#23262b', 'fill-opacity=".22" stroke-linejoin="round"') + P('M734 216C760 206 812 206 830 214C840 246 834 304 820 320C798 330 762 330 748 320C734 296 730 246 734 216Z', '#dff3ff', 14, '#23262b', 'fill-opacity=".22" stroke-linejoin="round"') + P('M594 244Q664 214 734 240', 'none', 13, '#23262b') + P('M476 244L520 224M770 240L794 222', 'none', 8, '#fff', 'stroke-linecap="round" opacity=".8"'),
    goggles: () => P('M462 150C410 170 372 210 352 262L372 296C392 246 424 206 474 186Z', '#4a4d55', 7, C.line, 'stroke-linejoin="round"') + P('M452 92C462 58 500 44 620 42C740 40 790 52 804 84C816 120 816 168 798 190C776 204 728 204 704 186C688 168 676 146 648 146C616 146 606 172 588 190C552 210 488 208 466 192C448 168 444 124 452 92Z', C.or, 8, C.line, 'stroke-linejoin="round"') + P('M478 100C488 78 520 70 620 68C722 66 766 74 778 96C786 124 786 154 776 170C756 178 734 176 722 166C704 142 684 120 648 120C608 120 592 146 572 168C548 182 506 182 488 172C474 150 472 122 478 100Z', '#a9dbef', 6, C.line) + P('M520 158L572 84M548 164L604 80M736 162L764 90', 'none', 13, '#fff', 'stroke-linecap="round" opacity=".65"'),
  };
  const belt = () => P('M385 792C500 850 700 850 806 752L804 806C720 890 500 900 380 846Z', '#8a5a36', 7, C.line, 'stroke-linejoin="round"') + P('M636 800L718 784L726 838L642 856Z', '#c3cad1', 7, C.line, 'stroke-linejoin="round"') + P('M654 815L703 805L708 826L659 838Z', '#8a5a36', 5);
  const LEG_BACK = 'M795 822C832 860 842 912 826 952C814 982 792 1002 776 1013C818 1003 864 1016 884 1045C880 1057 864 1057 850 1052C850 1066 838 1068 822 1064C812 1078 788 1076 762 1065C720 1058 668 1046 656 1030C654 1004 674 985 652 955L700 840Z';
  const LEG_F = 'M338 862C330 925 338 962 357 1012C352 1036 330 1056 315 1074C332 1085 362 1084 385 1076C392 1096 408 1106 418 1106C430 1104 445 1092 449 1074C474 1084 502 1085 519 1075C510 1055 490 1040 478 1022C502 990 527 942 526 884';
  const BODY = 'M404 415L402 500C396 530 346 580 340 760C328 840 332 930 345 988C420 1000 560 996 650 966C745 925 802 860 804 770C800 690 755 590 728 495L712 440Z';
  const legBack = () => P(LEG_BACK, C.g, LW, C.line, 'stroke-linejoin="round"') + P('M655 960C676 985 664 1005 658 1028C680 1044 720 1054 745 1058C700 1030 706 980 745 930L700 900Z', C.gd) + E(803,905,14,18,C.spot,15) + E(800,943,11,10,C.spot) + E(772,928,5,7,C.spot) + P('M776 1013C764 1018 752 1020 742 1020M790 1034C815 1036 838 1042 850 1052M768 1040C790 1046 810 1054 822 1064', 'none', 6, C.line, 'stroke-linecap="round"');
  const legFront = () => P(LEG_F + 'C520 815 480 800 430 800C372 800 345 820 338 862Z', C.g) + P('M341 880C338 930 345 965 362 1012C356 1036 340 1052 326 1072C345 1080 366 1078 384 1070C396 1040 386 1010 376 980C364 940 362 900 366 860Z', C.gd) + P(LEG_F, 'none', LW, C.line, 'stroke-linejoin="round" stroke-linecap="round"') + E(440,940,32,12,C.spot,-4) + E(402,957,13,6,C.spot,12) + E(438,972,18,6,C.spot,-6) + P('M390 1026Q418 1030 446 1026M385 1076C390 1062 400 1052 418 1050C436 1052 446 1062 449 1074', 'none', 5.5, C.line, 'stroke-linecap="round"');
  const torso = u => P(BODY, C.g) + `<g clip-path="url(#${u}t)">` + P('M345 620C420 700 400 880 360 1000L330 1000Z', C.gd, 0, '', 'opacity=".55"') + P('M500 430C522 540 528 620 502 700C474 790 474 880 512 1010L680 1000L840 860L750 430Z', C.cream) + P('M505 890C600 940 730 900 812 790L830 900L660 1010L510 1010Z', C.creamD) + P('M470 430H760L738 536C680 572 580 566 512 528Z', C.creamD)
    + P('M540 620Q645 648 748 610M515 728Q650 762 784 716M508 836Q650 868 796 822', 'none', 3.5, '#c9a36c', 'stroke-linecap="round"') + P('M412 650L440 668L458 700L425 704L405 690Z', C.or) + '</g>' + P('M404 415L402 500C396 530 346 580 341 760L338 864M712 440L728 495C755 590 800 690 804 770C802 860 745 925 650 966C600 982 540 990 500 991', 'none', LW, C.line, 'stroke-linecap="round"');

  /* props and effects. s = pop scale 0..1, l = seconds since the cue started */
  const pop = (x, y, s, g) => s < .01 ? '' : `<g transform="translate(${n(x)} ${n(y)}) scale(${n(s)})">${g}</g>`;
  const star = (x, y, r, rot) => P(`M0 ${-r}Q${r * .16} ${-r * .16} ${r * .72} 0Q${r * .16} ${r * .16} 0 ${r}Q${-r * .16} ${r * .16} ${-r * .72} 0Q${-r * .16} ${-r * .16} 0 ${-r}Z`, '#fdd663', 5, '#b9791c', `transform="translate(${n(x)} ${n(y)}) rotate(${n(rot)})" stroke-linejoin="round"`);
  const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;');
  const FX = {
    sparkle: (s, l) => [[70,300,50,0],[150,190,34,1.3],[-20,180,26,2.4]].map(([x, y, r, p]) => pop(x, y, s * (.8 + .3 * Math.sin(l * 5 + p)), star(0, 0, r, Math.sin(l * 2 + p) * 10))).join(''),
    bulb: (s, l) => { const k = .75 + .25 * Math.sin(l * 7); let r = ''; for (let i = 0; i < 9; i++) { const a = (-200 + i * 27.5) * D; r += `M${n(92 * Math.cos(a))} ${n(92 * Math.sin(a))}L${n((108 + 18 * k) * Math.cos(a))} ${n((108 + 18 * k) * Math.sin(a))}`; }
      return pop(985, 80 - 6 * Math.sin(l * 3), s, E(0, 0, 130, 130, '#ffe27a', 0, `opacity="${n(.28 * k)}"`) + P(r, 'none', 8, '#f2a71b', 'stroke-linecap="round"') + P('M-30 62C-32 40 -66 22 -66 -14A66 66 0 0 1 66 -14C66 22 32 40 30 62Z', '#ffd84f', 7, C.line, 'stroke-linejoin="round"') + P('M-40 -22Q-36 -52 -8 -60', 'none', 9, '#fff6cf', 'stroke-linecap="round"') + P('M-14 58L-18 10L-6 22L4 8L14 22L20 10L14 58', 'none', 5, '#c97a10', 'stroke-linejoin="round"') + P('M-30 62H30V92Q0 110 -30 92Z', '#8b97a3', 7, C.line, 'stroke-linejoin="round"') + P('M-30 77H30', 'none', 5)); },
    sweat: (s, l) => [[905,170,0],[930,275,.55]].map(([x, y, p]) => { const k = ((l * .8 + p) % 1); return pop(x, y + k * 34, s * (k < .8 ? 1 : (1 - k) * 5), P('M0 -34C14 -10 20 2 20 14A20 20 0 0 1 -20 14C-20 2 -14 -10 0 -34Z', '#bfe3fa', 5, '#2f78ad') + E(-6, 14, 5, 9, '#fff')); }).join(''),
    question: (s, l) => pop(975, 110, s, `<text text-anchor="middle" y="60" style="font-family:var(--vs-font-head,Arial,sans-serif)" font-weight="900" font-size="190" fill="${tint(C.or, -.16)}" stroke="${C.line}" stroke-width="14" paint-order="stroke" stroke-linejoin="round" transform="rotate(${n(12 + 6 * Math.sin(l * 4))})">?</text>`),
    bang: (s, l) => pop(965, 100, s * (1 + .05 * Math.sin(l * 14)), `<text text-anchor="middle" y="60" style="font-family:var(--vs-font-head,Arial,sans-serif)" font-weight="900" font-size="200" fill="${tint(C.crest, -.16)}" stroke="${C.line}" stroke-width="14" paint-order="stroke" stroke-linejoin="round" transform="rotate(12)">!</text>`),
    confetti: (s, l) => { let g = ''; const col = [C.or, '#fdd663', '#4aa8e0', C.crest, '#8bd450', '#b06fd8']; for (let i = 0; i < 44; i++) { const p = rnd(i) * .5, k = l - p; if (k < 0) continue; const vx = (rnd(i + 50) - .5) * 1300, vy = -900 - rnd(i + 90) * 700, y = 520 + vy * k + 900 * k * k, x = 600 + vx * (1 - Math.exp(-1.6 * k)) / 1.2; if (y > 1120) continue; g += `<rect x="-11" y="-7" width="22" height="14" rx="3" fill="${col[i % 6]}" opacity="${n(s)}" transform="translate(${n(x)} ${n(y)}) rotate(${n(rnd(i + 7) * 360 + k * 320)}) scale(1 ${n(Math.cos(k * 9 + i))})"/>`; } return g; },
    hearts: (s, l) => [[930,150,1,0],[1030,40,.75,.4],[860,10,.55,.75]].map(([x, y, k, p]) => { const u = (l * .55 + p) % 1; return pop(x + 18 * Math.sin(u * 7 + p * 9), y - u * 120, s * k * (u < .75 ? 1 : (1 - u) * 4), P('M0 30C-60 -6 -52 -60 -14 -58C-4 -57 0 -48 0 -40C0 -48 4 -57 14 -58C52 -60 60 -6 0 30Z', '#ff5f7e', 7, C.line, 'stroke-linejoin="round"') + E(-24, -38, 9, 13, '#ffc2cf', -30)); }).join(''),
    zzz: (s, l) => [0, .33, .66].map((p, i) => { const u = (l * .45 + p) % 1; return pop(930 + u * 90 + 20 * Math.sin(u * 6), 160 - u * 190, s * (.55 + .25 * i) * (u < .8 ? Math.min(1, u * 6) : (1 - u) * 5), `<text text-anchor="middle" y="30" style="font-family:var(--vs-font-head,Arial,sans-serif)" font-weight="900" font-size="96" fill="#9fc8ef" stroke="${C.line}" stroke-width="11" paint-order="stroke" stroke-linejoin="round" transform="rotate(-12)">z</text>`); }).join(''),
    notes: (s, l) => [[920,120,0],[1050,0,.5],[820,-20,.25]].map(([x, y, p], i) => { const u = (l * .6 + p) % 1; return pop(x + 30 * Math.sin(u * 8 + i), y - u * 110, s * (u < .8 ? 1 : (1 - u) * 5), `<g transform="rotate(${n(10 * Math.sin(l * 6 + i))})">` + P(i % 2 ? 'M-22 30V-50L38 -64V16' : 'M-10 30V-56Q22 -40 30 -16', 'none', 9, C.line, 'stroke-linecap="round" stroke-linejoin="round"') + E(-38, 30, 24, 18, i % 2 ? '#4aa8e0' : C.or, -20, `stroke="${C.line}" stroke-width="7"`) + (i % 2 ? E(22, 16, 24, 18, '#4aa8e0', -20, `stroke="${C.line}" stroke-width="7"`) : '') + '</g>'); }).join(''),
    shiver: (s, l) => s < .05 ? '' : [[300, 420, -1], [930, 420, 1]].map(([x, y, d]) => P(`M${x} ${y}q${d * 30} 30 0 60t0 60M${x + d * 40} ${y - 30}q${d * 30} 30 0 60t0 60`, 'none', 7, C.line, `stroke-linecap="round" opacity="${n(s * (.55 + .45 * Math.sin(l * 30)))}"`)).join(''),
    spaghetti: (s, l) => { let g = ''; for (let i = 0; i < 26; i++) { const c = i % 3 ? '#e2592a' : '#4d7146'; g += `<ellipse cx="${n((rnd(i) - .5) * 70)}" cy="${n(-72 + (rnd(i + 20) - .5) * 50)}" rx="${n(48 + rnd(i + 40) * 70)}" ry="${n(26 + rnd(i + 60) * 48)}" fill="none" stroke="${c}" stroke-width="6" transform="rotate(${n(rnd(i + 80) * 180 + Math.sin(l * 2 + i) * 2)} 0 -72)"/>`; } return pop(1080, 1085, s, P('M80 -8q40 -30 70 -6t60 -8', 'none', 6, '#e2592a', 'stroke-linecap="round"') + g); },
  };
  const benchy = () => P('M-40 -192V-236H-6V-196Z', '#e8622b', 6) + P('M-47 -248H2V-232H-47Z', '#f37b3b', 6) + P('M-56 -62L-64 -186L86 -200L92 -90Z', '#d9531f', 6) + P('M-64 -186L20 -192L24 -70L-56 -60Z', '#f07033', 6) + P('M-42 -84V-128A17 20 0 0 1 -8 -130V-80Z', '#fff3df', 5) + P('M42 -86V-134A13 17 0 0 1 68 -136V-96Z', '#fff3df', 5) + P('M-74 -196L92 -212L96 -190L-70 -172Z', '#f58345', 6)
    + P('M-155 -78C-110 -72 -50 -62 -8 -60C30 -72 80 -116 152 -134C150 -80 122 -30 86 2H-96C-126 -18 -148 -50 -155 -78Z', '#f07033', 7) + P('M-148 -62C-60 -44 0 -38 20 -50C60 -72 100 -100 146 -112', 'none', 5, '#b9431a') + P('M-120 -18C-40 0 60 0 112 -30L86 0H-96Z', '#d9531f') + `<circle cx="104" cy="-84" r="11" fill="#b9431a" stroke="${C.line}" stroke-width="5"/>`;
  function bubble(text, s, l) {
    const lines = String(text).split('\n'), w = Math.max(...lines.map(x => x.length)) * 31 + 110, h = lines.length * 62 + 74, cx = 900 + w / 2 - 40, cy = 40 - h / 2;
    if (s < .01) return '';
    return `<g transform="translate(900 110) scale(${n(s)}) translate(-900 -110)">` + P(`M${n(cx - w * .32)} ${n(cy + h * .36)}L898 112L${n(cx - w * .12)} ${n(cy + h * .46)}Z`, '#fff', 9, C.line, 'stroke-linejoin="round"') + `<rect x="${n(cx - w / 2)}" y="${n(cy - h / 2)}" width="${n(w)}" height="${n(h)}" rx="${n(Math.min(h / 2, 70))}" fill="#fff" stroke="${C.line}" stroke-width="8"/>` + P(`M${n(cx - w * .31)} ${n(cy + h * .34)}L${n(cx - w * .22)} ${n(cy + h * .62)}L${n(cx - w * .13)} ${n(cy + h * .4)}Z`, '#fff')
      + lines.map((x, i) => `<text x="${n(cx)}" y="${n(cy + (i - (lines.length - 1) / 2) * 62 + 19)}" text-anchor="middle" style="font-family:var(--vs-font-body,Arial,sans-serif)" font-weight="800" font-size="54" fill="#111">${esc(x)}</text>`).join('') + '</g>';
  }

  /* pose = numbers (blended) + switches. n = near arm (image left), f = far arm. angles: 0 right, 90 down, -90 up */
  const BASE = { n1:150, n2:76, nh:70, f1:38, f2:72, fh:78, lean:0, hr:0, hx:0, hy:0, smile:1, open:0, mw:1, lid:0, la:0, lb:0, ex:1, ps:1, gx:0, gy:0, wag:3, tb:0, spd:2.2, bob:1 };
  const SW = { nk:'fist', fk:'relax', front:false, eyes:'open', fx:[], prop:null, loop:null };
  const mk = o => ({ ...BASE, ...SW, ...o });
  const S = Math.sin, up = x => Math.max(0, x);
  const hop = (l, a = .12, d = .55) => S(clamp((l - a) / d) * Math.PI);
  const POSES = {
    idle: mk({}),
    wave: mk({ f1:18, f2:-48, fh:-54, fk:'open', open:.9, hr:-2, wag:6, spd:5, loop: l => ({ f2: 20 * S(l * 10), fh: 34 * S(l * 10 - .6), hr: 2.2 * S(l * 5) }) }),
    point: mk({ f1:24, f2:-26, fh:-14, fk:'point', open:.8, hr:2, gx:.7, loop: l => ({ f2: -5 * Math.abs(S(l * 5)), fh: -4 * Math.abs(S(l * 5)) }) }),
    pointUp: mk({ f1:10, f2:-72, fh:-66, fk:'point', open:.6, hr:-3, gx:.5, gy:-.7, loop: l => ({ f2: 5 * S(l * 7) }) }),
    thumbsUp: mk({ f1:22, f2:-38, fh:-6, fk:'thumb', eyes:'wink', open:.55, hr:3, loop: l => ({ f2: -7 * Math.abs(S(l * 5)) * Math.exp(-l) }) }),
    success: mk({ n1:140, n2:186, nh:184, nk:'palm', prop:'benchy', f1:22, f2:-38, fh:-6, fk:'thumb', hr:-2, gx:-.5, fx:['sparkle'], wag:6, spd:5, loop: l => ({ n2: 2.5 * S(l * 3), hr: 1.5 * S(l * 3) }) }),
    celebrate: mk({ n1:205, n2:-112, nh:-110, nk:'fist', f1:-18, f2:-66, fh:-70, fk:'fist', eyes:'happy', open:1.1, fx:['confetti'], wag:12, spd:11, loop: l => { const j = Math.abs(S(l * 6)); return { jump: -95 * j, n2: 14 * S(l * 12), f2: -14 * S(l * 12), hr: 4 * S(l * 6) }; } }),
    laugh: mk({ eyes:'happy', open:1.15, n1:84, n2:14, nh:6, nk:'relax', hr:-5, hy:4, wag:9, spd:8, loop: l => ({ hy: 7 * S(l * 19), open: .12 * S(l * 19), lean: 1.2 * S(l * 4) }) }),
    surprised: mk({ n1:150, n2:232, nh:238, nk:'open', f1:30, f2:-56, fh:-60, fk:'open', smile:-.1, open:1.05, mw:.42, ex:1.17, ps:.72, hy:-16, fx:['bang'], wag:1, loop: l => ({ hx: 5 * S(l * 45) * Math.exp(-l * 5) }) }),
    think: mk({ n1:50, n2:-74, nh:-62, nk:'fist', front:true, f1:40, f2:130, fh:130, fk:'fist', smile:.1, hr:-5, gx:.6, gy:-.9, lid:.12, wag:2, fx:['question'], loop: l => ({ hr: 2 * S(l * 1.8) }) }),
    idea: mk({ f1:10, f2:-72, fh:-66, fk:'point', open:1, ex:1.08, hy:-8, hr:2, fx:['bulb'], wag:8, spd:8, loop: l => ({ f2: 5 * S(l * 8) }) }),
    fail: mk({ n1:236, n2:-90, nh:-58, nk:'relax', front:true, f1:42, f2:128, fh:130, fk:'fist', smile:-.95, open:.22, mw:.5, lid:.24, la:.62, ps:.9, gx:-.1, gy:.6, hr:5, hy:10, lean:1.5, wag:1, tb:-1.5, fx:['sweat','spaghetti'], loop: l => ({ hr: 2.4 * S(l * 2.4), nh: 8 * S(l * 9) }) }),
    sad: mk({ n1:112, n2:88, nh:88, nk:'relax', f1:62, f2:84, fh:88, smile:-.9, lid:.3, la:.6, gy:.9, gx:-.2, hr:6, hy:22, lean:1.5, wag:.8, tb:-3, spd:1.2, bob:.6, loop: l => ({ hr: 1.5 * S(l * 1.4) }) }),
    angry: mk({ f1:40, f2:130, fh:130, fk:'fist', smile:-.7, lid:.3, la:-.6, ps:.85, hr:3, hy:6, wag:9, spd:12, loop: l => ({ hx: 2.5 * S(l * 34) }) }),
    shrug: mk({ n1:138, n2:196, nh:196, nk:'palm', f1:42, f2:-16, fh:-16, fk:'palm', smile:-.15, lid:.16, la:.25, hr:-7, hy:8, gx:.3, gy:-.4, fx:['question'], loop: l => ({ n1: -5 * S(Math.min(l * 6, Math.PI)), f1: 5 * S(Math.min(l * 6, Math.PI)), hr: 2 * S(l * 2) }) }),
    // added 2026-12-19: reactions for dialogue films (nod/shake while the other speaks, present the screen, sleep, love...)
    nod: mk({ smile:.8, open:.15, gy:.3, gx:.3, wag:4, spd:3, loop: l => ({ hr: 7 * up(S(l * 7)), hy: 5 * up(S(l * 7)) }) }),
    shakeHead: mk({ f1:20, f2:-62, fh:-64, fk:'point', smile:-.35, lid:.12, la:.3, loop: l => ({ hx: 9 * S(l * 11), gx: .55 * S(l * 11), hr: 1.5 * S(l * 11), fh: 16 * S(l * 11) }) }),
    listen: mk({ smile:.5, hr:5, hy:4, lean:1.5, gx:.85, gy:-.1, nk:'relax', wag:2.5, spd:1.8, loop: l => ({ hr: 2.5 * up(S(l * 2.4)), lean: .6 * S(l * 1.2) }) }),
    present: mk({ f1:-12, f2:-6, fh:-24, fk:'palm', open:.55, hr:2, gx:1, gy:-.15, wag:5, spd:4, loop: l => ({ f2: 5 * S(l * 3), fh: 5 * S(l * 3 - .4) }) }),
    explain: mk({ n1:96, n2:4, nh:-14, nk:'palm', f1:26, f2:-24, fh:-30, fk:'palm', open:.4, gx:.4, wag:4, spd:3.5, loop: l => ({ n2: 14 * S(l * 3.4), nh: 10 * S(l * 3.4 - .5), f2: -14 * S(l * 3.4 + 1.7), hr: 2 * S(l * 1.7) }) }),
    jump: mk({ n1:205, n2:-110, nh:-108, nk:'open', f1:-20, f2:-70, fh:-72, fk:'open', eyes:'happy', open:.95, wag:10, spd:9, loop: l => ({ jump: -170 * hop(l), n2: 16 * hop(l), f2: -16 * hop(l) }) }),
    dance: mk({ n1:190, n2:-40, nh:-40, nk:'fist', f1:-10, f2:-30, fh:-30, fk:'fist', eyes:'happy', open:.7, wag:12, spd:10, fx:['notes'], loop: l => ({ lean: 4 * S(l * 5), hx: 12 * S(l * 5), jump: -28 * Math.abs(S(l * 5)), n1: 18 * S(l * 5), n2: 22 * S(l * 10), f1: -18 * S(l * 5), f2: -22 * S(l * 10 + 1), hr: 4 * S(l * 5 + .6) }) }),
    scared: mk({ n1:-60, n2:-100, nh:-100, nk:'open', front:true, f1:-30, f2:-96, fh:-96, fk:'open', smile:-.55, open:.55, mw:.5, ex:1.2, ps:.62, gx:-.4, hy:12, lean:-3, wag:1, tb:-2, fx:['sweat','shiver'], loop: l => ({ hx: 3 * S(l * 58), n2: 4 * S(l * 47), f2: 4 * S(l * 51) }) }),
    sleepy: mk({ n1:120, n2:92, nh:92, nk:'relax', smile:.25, open:.12, mw:.55, lid:.86, gy:.6, hr:9, hy:20, lean:1.2, wag:.5, spd:.9, bob:.5, fx:['zzz'], loop: l => ({ hr: 2.5 * S(l * 1.25), hy: 4 * S(l * 1.25), open: .1 * up(S(l * 1.25)) }) }),
    love: mk({ f1:96, f2:-158, fh:-150, fk:'palm', n1:96, n2:-12, nh:-20, nk:'relax', eyes:'happy', smile:1, open:.4, hr:-6, hy:-4, wag:7, spd:4, fx:['hearts'], loop: l => ({ lean: 2 * S(l * 2.2), hr: 2 * S(l * 2.2 + .5) }) }),
    facepalm: mk({ n1:-52, n2:-62, nh:-58, nk:'open', front:true, smile:-.6, open:.1, mw:.6, lid:.55, la:.5, gy:.6, hr:8, hy:12, lean:1, wag:.8, tb:-1.5, loop: l => ({ hx: 2.5 * S(l * 2.5), nh: 4 * S(l * 2.5) }) }),
    bow: mk({ n1:110, n2:24, nh:10, nk:'relax', f1:70, f2:150, fh:150, fk:'relax', eyes:'happy', smile:.9, open:.2, lean:9, hr:16, hy:24, gy:.9, wag:5, spd:3 }),
    talk: mk({ f1:34, f2:-12, fh:-12, fk:'palm', open:.35, hr:0, loop: l => ({ f2: 13 * S(l * 3.1) + 6 * S(l * 5.3), fh: 12 * S(l * 3.1 - .5), hr: 2.2 * S(l * 2.3), hx: 3 * S(l * 1.7) }) }),
  };
  const NUM = Object.keys(BASE), SWK = Object.keys(SW), OFF = { bottom: [0, 1500], left: [-1500, 0], right: [1500, 0] };

  let uid = 0;
  function mount(svg, opt = {}) {
    const mo = { energy: 1, speed: 1, bounce: 1, ...(opt.motion || {}) }, TR = .42 / mo.speed;
    const back = x => { x = clamp(x); const s = 1.5 * mo.bounce; return 1 + (s + 1) * Math.pow(x - 1, 3) + s * Math.pow(x - 1, 2); };
    const pal = palette(opt.colors || {}), u = 'tg' + (uid++), cues = []; let last = 'idle';
    for (const c of [...(opt.cues || [{ at: 0, do: 'idle' }])].sort((a, b) => a.at - b.at)) {
      const move = c.do === 'enter' || c.do === 'exit', pose = move ? (c.pose || (c.do === 'enter' ? 'idle' : last)) : c.do;
      if (!POSES[pose]) throw new Error(`Unknown pose "${pose}". Use: ${Object.keys(POSES).join(', ')}, enter, exit`);
      cues.push({ ...c, move: move ? c.do : null, p: { ...POSES[pose], ...(c.set || {}) } }); last = pose;
    }
    if (!cues.length || cues[0].at > 0) cues.unshift({ at: 0, p: POSES.idle });
    const val = (i, t) => { const c = cues[i]; if (i === 0) return c.p; const k = back((t - c.at) / TR); const o = {}; for (const m of NUM) o[m] = lerp(c.from[m], c.p[m], (m === 'lid' || m === 'open' || m === 'la' || m === 'lb') ? smooth((t - c.at) / .25) : k); return o; };
    cues.forEach((c, i) => { if (i) c.from = { ...val(i - 1, c.at) }; });
    const idx = t => { let i = 0; while (i + 1 < cues.length && cues[i + 1].at <= t) i++; return i; };
    function state(t) {
      const i = idx(t), c = cues[i], l = t - c.at, e = i ? smooth(l / TR) : 1, q = { ...val(i, t), jump: 0 };
      const add = (cue, w) => { if (!cue.p.loop || w <= 0) return; const o = cue.p.loop(Math.max(0, t - cue.at)); for (const k in o) q[k] = (q[k] || 0) + o[k] * w * mo.energy; };
      add(c, e); if (i) add(cues[i - 1], 1 - e);
      const sw = i && l < TR * .35 ? cues[i - 1].p : c.p; for (const k of SWK) q[k] = sw[k];
      q.sq = i ? .055 * mo.bounce * Math.sin(clamp(l / .5) * Math.PI * 2) * (1 - clamp(l / .5)) : 0;
      return { q, i, c, l, e };
    }
    function travel(t) {
      let x = 0, y = 0, hidden = false;
      for (const c of cues) if (c.move && t >= c.at - (c.move === 'enter' ? 1e9 : 0)) {
        const o = OFF[c.side || 'bottom'], k = (t - c.at) / (c.move === 'enter' ? .6 : .4);
        if (c.move === 'enter') { if (t < c.at && !cues.some(d => d.at < c.at && d.p && (d.move === 'enter'))) { hidden = true; continue; } if (t < c.at) continue; hidden = false; const r = 1 - back(k); x = o[0] * r; y = o[1] * r; }
        else { const r = Math.pow(clamp(k), 2.2); x = o[0] * r; y = o[1] * r; hidden = k >= 1; }
      }
      return { x, y, hidden };
    }
    const blink = t => { let b = 0; const k = Math.floor(t / 2.7); for (const j of [k - 1, k]) { const at = j * 2.7 + .9 + rnd(j + 3) * 1.5; for (const a of rnd(j + 9) > .75 ? [at, at + .24] : [at]) { const d = (t - a) / .16; if (d > 0 && d < 1) b = Math.max(b, S(d * Math.PI)); } } return Math.min(1, b * 1.25); };
    const M = opt.mouth, trk = (a, t) => { if (!a) return 0; const x = t * M.fps, i = Math.floor(x); return lerp(a[i] || 0, a[i + 1] || 0, x - i); };
    svg.setAttribute('viewBox', opt.viewBox || '-160 -230 1600 1370'); svg.style.overflow = 'visible';
    function render(t) {
      const { q, i, c, l, e } = state(t), tv = travel(t); if (tv.hidden) return ''; C = pal;
      q.gx = clamp(q.gx + (opt.look || 0), -1, 1); const br = S(t * 2.6) * q.bob, prev = state(Math.max(0, t - .09)).q;
      if (M) { const mt = t - (M.at || 0), o = trk(M.open, mt), w = trk(M.wide, mt), on = trk(M.on, mt); q.open = lerp(q.open, o, on); q.mw = lerp(q.mw, .42 + .5 * w, on * .9); q.hy -= o * 5 * on; q.hr += 1.2 * S(t * 6) * o * on; }
      q.lid = Math.max(q.lid, blink(t)); if (i && cues[i - 1].p.eyes !== c.p.eyes) q.lid = Math.max(q.lid, S(clamp(l / (TR * .7)) * Math.PI));
      const jump = q.jump || 0, sy = 1 + q.sq + (jump < -2 ? .03 : 0), sx = 1 - q.sq * .8, hr = q.hr + br * .5;
      const A = arm([432, 590 - br * 2], q.n1, q.n2, q.nh, q.nk, -1), B = arm([738, 578 - br * 2], q.f1, q.f2, q.fh, q.fk, 1);
      const ps = c.p.prop && l >= TR * .35 ? back((l - .15) / .35) : 0, pp = i && cues[i - 1].p.prop ? 1 - clamp(l / .15) : 0, pr = Math.max(ps, pp);
      const H = `<g transform="translate(${n(q.hx)} ${n(q.hy - br * 3)}) rotate(${n(hr)} 560 470)">` + head(u, q, (prev.hr - q.hr) * 1.1 + (prev.jump - jump) * .12 + S(t * 3.1) * 1.4, q.eyes, opt.wear || []) + '</g>';
      const prop = pr > .01 ? `<g transform="translate(${n(A.palm[0] - 8)} ${n(A.palm[1] - 22)}) rotate(-3) scale(${n(pr)})">${benchy()}</g>` : '';
      const lean = `rotate(${n(q.lean)} 560 980)`, bs = `translate(0 ${n(980)}) scale(1 ${n(1 + br * .006)}) translate(0 -980)`;
      let fx = ''; for (const f of c.p.fx) fx += FX[f](f === 'confetti' ? 1 : back((l - .12) / .35), l); if (i) for (const f of cues[i - 1].p.fx) if (!c.p.fx.includes(f)) fx += FX[f](1 - clamp(l / .18), t - cues[i - 1].at);
      const say = (k, s, ll) => cues[k] && cues[k].say ? bubble(cues[k].say, s, ll) : '';
      return `<defs><clipPath id="${u}h"><path d="${HEAD}"/></clipPath><clipPath id="${u}t"><path d="${BODY}"/></clipPath><clipPath id="${u}a"><ellipse cx="517" cy="268" rx="${n(59 * q.ex)}" ry="${n(61 * q.ex)}"/></clipPath><clipPath id="${u}b"><ellipse cx="780" cy="262" rx="${n(34 * q.ex)}" ry="${n(51 * q.ex)}"/></clipPath></defs>`
        + `<g transform="translate(${n(tv.x)} ${n(tv.y)})">` + (opt.shadow === false ? '' : E(565, 1064, 400 * (1 + jump / 420), 48 * (1 + jump / 420), C.shadow, 0, `opacity="${n(.42 * (1 + jump / 300))}"`))
        + `<g transform="translate(${n(580 * (1 - sx))} ${n(1075 * (1 - sy) + jump)}) scale(${n(sx)} ${n(sy)})">` + tail(q.wag * mo.energy, q.tb, t * q.spd) + legBack()
        + `<g transform="${lean} ${bs}">` + B.svg + torso(u) + ((opt.wear || []).includes('belt') ? belt() : '') + '</g>' + legFront() + `<g transform="${lean} ${bs}">` + (q.front ? H + prop + A.svg : prop + A.svg + H) + '</g></g>' + fx + say(i, back((l - .1) / .35), l) + (i ? say(i - 1, 1 - clamp(l / .15), 1) : '') + '</g>';
    }
    const api = { seek(t) { svg.innerHTML = render(Math.max(0, t)); return api; }, get duration() { return cues[cues.length - 1].at + 2; } };
    return api.seek(0);
  }
  root.VideoMascot.register('tegu', { mount, POSES });
})(window);