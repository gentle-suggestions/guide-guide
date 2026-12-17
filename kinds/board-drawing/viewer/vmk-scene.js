// <vmk-scene> -- a VMK scene in a web page. One script tag, one element:
//
//   <script src="https://.../vmk/vmk-scene.js"></script>
//   <vmk-scene src="models/board.vmk/scene.vmk" height="420px"></vmk-scene>
//
// The element is the HOST (ideas/apps.md): it owns the DOM, the file and the
// gestures, and drives the viewer app (apps/viewer) through its vmkv_*
// exports. The engine never sees a DOM event.
//
// Attributes
//   src          the scene file. A .vmk bundle is a directory: point at its
//                scene.vmk (or a legacy flat .vmk)
//   poster       a still shown until the scene is live. Default: scene.png
//                beside the scene (scripts/posters.sh writes them)
//   poster-opaque  the same still with the paper opaque; shown instead of
//                `poster` when the element is not transparent, so a paper
//                toggle never shows the wrong kind of still
//   activate     when to go live: visible (default) | tap | never. visible
//                fires ONCE, the first time it scrolls into view; a tap (a
//                click on a desktop) wakes either kind, including one the
//                pool retired. No hover: a phone has none, and a mouse
//                across a grid would churn the pool
//   height       the frame's CSS height (default: 16:9 of the width, or the
//                --vmk-aspect custom property); width is the element's
//   caption      a line under the frame, rendered by the element (part
//                "caption", so a page styles it like its figcaptions)
//   alt          alt text, on the poster image
//   transparent  the page shows through the paper (live, engine-side alpha)
//   spin         turns per second while live and untouched (a slow turntable)
//   boil         seconds between redraws of the pen (wiggle's boil; 0.06 to 2).
//                Absent or 0: the pen holds still, and an untouched scene
//                draws nothing
//   pen-amp      the wobble's amplitude in px, over the file's own
//   pen-freq     the wobble's frequency in waves per 100 px, over the file's
//   pen-width    the stroke's width in px, over the file's
//   fps          the most frames a second it draws (default 30; 0 = every
//                frame the browser offers). At rest it draws none either way
//   turns        drag-orbit rate: full turns per viewport height (default 1)
//   debug        show the engine's sizes and drawn-frame counter
//
// The orbit point. Every orbit turns about one point fixed in the scene: the
// model's centre to start. Pan and zoom leave it where it is, so it may sit
// off-centre. A double tap or double click puts it on the surface there, or
// back on the model's centre off the model. Each orbit is a turntable:
// sideways turns about the world's up axis, up-down changes elevation,
// stopped short of straight up and down, no roll.
//
// EVENT `vmk-pivot` (bubbles, composed, cancelable), fired when the point is
// set and on each frame after while the mark shows (about 0.9 s), then once
// more with `end`. detail: { x, y } the point in the frame's own px, { clientX,
// clientY } the same in the window's (scroll and CSS transforms applied),
// `set` true on the first, `end` true on the last. A listener that calls
// preventDefault() on the first draws the mark itself; otherwise the element
// draws a small ring in --vmk-ink.
//
// The element WRITES one attribute back: `look=panel`, when the opened file
// is a vmquito document. It shapes the box (4:3, the panel's) and a page can
// style off it. Setting it by hand does nothing but lie about the file.
//
// POOL, least-recently-used. Every element is a poster until engaged;
// VmkScene.maxLive (3) can be live at once. A tap on a live tile only marks
// it most recent -- nothing restarts. Only a NEW boot past the cap retires
// the least recently touched: it snapshots its own canvas into its poster
// and stops. Going back and forth between three frames keeps all three; a
// fourth is what costs the oldest (Chris, 2026-08-27). The idle gate in the
// viewer app means a live-but-untouched instance draws nothing.
//
// Gestures (the desktop grammar, via the input seam)
//   scroll pan / Shift+scroll orbit / Cmd+scroll zoom toward the cursor
//   trackpad pinch: zoom about the cursor
//   one finger or mouse drag: orbit about the orbit point, viewport-relative
//   secondary-button drag (a two-finger click on a trackpad, Ctrl+click) or
//   middle-button drag: pan
//   double tap or double click: put the orbit point there
//   two fingers: pan + zoom about the midpoint, together (orbit_camera_gesture)
//
// UNITS: the engine's wheel unit is one raylib notch; a Mac trackpad reports
// px/10, and a wheel event is the NEGATED finger. WHEEL_SIGN flips it.

