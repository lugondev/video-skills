/* video-studio mascot runtime: films talk to "the active mascot", never to one character, so a switch needs no film edit.
   Roles: "lead" (default) and "partner"; a role nobody plays hides its element.
   const m = VideoMascot.mount(el, { role:'lead', cues:[{at:0,do:'enter',side:'bottom'},{at:1,do:'wave',say:'Xin chào!'}], at:0, mouth:VS_MOUTH.voice });
   Seeks itself on HyperFrames "hf-seek". Elsewhere call m.seek(seconds) (Remotion: frame / fps). */
(function (root) {
  const rigs = {}, manifests = {}, cast = {};
  const STANDARD = ['idle','wave','point','pointUp','thumbsUp','success','celebrate','laugh','surprised','think','idea','fail','sad','angry','shrug','talk',
    'nod','shakeHead','listen','present','explain','jump','dance','scared','sleepy','love','facepalm','bow'];
  const NEAR = { pointUp:'point', idea:'pointUp', thumbsUp:'success', success:'celebrate', celebrate:'wave', laugh:'celebrate', fail:'sad', sad:'idle', angry:'sad', shrug:'think', think:'idle', surprised:'idle', point:'talk', talk:'idle', wave:'idle',
    nod:'thumbsUp', shakeHead:'shrug', listen:'idle', present:'point', explain:'talk', jump:'celebrate', dance:'celebrate', scared:'surprised', sleepy:'sad', love:'laugh', facepalm:'fail', bow:'wave' };
  function nearest(id, pose, has) {
    const own = (manifests[id] || {}).fallback || {}, seen = new Set();
    while (!has(pose)) { if (seen.has(pose)) return 'idle'; seen.add(pose); pose = own[pose] || NEAR[pose] || 'idle'; }
    return pose;
  }
  /* type "images": one PNG/WebP/SVG per pose, animated as a paper puppet (pop, breathe, hop, slide) */
  function imageRig(man) {
    return { POSES: man.images, mount(svg, o) {
      const NS = 'http://www.w3.org/2000/svg', [, , W, H] = (man.viewBox || '0 0 1000 1000').split(' ').map(Number), g = document.createElementNS(NS, 'g'), im = {};
      svg.setAttribute('viewBox', `0 ${-H / 4} ${W} ${H * 1.25}`); svg.append(g);
      for (const k in man.images) { const i = im[k] = document.createElementNS(NS, 'image'); i.setAttribute('href', man.images[k]); i.setAttribute('width', W); i.setAttribute('height', H); g.append(i); }
      const cues = [{ at: -9, do: 'idle' }, ...o.cues];
      return { duration: cues[cues.length - 1].at + 2, seek(t) {
        let i = 0, pose = 'idle'; cues.forEach((c, k) => { if (c.at <= t) { i = k; if (c.do !== 'enter' && c.do !== 'exit') pose = c.do; else if (c.pose) pose = c.pose; } });
        const c = cues[i], l = Math.max(0, t - c.at), hop = Math.sin(Math.min(1, l / .35) * Math.PI) * 40 * ((o.motion || {}).energy || 1) * Math.exp(-l * 2), pop = 1 + .07 * Math.sin(l * 16) * Math.exp(-l * 7);
        const first = o.cues[0], k = Math.min(1, l / .5), off = c.do === 'enter' ? Math.pow(1 - k, 3) : c.do === 'exit' ? k * k : 0, dx = c.side === 'left' ? -1.2 * W : c.side === 'right' ? 1.2 * W : 0, dy = dx ? 0 : 1.2 * H;
        g.style.display = (first && first.do === 'enter' && t < first.at) || (c.do === 'exit' && k >= 1) ? 'none' : '';
        for (const p in im) im[p].style.display = p === pose ? '' : 'none';
        g.setAttribute('transform', `translate(${dx * off} ${dy * off - hop}) translate(${W / 2} ${H}) scale(${2 - pop} ${pop * (1 + .008 * Math.sin(t * 2.6))}) translate(${-W / 2} ${-H})`);
      } };
    } };
  }
  const api = root.VideoMascot = {
    STANDARD, rigs, manifests, cast,
    register(id, rig) { rigs[id] = rig; },
    use(man, role) { if (!man) return; manifests[man.id] = man; if (man.type === 'images') rigs[man.id] = imageRig(man); if (role) cast[role] = man; document.documentElement.dataset.cast = cast.partner ? 'duo' : cast.lead ? 'solo' : 'none'; },
    mount(el, opts = {}) {
      const role = opts.role || 'lead', id = opts.mascot || (cast[role] || {}).id, at = opts.at || 0;
      if (!id || id === 'none') { el.style.display = 'none'; return { id: 'none', duration: 0, seek() {} }; }
      const rig = rigs[id], man = (!opts.mascot && cast[role]) || manifests[id] || {}; if (!rig) throw new Error(`Mascot "${id}" is not loaded. Run studio.py apply.`);
      const has = p => !!rig.POSES[p];
      const cues = (opts.cues || (root.VS_CUES || {})[role] || [{ at: 0, do: 'idle' }]).map(c => c.do === 'enter' || c.do === 'exit' ? { ...c, ...(c.pose ? { pose: nearest(id, c.pose, has) } : {}) } : { ...c, do: nearest(id, c.do, has) });
      const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); svg.style.cssText = 'display:block;width:100%;height:100%;overflow:visible'; svg.setAttribute('preserveAspectRatio', 'xMidYMax meet');
      el.textContent = ''; el.append(svg);
      const motion = { ...(man.options || {}).motion, ...opts.motion }, inst = rig.mount(svg, { ...(man.options || {}), ...opts, motion, cues }), out = { id, duration: inst.duration, seek(t) { inst.seek(Math.max(0, t - at)); return out; } };
      if (opts.autoSeek !== false) root.addEventListener('hf-seek', e => out.seek(e.detail.time));
      return out.seek(0);
    },
  };
})(window);