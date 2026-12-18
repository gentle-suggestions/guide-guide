/* paper.js: the two drawn things in the paper-and-marker look.

   Paper   any element with class "paper" gets a cut sheet behind its content. The sheet is a small
           2.5D model (mesh, relax, render below): a mesh of facets with heights, lit from one
           light. It is drawn as flat vector fills: the sheet, the shadow it throws on the ground,
           and up to three passes of one faint black over the facets turned from the light.
           Where the paper lies on the ground it has no shadow. A faint tiled pulp texture sits on it.
           data-shape="circle|blob|star|burst|arrow|bubble" cuts that outline instead of a
           rectangle; Paper.shapes takes more.
           An SVG shape with class "paper" (a <path> with curves, a <circle>, a <polyline>) is cut
           from paper too: filled, or with fill="none" a strip as wide as its stroke, with the
           ends stroke-linecap asks for (butt, round, square). Paper.path() makes one in script.
           The element's content is printed on the sheet and bends with it (print below); it
           belongs in child elements, not bare text.
           Paper.reseed(el) cuts one sheet again, differently: a <button class="paper"> that
           changes what it says in its click handler and then calls it is a paper button.
           Paper.draw(el) draws one sheet again as it is, after its content changed.
           Paper.cut() draws the same paper in any shape that lies between two lines, into an
           SVG group: the area under a graph, or a strip along it (Paper.band()).
   Marker  Paper.line() turns a polyline into a wobbling marker stroke; class "rule" is a ruled
           line across its box. Inside a .boil element a stroke is redrawn every frame of the boil.
   Board   <svg class="board" data-labels='...'> is a picture of a board drawn by VMK (board_vmk.py
           --fig writes it); its labels are drawn here in marker, each led to its parts.
   Phone   a board is recorded twice, the second time for a phone (board_vmk.py --width 358), so its
           pen is as wide on a phone as in the column. Class "wide-only" is shown above 640 px,
           "phone-only" at 640 px and below; <vmk-scene data-poster-phone="..."> names the poster
           a phone starts from.
   Pivot   a live board (<vmk-scene>) marks the point it turns round with a small paper circle,
           --pivot across, cut again each time the point is set (the vmk-pivot event).
   Layers  <button class="paper" data-layer="board/NAME.F.Cu.vmk.txt"> lays that scene over a live
           board and takes it off again (board_vmk.py scene writes a board's copper layers so). The
           board is the <vmk-scene> named by data-scene, an id, or else the one in the button's
           section, or the page's first. A button that starts with aria-pressed="true" starts on.
           Off, the button's lettering is grey; on, it is ink on the layer's own colour. The view
           stays where the reader left it.
   Picks   <button class="paper" data-pick="3"> paints material 3 of a live board's scene (several:
           "3 4") in the button's --pick colour, or salmon, and a second press puts it back: a board
           painted by board_vmk.py with one palette name a group of parts has a material a group,
           numbered from 2 in the order the names were first painted (1 is the board). One pick is
           on at a time on a board; the button wears the colour while it is on. Layers stay as they are.

   The numbers come from CSS custom properties on the element or anything above it:
     --wiggle   0..1   how unsteady the cut and the strokes are (the same number the type uses)
     --freq     1..8.5 how short the strokes' waves are, as a multiple of a stroke's own long
                       wave; 6.5 matches the type, whose frequency is baked into the font
     --crumple  0..1   how far the facets lift
     --facet    0.5..2 size of the facets, as a multiple of the usual
     --rest     0..0.9 the share of the sheet that lies on the ground
     --throw    0..3   shadow length per unit of lift; the lower the light, the stronger the tones
     --light    deg    the way the shadow falls; 0 is right, 90 is down
     --lean     0..1.5 how far a lifted point of the sheet slides toward the light on screen
     --tilt     0..4   the same for what is printed on the sheet: how far it bends at the folds.
                       It moves the print only, not the sheet
     --seed     int    which sheet; leave it out and each paper gets its own
   --paper (colour), --shadow (the ground shadow's opacity), --shade (one tone pass on the paper)
   and --pulp (texture strength) are plain
   CSS and need no redraw. Nothing here runs per frame except the boil, which swaps a path's d. */
