/* Scroll moves a camera over the drawing in scene.js.
   All rectangles are [x0, y0, x1, y1] in world units of that drawing. */
(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const view = $("view"), track = $("track"), root = document.documentElement;
  const still = matchMedia("(prefers-reduced-motion: reduce)");
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  const smooth = (t) => { t = clamp(t); return t * t * (3 - 2 * t); };
  const mix = (a, b, t) => a + (b - a) * t;

  // ---------- camera stops ----------
  // wide / tall: what must be in frame on landscape / portrait screens.
  // steps: on portrait screens the camera slides sideways along this many columns
  // at: which part of the box sticks to the same part of the screen when there is room to spare.
  const STOPS = [
    { id: "top", layer: "mid", wide: [-400, 225, 2340, 1860], tall: [-60, 70, 900, 1860], at: [0.5, 1] },
    { id: "about", layer: "mid", wide: [190, 320, 1190, 898], tall: [228, 205, 568, 800], at: [0.5, 1] },
    { id: "experience", layer: "mid", wide: [-340, 880, 220, 1210], tall: [-283, 900, -39, 1200], at: [0.5, 0.5] },
    { id: "projects", layer: "mid", wide: [722, 850, 1502, 1290], tall: [744, 880, 993, 1240], at: [0.5, 0.5], steps: 3 },
    { id: "certs", layer: "front", wide: [1720, 395, 2040, 765], tall: [1786, 410, 1974, 760], at: [0.5, 0.5] },
    { id: "stack", layer: "far", wide: [1985, 770, 2395, 975], tall: [2082, 800, 2192, 968], at: [0.5, 0.85] },
    { id: "contact", layer: "mid", wide: [-400, 225, 2340, 1860], tall: [-60, 70, 900, 1860], at: [0.5, 1] },
    { id: "game", layer: "far", wide: [2166, 846, 2170.6, 852.4], at: [0.5, 0.5], cover: 1.12 },
  ];
  // cover: the box fills the whole screen instead of fitting in it, this many times over
  // how strongly a layer follows the camera; far things move less
  const DEPTH = { far: 0.9, mid: 1, front: 1.1 };
  const LIT_AT = STOPS.findIndex((s) => s.id === "certs");

  // Text fades in as the camera arrives at its stop. fade: also ignore clicks while faded out.
  // null = the edge of the visible frame at that stop, minus a small margin
  // hideAt: stop where the panel would only show as a cut-off corner
  // goneAt: after this stop the panel is out of the way of the window behind it
  // portal: a full-screen view seen only through this box
  // pan: if the text is taller than the screen, the camera travels down along it
  const PANELS = {
    top: { stop: 0, fade: 1, wide: [690, 300, 1700, 770], tall: [4, null, null, 565] },
    tobi: { stop: 1, wide: [300, 585, 505, 775] },
    about: { stop: 1, fade: 1, wide: [625, 345, 1165, 775], tall: [null, null, null, 574] },
    experience: { stop: 2, pan: 1, wide: [-272, null, -48, null], tall: [-274, null, -48, null] },
    "plank-0": { stop: 3, wide: [752, 902, 1480, 990] },
    "plank-1": { stop: 3, wide: [752, 1016, 1480, 1104] },
    "plank-2": { stop: 3, wide: [752, 1130, 1480, 1218] },
    certs: { stop: 4, layer: "front", wide: [1786, 438, 1974, 738] },
    stack: { stop: 5, layer: "far", hideAt: 4, goneAt: 6, wide: [2034, 780, 2336, 921], tall: [2086, null, 2188, 921] },
    contact: { stop: 6, fade: 1, wide: [690, 300, 1700, 770], tall: [4, null, null, 565] },
    game: { stop: 7, layer: "far", portal: 1, wide: [2166, 846, 2170.6, 852.4] },
  };

  // ---------- content ----------
  const el = (tag, cls, text) => {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text) n.textContent = text;
    return n;
  };

  $("bio").textContent = ABOUT.bio;

  for (const job of TIMELINE) {
    const li = el("li"), h = el("h3", "", job.role);
    if (job.current) h.append(" ", el("span", "now", "now"));
    li.append(h, el("p", "", job.desc));
    $("timeline").append(li);
  }

  const PER_BOARD = 3;
  PROJECTS.forEach((p, i) => {
    const li = el("li"), a = el("a"), img = el("img"), text = el("span", "text");
    a.href = p.link;
    img.src = p.thumb;
    img.alt = "";
    img.width = 640;
    img.height = 400;
    img.decoding = "async";
    text.append(el("span", "c", PROJECT_CATEGORIES.find((c) => c.key === p.category).label), el("span", "t", p.title), el("span", "d", p.description));
    a.append(img, text);
    li.append(a);
    view.querySelector(`[data-panel="plank-${Math.floor(i / PER_BOARD)}"]`).append(li);
  });

  CERT_INFO.forEach((c, i) => {
    const li = el("li"), b = el("button");
    b.type = "button";
    b.append(el("span", "t", c.title), el("span", "i", c.issuer));
    b.addEventListener("click", () => openCert(i));
    li.append(b);
    $("certlist").append(li);
  });

  for (const item of ABOUT.stack.split(" · ")) {
    const [, name, detail] = item.match(/^(.*?)(?: \(((?!AHK|learning).*)\))?$/);
    const li = el("li", "", name);
    if (detail) li.append(el("small", "", detail));
    $("stacklist").append(li);
  }

  // ---------- certificate viewer ----------
  const box = $("lightbox");
  let shown = 0;
  function showCert(i) {
    shown = (i + CERT_INFO.length) % CERT_INFO.length;
    const c = CERT_INFO[shown];
    $("lb-img").src = `assets/certs/${c.file}.png`;
    $("lb-img").alt = `Certificate: ${c.title}`;
    $("lb-title").textContent = c.title;
    $("lb-issuer").textContent = c.issuer;
  }
  function openCert(i) { showCert(i); box.showModal(); }
  $("lb-prev").addEventListener("click", () => showCert(shown - 1));
  $("lb-next").addEventListener("click", () => showCert(shown + 1));
  $("lb-close").addEventListener("click", () => box.close());
  box.addEventListener("click", (e) => { if (e.target === box) box.close(); });
  box.addEventListener("keydown", (e) => {
    if (e.key === "ArrowLeft") showCert(shown - 1);
    if (e.key === "ArrowRight") showCert(shown + 1);
  });

  // ---------- drawing ----------
  const layers = {};
  for (const name of ["far", "mid", "front"]) {
    layers[name] = $(name);
    layers[name].innerHTML = `<svg viewBox="-1700 -1400 5400 4000">${SCENE[name]}</svg>`;
  }

  // Leaves fall with the scroll: [x, start y, from stop, to stop, drift, size, spin].
  // Each one falls during a move between stops, so none crosses text while the camera rests.
  const LEAVES = [[120, -200, -1, 1, 40, 0.5, 300], [2170, -60, -0.8, 0.9, 60, 0.6, -260], [330, -700, 1.1, 1.9, 120, 0.55, 420],
    [1010, -700, 2.1, 2.9, 160, 0.6, -380], [1560, -800, 3.15, 3.9, 130, 0.55, 340], [180, -900, 5.1, 5.95, 90, 0.6, 500], [1500, -900, 5.2, 5.9, 120, 0.5, -460]]
    .map((d) => {
      $("leaves").insertAdjacentHTML("beforeend", `<svg viewBox="0 0 100 100">${SCENE.leaf}</svg>`);
      return { d, el: $("leaves").lastElementChild };
    });

  // Paper grain: one tile at two sizes that cross-fade, so specks keep their size at any zoom.
  // It is cream, so it shows on ink and disappears on the paper.
  const grain = [...view.querySelectorAll(".grain")], TILE = 512;
  {
    const c = Object.assign(document.createElement("canvas"), { width: TILE, height: TILE }), g = c.getContext("2d");
    let seed = 7;
    const r = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    g.strokeStyle = "#e8ddcc";
    g.lineCap = "round";
    for (let i = 0; i < 620; i++) {
      const x = r() * TILE, y = r() * TILE, a = r() * 6.3, n = r() < 0.3 ? 2 + r() * 4 : 0.2;
      g.globalAlpha = 0.2 + r() * 0.5;
      g.lineWidth = 0.6 + r() * 0.9;
      for (const dx of [0, -TILE, TILE]) for (const dy of [0, -TILE, TILE]) {
        g.beginPath();
        g.moveTo(x + dx, y + dy);
        g.lineTo(x + dx + Math.cos(a) * n, y + dy + Math.sin(a) * n);
        g.stroke();
      }
    }
    const url = `url(${c.toDataURL()})`;
    grain.forEach((n) => { n.style.backgroundImage = url; });
  }

  // ---------- layout: recomputed on resize ----------
  let W, H, tall, home, stops, ends, road, length;
  const panels = [...view.querySelectorAll("[data-panel]")].map((node) => ({ node, ...PANELS[node.dataset.panel] }));

  // a camera is { x, y, s }: world point at the centre of the screen, and scale
  const onLayer = (cam, name) => {
    const d = DEPTH[name];
    return { x: home.x + (cam.x - home.x) * d, y: home.y + (cam.y - home.y) * d, s: home.s * (cam.s / home.s) ** d };
  };
  const fromLayer = (cam, name) => {
    const d = DEPTH[name];
    return { x: home.x + (cam.x - home.x) / d, y: home.y + (cam.y - home.y) / d, s: home.s * (cam.s / home.s) ** (1 / d) };
  };
  function frame(stop) {
    const [x0, y0, x1, y1] = (tall && stop.tall) || stop.wide, [ax, ay] = stop.at;
    const fw = W / (x1 - x0), fh = H / (y1 - y0), s = stop.cover ? Math.max(fw, fh) * stop.cover : Math.min(fw, fh);
    return { x: mix(x0, x1, ax) + (0.5 - ax) * W / s, y: mix(y0, y1, ay) + (0.5 - ay) * H / s, s };
  }

  // van Wijk & Nuij smooth zoom: pulls back, travels, then closes in
  function flight(a, b) {
    const rho = 1.25, w0 = W / a.s, w1 = W / b.s, dx = b.x - a.x, dy = b.y - a.y, u1 = Math.hypot(dx, dy);
    if (u1 < 1e-3) {
      const S = Math.abs(Math.log(w1 / w0)) / rho;
      return { S, at: (t) => ({ x: a.x, y: a.y, s: a.s * (b.s / a.s) ** t }) };
    }
    const r2 = rho * rho, b0 = (w1 * w1 - w0 * w0 + r2 * r2 * u1 * u1) / (2 * w0 * r2 * u1);
    const b1 = (w1 * w1 - w0 * w0 - r2 * r2 * u1 * u1) / (2 * w1 * r2 * u1);
    const r0 = -Math.asinh(b0), S = (-Math.asinh(b1) - r0) / rho;
    return {
      S,
      at(t) {
        if (t >= 1) return b;
        const q = rho * t * S + r0, w = w0 * Math.cosh(r0) / Math.cosh(q);
        const u = w0 * (Math.cosh(r0) * Math.tanh(q) - Math.sinh(r0)) / r2 / u1;
        return { x: a.x + dx * u, y: a.y + dy * u, s: W / w };
      },
    };
  }

  function layout() {
    const keep = road ? indexAt(scrollY) : null;
    W = view.clientWidth;
    H = view.clientHeight;
    tall = W / H < 1;
    root.classList.toggle("narrow", tall);
    home = frame(STOPS[0]);
    stops = STOPS.map((s) => fromLayer(frame(s), s.layer));
    ends = [...stops];
    for (const p of panels) {
      const layer = p.layer || "mid", c = onLayer(stops[p.stop], layer), gap = 16 / c.s;
      const edge = [c.x - W / 2 / c.s + gap, c.y - H / 2 / c.s + gap, c.x + W / 2 / c.s - gap, c.y + H / 2 / c.s - gap];
      const [x0, y0, x1, y1] = p.rect = ((tall && p.tall) || p.wide).map((v, i) => v ?? edge[i]);
      p.s = c.s;
      if (p.portal) continue; // always as large as the screen
      p.node.style.width = `${(x1 - x0) * p.s}px`;
      p.node.style.height = `${(y1 - y0) * p.s}px`;
      if (p.pan) {
        const extra = p.node.scrollHeight - p.node.clientHeight;
        p.node.classList.toggle("long", extra > 1);
        if (extra > 1) ends[p.stop] = { ...stops[p.stop], y: stops[p.stop].y + extra / p.s };
      }
    }
    STOPS.forEach((s, i) => {
      if (!tall || !s.steps) return;
      const [x0, , x1] = PANELS["plank-0"].wide, column = (x1 - x0) * 1.02 / s.steps; // 1.02: the 2% gap in .plank
      ends[i] = { ...stops[i], x: stops[i].x + column * (s.steps - 1) };
    });
    // road: alternating holds (camera rests, or pans along a long text) and moves, in pixels of scroll
    road = [];
    length = 0;
    stops.forEach((cam, i) => {
      const pan = Math.hypot(ends[i].x - cam.x, ends[i].y - cam.y) * cam.s * 1.4;
      road.push({ i, pan, from: length, to: (length += (i === 0 ? 0.25 : 0.6) * H + pan) });
      if (stops[i + 1]) {
        const path = flight(ends[i], stops[i + 1]);
        road.push({ i, path, from: length, to: (length += clamp(path.S * 0.75, 1.2, STOPS[i + 1].cover ? 3.2 : 2.2) * H) });
      }
    });
    track.style.height = `${length + innerHeight}px`;
    if (keep !== null) scrollTo({ top: scrollFor(keep), behavior: "instant" });
    at = scrollY;
    wake();
  }

  const holdOf = (i) => road.find((r) => !r.path && r.i === i);
  const scrollFor = (i, step = 0) => {
    const hold = holdOf(Math.round(i));
    if (step) return hold.from + 0.3 * H + hold.pan * step / (STOPS[i].steps - 1);
    return i === 0 ? 0 : hold.from + 0.2 * H; // just inside the hold
  };
  function resting(i, y) {
    const hold = holdOf(i), a = stops[i], b = ends[i], n = STOPS[i].steps;
    if (!hold.pan) return a;
    let t = clamp((y - hold.from - 0.3 * H) / hold.pan);
    if (n) { // pause on every column
      const v = t * (n - 1), k = Math.min(n - 2, Math.floor(v));
      t = (still.matches ? Math.round(v) : k + smooth((v - k - 0.25) / 0.5)) / (n - 1);
    }
    return { x: mix(a.x, b.x, t), y: mix(a.y, b.y, t), s: a.s };
  }
  const indexAt = (y) => {
    const seg = road.find((r) => y <= r.to) || road.at(-1);
    return seg.path ? seg.i + smooth((y - seg.from) / (seg.to - seg.from)) : seg.i;
  };

  function stateAt(y) {
    if (still.matches) { // no camera moves: cut from stop to stop, pan only where text is long
      const i = Math.round(indexAt(y));
      return { cam: resting(i, y), pos: i };
    }
    const seg = road.find((r) => y <= r.to) || road.at(-1);
    const pos = indexAt(y);
    return { cam: seg.path ? seg.path.at(pos - seg.i) : resting(seg.i, y), pos };
  }

  // ---------- render ----------
  let active = -1, lit = -1, greeted = false;
  function render({ cam, pos, weight }) {
    const place = {};
    for (const name in layers) {
      const c = onLayer(cam, name);
      const t = place[name] = { s: c.s, x: W / 2 - c.x * c.s, y: H / 2 - c.y * c.s };
      layers[name].style.transform = `translate(${t.x}px,${t.y}px) scale(${t.s})`;
    }
    const m = place.mid;

    const glow = clamp((pos - LIT_AT + 0.4) / 0.35);
    if (glow !== lit) view.style.setProperty("--lit", lit = glow);

    for (const p of panels) {
      if (p.portal) { lookThrough(p, place[p.layer], pos); continue; }
      const t = place[p.layer || "mid"], k = t.s / p.s, rest = Math.abs(k - 1) < 1e-4;
      let x = t.x + p.rect[0] * t.s, y = t.y + p.rect[1] * t.s;
      if (rest) { x = Math.round(x); y = Math.round(y); }
      p.node.style.transform = `translate(${x}px,${y}px)${rest ? "" : ` scale(${k})`}`;
      const near = (i, reach) => (weight ? weight(i) : smooth(1 - (Math.abs(pos - i) - 0.04) / reach));
      const o = near(p.stop, p.fade ? 0.22 : 0.3);
      if (p.hideAt) { // the containers stay in the picture, only their labels fade
        p.node.style.setProperty("--near", o);
        p.node.style.opacity = (1 - near(p.hideAt, 0.4)) * smooth(1 - (pos - p.goneAt) / 0.12);
      } else p.node.style.opacity = o;
      if (p.fade) p.node.style.pointerEvents = o > 0.5 ? "" : "none";
    }

    const l = Math.log2(m.s) + 12, f = l - Math.floor(l);
    [[TILE * 2 ** f, 1 - f], [TILE / 2 * 2 ** f, f]].forEach(([size, o], i) => {
      const g = grain[i].style;
      g.backgroundSize = `${size}px`;
      g.backgroundPosition = `${m.x % size}px ${m.y % size}px`;
      g.opacity = o;
    });

    for (const { d: [x0, y0, from, to, drift, size, spin], el: node } of LEAVES) {
      const t = clamp((pos - from) / (to - from)), y = mix(y0, 1690, t), x = x0 + drift * Math.sin(t * 9) * (1 - t * 0.6);
      node.style.transform = `translate(${m.x + x * m.s}px,${m.y + y * m.s}px) scale(${size * m.s},${size * m.s * mix(1, 0.45, smooth((t - 0.8) / 0.2))}) rotate(${spin * t}deg)`;
    }

    bubble.style.transform = `translate(${clamp(m.x + 395 * m.s, 8, W - 250)}px,${Math.max(8, m.y + 572 * m.s)}px) translateY(-100%)`;

    const now = Math.round(pos);
    if (now !== active) setActive(now);
    if (!greeted && !tall && pos === 1 && !weight) { greeted = true; speak(); }
  }

  // The film stays close to screen size and the window opens over it, so it looks like a room behind the glass.
  const walk = $("walk");
  function lookThrough(p, t, pos) {
    const rim = 0.16, [x0, y0, x1, y1] = p.rect; // rim: a strip of the lit window left as its frame
    const l = t.x + (x0 + rim) * t.s, r = t.x + (x1 - rim) * t.s, u = t.y + (y0 + rim) * t.s, d = t.y + (y1 - rim) * t.s;
    const seen = r > 0 && l < W && d > 0 && u < H, open = l <= 0 && u <= 0 && r >= W && d >= H;
    const size = clamp(Math.max((r - l) / W, (d - u) / H)), light = smooth((size - 0.05) / 0.3), away = 1 - size;
    p.node.style.visibility = seen ? "" : "hidden";
    if (seen) {
      p.node.style.clipPath = open ? "none" : `inset(${Math.max(0, u)}px ${Math.max(0, W - r)}px ${Math.max(0, H - d)}px ${Math.max(0, l)}px)`;
      p.node.style.opacity = light;
      walk.style.transform = `translate(${((l + r) / 2 - W / 2) * away}px,${((u + d) / 2 - H / 2) * away}px) scale(${mix(0.45, 1, size)})`;
      p.node.style.setProperty("--near", smooth((Math.min((r - l) / W, (d - u) / H) - 0.97) / 0.06)); // words come once it is wide open
    }
    // nothing of the drawing is left on screen
    for (const name in layers) layers[name].style.visibility = open && light === 1 ? "hidden" : "";
    if (pos > p.stop - 2.2 && !walk.poster) { // fetched only by those who get this far
      walk.poster = "assets/frontline/walk.webp";
      walk.src = "assets/frontline/walk.mp4";
      if (!still.matches) walk.preload = "auto";
    }
    const run = seen && light > 0 && !still.matches;
    if (run && walk.paused) walk.play().catch(() => {});
    else if (!run && !walk.paused) walk.pause();
  }

  function setActive(i) {
    const first = active < 0;
    active = i;
    for (const a of document.querySelectorAll(".bar nav a")) {
      if (a.hash === `#${STOPS[i].id}`) a.setAttribute("aria-current", "true");
      else a.removeAttribute("aria-current");
    }
    if (still.matches && !first) view.animate({ opacity: [0, 1] }, 250);
    if (!first) history.replaceState(null, "", i ? `#${STOPS[i].id}` : location.pathname + location.search);
  }

  // ---------- loop: runs only while something moves ----------
  let at = 0, last = 0, raf = 0, trip = null;
  const wake = () => { if (!raf) { last = performance.now(); raf = requestAnimationFrame(tick); } };
  function tick(now) {
    raf = 0;
    const dt = Math.min(64, now - last);
    last = now;
    if (trip) {
      trip.t0 ??= now;
      const t = clamp((now - trip.t0) / trip.ms), e = smooth(t);
      if (t < 1) {
        render({ cam: trip.path.at(e), pos: mix(trip.from, trip.to, e), weight: (i) => (i === trip.to && i === trip.from ? 1 : i === trip.to ? smooth(e * 4 - 3) : i === Math.round(trip.from) ? smooth(1 - e * 4) : 0) });
        raf = requestAnimationFrame(tick);
        return;
      }
      trip = null;
      at = scrollY;
    }
    const gap = scrollY - at;
    at = still.matches || Math.abs(gap) < 0.5 ? scrollY : at + gap * (1 - Math.exp(-dt / 90));
    render(stateAt(at));
    if (at !== scrollY) raf = requestAnimationFrame(tick);
  }

  // menu links fly straight to their stop instead of scrolling past everything between
  function go(i, step = 0) {
    const from = stateAt(at), goal = scrollFor(i, step);
    scrollTo({ top: goal, behavior: "instant" });
    if (still.matches) { at = goal; trip = null; wake(); return; }
    const path = flight(from.cam, stateAt(goal).cam);
    trip = { path, goal, from: from.pos, to: i, ms: clamp(path.S * 420, 700, 2000) };
    wake();
  }
  const stopOf = (hash) => STOPS.findIndex((s) => `#${s.id}` === hash);

  // on phones the links sit behind the Menu button; anything else you do puts them away again
  const bar = document.querySelector(".bar"), toggle = bar.querySelector(".toggle");
  let openedAt = 0;
  function showMenu(on) {
    bar.classList.toggle("open", on);
    toggle.setAttribute("aria-expanded", on);
    openedAt = scrollY;
  }
  const menuOpen = () => bar.classList.contains("open");
  bar.addEventListener("click", (e) => {
    showMenu(!menuOpen() && toggle.contains(e.target));
    const i = stopOf(e.target.closest("a")?.hash);
    if (i < 0) return;
    e.preventDefault();
    go(i);
  });
  // on document: Safari does not focus a button when it is tapped
  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape" || !menuOpen()) return;
    showMenu(false);
    toggle.focus();
  });
  bar.addEventListener("focusout", (e) => { if (e.relatedTarget && !bar.contains(e.relatedTarget)) showMenu(false); });
  addEventListener("scroll", () => { if (menuOpen() && Math.abs(scrollY - openedAt) > 30) showMenu(false); }, { passive: true });
  addEventListener("hashchange", () => { const i = stopOf(location.hash); if (i >= 0 && i !== active) go(i); });
  addEventListener("scroll", () => {
    if (trip && Math.abs(scrollY - trip.goal) > 2) { trip = null; at = scrollY; } // the user took over
    wake();
  }, { passive: true });

  for (const p of panels) {
    if (p.node.dataset.panel === "tobi") continue;
    // from far away a click on a board or the lantern brings you closer instead of opening a tiny link
    p.node.addEventListener("click", (e) => {
      if (active === p.stop && !trip) return;
      e.preventDefault();
      e.stopPropagation();
      go(p.stop);
    }, true);
    p.node.addEventListener("focusin", (e) => {
      if (!e.target.matches(":focus-visible")) return;
      const step = tall && STOPS[p.stop].steps ? [...p.node.children].indexOf(e.target.closest("li")) : 0;
      if (active !== p.stop || step || ends[p.stop].x !== stops[p.stop].x) go(p.stop, step);
    });
  }

  // ---------- Tobi talks ----------
  const bubble = $("bubble");
  let quip = Math.floor(Math.random() * QUIPS.length), hush;
  function speak() {
    bubble.textContent = QUIPS[quip++ % QUIPS.length];
    bubble.classList.add("on");
    clearTimeout(hush);
    hush = setTimeout(() => bubble.classList.remove("on"), 4000);
  }
  view.querySelector('[data-panel="tobi"]').addEventListener("click", speak);

  // ---------- start ----------
  // phones fire resize when the address bar slides away; the stage uses svh, so only real changes matter
  new ResizeObserver(() => { if (view.clientWidth !== W || view.clientHeight !== H) layout(); }).observe(view);
  still.addEventListener("change", wake);
  layout();
  const start = stopOf(location.hash);
  if (start > 0) { scrollTo({ top: scrollFor(start), behavior: "instant" }); at = scrollY; }
  render(stateAt(at));
})();