(() => {
  const BASE = new URL('.', document.currentScript.src).href;
  const WHEEL = 0.1, WHEEL_SIGN = -1;

  let runtime = null;   // Promise<createVmk>
  function loadRuntime() {
    if (!runtime) runtime = new Promise((res, rej) => {
      if (window.createVmk) return res(window.createVmk);
      const s = document.createElement('script');
      s.src = BASE + 'vmk_viewer.js';
      s.onload = () => res(window.createVmk);
      s.onerror = () => rej(new Error('vmk: runtime failed to load from ' + s.src));
      document.head.appendChild(s);
    });
    return runtime;
  }

  const live = [];   // pool, least recently touched first

  // Emscripten's GLFW shim registers a WINDOW-level, capture-phase keydown
  // listener that preventDefaults Backspace and Tab -- page-wide, for as
  // long as any instance exists. Tap a scene, and Backspace stops working
  // in every text field on the page until a refresh. This listener is
  // registered first (at element definition, before any runtime boots),
  // so in capture order it runs first: those two keys reach the shim only
  // when a viewer canvas is the target. The viewer takes no keys anyway.
  window.addEventListener('keydown', (e) => {
    if (e.key !== 'Backspace' && e.key !== 'Tab') return;
    const t = e.composedPath()[0];
    if (t instanceof HTMLCanvasElement && t.getRootNode()?.host?.tagName === 'VMK-SCENE') return;
    e.stopImmediatePropagation();
  }, true);

  const CSS = `
    :host { display: block; width: 100%; -webkit-user-select: none; user-select: none; }
    /* The finger belongs to the page until the scene is live, and then only
       over the picture. touch-action: none on the whole host made every
       poster and every caption a place a scroll could not start, so a page of
       scenes could hardly be scrolled at all (Chris, 2026-09-13). */
    :host([live]) .frame { touch-action: none; }
    /* iOS sends a click to a plain element only when it looks clickable. */
    :host(:not([live])) .frame { cursor: pointer; }
    .frame { position: relative; width: 100%; aspect-ratio: var(--vmk-aspect, 16 / 9); overflow: hidden; }
    /* A panel document is 320x240 and the viewer draws it centred at a whole
       number scale, transparent outside. In a 16:9 box that is a band of page
       above and below the picture; 4:3 makes the box the picture's shape, so
       the only margin left is the one the whole-number scale rounds off. Set
       from info() after the file opens -- never by the page. */
    :host([look="panel"]) .frame { aspect-ratio: 4 / 3; }
    :host([height]) .frame { aspect-ratio: auto; height: var(--vmk-height); }
    figcaption { display: none; }
    figcaption.has { display: block; }
    canvas, img { position: absolute; inset: 0; width: 100%; height: 100%; display: block; }
    /* The poster gets the size the live picture will land at (set in px by
       panelPoster), centred the way the viewer centres the picture. Not auto
       margins: they cannot centre a poster wider than its frame, and a frame
       narrower than 320px has one -- the poster pinned left while the live
       picture overhung both sides, and the tap slid the scene 7px
       (Chris, 2026-09-14). */
    :host([look="panel"]) img { inset: auto; left: 50%; top: 50%; translate: -50% -50%; }
    /* contain, not cover: the live view is height-fit (the ortho frustum is
       a fixed height, perspective a fixed vertical fov), so a poster shown
       height-fit lands the scene at exactly the live scale and position,
       whatever the box's aspect. cover scaled a 16:9 poster by width in a
       wide box and the tap read as the camera jumping out. */
    img { object-fit: contain; }
    canvas { opacity: 0; transition: opacity .25s ease; }
    :host([live]) canvas { opacity: 1; }
    /* The poster leaves when the fade has ENDED, not when it starts. Hidden at
       once, it left the canvas at opacity 0 over nothing, and the page showed
       through for the first frames of the .25s -- the blink on every tap
       (Chris, 2026-09-13). The delay rides only the way in: retiring drops
       the attribute and this transition with it, so the poster is back at once. */
    :host([live]) img { visibility: hidden; transition: visibility 0s linear .25s; }
    .status { position: absolute; left: 8px; bottom: 6px; font: 11px/1.4 system-ui, sans-serif;
              color: rgba(0,0,0,.55); pointer-events: none; display: none; }
    :host([debug]) .status { display: block; }
    /* the orbit point, when no page marks it (vmk-pivot) */
    .pivot { position: absolute; z-index: 1; width: 8px; height: 8px; margin: -4px 0 0 -4px; border-radius: 50%;
             border: 1.5px solid var(--vmk-ink, #1c1b19); pointer-events: none; display: none; }
  `;

  class VmkScene extends HTMLElement {
    static maxLive = 3;
    static get observedAttributes() { return ['src', 'poster', 'poster-opaque', 'transparent', 'height', 'caption', 'alt', 'boil', 'pen-amp', 'pen-freq', 'pen-width', 'fps']; }

    constructor() {
      super();
      const root = this.attachShadow({ mode: 'open' });
      root.innerHTML = `<style>${CSS}</style><div class="frame" part="frame"><img part="poster" alt=""><canvas part="canvas"></canvas><div class="status"></div><div class="pivot"></div></div><figcaption part="caption"></figcaption>`;
      this.frame = root.querySelector('.frame');
      this.poster = root.querySelector('img');
      this.statusEl = root.querySelector('.status');
      this.pivotEl = root.querySelector('.pivot');
      this.captionEl = root.querySelector('figcaption');
      this.canvas = null;
      this.freshCanvas();
      this.module = null;      // the emscripten Module once live
      this.api = null;
      this.doc = null;         // the open scene's file in the Module's file system
      this.booting = false;
      this.touched = false;    // a user gesture ended the spin
      this.spinRaf = 0;
    }

    // --- lifecycle ---------------------------------------------------------
    connectedCallback() {
      this.applyHeight();
      this.applyCaption();
      this.applyPoster();
      const mode = this.getAttribute('activate') || 'visible';
      if (mode === 'visible') {
        // Once. Re-waking on every scroll-into-view would evict a tile the
        // reader just tapped; after the first time, a tap brings it back.
        this.io = new IntersectionObserver((es) => {
          for (const e of es) if (e.isIntersecting) { this.io.disconnect(); this.activate(); }
        }, { rootMargin: '100px' });
        this.io.observe(this);
      }
      if (mode !== 'never') {
        // A tap or a click, never hover: on a phone the pointer stays where
        // the finger last touched, and every tile that scrolls under that
        // point gets a pointerenter -- a scroll woke tile after tile and
        // evicted the ones just woken.
        // A tap, not a touchstart: with a poster that lets the page scroll,
        // the touch that begins a scroll lands on it too, and would wake
        // every tile the thumb crossed. A click only comes from a tap.
        this.addEventListener('click', () => this.activate());
      }

      this.ro = new ResizeObserver(() => this.resize());
      this.ro.observe(this.frame);
      this.bindGestures();
    }
    disconnectedCallback() {
      this.io?.disconnect(); this.ro?.disconnect();
      this.retire(false);
    }
    attributeChangedCallback(name, _old, val) {
      if (name === 'poster' || name === 'poster-opaque' || name === 'src' || name === 'transparent') this.applyPoster();
      if (name === 'src' && this.api) this.load();
      if (name === 'transparent' && this.api) this.api.transparent(val !== null ? 1 : 0);
      if (name === 'boil' || name === 'pen-amp' || name === 'pen-freq' || name === 'pen-width' || name === 'fps') this.applyPen();
      if (name === 'height') this.applyHeight();
      if (name === 'caption' || name === 'alt') this.applyCaption();
    }

    // A canvas whose WebGL context has been lost -- by retire(), or by iOS
    // dropping it under pressure -- can never get a new one, so a re-woken
    // tile on the same canvas boots onto a dead context. Every boot gets a
    // fresh node; gestures live on the host, so nothing needs rebinding.
    freshCanvas() {
      const c = document.createElement('canvas');
      c.setAttribute('part', 'canvas');
      c.addEventListener('webglcontextlost', (e) => {
        e.preventDefault();
        if (!this.api || c !== this.canvas) return;
        this.retire(false);
        this.say('context lost -- tap to wake');
        this.dispatchEvent(new CustomEvent('vmk-lost'));
      });
      c.addEventListener('contextmenu', (e) => e.preventDefault());
      if (this.canvas) this.canvas.replaceWith(c); else this.frame.querySelector('canvas').replaceWith(c);
      this.canvas = c;
    }

    applyHeight() {
      // The attribute sizes the FRAME; the host grows to frame + caption.
      const h = this.getAttribute('height');
      if (h) this.style.setProperty('--vmk-height', h); else this.style.removeProperty('--vmk-height');
    }
    applyCaption() {
      const c = this.getAttribute('caption') || '';
      this.captionEl.textContent = c;
      this.captionEl.classList.toggle('has', !!c);
      this.poster.alt = this.getAttribute('alt') || c;
    }

    posterUrl() {
      const opaque = !this.hasAttribute('transparent');
      const p = (opaque && this.getAttribute('poster-opaque')) || this.getAttribute('poster');
      if (p) return p;
      const src = this.getAttribute('src') || '';
      return src.replace(/scene\.vmk$/, 'scene.png').replace(/\.vmk$/, '.png');
    }
    applyPoster() {
      const url = this.posterUrl();
      if (url && !this.poster.dataset.snapshot) this.poster.src = url;
    }

    // --- pool --------------------------------------------------------------
    touch() {
      const i = live.indexOf(this);
      if (i >= 0) live.splice(i, 1);
      live.push(this);
    }
    async activate() {
      if (this.api) { this.touch(); return; }
      if (this.booting || !this.getAttribute('src')) return;
      this.booting = true;
      while (live.length >= VmkScene.maxLive) live[0].retire(true);
      this.touch();
      try { await this.boot(); }
      catch (e) { console.error(e); this.say(e.message); const i = live.indexOf(this); if (i >= 0) live.splice(i, 1); }
      this.booting = false;
    }
    // Snapshot the canvas into the poster, then stop. The drawing buffer only
    // survives until the browser composites, so draw and read in one task.
    retire(snapshot) {
      const i = live.indexOf(this);
      if (i >= 0) live.splice(i, 1);
      if (!this.api) return;
      if (snapshot) {
        try { this.api.frameNow(); this.poster.src = this.canvas.toDataURL(); this.poster.dataset.snapshot = '1'; this.panelPoster(); }
        catch (e) { /* keep the original poster */ }
      }
      this.stopSpin();
      this.removeAttribute('live');
      try { this.api.stop(); } catch (e) {}
      try {
        const gl = this.canvas.getContext('webgl') || this.canvas.getContext('webgl2');
        if (gl && !gl.isContextLost()) gl.getExtension('WEBGL_lose_context')?.loseContext();
      } catch (e) {}
      this.api = null; this.module = null; this.doc = null;
      this.freshCanvas();
    }

    // --- boot --------------------------------------------------------------
    async boot() {
      const createVmk = await loadRuntime();
      const M = await createVmk({
        canvas: this.canvas,
        locateFile: (f) => BASE + f,
        print: () => {}, printErr: (s) => { if (/^(VMK|viewer|cam)/.test(s)) console.log('[vmk]', s); },
      });
      this.module = M;
      const w = (n, ret, args) => M.cwrap(n, ret, args);
      this.api = {
        pointer: w('vmkv_pointer', null, ['number', 'number']),
        pan:     w('vmkv_pan', null, ['number', 'number']),
        orbit:   w('vmkv_orbit', null, ['number', 'number']),
        orbitPx: w('vmkv_orbit_px', null, ['number', 'number', 'number']),
        zoom:    w('vmkv_zoom', null, ['number']),
        gesture: w('vmkv_gesture', null, ['number', 'number', 'number', 'number', 'number']),
        resize:  w('vmkv_resize', null, ['number', 'number']),
        open:    w('vmkv_open', 'number', ['string']),
        toggleWire: w('vmkv_toggle_wire', null, []),
        transparent: w('vmkv_set_transparent', null, ['number']),
        pen:     w('vmkv_set_pen', null, ['number', 'number']),
        penWidth: w('vmkv_set_pen_width', null, ['number']),
        fps:     w('vmkv_set_fps', null, ['number']),
        setPivot: w('vmkv_set_pivot', null, ['number', 'number']),
        pivotPx: w('vmkv_pivot_px', 'string', []),
        boil:    w('vmkv_set_boil', null, ['number']),
        info:    w('vmkv_info', 'string', []),
        frameNow: w('vmkv_frame_now', null, []),
        stop:    w('vmkv_stop', null, []),
      };
      if (this.hasAttribute('transparent')) this.api.transparent(1);
      this.applyPen();
      this.resize();
      await this.load();
      if (this.hasAttribute('debug')) this.debugTimer = setInterval(() => this.say(this.api?.info() || ''), 500);
    }
    async load() {
      const src = this.getAttribute('src');
      this.say('fetching…');
      const r = await fetch(src);
      if (!r.ok) throw new Error(`vmk: ${r.status} fetching ${src}`);
      const text = await r.text();
      const dir = '/doc' + (++VmkScene.seq);
      this.module.FS.mkdir(dir);
      const path = dir + '/' + (src.split('/').filter(Boolean).pop() || 'scene.vmk');
      this.module.FS.writeFile(path, text);
      if (!this.api.open(path)) throw new Error('vmk: could not open ' + src);
      // The scene before this one: its text is megabytes, and a page that
      // loads again (a Reset button, a new src) would keep every copy.
      if (this.doc) { try { this.module.FS.unlink(this.doc.path); this.module.FS.rmdir(this.doc.dir); } catch (e) {} }
      this.doc = { dir, path };
      // Which LOOK the viewer picked is the file's business (an `origin
      // vmquito` line), and only info() knows. It reflects onto the host as
      // an attribute so CSS can give the box the picture's shape. Cleared
      // for a Mac file: the same element can open one next.
      if (/look=panel/.test(this.api.info() || '')) this.setAttribute('look', 'panel');
      else this.removeAttribute('look');
      this.panelPoster();
      this.resize();       // the box just changed shape
      this.say('');
      // Let the ink converge before the poster lifts (a few settle frames).
      setTimeout(() => { this.setAttribute('live', ''); this.startSpin(); }, 120);
      this.dispatchEvent(new CustomEvent('vmk-live'));
    }
    // The pen's attributes, pushed whole: a missing one is -1, "the file's".
    applyPen() {
      if (!this.api) return;
      const num = (a) => { const v = parseFloat(this.getAttribute(a)); return Number.isFinite(v) ? v : -1; };
      this.api.pen(num('pen-amp'), num('pen-freq'));
      this.api.penWidth(num('pen-width'));
      if (this.hasAttribute('fps')) this.api.fps(Math.max(0, num('fps')));
      this.api.boil(Math.max(0, num('boil')));
    }
    resize() {
      this.panelPoster();
      if (this.api) this.api.resize(this.frame.clientWidth | 0, this.frame.clientHeight | 0);
    }

    // The panel look draws 320x240 at the largest whole-number scale that
    // fits, centred (apps/viewer panel_draw). The poster is the same picture,
    // so it takes the same rectangle: stretched to the frame it would be up to
    // one panel-width bigger than the live view and the tap would read as the
    // camera jumping in.
    // A retired instance's poster is a snapshot of the whole CANVAS, margins
    // and all, so that one covers the frame like any other image.
    panelPoster() {
      if (this.getAttribute('look') !== 'panel' || this.poster.dataset.snapshot) {
        this.poster.style.width = ''; this.poster.style.height = '';
        return;
      }
      const s = Math.max(1, Math.min((this.frame.clientWidth | 0) / 320,
                                     (this.frame.clientHeight | 0) / 240) | 0);
      this.poster.style.width = (320 * s) + 'px';
      this.poster.style.height = (240 * s) + 'px';
    }
    say(s) { this.statusEl.textContent = s; }

    // The orbit point moved: the engine sets it on its next frame, so the mark
    // follows the engine's own answer (vmkv_pivot_px) while the view glides,
    // as vmk-pivot events, then goes. A page that takes the first one draws
    // the mark; else the ring here does.
    showPivot() {
      const until = performance.now() + 900, ring = this.pivotEl;
      let frames = 0, first = true, own = true, last = null;
      const say = (end) => {
        const r = this.frame.getBoundingClientRect(), k = this.frame.clientWidth ? r.width / this.frame.clientWidth : 1;
        const e = new CustomEvent('vmk-pivot', { bubbles: true, composed: true, cancelable: true,
          detail: { x: last[0], y: last[1], clientX: r.left + last[0] * k, clientY: r.top + last[1] * k, set: first, end } });
        this.dispatchEvent(e);
        if (first && e.defaultPrevented) own = false;
        first = false;
        ring.style.display = own && !end ? 'block' : 'none';
        ring.style.left = last[0] + 'px'; ring.style.top = last[1] + 'px';
      };
      cancelAnimationFrame(this.pivotRaf);
      const step = (now) => {
        if (!this.api) return;
        if (++frames > 2) {
          const xy = (this.api.pivotPx() || '').split(' ').map(Number);
          if (xy.length === 2 && xy.every(Number.isFinite)) { last = xy; say(false); }
        }
        if (now < until) this.pivotRaf = requestAnimationFrame(step);
        else if (last) say(true);
      };
      this.pivotRaf = requestAnimationFrame(step);
    }

    // --- spin: a slow turntable until the first touch --------------------
    startSpin() {
      const tps = parseFloat(this.getAttribute('spin') || '0');
      if (!(tps > 0) || this.touched) return;
      let last = performance.now();
      const step = (now) => {
        if (!this.api || this.touched) return;
        const dt = (now - last) / 1000; last = now;
        // orbitPx with turns=1: a viewport height of drag is one turn
        this.api.orbitPx(tps * this.frame.clientHeight * dt, 0, 1);
        this.spinRaf = requestAnimationFrame(step);
      };
      this.spinRaf = requestAnimationFrame(step);
    }
    stopSpin() { if (this.spinRaf) cancelAnimationFrame(this.spinRaf); this.spinRaf = 0; }
    userTouched() { this.touched = true; this.stopSpin(); if (this.api) this.touch(); }

    // --- gestures ----------------------------------------------------------
    bindGestures() {
      // The frame: the canvas is swapped on every boot, the frame is not. Not
      // the host, which holds the caption too -- a drag that starts on a
      // caption is a scroll of the page, not an orbit.
      const c = this.frame;
      const turns = () => parseFloat(this.getAttribute('turns') || '1');
      // Frame px, the space vmkv_resize told the engine about. Client rects are
      // screen px, and a page that scales the element (a CSS transform, as the
      // grid plate does to fit a phone) makes the two differ: unscaled, every
      // pinch anchored toward the frame's top-left corner (Chris, 2026-09-15).
      const scale = () => { const r = this.frame.getBoundingClientRect(); return r.width > 0 ? this.frame.clientWidth / r.width : 1; };
      const rel = (x, y) => { const r = this.frame.getBoundingClientRect(), k = r.width > 0 ? this.frame.clientWidth / r.width : 1;
                              return [(x - r.left) * k, (y - r.top) * k]; };

      // A double tap or double click puts the orbit point there.
      const setPoint = (px, py) => { this.api.setPivot(px, py); this.api.pointer(px, py); this.showPivot(); };
      c.addEventListener('dblclick', (e) => {
        if (!this.api) return;
        e.preventDefault(); setPoint(...rel(e.clientX, e.clientY));
      });
      let lastTap = null;   // [time, x, y] of the last one-finger touch down

      c.addEventListener('wheel', (e) => {
        if (!this.api) return;
        e.preventDefault(); this.userTouched();
        const [px, py] = rel(e.clientX, e.clientY);
        this.api.pointer(px, py);
        const k = (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? 400 : 1);
        const dx = WHEEL_SIGN * e.deltaX * k, dy = WHEEL_SIGN * e.deltaY * k;
        if (e.ctrlKey && !e.metaKey) this.api.gesture(0, 0, Math.exp(-e.deltaY * 0.01), px, py);   // trackpad pinch
        else if (e.metaKey || e.ctrlKey) this.api.zoom(dy * WHEEL);
        else if (e.shiftKey) this.api.orbit(dx * WHEEL, dy * WHEEL);
        else this.api.pan(dx * WHEEL, dy * WHEEL);
      }, { passive: false });

      // Safari's pinch: gesturechange carries an absolute scale since
      // gesturestart. iOS sends these ALONGSIDE the touch events for the same
      // two fingers, and without clientX -- handled too, a pinch zoomed twice,
      // half of it about NaN. The touch path owns any pinch that has touches;
      // this one is a desktop Safari trackpad's.
      const touches = new Map();
      let gScale = 1, gAt = [0, 0];
      c.addEventListener('gesturestart', (e) => { e.preventDefault(); gScale = 1; gAt = rel(e.clientX, e.clientY); });
      c.addEventListener('gesturechange', (e) => {
        e.preventDefault(); if (!this.api || touches.size || !Number.isFinite(e.clientX)) return;
        this.api.gesture(0, 0, e.scale / gScale, gAt[0], gAt[1]); gScale = e.scale;
      });
      c.addEventListener('gestureend', (e) => e.preventDefault());

      // Touch: one finger orbits; two fingers are one gesture, pan + scale
      // about the midpoint, every event, together. PINCH softens the spread
      // ratio: 0.75 is a quarter less zoom for the same fingers (Chris,
      // 2026-09-15: "zoom sensitivity is also too high").
      const PINCH = 0.75;
      let mid = null, dist = 0;
      const spread = () => {
        const p = [...touches.values()];
        return [[(p[0][0] + p[1][0]) / 2, (p[0][1] + p[1][1]) / 2], Math.hypot(p[0][0] - p[1][0], p[0][1] - p[1][1])];
      };
      const twoBegin = () => { if (touches.size === 2) [mid, dist] = spread(); else mid = null; };
      c.addEventListener('touchstart', (e) => {
        if (!this.api) return;
        e.preventDefault(); this.userTouched();
        for (const t of e.changedTouches) touches.set(t.identifier, rel(t.clientX, t.clientY));
        // A second tap within 300 ms and 30 px of the first is a double tap:
        // it sets the point, and that finger does not orbit.
        if (e.touches.length === 1) {
          const t = e.changedTouches[0], p = touches.get(t.identifier);
          if (lastTap && e.timeStamp - lastTap[0] < 300 && Math.hypot(p[0] - lastTap[1], p[1] - lastTap[2]) < 30) {
            setPoint(p[0], p[1]); lastTap = null; touches.delete(t.identifier); return;
          }
          lastTap = [e.timeStamp, p[0], p[1]];
        } else lastTap = null;
        twoBegin();
      }, { passive: false });
      c.addEventListener('touchmove', (e) => {
        if (!this.api) return;
        e.preventDefault();
        if (touches.size === 1) {
          const t = e.changedTouches[0];
          const prev = touches.get(t.identifier); if (!prev) return;
          const cur = rel(t.clientX, t.clientY);
          this.api.pointer(cur[0], cur[1]);
          this.api.orbitPx(cur[0] - prev[0], cur[1] - prev[1], turns());
          touches.set(t.identifier, cur);
        } else if (touches.size >= 2 && mid) {
          for (const t of e.changedTouches) if (touches.has(t.identifier)) touches.set(t.identifier, rel(t.clientX, t.clientY));
          const [m, d] = spread();
          this.api.pointer(m[0], m[1]);
          this.api.gesture(m[0] - mid[0], m[1] - mid[1], (dist > 0 && d > 0) ? Math.pow(d / dist, PINCH) : 1, m[0], m[1]);
          mid = m; dist = d;
        }
      }, { passive: false });
      const touchEnd = (e) => { for (const t of e.changedTouches) touches.delete(t.identifier); twoBegin(); };
      c.addEventListener('touchend', touchEnd);
      c.addEventListener('touchcancel', touchEnd);

      // Mouse drag orbits. A drag with the secondary button (a two-finger click
      // on a trackpad, or Ctrl+click) or the middle button pans: the same step
      // two fingers make on a touch screen, with no zoom.
      let drag = null, panning = false;
      c.addEventListener('mousedown', (e) => {
        if (e.button > 2 || !this.api) return;
        panning = e.button !== 0 || e.ctrlKey;
        if (e.button === 1) e.preventDefault();   // no autoscroll
        drag = [e.clientX, e.clientY]; this.userTouched();
      });
      window.addEventListener('mousemove', (e) => {
        if (!this.api) return;
        const [px, py] = rel(e.clientX, e.clientY);
        this.api.pointer(px, py);
        if (!drag) return;
        const k = scale(), dx = (e.clientX - drag[0]) * k, dy = (e.clientY - drag[1]) * k;
        if (panning) this.api.gesture(dx, dy, 1, px, py); else this.api.orbitPx(dx, dy, turns());
        drag = [e.clientX, e.clientY];
      });
      window.addEventListener('mouseup', () => { drag = null; });
    }
  }
  VmkScene.seq = 0;
  customElements.define('vmk-scene', VmkScene);
  window.VmkScene = VmkScene;
})();