(function () {
  'use strict';
  var NS = 'http://www.w3.org/2000/svg';

  // ---- noise, from the Wiggle app
  function hash32(a, b, c) {
    var h = Math.imul(a, 374761393) + Math.imul(b, 668265263) + Math.imul(c, 2246822519);
    h = Math.imul(h ^ (h >>> 13), 1274126177);
    return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
  }
  function ring(P, s0, s1, s2) {
    var v = new Float32Array(P);
    for (var i = 0; i < P; i++) v[i] = hash32(s0, s1, s2 * 7919 + i) * 2 - 1;
    return v;
  }
  function sampleRing(v, t) {
    var P = v.length, x = t * P, i = Math.floor(x), f = x - i, e = f * f * (3 - 2 * f);
    return v[((i % P) + P) % P] * (1 - e) + v[(((i + 1) % P) + P) % P] * e;
  }
  function num(el, name, d) {
    var v = parseFloat(getComputedStyle(el).getPropertyValue(name));
    return isFinite(v) ? v : d;
  }
  function f2(n) { return Math.round(n * 100) / 100; }
  function poly(pts) {
    if (pts.length < 3) return '';
    var d = 'M' + f2(pts[0][0]) + ' ' + f2(pts[0][1]);
    for (var i = 1; i < pts.length; i++) d += 'L' + f2(pts[i][0]) + ' ' + f2(pts[i][1]);
    return d + 'Z';
  }

  // ---- marker stroke: even points, pushed along the normal, quadratics through the midpoints
  function line(pts, o) {
    o = o || {};
    var closed = !!o.closed, amp = o.amp || 0, wave = o.wave || 46, seed = o.seed | 0, frame = o.frame | 0;
    var n = pts.length, segs = closed ? n : n - 1, L = [], total = 0, i, k;
    for (i = 0; i < segs; i++) {
      var a = pts[i], b = pts[(i + 1) % n], l = Math.hypot(b[0] - a[0], b[1] - a[1]);
      L.push(l); total += l;
    }
    if (!(total > 0)) return '';
    var m = Math.max(closed ? 8 : 3, Math.round(total / (o.spacing || 6)));
    var step = closed ? total / m : total / (m - 1), out = [], carried = 0;
    for (i = 0, k = 0; k < m; k++) {
      var want = Math.min(step * k, total);
      while (i < segs - 1 && carried + L[i] < want) { carried += L[i]; i++; }
      var t = L[i] > 0 ? Math.min(1, (want - carried) / L[i]) : 0, p = pts[i], q = pts[(i + 1) % n];
      out.push([p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t]);
    }
    if (amp > 0) {
      var P1 = closed ? Math.max(3, Math.round(total / wave)) : Math.ceil(total / wave) + 2;
      var span = closed ? total : P1 * wave;
      var v1 = ring(P1, seed, frame + 1, 1), v2 = ring(P1 * 2, seed + 9187, frame + 1, 1);
      var src = out.map(function (p) { return [p[0], p[1]]; });
      for (k = 0; k < m; k++) {
        var pa = src[closed ? (k - 1 + m) % m : Math.max(0, k - 1)], pb = src[closed ? (k + 1) % m : Math.min(m - 1, k + 1)];
        var dx = pb[0] - pa[0], dy = pb[1] - pa[1], ln = Math.hypot(dx, dy) || 1, tt = (step * k) / span;
        var d = (sampleRing(v1, tt) * 0.72 + sampleRing(v2, tt) * 0.28) * amp;
        out[k][0] += -dy / ln * d; out[k][1] += dx / ln * d;
      }
    }
    var s, r;
    if (closed) {
      s = 'M' + f2((out[m - 1][0] + out[0][0]) / 2) + ' ' + f2((out[m - 1][1] + out[0][1]) / 2);
      for (k = 0; k < m; k++) { p = out[k]; r = out[(k + 1) % m]; s += 'Q' + f2(p[0]) + ' ' + f2(p[1]) + ' ' + f2((p[0] + r[0]) / 2) + ' ' + f2((p[1] + r[1]) / 2); }
      return s + 'Z';
    }
    s = 'M' + f2(out[0][0]) + ' ' + f2(out[0][1]);
    for (k = 1; k < m - 1; k++) { p = out[k]; r = out[k + 1]; s += 'Q' + f2(p[0]) + ' ' + f2(p[1]) + ' ' + f2((p[0] + r[0]) / 2) + ' ' + f2((p[1] + r[1]) / 2); }
    return s + 'L' + f2(out[m - 1][0]) + ' ' + f2(out[m - 1][1]);
  }

  // ---- the sheet: a small 2.5D model
  /* A sheet is a triangle mesh. Each vertex has a place on the flat paper and a height off the
     ground; a share of them (--rest) lie on the ground. Lifting a vertex does not stretch the
     paper: relax() pulls the mesh in until every edge is its flat length again, which is what
     makes the outline go slightly out of true. Each facet is then lit from one light: its tone
     is zero to three passes of the same faint black, and the shadow is every facet thrown onto
     the ground along the light, so it shows only where the paper is off the ground. */
  function field2(x, y, seed, wave) {
    var gx = x / wave, gy = y / wave, ix = Math.floor(gx), iy = Math.floor(gy), fx = gx - ix, fy = gy - iy;
    var ex = fx * fx * (3 - 2 * fx), ey = fy * fy * (3 - 2 * fy);
    function v(i, j) { return hash32(seed, 501, (i & 0xffff) * 65536 + (j & 0xffff)) * 2 - 1; }
    return (v(ix, iy) * (1 - ex) + v(ix + 1, iy) * ex) * (1 - ey) + (v(ix, iy + 1) * (1 - ex) + v(ix + 1, iy + 1) * ex) * ey;
  }

  function mesh(W, H, p, rails) {
    var S = p.seed | 0, c = p.crumple, w = p.wiggle, i, j, k;
    function R(a, b) { return hash32(S, a, b || 0); }
    // facets: rows of points, every other row shifted half a step, all of them nudged
    var s = Math.max(34, Math.min(110, Math.min(W, H) / 2.4)) * (1.2 - 0.5 * c) * p.facet;
    var nr = Math.max(1, Math.round(H / (s * 0.87))), nc = Math.max(1, Math.round(W / s)), dx = W / nc, dy = H / nr;
    var V = [], rows = [], cut = 0.5 + 2.2 * w, cj = 1 + 4 * w;
    // a sheet that is not a rectangle lies between two rails: u runs along them, v across
    function place(u, v) {
      if (!rails) return [u, v];
      var U = rails.U, n = 0;
      while (n < U.length - 2 && U[n + 1] < u) n++;
      var t = Math.max(0, Math.min(1, (u - U[n]) / ((U[n + 1] - U[n]) || 1))), q = v / H, a = rails.top, b = rails.bottom;
      var ax = a[n][0] + (a[n + 1][0] - a[n][0]) * t, ay = a[n][1] + (a[n + 1][1] - a[n][1]) * t;
      var bx = b[n][0] + (b[n + 1][0] - b[n][0]) * t, by = b[n][1] + (b[n + 1][1] - b[n][1]) * t;
      return [ax + (bx - ax) * q, ay + (by - ay) * q];
    }
    for (j = 0; j <= nr; j++) {
      var xs = [];
      if (j % 2 === 0) for (i = 0; i <= nc; i++) xs.push(i * dx);
      else { xs.push(0); for (i = 0; i < nc; i++) xs.push((i + 0.5) * dx); xs.push(W); }
      // the rails' own corners are kept exactly, on the two rows that run along them
      var knots = {};
      if (rails && (j === 0 || j === nr)) {
        var inner = rails.U.slice(1, -1);
        xs = xs.filter(function (x, n, all) { return n === 0 || n === all.length - 1 || !inner.some(function (u) { return Math.abs(u - x) < 0.35 * dx; }); });
        xs = xs.concat(inner).sort(function (a, b) { return a - b; });
        inner.forEach(function (u) { knots[u] = 1; });
      }
      var row = [];
      for (i = 0; i < xs.length; i++) {
        var ex = i === 0 || i === xs.length - 1, ey = j === 0 || j === nr, id = V.length, knot = knots[xs[i]] === 1;
        var u = xs[i] + (ex || knot ? 0 : (R(id, 1) * 2 - 1) * 0.32 * dx), q = place(u, j * dy + (ey ? 0 : (R(id, 2) * 2 - 1) * 0.32 * dy));
        var x = q[0], y = q[1];
        // the cut: corners a little off, the edge between them not quite straight
        if (ex && ey) { if (!rails) { x += (R(id, 3) * 2 - 1) * cj; y += (R(id, 4) * 2 - 1) * cj; } }
        else if (knot) { /* stays where the data put it */ }
        else if (ex) x += (R(id, 3) * 2 - 1) * cut;
        else if (ey) y += (R(id, 4) * 2 - 1) * cut;
        V.push({ x: x, y: y, fx: x, fy: y, u: u, z: 0, edge: ex || ey });
        row.push(id);
      }
      rows.push(row);
    }
    var T = [];
    for (j = 0; j < nr; j++) {
      var A = rows[j], B = rows[j + 1], ia = 0, ib = 0;
      while (ia < A.length - 1 || ib < B.length - 1) {
        if (ib === B.length - 1 || (ia < A.length - 1 && V[A[ia + 1]].u < V[B[ib + 1]].u)) { T.push([A[ia], A[ia + 1], B[ib]]); ia++; }
        else { T.push([A[ia], B[ib + 1], B[ib]]); ib++; }
      }
    }
    var loop = rows[0].slice();
    for (j = 1; j < nr; j++) loop.push(rows[j][rows[j].length - 1]);
    loop = loop.concat(rows[nr].slice().reverse());
    for (j = nr - 1; j >= 1; j--) loop.push(rows[j][0]);

    // heights: slow noise plus a little of each vertex's own, with the lowest share pressed flat
    if (c > 0.01) {
      var hmax = s * (0.05 + 0.22 * c);
      var raw = V.map(function (v, n) { return 0.6 * field2(v.fx, v.fy, S, 2.2 * s) + 0.4 * (R(n, 5) * 2 - 1); });
      var sorted = raw.slice().sort(function (a, b) { return a - b; });
      var floor = sorted[Math.min(sorted.length - 1, Math.floor(p.rest * sorted.length))], span = (sorted[sorted.length - 1] - floor) || 1;
      V.forEach(function (v, n) { v.z = Math.max(0, raw[n] - floor) / span * hmax; });
      // one or two corners curl up
      var corners = [rows[0][0], rows[0][rows[0].length - 1], rows[nr][rows[nr].length - 1], rows[nr][0]];
      var first = Math.floor(R(7, 7) * 4), picks = [first];
      if (R(8, 8) < 0.5) picks.push((first + 1 + Math.floor(R(9, 9) * 3)) % 4);
      picks.forEach(function (ci, n) {
        var q = V[corners[ci]], amt = hmax * (0.5 + 0.7 * R(10 + n, 1)), rad = 1.7 * s;
        V.forEach(function (v) { var d = Math.hypot(v.fx - q.fx, v.fy - q.fy); if (d < rad) { var t = 1 - d / rad; v.z += amt * t * t; } });
      });
    }
    return { V: V, T: T, loop: loop, W: W, H: H };
  }

  // ---- a sheet of any outline
  function inside(q, poly) {
    var c = false;
    for (var i = 0, j = poly.length - 1; i < poly.length; j = i++) {
      var a = poly[i], b = poly[j];
      if ((a[1] > q[1]) !== (b[1] > q[1]) && q[0] < (b[0] - a[0]) * (q[1] - a[1]) / (b[1] - a[1]) + a[0]) c = !c;
    }
    return c;
  }
  function edgeDist(q, poly) {
    var best = Infinity;
    for (var i = 0, j = poly.length - 1; i < poly.length; j = i++) {
      var a = poly[j], b = poly[i], dx = b[0] - a[0], dy = b[1] - a[1], l2 = dx * dx + dy * dy || 1;
      var t = Math.max(0, Math.min(1, ((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / l2));
      best = Math.min(best, Math.hypot(q[0] - a[0] - dx * t, q[1] - a[1] - dy * t));
    }
    return best;
  }
  /* Delaunay triangles of a set of points (Bowyer-Watson; fine for the few dozen a sheet has). */
  function delaunay(P) {
    var n = P.length, x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity, i;
    for (i = 0; i < n; i++) { x0 = Math.min(x0, P[i][0]); y0 = Math.min(y0, P[i][1]); x1 = Math.max(x1, P[i][0]); y1 = Math.max(y1, P[i][1]); }
    var d = Math.max(x1 - x0, y1 - y0) * 20 + 1, mx = (x0 + x1) / 2, my = (y0 + y1) / 2;
    var Q = P.concat([[mx - d, my - d], [mx + d, my - d], [mx, my + d]]);
    function turn(t) { var a = Q[t[0]], b = Q[t[1]], c = Q[t[2]]; return (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1]) > 0 ? t : [t[0], t[2], t[1]]; }
    function inCircle(t, q) {
      var a = Q[t[0]], b = Q[t[1]], c = Q[t[2]], ax = a[0] - q[0], ay = a[1] - q[1], bx = b[0] - q[0], by = b[1] - q[1], cx = c[0] - q[0], cy = c[1] - q[1];
      return (ax * ax + ay * ay) * (bx * cy - cx * by) - (bx * bx + by * by) * (ax * cy - cx * ay) + (cx * cx + cy * cy) * (ax * by - bx * ay) > 0;
    }
    var T = [turn([n, n + 1, n + 2])];
    for (i = 0; i < n; i++) {
      var keep = [], edges = {};
      T.forEach(function (t) {
        if (!inCircle(t, Q[i])) { keep.push(t); return; }
        for (var e = 0; e < 3; e++) { var a = t[e], b = t[(e + 1) % 3], key = a < b ? a + ',' + b : b + ',' + a; edges[key] = edges[key] ? null : [a, b]; }
      });
      for (var key in edges) if (edges[key]) keep.push(turn([edges[key][0], edges[key][1], i]));
      T = keep;
    }
    return T.filter(function (t) { return t[0] < n && t[1] < n && t[2] < n; });
  }

  /* The same sheet for any outline: points along the cut, a loose lattice of points inside, and
     the Delaunay triangles between them. shape is { pts, smooth }: smooth outlines are cut as a
     curve, the rest as straight snips between their corners. */
  function meshPoly(shape, W, H, p) {
    var S = p.seed | 0, c = p.crumple, w = p.wiggle, i, k;
    function R(a, b) { return hash32(S, a, b || 0); }
    var s = Math.max(34, Math.min(110, (shape.size || Math.min(W, H)) / 2.4)) * (1.2 - 0.5 * c) * p.facet;
    var cut = 0.5 + 2.2 * w, cj = (1 + 4 * w) * 0.6, gid = 0;
    var seg = shape.smooth ? 16 : shape.exact ? Math.min(shape.seg || Infinity, 0.75 * s) : 0.75 * s;
    /* A strip (a stroked path) is cut along its centre line: both edges wander together, so the
       width holds, and a narrow strip is level across, so it lifts and bends along its length
       and does not twist. Each edge point carries its place on the centre line (m). */
    var level = shape.size ? Math.max(0, Math.min(1, (1.5 * s - shape.size / 3) / (0.7 * s))) : 0, rings = {};
    function mix(a, b, f) {
      var sb = b.s;
      if (a.closed) { if (sb - a.s > a.len / 2) sb -= a.len; else if (a.s - sb > a.len / 2) sb += a.len; }
      var nx = a.n[0] + (b.n[0] - a.n[0]) * f, ny = a.n[1] + (b.n[1] - a.n[1]) * f, l = Math.hypot(nx, ny) || 1;
      return { c: [a.c[0] + (b.c[0] - a.c[0]) * f, a.c[1] + (b.c[1] - a.c[1]) * f], n: [nx / l, ny / l], s: a.s + (sb - a.s) * f, len: a.len, id: a.id, closed: a.closed };
    }
    // the cut: each loop of the outline, sampled, and moved a little off true
    var loops = (shape.loops || [shape.pts]).map(function (src, li) {
      var n = src.length, B = [], total = 0;
      for (i = 0; i < n; i++) {
        var a = src[i], b = src[(i + 1) % n], L = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, m = Math.max(1, Math.ceil(L / seg)), tip = true;
        if (shape.exact) {   // on a drawn path only a real corner is a corner
          var z = src[(i - 1 + n) % n], ux = a[0] - z[0], uy = a[1] - z[1], vx = b[0] - a[0], vy = b[1] - a[1];
          tip = Math.abs(Math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)) > 0.5;
        }
        for (k = 0; k < m; k++) B.push({ x: a[0] + (b[0] - a[0]) * k / m, y: a[1] + (b[1] - a[1]) * k / m, nx: (b[1] - a[1]) / L, ny: -(b[0] - a[0]) / L, tip: k === 0 && tip, at: total + L * k / m,
          m: a.m && b.m ? mix(a.m, b.m, k / m) : null });
        total += L;
      }
      B.total = total;
      return B;
    });
    /* How far the cut may wander at a point of a drawn outline: under a third of the paper's
       width there, and of the gap beside it, so a hairline stays a hairline and never crosses itself. */
    function room(q, li, j, ux, uy) {
      var best = Infinity;
      loops.forEach(function (B, lj) {
        for (var e = 0, nb = B.length; e < nb; e++) {
          var f = (e + 1) % nb;
          if (lj === li && (e === j || f === j)) continue;
          var a = B[e], b = B[f], ex = b.x - a.x, ey = b.y - a.y, den = ux * ey - uy * ex;
          if (Math.abs(den) < 1e-9) continue;
          var t = ((a.x - q.x) * ey - (a.y - q.y) * ex) / den, u = ((a.x - q.x) * uy - (a.y - q.y) * ux) / den;
          if (u >= 0 && u <= 1 && Math.abs(t) > 0.05 && Math.abs(t) < best) best = Math.abs(t);
        }
      });
      return best;
    }
    loops = loops.map(function (B, li) {
      var nb = B.length, total = B.total, wob = ring(Math.max(3, Math.round((shape.exact ? total : nb * seg) / 70)), S, 71 + li, 1);
      return B.map(function (q, j) {
        var id = gid++, out;
        if (shape.smooth || shape.exact) {
          var pa = B[(j - 1 + nb) % nb], pb = B[(j + 1) % nb], l = Math.hypot(pb.x - pa.x, pb.y - pa.y) || 1, d = sampleRing(wob, shape.exact ? q.at / total : j / nb) * cut * 1.3;
          if (shape.exact && !q.m) { var lim = 0.3 * room(q, li, j, (pb.y - pa.y) / l, -(pb.x - pa.x) / l); d = Math.max(-lim, Math.min(lim, d)); }
          if (q.m) {   // the centre line's wander, and a little of the edge's own
            var cw = rings[q.m.id] || (rings[q.m.id] = ring(Math.max(3, Math.round(q.m.len / 70)), S, 171 + q.m.id, 1)), dc = sampleRing(cw, q.m.s / q.m.len) * cut * 1.3;
            d *= 0.3;
            out = [q.x + q.m.n[0] * dc + (pb.y - pa.y) / l * d, q.y + q.m.n[1] * dc - (pb.x - pa.x) / l * d];
            out.a = [q.m.c[0] + q.m.n[0] * dc, q.m.c[1] + q.m.n[1] * dc];
          } else out = [q.x + (pb.y - pa.y) / l * d, q.y - (pb.x - pa.x) / l * d];
        } else if (q.tip) out = [q.x + (R(id, 3) * 2 - 1) * cj, q.y + (R(id, 4) * 2 - 1) * cj];
        else { var e = (R(id, 3) * 2 - 1) * cut; out = [q.x + q.nx * e, q.y + q.ny * e]; }
        out.tip = q.tip;
        return out;
      });
    });
    var outline = loops.map(function (l) { return l.slice(); });
    function within(q) { var on = false; outline.forEach(function (l) { if (inside(q, l)) on = !on; }); return on; }   // a loop inside a loop is a hole
    function clear(q) { var d = Infinity; outline.forEach(function (l) { d = Math.min(d, edgeDist(q, l)); }); return d; }
    var x0 = 0, y0 = 0, x1 = W, y1 = H;
    if (shape.exact) {
      x0 = y0 = Infinity; x1 = y1 = -Infinity;
      outline.forEach(function (l) { l.forEach(function (q) { x0 = Math.min(x0, q[0]); y0 = Math.min(y0, q[1]); x1 = Math.max(x1, q[0]); y1 = Math.max(y1, q[1]); }); });
    }
    var inner = [], dy = s * 0.87, row = 0;
    for (var y = y0 + dy * 0.5; y < y1; y += dy, row++) for (var x = x0 + (row % 2 ? 0.5 : 0) * s + s * 0.25; x < x1; x += s) {
      var hid = gid + inner.length, q = [x + (R(hid, 1) * 2 - 1) * 0.3 * s, y + (R(hid, 2) * 2 - 1) * 0.3 * dy];
      if (within(q) && clear(q) > 0.42 * s) inner.push(q);
    }
    // triangles; where one would cut across the outline, the outline gets another point and they are made again
    var pts, T, idx, nbnd, tries = 0;
    for (;;) {
      pts = [];
      idx = loops.map(function (l) { return l.map(function (q) { pts.push(q); return pts.length - 1; }); });
      nbnd = pts.length;
      pts = pts.concat(inner);
      T = delaunay(pts);
      if (tries++ >= 8) break;
      var have = {}, added = 0;
      T.forEach(function (t) { for (var e = 0; e < 3; e++) { var a = t[e], b = t[(e + 1) % 3]; have[a < b ? a + ',' + b : b + ',' + a] = 1; } });
      loops = loops.map(function (l, li) {
        var out = [];
        l.forEach(function (q, j) {
          out.push(q);
          var a = idx[li][j], b = idx[li][(j + 1) % l.length], r = l[(j + 1) % l.length];
          if (!have[a < b ? a + ',' + b : b + ',' + a] && Math.hypot(r[0] - q[0], r[1] - q[1]) > 1.5) { var m = [(q[0] + r[0]) / 2, (q[1] + r[1]) / 2]; m.tip = false; if (q.a && r.a) m.a = [(q.a[0] + r.a[0]) / 2, (q.a[1] + r.a[1]) / 2]; out.push(m); added++; }
        });
        return out;
      });
      if (!added) break;
    }
    // ax, ay: where a point's height is read from; on a narrow strip, its place on the centre line
    var V = pts.map(function (q, id) {
      return { x: q[0], y: q[1], fx: q[0], fy: q[1], z: 0, edge: id < nbnd, ax: q.a ? q[0] + (q.a[0] - q[0]) * level : q[0], ay: q.a ? q[1] + (q.a[1] - q[1]) * level : q[1] };
    });
    T = T.filter(function (t) {
      return within([(pts[t[0]][0] + pts[t[1]][0] + pts[t[2]][0]) / 3, (pts[t[0]][1] + pts[t[1]][1] + pts[t[2]][1]) / 3]);
    });
    if (c > 0.01) {
      // heights as on the rectangle, but smooth from point to point: the cut has many points close together
      var hmax = s * (0.05 + 0.22 * c);
      var raw = V.map(function (v) { return 0.6 * field2(v.ax, v.ay, S, 2.2 * s) + 0.4 * field2(v.ax, v.ay, S + 77, 0.9 * s); });
      var sorted = raw.slice().sort(function (a, b) { return a - b; });
      var floor = sorted[Math.min(sorted.length - 1, Math.floor(p.rest * sorted.length))], span = (sorted[sorted.length - 1] - floor) || 1;
      V.forEach(function (v, id) { v.z = Math.max(0, raw[id] - floor) / span * hmax; });
      var tips = [];
      for (i = 0; i < nbnd; i++) if (pts[i].tip) tips.push(i);
      if (!tips.length) for (i = 0; i < nbnd; i++) tips.push(i);
      var picks = [tips[Math.floor(R(7, 7) * tips.length)]];
      if (R(8, 8) < 0.5) picks.push(tips[Math.floor(R(9, 9) * tips.length)]);
      picks.forEach(function (id, k) {
        var q = V[id], amt = hmax * (0.5 + 0.7 * R(10 + k, 1)), rad = 1.7 * s;
        V.forEach(function (v) { var d = Math.hypot(v.ax - q.ax, v.ay - q.ay); if (d < rad) { var t = 1 - d / rad; v.z += amt * t * t; } });
      });
    }
    return { V: V, T: T, loop: idx[0], loops: idx, W: W, H: H };
  }

  // ---- paper from an SVG path
  /* Any SVG shape element with class "paper" is cut from paper: a <path> with curves, a <circle>,
     a <polyline>. With a fill it is the filled shape, holes and all. With fill="none" and a
     stroke it is a strip of paper as wide as stroke-width, with the ends stroke-linecap asks for
     (butt, round, square) and the corners stroke-linejoin asks for. The fill or stroke colour is
     the paper's colour. The browser measures the path; the points are worked in screen pixels, so
     facets and shadow are the same size whatever the viewBox. */
  function simplify(pts, tol) {
    var n = pts.length, keep = new Uint8Array(n), stack = [[0, n - 1]];
    keep[0] = keep[n - 1] = 1;
    while (stack.length) {
      var r = stack.pop(), a = pts[r[0]], b = pts[r[1]], dx = b[0] - a[0], dy = b[1] - a[1], l2 = dx * dx + dy * dy, best = -1, far = tol;
      for (var i = r[0] + 1; i < r[1]; i++) {
        var q = pts[i], t = l2 ? Math.max(0, Math.min(1, ((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / l2)) : 0, d = Math.hypot(q[0] - a[0] - dx * t, q[1] - a[1] - dy * t);
        if (d > far) { far = d; best = i; }
      }
      if (best > 0) { keep[best] = 1; stack.push([r[0], best], [best, r[1]]); }
    }
    return pts.filter(function (q, i) { return keep[i]; });
  }
  function tidy(pts, closed) {   // no two points on top of each other
    var out = [];
    pts.forEach(function (q) { var l = out[out.length - 1]; if (!l || Math.hypot(q[0] - l[0], q[1] - l[1]) > 0.4) out.push(q); });
    if (closed) while (out.length > 1 && Math.hypot(out[0][0] - out[out.length - 1][0], out[0][1] - out[out.length - 1][1]) <= 0.4) out.pop();
    return out;
  }
  function flatten(el, k) {
    var L = el.getTotalLength();
    if (!(L > 0)) return [];
    var step = Math.max(1.5 / k, L / 3000), n = Math.ceil(L / step), subs = [], cur = [], prev = null;
    for (var i = 0; i <= n; i++) {
      var q = el.getPointAtLength(Math.min(L, i * step)), pt = [q.x * k, q.y * k];
      if (prev && Math.hypot(pt[0] - prev[0], pt[1] - prev[1]) > 1.5 * step * k) { subs.push(cur); cur = []; }   // a jump: the next subpath
      cur.push(pt); prev = pt;
    }
    subs.push(cur);
    /* A sharp corner falls between two samples, which would cut it off. Where the line turns
       hard inside one step, the corner is where the run before and the run after meet. */
    subs = subs.map(function (s) {
      var out = [], lim = 1.5 * step * k;
      for (var i = 0; i < s.length; i++) {
        out.push(s[i]);
        if (i < 1 || i > s.length - 3) continue;
        var a = s[i - 1], b = s[i], c = s[i + 1], d = s[i + 2], ux = b[0] - a[0], uy = b[1] - a[1], vx = d[0] - c[0], vy = d[1] - c[1];
        var cr = ux * vy - uy * vx, turn = Math.abs(Math.atan2(cr, ux * vx + uy * vy));
        if (turn < 0.5 || turn > 3 || Math.abs(cr) < 1e-9) continue;
        var t = ((c[0] - b[0]) * vy - (c[1] - b[1]) * vx) / cr, x = [b[0] + ux * t, b[1] + uy * t];
        if (Math.hypot(x[0] - b[0], x[1] - b[1]) < lim && Math.hypot(x[0] - c[0], x[1] - c[1]) < lim) out.push(x);
      }
      return out;
    });
    return subs.filter(function (s) { return s.length > 1; }).map(function (s) {
      var a = s[0], b = s[s.length - 1];
      return { pts: s, closed: s.length > 3 && Math.hypot(a[0] - b[0], a[1] - b[1]) < 1.5 * step * k };
    });
  }
  /* One edge of a stroke: the line's points moved h to the left of the way it runs. */
  function side(pts, h, closed, join) {
    var n = pts.length, out = [], mark = 0;
    function dir(a, b) { var dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1; return [dx / l, dy / l, l]; }
    for (var i = 0; i < n; i++) {
      for (; mark < out.length; mark++) out[mark].m = pts[i - 1].m;
      var p = pts[i], d1 = closed || i > 0 ? dir(pts[(i - 1 + n) % n], p) : null, d2 = closed || i < n - 1 ? dir(p, pts[(i + 1) % n]) : null;
      if (!d1 || !d2) { var d = d1 || d2; out.push([p[0] + d[1] * h, p[1] - d[0] * h]); continue; }
      var ang = Math.atan2(d1[0] * d2[1] - d1[1] * d2[0], d1[0] * d2[0] + d1[1] * d2[1]), half = Math.abs(ang) / 2;
      var n1 = [d1[1], -d1[0]], n2 = [d2[1], -d2[0]];
      if (half < 0.01) { out.push([p[0] + n1[0] * h, p[1] + n1[1] * h]); continue; }
      var bx = n1[0] + n2[0], by = n1[1] + n2[1], bl = Math.hypot(bx, by) || 1;
      bx /= bl; by /= bl;
      if (ang < 0) {   // the inside of the bend: where the two edges meet, held back where the legs are short
        var reach = Math.min(h / Math.cos(half), 0.5 * Math.min(d1[2], d2[2]) / Math.sin(half), 4 * h);
        out.push([p[0] + bx * reach, p[1] + by * reach]);
      } else if (ang > 0.35 && join === 'round') {
        var steps = Math.max(2, Math.ceil(ang * h / 6)), a0 = Math.atan2(n1[1], n1[0]);
        for (var j = 0; j <= steps; j++) out.push([p[0] + Math.cos(a0 + ang * j / steps) * h, p[1] + Math.sin(a0 + ang * j / steps) * h]);
      } else if (ang > 0.35 && (join === 'bevel' || 1 / Math.cos(half) > 4)) {
        out.push([p[0] + n1[0] * h, p[1] + n1[1] * h], [p[0] + n2[0] * h, p[1] + n2[1] * h]);
      } else out.push([p[0] + bx * h / Math.cos(half), p[1] + by * h / Math.cos(half)]);
    }
    for (; mark < out.length; mark++) out[mark].m = pts[n - 1].m;
    return out;
  }
  /* The outline of a stroke of half-width h along a line: one loop, or two for a closed line. */
  function strokeLoops(pts, h, closed, cap, join, id) {
    // each point's place on the centre line: where, which way is left, how far along
    var n = pts.length, at = 0, i;
    function unit(a, b) { var dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1; return [dx / l, dy / l]; }
    var metas = pts.map(function (q, i) {
      var d1 = closed || i > 0 ? unit(pts[(i - 1 + n) % n], q) : null, d2 = closed || i < n - 1 ? unit(q, pts[(i + 1) % n]) : null;
      var nx = (d1 ? d1[1] : 0) + (d2 ? d2[1] : 0), ny = -(d1 ? d1[0] : 0) - (d2 ? d2[0] : 0), l = Math.hypot(nx, ny) || 1;
      var m = { c: q, n: [nx / l, ny / l], s: at, id: id, closed: closed };
      var nxt = pts[(i + 1) % n];
      if (closed || i < n - 1) at += Math.hypot(nxt[0] - q[0], nxt[1] - q[1]);
      return m;
    });
    pts = pts.map(function (q, i) { var c = [q[0], q[1]]; c.m = metas[i]; metas[i].len = at || 1; return c; });
    var back = pts.slice().reverse();
    if (closed) return [side(pts, h, true, join), side(back, h, true, join)];
    function end(p, q) {   // the end at p, coming from q, going round from the left edge to the right
      var dx = p[0] - q[0], dy = p[1] - q[1], l = Math.hypot(dx, dy) || 1, out = [];
      dx /= l; dy /= l;
      if (cap === 'square') out.push([p[0] + (dy + dx) * h, p[1] + (-dx + dy) * h], [p[0] + (-dy + dx) * h, p[1] + (dx + dy) * h]);
      else if (cap === 'round') {
        var steps = Math.max(4, Math.ceil(Math.PI * h / 5));
        for (var j = 1; j < steps; j++) { var a = Math.PI * j / steps; out.push([p[0] + (dy * Math.cos(a) + dx * Math.sin(a)) * h, p[1] + (-dx * Math.cos(a) + dy * Math.sin(a)) * h]); }
      }
      out.forEach(function (c) { c.m = p.m; });
      return out;
    }
    return [side(pts, h, false, join).concat(end(pts[n - 1], pts[n - 2]), side(back, h, false, join), end(pts[0], pts[1]))];
  }
  function shapeOf(el) {
    var m = el.getCTM(), k = m ? Math.sqrt(Math.abs(m.a * m.d - m.b * m.c)) || 1 : 1;
    var cs = getComputedStyle(el), filled = cs.fill !== 'none', sw = (parseFloat(cs.strokeWidth) || 0) * k, loops = [];
    flatten(el, k).forEach(function (sub, id) {
      if (filled) { var q = tidy(simplify(sub.pts, 0.4), true); if (q.length > 2) loops.push(q); return; }
      var line = tidy(simplify(sub.pts, 0.3), sub.closed);
      if (sw > 0 && cs.stroke !== 'none' && line.length > 1) strokeLoops(line, sw / 2, sub.closed && line.length > 2, cs.strokeLinecap, cs.strokeLinejoin, id).forEach(function (l) { l = tidy(l, true); if (l.length > 2) loops.push(l); });
    });
    var x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    loops.forEach(function (l) { l.forEach(function (q) { x0 = Math.min(x0, q[0]); y0 = Math.min(y0, q[1]); x1 = Math.max(x1, q[0]); y1 = Math.max(y1, q[1]); }); });
    return { loops: loops, exact: true, k: k, W: x1 - x0, H: y1 - y0, colour: filled ? cs.fill : cs.stroke,
      seg: filled ? 0 : Math.max(10, 1.6 * sw), size: filled ? 0 : 3 * sw };
  }

  /* Outlines by name, each drawn to fill a W by H box. data-shape on a .paper picks one. */
  function ellipse(W, H, rad) {
    var n = Math.max(16, Math.round(Math.PI * (W + H) / 2 / 15)), out = [];
    for (var i = 0; i < n; i++) { var t = i / n, a = t * Math.PI * 2 - Math.PI / 2, r = rad(t); out.push([W / 2 + Math.cos(a) * W / 2 * r, H / 2 + Math.sin(a) * H / 2 * r]); }
    return out;
  }
  function spikes(W, H, n, inner) {
    var out = [];
    for (var i = 0; i < n * 2; i++) { var a = -Math.PI / 2 + i * Math.PI / n, r = i % 2 ? inner : 1; out.push([W / 2 + Math.cos(a) * W / 2 * r, H / 2 + Math.sin(a) * H / 2 * r]); }
    return out;
  }
  function arc(out, cx, cy, r, a0, a1) { for (var i = 0; i <= 4; i++) { var a = a0 + (a1 - a0) * i / 4; out.push([cx + Math.cos(a) * r, cy + Math.sin(a) * r]); } }
  var shapes = {
    circle: function (W, H) { return { smooth: true, pts: ellipse(W, H, function () { return 1; }) }; },
    blob: function (W, H, seed) {
      var v1 = ring(4, seed, 61, 1), v2 = ring(9, seed, 62, 1);
      return { smooth: true, pts: ellipse(W, H, function (t) { return 0.86 + 0.1 * sampleRing(v1, t) + 0.04 * sampleRing(v2, t); }) };
    },
    star: function (W, H) { return { pts: spikes(W, H, 5, 0.47) }; },
    burst: function (W, H) { return { pts: spikes(W, H, 12, 0.8) }; },
    arrow: function (W, H) {
      var hw = Math.min(0.42 * W, 0.95 * H);
      return { pts: [[0, 0.27 * H], [W - hw, 0.27 * H], [W - hw, 0], [W, 0.5 * H], [W - hw, H], [W - hw, 0.73 * H], [0, 0.73 * H]] };
    },
    bubble: function (W, H) {
      var hb = 0.76 * H, r = Math.min(20, hb / 3), out = [], q = Math.PI / 2;
      arc(out, r, r, r, 2 * q, 3 * q); arc(out, W - r, r, r, 3 * q, 4 * q); arc(out, W - r, hb - r, r, 0, q);
      out.push([0.36 * W, hb], [0.15 * W, H], [0.21 * W, hb]);
      arc(out, r, hb - r, r, q, 2 * q);
      return { pts: out };
    }
  };

  /* Paper does not stretch. Pull the plan view in until each edge, measured in 3D, is as long
     as it was flat. */
  function relax(m) {
    var seen = {}, E = [], V = m.V;
    m.T.forEach(function (t) {
      [[t[0], t[1]], [t[1], t[2]], [t[2], t[0]]].forEach(function (e) {
        var a = Math.min(e[0], e[1]), b = Math.max(e[0], e[1]), key = a + ',' + b;
        if (!seen[key]) { seen[key] = 1; E.push([a, b, Math.hypot(V[b].fx - V[a].fx, V[b].fy - V[a].fy)]); }
      });
    });
    for (var it = 0; it < 8; it++) for (var n = 0; n < E.length; n++) {
      var a = V[E[n][0]], b = V[E[n][1]], dx = b.x - a.x, dy = b.y - a.y, dz = b.z - a.z;
      var l = Math.sqrt(dx * dx + dy * dy + dz * dz) || 1, k = 0.5 * (l - E[n][2]) / l;
      a.x += dx * k; a.y += dy * k; b.x -= dx * k; b.y -= dy * k;
    }
    return m;
  }

  function tri(a, b, c) {   // one orientation, so pieces of one path add up and never cancel
    var ccw = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1]) > 0;
    return 'M' + f2(a[0]) + ' ' + f2(a[1]) + 'L' + f2(ccw ? b[0] : c[0]) + ' ' + f2(ccw ? b[1] : c[1]) + 'L' + f2(ccw ? c[0] : b[0]) + ' ' + f2(ccw ? c[1] : b[1]) + 'Z';
  }

  function render(m, p) {
    var V = m.V, Tx = Math.cos(p.light * Math.PI / 180), Ty = Math.sin(p.light * Math.PI / 180), k = p.throw;
    // each vertex thrown onto the ground; an edge vertex tucks a pixel in under the sheet
    var near = V.map(function () { return [0, 0, 0]; });
    m.T.forEach(function (t) {
      for (var a = 0; a < 3; a++) for (var b = 0; b < 3; b++) if (a !== b) { near[t[a]][0] += V[t[b]].x; near[t[a]][1] += V[t[b]].y; near[t[a]][2]++; }
    });
    var G = V.map(function (v, n) {
      var x = v.x + Tx * k * v.z, y = v.y + Ty * k * v.z;
      if (v.edge && near[n][2]) { var dx = near[n][0] / near[n][2] - v.x, dy = near[n][1] / near[n][2] - v.y, l = Math.hypot(dx, dy) || 1; x += dx / l; y += dy / l; }
      return [x, y];
    });
    // seen a little from the light's side: a lifted point slides toward the light by its height
    var lean = p.lean == null ? p.tilt : p.lean;
    var P = V.map(function (v) { return [v.x - Tx * lean * v.z, v.y - Ty * lean * v.z]; });
    // what is printed slides by its own amount, so its bend can be set apart from the sheet's
    var Q = V.map(function (v) { return [v.x - Tx * p.tilt * v.z, v.y - Ty * p.tilt * v.z]; });
    var shadow = '', tone = ['', '', ''], warp = [];
    m.T.forEach(function (t) {
      var a = V[t[0]], b = V[t[1]], c = V[t[2]];
      shadow += tri(G[t[0]], G[t[1]], G[t[2]]);
      // where this facet's piece of the flat sheet ends up on screen, for whatever is printed on it
      var x0 = a.fx, y0 = a.fy, ax = b.fx - x0, ay = b.fy - y0, bx = c.fx - x0, by = c.fy - y0, fd = ax * by - bx * ay;
      if (Math.abs(fd) > 1e-6) {
        var p0 = Q[t[0]], ux = Q[t[1]][0] - p0[0], uy = Q[t[1]][1] - p0[1], vx = Q[t[2]][0] - p0[0], vy = Q[t[2]][1] - p0[1];
        var ma = (ux * by - vx * ay) / fd, mc = (vx * ax - ux * bx) / fd, mb = (uy * by - vy * ay) / fd, md = (vy * ax - uy * bx) / fd;
        var gx0 = (a.fx + b.fx + c.fx) / 3, gy0 = (a.fy + b.fy + c.fy) / 3;
        var clip = [a, b, c].map(function (q) {   // a hair larger than the facet, so no seam shows through a letter
          var dx = q.fx - gx0, dy = q.fy - gy0, l = Math.hypot(dx, dy) || 1;
          return f2(q.fx + dx / l * 0.7) + 'px ' + f2(q.fy + dy / l * 0.7) + 'px';
        }).join(',');
        warp.push({
          clip: 'polygon(' + clip + ')',
          matrix: 'matrix(' + [ma, mb, mc, md, p0[0] - ma * x0 - mc * y0, p0[1] - mb * x0 - md * y0].map(function (n) { return Math.round(n * 1e5) / 1e5; }).join(',') + ')',
          box: [Math.min(a.fx, b.fx, c.fx), Math.min(a.fy, b.fy, c.fy), Math.max(a.fx, b.fx, c.fx), Math.max(a.fy, b.fy, c.fy)]
        });
      }
      var e1x = b.x - a.x, e1y = b.y - a.y, e2x = c.x - a.x, e2y = c.y - a.y, det = e1x * e2y - e2x * e1y;
      if (Math.abs(det) < 1e-6) return;
      var gx = ((b.z - a.z) * e2y - (c.z - a.z) * e1y) / det, gy = ((c.z - a.z) * e1x - (b.z - a.z) * e2x) / det;
      // brightness against a flat facet: 1 is flat, less is turned from the light
      var r = (1 + k * (gx * Tx + gy * Ty)) / Math.sqrt(1 + gx * gx + gy * gy), d = Math.max(0, 1 - r) * 12;
      var level = d < 0.35 ? 0 : d < 1 ? 1 : d < 1.8 ? 2 : 3;
      for (var n = 0; n < level; n++) tone[n] += tri(P[t[0]], P[t[1]], P[t[2]]);
    });
    var sheet = (m.loops || [m.loop]).map(function (l) { return poly(l.map(function (n) { return P[n]; })); }).join('');
    return { sheet: sheet, shadow: shadow, tone: tone, warp: warp };
  }

  function sheet(W, H, p) { return render(relax(mesh(W, H, p)), p); }

  /* A strip of the given width along a line, as two rails for cut(). */
  function band(pts, width) {
    var top = [], bottom = [], n = pts.length, h = width / 2;
    for (var i = 0; i < n; i++) {
      var a = pts[Math.max(0, i - 1)], b = pts[i], c = pts[Math.min(n - 1, i + 1)];
      var d1x = b[0] - a[0], d1y = b[1] - a[1], d2x = c[0] - b[0], d2y = c[1] - b[1], l1 = Math.hypot(d1x, d1y), l2 = Math.hypot(d2x, d2y);
      if (!l1) { d1x = d2x; d1y = d2y; l1 = l2; }
      if (!l2) { d2x = d1x; d2y = d1y; l2 = l1; }
      var nx = -(d1y / l1 + d2y / l2), ny = d1x / l1 + d2x / l2, ln = Math.hypot(nx, ny) || 1;
      nx /= ln; ny /= ln;
      var m = h / Math.max(0.5, nx * (-d1y / l1) + ny * (d1x / l1));
      top.push([b[0] - nx * m, b[1] - ny * m]); bottom.push([b[0] + nx * m, b[1] + ny * m]);
    }
    return { top: top, bottom: bottom };
  }

  // ---- pulp: one small tile of flecks and fibres, made once
  function pulp() {
    if (document.getElementById('paper-pulp')) return;
    var n = 320, cv = document.createElement('canvas'); cv.width = cv.height = n;
    var g = cv.getContext('2d'), im = g.createImageData(n, n), i, k;
    for (i = 0; i < n * n; i++) {
      var a = Math.pow(hash32(i, 9, 5), 4), dark = hash32(i, 7, 3) < 0.5;
      im.data[i * 4] = dark ? 70 : 255; im.data[i * 4 + 1] = dark ? 52 : 255; im.data[i * 4 + 2] = dark ? 34 : 255;
      im.data[i * 4 + 3] = a * (dark ? 60 : 110);
    }
    g.putImageData(im, 0, 0);
    g.lineCap = 'round';
    for (k = 0; k < 110; k++) {
      var x = hash32(k, 1, 2) * n, y = hash32(k, 2, 2) * n, ang = hash32(k, 3, 2) * Math.PI * 2, len = 6 + hash32(k, 4, 2) * 22;
      var bx = Math.cos(ang) * len, by = Math.sin(ang) * len, kx = -by * 0.25 * (hash32(k, 5, 2) - 0.5), ky = bx * 0.25 * (hash32(k, 5, 2) - 0.5);
      g.strokeStyle = k % 3 ? 'rgba(255,255,255,.2)' : 'rgba(70,52,34,.09)';
      g.lineWidth = 0.8 + hash32(k, 6, 2) * 0.9;
      for (var ox = -n; ox <= n; ox += n) for (var oy = -n; oy <= n; oy += n) {
        g.beginPath(); g.moveTo(x + ox, y + oy); g.quadraticCurveTo(x + ox + bx / 2 + kx, y + oy + by / 2 + ky, x + ox + bx, y + oy + by); g.stroke();
      }
    }
    var svg = document.createElementNS(NS, 'svg');
    svg.setAttribute('width', 0); svg.setAttribute('height', 0); svg.setAttribute('aria-hidden', 'true');
    svg.style.position = 'absolute';
    svg.innerHTML = '<defs><pattern id="paper-pulp" patternUnits="userSpaceOnUse" width="160" height="160"><image href="' + cv.toDataURL('image/png') + '" width="160" height="160"/></pattern></defs>';
    document.body.appendChild(svg);
  }

  // ---- putting them on the page
  var salt = 0, auto = 0, boiling = [], frame = 0;
  function params(el) {
    if (!el.dataset.paperId) el.dataset.paperId = String(++auto);
    // --seed is inherited, so a paper inside a paper adds its own number to it
    var own = num(el, '--seed', 0), nested = el.parentElement && el.parentElement.closest('.paper');
    return {
      seed: (own && !nested ? own : own + el.dataset.paperId * 13) + salt * 101 + (+el.dataset.paperCut || 0) * 977,
      wiggle: num(el, '--wiggle', 0.07), crumple: num(el, '--crumple', 0.03), facet: num(el, '--facet', 0.65) || 1,
      rest: num(el, '--rest', 0.65), throw: num(el, '--throw', 2.05), light: num(el, '--light', 56), tilt: num(el, '--tilt', 1.2), lean: num(el, '--lean', 0.6)
    };
  }
  var ro = null;
  var ART = '<path class="p-shadow"/><path class="p-sheet"/><path class="p-pulp" fill="url(#paper-pulp)"/><path class="p-shade"/><path class="p-shade"/><path class="p-shade"/>';
  function setArt(host, s) {
    var ps = host.children;
    ps[0].setAttribute('d', s.shadow); ps[1].setAttribute('d', s.sheet); ps[2].setAttribute('d', s.sheet);
    for (var n = 0; n < 3; n++) ps[3 + n].setAttribute('d', s.tone[n]);
  }
  function drawPaper(el) {
    var W = el.offsetWidth, H = el.offsetHeight;
    if (!W || !H) return;
    if (ro && !el.dataset.paperSeen) { el.dataset.paperSeen = '1'; ro.observe(el); }   // one added after the page loaded
    var art = el.querySelector(':scope > .paper-art');
    if (!art) {
      art = document.createElementNS(NS, 'svg');
      art.setAttribute('class', 'paper-art'); art.setAttribute('aria-hidden', 'true');
      art.innerHTML = ART;
      el.prepend(art);
    }
    if (art.children.length !== 6) art.innerHTML = ART;   // something else wrote into it
    var p = params(el), shape = shapes[el.dataset.shape];
    var s = shape ? render(relax(meshPoly(shape(W, H, p.seed), W, H, p)), p) : sheet(W, H, p);
    setArt(art, s);
    el.classList.add('is-drawn');
    print(el, art, s.warp);
  }
  function drawShape(el) {
    var svg = el.ownerSVGElement;
    if (!svg || !el.getTotalLength) return;
    if (ro && !svg.dataset.paperSeen) { svg.dataset.paperSeen = '1'; ro.observe(svg); }
    var shape = shapeOf(el);
    if (!shape.loops.length) return;
    var g = el._paperArt;
    if (!g || !g.isConnected) {
      g = document.createElementNS(NS, 'g');
      g.setAttribute('aria-hidden', 'true');
      el.parentNode.insertBefore(g, el);
      el._paperArt = g;
    }
    if (g.children.length !== 6) g.innerHTML = ART;
    g.setAttribute('transform', ((el.getAttribute('transform') || '') + ' scale(' + 1 / shape.k + ')').trim());
    g.style.setProperty('--paper', shape.colour);
    var p = params(el);
    setArt(g, render(relax(meshPoly(shape, shape.W, shape.H, p)), p));
    svg.style.overflow = 'visible';
    el.classList.add('is-drawn');
  }
  function drawOne(el) { if (el instanceof SVGElement) drawShape(el); else drawPaper(el); }
  /* What is printed on the sheet bends with it. Each facet gets its own copy of the content,
     clipped to that facet and moved to where the facet went. The content itself stays in place,
     unseen, for layout, selection and screen readers. A sheet that holds controls stays flat,
     because a copy of a slider cannot be dragged; so does one marked data-flat. */
  function print(el, art, warp) {
    var ink = el.querySelector(':scope > .paper-ink');
    if (el.hasAttribute('data-flat') || el.querySelector('input,button,select,textarea,a[href],video,canvas,iframe')) {
      if (ink) ink.remove();
      el.classList.remove('is-warped');
      return;
    }
    // the copies are pictures: inert, so a copied button takes no focus and no click
    if (!ink) { ink = document.createElement('div'); ink.className = 'paper-ink'; ink.setAttribute('aria-hidden', 'true'); ink.inert = true; art.after(ink); }
    var kids = [].filter.call(el.childNodes, function (n) { return n !== art && n !== ink; });
    var copy = el.cloneNode(false);
    copy.classList.add('paper-copy'); copy.classList.remove('is-warped'); copy.removeAttribute('id'); copy.tabIndex = -1;
    kids.forEach(function (n) { copy.appendChild(n.cloneNode(true)); });
    copy.querySelectorAll('[id]').forEach(function (n) { n.removeAttribute('id'); });
    var er = el.getBoundingClientRect();
    var rects = kids.filter(function (n) { return n.nodeType === 1; }).map(function (n) { var r = n.getBoundingClientRect(); return [r.left - er.left - 3, r.top - er.top - 3, r.right - er.left + 3, r.bottom - er.top + 3]; });
    var frag = document.createDocumentFragment();
    warp.forEach(function (w) {
      if (!rects.some(function (r) { return r[0] < w.box[2] && r[2] > w.box[0] && r[1] < w.box[3] && r[3] > w.box[1]; })) return;
      var facet = document.createElement('div');
      facet.className = 'facet'; facet.style.clipPath = w.clip; facet.style.transform = w.matrix;
      facet.appendChild(copy.cloneNode(true));
      frag.appendChild(facet);
    });
    ink.replaceChildren(frag);
    el.classList.add('is-warped');
  }
  /* Paper in any shape that lies between two rails, drawn into an SVG <g>: rails.top and
     rails.bottom are polylines with the same number of points, paired. The area under a line is
     the line over its baseline; a strip is band(line, width). The <g> carries --paper and --seed. */
  function cut(g, rails) {
    pulp();
    if (!g.firstChild) g.innerHTML = ART;
    var top = rails.top, bot = rails.bottom, U = [0], hs = 0, n = top.length, i;
    for (i = 0; i < n; i++) {
      hs += Math.hypot(top[i][0] - bot[i][0], top[i][1] - bot[i][1]);
      if (i) U.push(U[i - 1] + Math.hypot((top[i][0] + bot[i][0] - top[i - 1][0] - bot[i - 1][0]) / 2, (top[i][1] + bot[i][1] - top[i - 1][1] - bot[i - 1][1]) / 2));
    }
    var p = params(g), W = U[n - 1], H = hs / n;
    if (!(W > 0 && H > 0)) return;
    setArt(g, render(relax(mesh(W, H, p, { top: top, bottom: bot, U: U })), p));
  }
  /* A marker stroke on a <path>. Inside a .boil element it is drawn three ways and stepped. */
  function mark(path, pts, o) {
    o = Object.assign({}, o);
    o.wave = (o.wave || 34) / Math.max(0.25, num(path, '--freq', 6.5));   // o.wave is the wavelength at --freq 1
    o.spacing = Math.min(o.spacing || 6, o.wave / 5);
    boiling = boiling.filter(function (b) { return b.path !== path && b.path.isConnected; });
    if (path.closest('.boil')) {
      var ds = [0, 1, 2].map(function (f) { return line(pts, Object.assign({}, o, { frame: f })); });
      boiling.push({ path: path, ds: ds });
      path.setAttribute('d', ds[frame]);
    } else path.setAttribute('d', line(pts, o));
  }
  function drawRule(el) {
    var W = el.offsetWidth, H = el.offsetHeight;
    if (!W) return;
    var svg = el.querySelector('svg');
    if (!svg) { svg = document.createElementNS(NS, 'svg'); svg.setAttribute('aria-hidden', 'true'); svg.innerHTML = '<path class="mk"/>'; el.appendChild(svg); }
    var p = params(el);
    mark(svg.firstChild, [[2, H / 2], [W - 2, H / 2]], { amp: 2.4 * p.wiggle, wave: 45, seed: p.seed });
  }
  /* A board picture's labels: <svg class="board" data-labels='[{"text": "USB-C", "to": [[x, y]]}]'>, as
     board_vmk.py --fig writes it, x and y in the picture's own px. Each label is marker lettering under
     the board with a marker line to each of its parts, sized to the page; a board shown narrower than
     520 px has none. */
  function drawBoard(svg) {
    var labels, g = svg.querySelector('g.labels');
    try { labels = JSON.parse(svg.dataset.labels || '[]'); } catch (e) { return; }
    if (!g) { g = document.createElementNS(NS, 'g'); g.setAttribute('class', 'labels'); svg.appendChild(g); }
    while (g.firstChild) g.removeChild(g.firstChild);
    var vb = svg.viewBox.baseVal, k = svg.clientWidth / vb.width, w = num(svg, '--wiggle', 0.07);
    if (!k || svg.clientWidth < 520) return;
    labels.forEach(function (L, i) {
      var x = 0, size = 13 / k, y = vb.height - 14 / k;
      L.to.forEach(function (t) { x += t[0] / L.to.length; });
      x += 60 / k;                                   // the text sits right of its parts, under the board
      L.to.forEach(function (t, j) {
        var p = document.createElementNS(NS, 'path');
        g.appendChild(p);
        mark(p, [[x + (j - (L.to.length - 1) / 2) * 40 / k, y - size * 1.25], t], { amp: 2 * w / k, wave: 45 / k, seed: 61 + i * 3 + j });
      });
      var t = document.createElementNS(NS, 'text');
      t.setAttribute('x', x); t.setAttribute('y', y); t.setAttribute('font-size', size.toFixed(1)); t.setAttribute('text-anchor', 'middle');
      t.textContent = L.text;
      g.appendChild(t);
    });
  }
  var hooks = [], queued = false;
  function redraw() {
    if (queued) return;
    queued = true;
    requestAnimationFrame(function () {
      queued = false;
      pulp();
      document.querySelectorAll('.paper:not(.paper-copy)').forEach(drawOne);
      document.querySelectorAll('.rule').forEach(drawRule);
      document.querySelectorAll('svg.board[data-labels]').forEach(drawBoard);
      hooks.forEach(function (h) { h(); });
    });
  }
  function start() {
    redraw();
    if (window.ResizeObserver) {
      ro = new ResizeObserver(redraw);
      document.querySelectorAll('.paper:not(.paper-copy),.rule,svg.board').forEach(function (el) { if (el instanceof SVGElement && !el.classList.contains('board')) el = el.ownerSVGElement; if (el) { el.dataset.paperSeen = '1'; ro.observe(el); } });
    } else addEventListener('resize', redraw);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(redraw);
    var still = matchMedia('(prefers-reduced-motion:reduce)');
    var ms = num(document.documentElement, '--boil', 1.44) * 1000 / 3;
    setInterval(function () {
      if (still.matches || document.hidden || !boiling.length) return;
      frame = (frame + 1) % 3;
      boiling.forEach(function (b) { if (b.path.isConnected) b.path.setAttribute('d', b.ds[frame]); });
    }, ms);
  }
  window.Paper = {
    line: line, mark: mark, cut: cut, band: band, shapes: shapes, mesh: mesh, meshPoly: meshPoly, relax: relax, render: render, sheet: sheet, num: num, redraw: redraw,
    reroll: function () { salt++; redraw(); },
    draw: function (el) { if (el.classList.contains('paper')) { pulp(); drawOne(el); } },
    /* a paper path made in script: path(svgOrGroup, 'M10 80 C 40 10, 65 10, 95 80', { width: 16, cap: 'round', colour: 'var(--sky)' });
       leave width out and the path is a filled shape */
    path: function (parent, d, o) {
      o = o || {};
      var el = document.createElementNS(NS, 'path');
      el.setAttribute('d', d); el.setAttribute('class', 'paper');
      if (o.width) { el.style.fill = 'none'; el.style.stroke = o.colour || 'var(--white)'; el.style.strokeWidth = o.width; el.style.strokeLinecap = o.cap || 'butt'; el.style.strokeLinejoin = o.join || 'round'; }
      else el.style.fill = o.colour || 'var(--white)';
      if (o.seed) el.style.setProperty('--seed', o.seed);
      parent.appendChild(el);
      this.draw(el);
      return el;
    },
    shapeOf: shapeOf,
    // one sheet cut again; a shape drawn with cut() is cut again by calling cut() after this
    reseed: function (el) { el.dataset.paperCut = (+el.dataset.paperCut || 0) + 1; this.draw(el); },
    onredraw: function (fn) { hooks.push(fn); }
  };
  /* The point a live board turns round (<vmk-scene> fires vmk-pivot as it moves): a small paper
     circle over the scene, cut again each time the point is set, following it while the view
     glides, then fading. Cancelling the event tells the scene not to draw its own ring. */
  var dot = null;
  document.addEventListener('vmk-pivot', function (e) {
    var d = e.detail;
    e.preventDefault();
    if (!dot) {
      dot = document.createElement('div');
      dot.className = 'paper vmk-pivot gone'; dot.dataset.shape = 'circle'; dot.setAttribute('aria-hidden', 'true');
      document.body.appendChild(dot);
    }
    dot.style.left = (d.clientX + scrollX) + 'px'; dot.style.top = (d.clientY + scrollY) + 'px';
    if (d.set) { dot.classList.remove('gone'); window.Paper.reseed(dot); }
    if (d.end) dot.classList.add('gone');
  });
  /* Layers over a live board. A layer is a scene of its own in the board's frame (one material, a
     copper layer); on, its vertices, faces and edges are added to the board's scene, its ids moved
     past the board's, and the viewer opens the sum. The engine is not asked to hide anything. */
  var texts = {}, boards = new Map();
  function fetched(url) {
    return texts[url] || (texts[url] = fetch(url).then(function (r) {
      if (!r.ok) throw new Error('paper.js: ' + r.status + ' fetching ' + url);
      return r.text();
    }).then(parse));
  }
  function parse(t) {                                // a .vmk scene (format 5) as its counted blocks
    var L = t.split('\n'), o = { mark: +L[2].split(' ')[1] }, i = 3;
    ['verts', 'faces', 'edges', 'mats'].forEach(function (k) {
      var n = +L[i].split(' ')[1];
      o[k] = L.slice(i + 1, i + 1 + n); i += 1 + n;
    });
    o.tail = L.slice(i);                             // the camera, the shot, the style
    return o;
  }
  function sum(base, layers, camera) {
    var verts = base.verts.slice(), faces = base.faces.slice(), edges = base.edges.slice(),
        mats = base.mats.slice(), tail = base.tail.slice(), mark = base.mark;
    layers.forEach(function (l) {
      var at = verts.length, slot = {}, i, t, k;
      l.mats.forEach(function (row, j) {             // a material the board already has is shared; slot 0 is the page
        var body = row.slice(row.indexOf(' ') + 1), have = -1;
        if (!j) { slot[0] = 0; return; }
        mats.forEach(function (m, n) { if (n && m.slice(m.indexOf(' ') + 1) === body) have = n; });
        if (have < 0) {
          have = mats.length; mats.push(have + ' ' + body);
          l.tail.forEach(function (line) {           // and its grain comes with it
            var m = line.match(/^mat_pulp (\d+) (\S+)/);
            var end = tail.findIndex(function (x) { return /^light_dir /.test(x); });
            if (m && +m[1] === j) tail.splice(end < 0 ? tail.length : end, 0, 'mat_pulp ' + have + ' ' + m[2]);
          });
        }
        slot[j] = have;
      });
      for (i = 0; i < l.verts.length; i++) {
        t = l.verts[i]; k = t.lastIndexOf(' ');
        verts.push(t.slice(0, k + 1) + (+t.slice(k + 1) + mark));
      }
      for (i = 0; i < l.faces.length; i++) {
        t = l.faces[i].split(' '); k = +t[0];
        for (var v = 1; v <= k; v++) t[v] = +t[v] + at;
        t[k + 1] = slot[+t[k + 1]]; t[k + 2] = +t[k + 2] + mark;
        faces.push(t.join(' '));
      }
      for (i = 0; i < l.edges.length; i++) {
        t = l.edges[i].split(' ');
        edges.push((+t[0] + at) + ' ' + (+t[1] + at) + ' ' + (+t[2] + mark));
      }
      mark += l.mark;
    });
    if (camera) tail[0] = camera;
    return ['vmk26 5', 'units mm', 'watermark ' + mark, 'verts ' + verts.length].concat(verts, ['faces ' + faces.length], faces,
      ['edge_ids ' + edges.length], edges, ['materials ' + mats.length], mats, tail).join('\n');
  }
  function cameraOf(sc) {                            // the viewer names its camera in one line of its dump
    var got = null, old = console.log;
    console.log = function (a, b) { if (a === '[vmk]' && /^cam /.test(b)) got = b; else old.apply(console, arguments); };
    try { sc.module._vmkv_dump(); } catch (e) {} finally { console.log = old; }
    var m = got && got.match(/^cam target=\(([^)]*)\).* dist=(\S+) .* q=\(([^)]*)\).* ortho=(\d)/);
    if (!m) return null;
    var v = (m[1] + ' ' + m[2] + ' ' + m[3]).split(/\s+/).map(Number);
    return v.length === 8 && v.every(isFinite) ? 'camera ' + v.join(' ') + ' ' + m[4] : null;
  }
  function boardOf(btn) {
    var id = btn.dataset.scene, sec = btn.closest('section');
    return (id && document.getElementById(id)) || (sec && sec.querySelector('vmk-scene')) || document.querySelector('vmk-scene');
  }
  function rgbOf(css) {                              // any CSS colour as [r, g, b]
    var c = document.createElement('canvas').getContext('2d');
    c.fillStyle = '#000'; c.fillStyle = css; c.fillRect(0, 0, 1, 1);
    return [].slice.call(c.getImageData(0, 0, 1, 1).data, 0, 3);
  }
  function darkOf(c) {                               // a paper colour's shadow side, as board_vmk.py's dark_of
    var lin = c.map(function (v) { return v > 10 ? Math.pow((v / 255 + 0.055) / 1.055, 2.4) : v / 255 / 12.92; });
    var y = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2];
    return lin.map(function (v) {
      v = Math.max(0, (y + (v - y) * 1.5) * 0.30);
      return Math.round(255 * (v > 0.0031308 ? 1.055 * Math.pow(v, 1 / 2.4) - 0.055 : 12.92 * v));
    });
  }
  function pickColour(b) {
    var cs = getComputedStyle(b);
    return (cs.getPropertyValue('--pick') || cs.getPropertyValue('--salmon') || '#f3cdbc').trim();
  }
  function painted(base, picks) {                    // the board's scene with the picked materials in their colour
    if (!picks.length) return base;
    var mats = base.mats.slice();
    picks.forEach(function (b) {
      var lit = rgbOf(pickColour(b)), dark = darkOf(lit);
      b.dataset.pick.split(/[\s,]+/).forEach(function (n) {
        var t = (mats[+n] || '').split(' ');
        if (t.length < 11) return;
        mats[+n] = [t[0]].concat(lit, [t[4]], dark, t.slice(8)).join(' ');
      });
    });
    return Object.assign({}, base, { mats: mats });
  }
  function lay(sc) {                                 // show the board with the layers whose buttons are on
    var st = boards.get(sc);
    if (!st) {
      st = { shown: '', busy: Promise.resolve() };
      boards.set(sc, st);
      sc.addEventListener('vmk-live', function () { st.shown = ''; lay(sc); });   // a fresh load is the board alone
    }
    st.busy = st.busy.then(function () {
      var on = [].filter.call(document.querySelectorAll('button[data-layer][aria-pressed="true"]:not(.paper-copy)'), function (b) { return boardOf(b) === sc; });
      var picks = [].filter.call(document.querySelectorAll('button[data-pick][aria-pressed="true"]:not(.paper-copy)'), function (b) { return boardOf(b) === sc; });
      var want = on.map(function (b) { return b.dataset.layer; }).concat(picks.map(function (b) { return 'pick ' + b.dataset.pick + ' ' + pickColour(b); })).join('\n');
      if (want === st.shown) return;
      if (!sc.api) {                                 // not live yet: wake it, and its vmk-live comes back here
        if (want) sc.activate();
        return;
      }
      return Promise.all([fetched(sc.getAttribute('src'))].concat(on.map(function (b) { return fetched(b.dataset.layer); }))).then(function (got) {
        if (!sc.api) return;
        on.forEach(function (b, i) {                 // the button wears its layer's colour
          var c = (got[i + 1].mats[1] || '').split(' ');
          if (c.length > 3) { b.style.setProperty('--paper', 'rgb(' + c.slice(1, 4).join(',') + ')'); window.Paper.draw(b); }
        });
        sc.module.FS.writeFile('/layers.vmk', sum(painted(got[0], picks), got.slice(1), cameraOf(sc)));
        if (sc.api.open('/layers.vmk')) { sc.applyPen(); sc.resize(); st.shown = want; }
      });
    }).catch(function (e) { console.log(String(e)); });
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('button[data-layer]:not(.paper-copy)'), sc = b && boardOf(b);
    if (!sc) return;
    var on = b.getAttribute('aria-pressed') !== 'true';
    b.setAttribute('aria-pressed', on ? 'true' : 'false');
    if (!on) b.style.removeProperty('--paper');
    window.Paper.reseed(b);
    lay(sc);
  });
  document.addEventListener('click', function (e) {  // a pick: one on at a time on a board
    var b = e.target.closest && e.target.closest('button[data-pick]:not(.paper-copy)'), sc = b && boardOf(b);
    if (!sc) return;
    var on = b.getAttribute('aria-pressed') !== 'true';
    [].forEach.call(document.querySelectorAll('button[data-pick][aria-pressed="true"]:not(.paper-copy)'), function (o) {
      if (boardOf(o) !== sc) return;
      o.setAttribute('aria-pressed', 'false'); o.style.removeProperty('--paper'); window.Paper.draw(o);
    });
    b.setAttribute('aria-pressed', on ? 'true' : 'false');
    if (on) b.style.setProperty('--paper', pickColour(b));
    window.Paper.reseed(b);
    lay(sc);
  });
  function layers() {                                // buttons that start on
    [].forEach.call(document.querySelectorAll('button[data-layer][aria-pressed="true"]:not(.paper-copy), button[data-pick][aria-pressed="true"]:not(.paper-copy)'), function (b) { var sc = boardOf(b); if (sc) lay(sc); });
  }
  function posters() {                               // on a phone, a live board starts from its phone recording
    if (!matchMedia('(max-width:640px)').matches) return;
    [].forEach.call(document.querySelectorAll('vmk-scene[data-poster-phone]'), function (sc) { sc.setAttribute('poster', sc.dataset.posterPhone); });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', function () { posters(); start(); layers(); }); else { posters(); start(); layers(); }
})();
