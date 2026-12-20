// 움직이는 캔들 차트. 끌기=이동, 휠·두 손가락=확대, 누르기=그날 내용.
(async () => {
  const box = document.getElementById('cb-chart');
  if (!box) return;
  const [D, M] = await Promise.all([fetch(box.dataset.src).then(r => r.json()), window.CB]);
  if (M.locked) return;
  // 이 사람이 볼 수 있는 기법과 사례만 들어 있다
  const TECHS = M.techs || [{ ...D.tech, cases: M.cases || D.tech.cases }], at = d => D.date.indexOf(d);
  let tech, VOL;
  const q = s => box.querySelector(s), cv = q('.k-main'), nav = q('.k-nav'), read = q('.k-read'), info = q('.k-info');
  const ctx = cv.getContext('2d'), ntx = nav.getContext('2d'), nf = new Intl.NumberFormat('ko-KR');
  // 색은 site.css 의 --c-* 를 읽는다. 다크·라이트를 바꾸면 다시 읽고 그린다
  let C, UP, DOWN, HIT, END, INK, DIM;
  const skin = () => {
    const css = getComputedStyle(document.documentElement);
    C = k => css.getPropertyValue('--c-' + k).trim();
    [UP, DOWN, HIT, END, INK, DIM] = ['up', 'down', 'hit', 'end', 'ink', 'dim'].map(C);
  };
  skin();
  const WORD = ['포착', '종료'];
  const MA = [5, 20, 60, 120];
  const FONT = '12px Pretendard,"Malgun Gothic",system-ui,sans-serif';
  const GAP = 4;                                  // 오른쪽 끝 여백(봉 수)

  // ---- 일·주·월봉 만들기 ----
  const monday = s => {
    const d = new Date(s + 'T00:00:00Z');
    d.setUTCDate(d.getUTCDate() - (d.getUTCDay() + 6) % 7);
    return d.toISOString().slice(0, 10);
  };
  function build(kind) {
    const key = kind === 'D' ? s => s : kind === 'W' ? monday : s => s.slice(0, 7);
    const B = [], of = [];
    let last;
    D.date.forEach((s, i) => {
      const k = key(s);
      if (k !== last) {
        last = k;
        B.push({ a: i, b: i, o: D.o[i], h: D.h[i], l: D.l[i], c: D.c[i], v: D.v[i] || 0 });
      } else {
        const t = B.at(-1);
        t.b = i; t.h = Math.max(t.h, D.h[i]); t.l = Math.min(t.l, D.l[i]); t.c = D.c[i]; t.v += D.v[i] || 0;
      }
      of.push(B.length - 1);
    });
    const avg = MA.map(m => {
      let s = 0;
      return B.map((t, i) => { s += t.c; if (i >= m) s -= B[i - m].c; return i >= m - 1 ? s / m : null; });
    });
    const hit = new Map(), end = new Map(), put = (m, k, v) => m.set(k, [...(m.get(k) || []), v]);
    D.signals.forEach((g, i) => { put(hit, of[g[0]], i); if (!VOL && g[2] != null) put(end, of[g[1]], i); });
    return { B, of, avg, hit, end };
  }

  let SETS = {};
  let tf = 'D', S, right, n, sel, hov = null, log = false, marks = true, G = {};
  // n: 화면에 보이는 봉 수, right: 화면 오른쪽 끝의 봉 위치
  const clamp = () => {
    const N = S.B.length + GAP;
    n = Math.max(15, Math.min(N, n));
    right = Math.max(n, Math.min(N, right));
  };
  function setTf(t) {
    const day = S ? S.B[sel].b : D.date.length - 1, part = S ? n / S.B.length : 0;
    tf = t;
    S = SETS[t] ||= build(t);
    sel = S.of[day];
    n = part ? Math.max(60, part * S.B.length) : innerWidth < 720 ? 60 : 130;
    right = part ? sel + n / 2 : S.B.length + GAP;
    clamp();
    box.querySelectorAll('[data-tf]').forEach(b => b.setAttribute('aria-pressed', b.dataset.tf === t));
    show();
  }

  // ---- 그리기 ----
  function size(c, x) {
    const d = devicePixelRatio || 1, w = c.clientWidth, h = c.clientHeight;
    if (c.width !== Math.round(w * d) || c.height !== Math.round(h * d)) { c.width = Math.round(w * d); c.height = Math.round(h * d); }
    x.setTransform(d, 0, 0, d, 0, 0);
    x.clearRect(0, 0, w, h);
    return [w, h];
  }
  function steps(lo, hi, k) {
    const raw = (hi - lo) / k, p = 10 ** Math.floor(Math.log10(raw)), s = [1, 2, 5, 10].map(m => m * p).find(m => m >= raw), out = [];
    for (let v = Math.ceil(lo / s) * s; v <= hi; v += s) out.push(v);
    return out;
  }
  // 천 주 단위 값을 만·억 주로
  const volText = k => k >= 1e5 ? nf.format(Math.round(k / 1e4) / 10) + '억' : nf.format(Math.round(k / 10)) + '만';
  let queued = false;
  const paint = () => { if (!queued) { queued = true; requestAnimationFrame(() => { queued = false; draw(); }); } };

  function draw() {
    const [W, H] = size(cv, ctx), R = W < 620 ? 66 : 84, T = 16, PB = Math.round(H * .74), VT = PB + 16, VB = H - 24, PW = W - R;
    const from = right - n, bw = PW / n, x = i => (i - from + .5) * bw;
    const i0 = Math.max(0, Math.floor(from)), i1 = Math.min(S.B.length - 1, Math.ceil(right));
    let lo = Infinity, hi = 0, vm = 1, li = i0, hx = i0;
    for (let i = i0; i <= i1; i++) {
      const t = S.B[i];
      if (x(i) < 0 || x(i) > PW) continue;
      if (t.l < lo) { lo = t.l; li = i; }
      if (t.h > hi) { hi = t.h; hx = i; }
      vm = Math.max(vm, t.v);
    }
    const f = log ? Math.log : v => v, g = log ? Math.exp : v => v;
    const pad = (f(hi) - f(lo) || 1) * .1, A = f(lo) - pad, Z = f(hi) + pad;
    const y = v => PB - (f(v) - A) / (Z - A) * (PB - T), vy = v => VB - v / vm * (VB - VT);
    G = { from, bw, PW };
    ctx.textBaseline = 'middle';
    ctx.lineWidth = 1;
    const seg = (x1, y1, x2, y2, c) => { ctx.strokeStyle = c; ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke(); };
    const text = (s, X, Y, c, al = 'left', bold = false) => { ctx.font = (bold ? '700 ' : '') + FONT; ctx.textAlign = al; ctx.fillStyle = c; ctx.fillText(s, X, Y); };
    const inside = fn => { ctx.save(); ctx.beginPath(); ctx.rect(0, 0, PW, H); ctx.clip(); fn(); ctx.restore(); };

    // 1) 포착 배경: 포착부터 끝까지의 보유 구간
    if (marks) inside(() => {
      ctx.fillStyle = C(VOL ? 'hold' : 'hold2');
      for (const s of D.signals) {
        const p = S.of[s[0]], e = S.of[s[1]];
        if (e >= i0 && p <= i1) ctx.fillRect(x(p) - bw / 2, T, (e - p + 1) * bw, VB - T);
      }
    });
    // 2) 눈금
    for (const v of steps(g(A), g(Z), H < 420 ? 4 : 7)) {
      const Y = Math.round(y(v)) + .5;
      if (!(Y >= T && Y <= PB)) continue;
      seg(0, Y, PW, Y, C('grid'));
      text(nf.format(v), PW + 7, Y, DIM);
    }
    seg(0, PB + 6.5, W, PB + 6.5, C('axis'));
    seg(PW + .5, 0, PW + .5, H, C('axis'));
    seg(0, VB + .5, W, VB + .5, C('axis'));
    text(volText(vm), PW + 7, VT + 4, DIM);

    inside(() => {
      // 3) 날짜 눈금: 좁게 볼 때는 달, 넓게 볼 때는 해
      const cut = tf === 'D' && n < 400 ? 7 : 4;
      let prev = i0 ? D.date[S.B[i0 - 1].a].slice(0, cut) : '', lx = -99;
      for (let i = i0; i <= i1; i++) {
        const d = D.date[S.B[i].a], k = d.slice(0, cut);
        if (k === prev) continue;
        prev = k;
        const X = Math.round(x(i) - bw / 2) + .5;
        if (X - lx < 58) continue;
        lx = X;
        seg(X, T, X, VB, C('grid'));
        text(cut === 4 || d.slice(5, 7) === '01' ? d.slice(0, 4) : +d.slice(5, 7) + '월', X + 3, H - 12, DIM);
      }
      // 4) 캔들과 거래량. 포착·종료한 날은 테두리와 거래량 색을 바꾼다
      const w = Math.max(1, Math.min(bw * .72, 26)), upVol = C('up-vol'), downVol = C('down-vol');
      for (let i = i0; i <= i1; i++) {
        const t = S.B[i], X = x(i), up = t.c >= t.o, c = up ? UP : DOWN;
        const on = marks && S.hit.has(i), off = marks && S.end.has(i), p = y(Math.max(t.o, t.c)), h = Math.max(1, y(Math.min(t.o, t.c)) - p);
        seg(X, y(t.h), X, y(t.l), c);
        ctx.fillStyle = c;
        ctx.fillRect(X - w / 2, p, w, h);
        const vw = on || off ? Math.max(w, 2.5) : w;
        ctx.fillStyle = on ? HIT : off ? END : up ? upVol : downVol;
        ctx.fillRect(X - vw / 2, vy(t.v), vw, VB - vy(t.v));
        if ((on || off) && bw > 5) {
          ctx.strokeStyle = on ? HIT : END;
          ctx.lineWidth = 2;
          ctx.strokeRect(X - w / 2 - 2.5, p - 2.5, w + 5, h + 5);
          ctx.lineWidth = 1;
        }
      }
      // 5) 이동평균
      ctx.save(); ctx.beginPath(); ctx.rect(0, T - 8, PW, PB - T + 14); ctx.clip();
      ctx.lineWidth = 1.3;
      MA.forEach((m, k) => {
        ctx.strokeStyle = C('ma' + m);
        ctx.beginPath();
        let go = false;
        for (let i = Math.max(0, i0 - 1); i <= i1; i++) {
          const v = S.avg[k][i];
          if (v == null) continue;
          if (go) ctx.lineTo(x(i), y(v)); else ctx.moveTo(x(i), y(v));
          go = true;
        }
        ctx.stroke();
      });
      ctx.restore();
      // 6) 화면 안 최고·최저
      if (lo < Infinity) for (const [i, v, name, top] of [[hx, hi, '최고', true], [li, lo, '최저', false]]) {
        const left = x(i) > PW / 2, s = `${name} ${nf.format(v)} (${D.date[S.B[i].a].slice(2).replaceAll('-', '.')})`;
        text(left ? s + ' →' : '← ' + s, x(i) + (left ? -6 : 6), y(v) + (top ? -8 : 9), top ? UP : DOWN, left ? 'right' : 'left');
      }
      // 7) 포착·종료 꼬리표. 멀리서 볼 때는 세모만
      if (marks) for (const [m, word, c, dir] of [[S.hit, WORD[0], HIT, 1], [S.end, WORD[1], END, -1]]) {
        let lastX = -99;
        for (const i of [...m.keys()].sort((p, r) => p - r)) {
          if (i < i0 || i > i1) continue;
          const X = x(i), Y = dir > 0 ? Math.min(PB - 26, y(S.B[i].l) + 7) : Math.max(T + 18, y(S.B[i].h) - 7), z = n > 600 ? 3.5 : 6;
          ctx.fillStyle = c;
          ctx.beginPath(); ctx.moveTo(X, Y); ctx.lineTo(X - z, Y + dir * z * 1.4); ctx.lineTo(X + z, Y + dir * z * 1.4); ctx.fill();
          if (n > 320 || X - lastX < 48) continue;
          lastX = X;
          ctx.font = '700 ' + FONT;
          const tw = ctx.measureText(word).width + 10, ty = dir > 0 ? Y + 17 : Y - 17;
          ctx.fillRect(X - tw / 2, ty - 8.5, tw, 17);
          text(word, X, ty, '#fff', 'center', true);
        }
      }
      if (sel >= from - 1 && sel <= right) { ctx.setLineDash([2, 2]); seg(x(sel), T, x(sel), VB, INK); ctx.setLineDash([]); }
    });

    // 8) 현재가 꼬리표와 십자선
    const tag = (s, Y, c) => { ctx.fillStyle = c; ctx.fillRect(PW + 1, Y - 9, R - 1, 18); text(s, PW + 7, Y, '#fff'); };
    const L = S.B.at(-1), LY = y(L.c), LC = L.c >= L.o ? UP : DOWN, TC = C(L.c >= L.o ? 'up-tag' : 'down-tag');
    if (LY > T && LY < PB) { ctx.setLineDash([3, 3]); seg(0, LY, PW, LY, LC + '88'); ctx.setLineDash([]); tag(nf.format(L.c), LY, TC); }
    if (hov) {
      const X = x(hov.i), cx = Math.max(42, Math.min(PW - 42, X));
      ctx.setLineDash([4, 3]);
      seg(X, T, X, VB, C('cross'));
      const on = hov.y > T && hov.y < PB;
      if (on) seg(0, hov.y, PW, hov.y, C('cross'));
      ctx.setLineDash([]);
      if (on) tag(nf.format(Math.round(g(A + (PB - hov.y) / (PB - T) * (Z - A)))), hov.y, C('tag'));
      ctx.fillStyle = C('tag');
      ctx.fillRect(cx - 42, VB + 2, 84, 19);
      text(D.date[S.B[hov.i].a], cx, VB + 12, '#fff', 'center');
    }
    header(hov ? hov.i : sel);
    drawNav();
  }

  function header(i) {
    const t = S.B[i], p = i ? S.B[i - 1].c : null, r = p ? (t.c / p - 1) * 100 : null, c = r > 0 ? 'k-up' : r < 0 ? 'k-dn' : '';
    const cell = (k, v, cl = '') => `<span>${k} <b class="${cl}">${v}</b></span>`;
    read.innerHTML = `<b>${D.date[t.a]}${t.b > t.a ? ' ~ ' + D.date[t.b].slice(5) : ''}</b>` + cell('시', nf.format(t.o)) + cell('고', nf.format(t.h))
      + cell('저', nf.format(t.l)) + cell('종', nf.format(t.c), c) + cell('등락', r == null ? '—' : (r > 0 ? '+' : '') + r.toFixed(2) + '%', c) + cell('거래량', volText(t.v) + ' 주')
      + MA.map((k, j) => `<span style="color:var(--c-ma${k})">${k}선 <b>${S.avg[j][i] == null ? '—' : nf.format(Math.round(S.avg[j][i]))}</b></span>`).join('');
  }

  // 아래 전체 기간 띠: 끌어서 이동
  function drawNav() {
    const [W, H] = size(nav, ntx), N = S.B.length + GAP, X = i => i / N * W;
    let lo = Infinity, hi = 0;
    for (const t of S.B) { lo = Math.min(lo, t.c); hi = Math.max(hi, t.c); }
    const y = v => H - 8 - Math.log(v / lo) / Math.log(hi / lo) * (H - 14);
    ntx.beginPath(); ntx.moveTo(0, H);
    S.B.forEach((t, i) => ntx.lineTo(X(i + .5), y(t.c)));
    ntx.lineTo(X(S.B.length), H);
    ntx.fillStyle = C('nav'); ntx.fill();
    if (marks) { ntx.fillStyle = HIT; for (const i of S.hit.keys()) ntx.fillRect(X(i), H - 5, 1.5, 5); }
    const a = X(right - n), w = Math.max(6, X(n));
    ntx.fillStyle = C('window'); ntx.fillRect(a, 0, w, H);
    ntx.strokeStyle = HIT; ntx.lineWidth = 1.5; ntx.strokeRect(a + .75, .75, w - 1.5, H - 1.5);
  }

  // ---- 고른 날의 내용 ----
  const pct = v => `<b class="${v > 0 ? 'k-up' : v < 0 ? 'k-dn' : ''}">${v > 0 ? '+' : ''}${v.toFixed(1)}%</b>`;
  const FLOW = { '+': ['순매수', 'k-up'], '-': ['순매도', 'k-dn'], '0': ['같음', ''], '?': ['자료 없음', ''] };
  function show() {
    paint();
    const t = S.B[sel], first = D.date[t.a], last = D.date[t.b], one = t.a === t.b, out = [];
    q('.k-day').value = first;
    for (const i of S.hit.get(sel) || []) {
      const [a, e, gain] = D.signals[i];
      out.push(`<p class="k-sig k-hit"><strong>포착</strong> ${D.date[a]} · ${tech.why} ` + (VOL
        ? `${gain == null ? '아직 석 달이 지나지 않았습니다.' : `석 달 보유한 결과 ${pct(gain)}`}`
        : `${gain == null ? '아직 파는 쪽으로 바뀌지 않았습니다.' : `${D.date[e]}(${e - a}거래일 뒤)에 파는 쪽으로 바뀌었고, 그동안 보유한 결과 ${pct(gain)}`}`) + '</p>');
    }
    const ends = S.end.get(sel) || [];
    if (ends.length) out.push(`<p class="k-sig k-end"><strong>${WORD[1]}</strong> ${D.date[D.signals[ends[0]][1]]} · ${ends.map(i => `${D.date[D.signals[i][0]]} 포착 결과 ${pct(D.signals[i][2])}`).join(', ')}</p>`);
    if (!out.length) {
      const k = D.signals.find(s => s[0] < t.a && s[1] >= t.b);
      if (k) out.push(`<p class="k-sig k-hit"><strong>보유 구간</strong> ${D.date[k[0]]} 포착 뒤 ${t.b - k[0]}거래일째입니다.</p>`);
    }
    const week = '일월화수목금토'[new Date(first + 'T00:00:00').getDay()];
    const flow = one ? ['개인', '외국인', '기관'].map((k, i) => `<span>${k} <b class="${FLOW[D.flow[t.a][i]][1]}">${FLOW[D.flow[t.a][i]][0]}</b></span>`).join('') : '';
    info.innerHTML = `<p class="k-line"><b>${one ? `${first} (${week})` : `${first} ~ ${last}`}</b>${flow}</p>`
      + (out.join('') || `<p class="k-sig">${one ? '이날은' : '이 기간에는'} 공개한 사례가 없습니다.</p>`);
    document.querySelectorAll('tr[data-i]').forEach(r => r.classList.toggle('on', S.of[D.signals[r.dataset.i][0]] === sel));
  }
  const goDay = i => { sel = S.of[i]; right = sel + n / 2; clamp(); show(); };
  // 그 날짜, 또는 휴장일이면 바로 앞 거래일
  const near = s => { const i = D.date.findIndex(d => d > s); return i < 0 ? D.date.length - 1 : Math.max(0, i - 1); };
  const zoom = (k, at = right - n / 2) => { const r = (right - at) / n; n *= k; clamp(); right = at + r * n; clamp(); paint(); };

  // ---- 조작 ----
  const bar = X => Math.max(0, Math.min(S.B.length - 1, Math.floor(G.from + X / G.bw))), P = new Map();
  let drag = null, pinch = null, glide = 0;
  cv.addEventListener('pointerdown', e => {
    cancelAnimationFrame(glide);
    cv.setPointerCapture(e.pointerId);
    P.set(e.pointerId, e.offsetX);
    if (P.size === 2) {
      const [a, b] = [...P.values()], m = (a + b) / 2;
      pinch = { d: Math.abs(a - b) || 1, n, mid: G.from + m / G.bw, r: 1 - m / G.PW };
      drag = null;
    } else drag = { x: e.offsetX, right, moved: false, t: e.timeStamp, v: 0, px: e.offsetX };
  });
  cv.addEventListener('pointermove', e => {
    if (P.has(e.pointerId)) P.set(e.pointerId, e.offsetX);
    if (pinch && P.size === 2) {
      const [a, b] = [...P.values()];
      n = pinch.n * pinch.d / (Math.abs(a - b) || 1); clamp();
      right = pinch.mid + pinch.r * n; clamp();
      hov = null;
      return paint();
    }
    if (drag) {
      const m = e.offsetX - drag.x;
      if (Math.abs(m) > 4) drag.moved = true;
      if (drag.moved) {
        const dt = e.timeStamp - drag.t;
        if (dt > 0) drag.v = .6 * drag.v + .4 * (e.offsetX - drag.px) / dt;
        drag.t = e.timeStamp; drag.px = e.offsetX;
        right = drag.right - m / G.bw; clamp();
        hov = null; cv.style.cursor = 'grabbing';
        return paint();
      }
    }
    if (e.pointerType === 'mouse') { hov = e.offsetX < G.PW ? { i: bar(e.offsetX), y: e.offsetY } : null; paint(); }
  });
  const up = e => {
    P.delete(e.pointerId);
    cv.style.cursor = '';
    if (drag && e.type === 'pointerup') {
      if (!drag.moved) { if (e.offsetX < G.PW) { sel = bar(e.offsetX); show(); } }
      else if (e.timeStamp - drag.t < 60 && !matchMedia('(prefers-reduced-motion:reduce)').matches) {
        let v = drag.v * 16;      // 놓은 뒤 조금 더 미끄러지게
        const run = () => { v *= .93; if (Math.abs(v) < .4) return; right -= v / G.bw; clamp(); draw(); glide = requestAnimationFrame(run); };
        run();
      }
    }
    drag = null;
    if (P.size < 2) pinch = null;
  };
  cv.addEventListener('pointerup', up);
  cv.addEventListener('pointercancel', up);
  cv.addEventListener('pointerleave', () => { hov = null; paint(); });
  cv.addEventListener('wheel', e => {
    e.preventDefault();
    cancelAnimationFrame(glide);
    if (Math.abs(e.deltaX) > Math.abs(e.deltaY) || e.shiftKey) { right += (e.deltaX || e.deltaY) / G.bw; clamp(); paint(); }
    else zoom(e.deltaY > 0 ? 1.15 : 1 / 1.15, G.from + Math.min(e.offsetX, G.PW) / G.bw);
  }, { passive: false });
  cv.addEventListener('keydown', e => {
    const k = { ArrowLeft: -1, ArrowRight: 1, PageUp: -20, PageDown: 20 }[e.key];
    if (k) {
      e.preventDefault();
      hov = null;
      sel = Math.max(0, Math.min(S.B.length - 1, sel + k));
      if (sel < right - n + 1) right = sel + n - 1;
      if (sel > right - 2) right = sel + 2;
      clamp(); show();
    } else if (e.key === '+' || e.key === '=') zoom(1 / 1.3);
    else if (e.key === '-') zoom(1.3);
  });
  let hold = null;
  const navAt = e => e.offsetX / nav.clientWidth * (S.B.length + GAP);
  nav.addEventListener('pointerdown', e => {
    cancelAnimationFrame(glide);
    nav.setPointerCapture(e.pointerId);
    const i = navAt(e);
    hold = i > right - n && i < right ? i - right : -n / 2;   // 띠 밖을 누르면 그 자리를 가운데로
    right = i - hold; clamp(); paint();
  });
  nav.addEventListener('pointermove', e => { if (hold != null) { right = navAt(e) - hold; clamp(); paint(); } });
  for (const t of ['pointerup', 'pointercancel']) nav.addEventListener(t, () => { hold = null; });

  box.querySelectorAll('[data-tf]').forEach(b => { b.onclick = () => setTf(b.dataset.tf); });
  box.querySelectorAll('[data-m]').forEach(b => {
    b.onclick = () => { const m = +b.dataset.m; n = m ? m * { D: 20.5, W: 4.35, M: 1 }[tf] + GAP : 1e9; right = 1e9; clamp(); paint(); };
  });
  q('.k-in').onclick = () => zoom(1 / 1.4);
  q('.k-out').onclick = () => zoom(1.4);
  q('.k-log').onclick = e => { log = !log; e.currentTarget.setAttribute('aria-pressed', log); paint(); };
  q('.k-mark').onclick = e => { marks = !marks; e.currentTarget.setAttribute('aria-pressed', marks); paint(); };
  q('.k-day').onchange = e => { if (e.target.value) goDay(near(e.target.value)); };
  const jump = s => {
    const A = [...S.hit.keys()].sort((a, b) => a - b), i = s > 0 ? A.find(k => k > sel) : A.filter(k => k < sel).pop();
    if (i != null) goDay(S.B[i].a);
  };
  q('.k-prev').onclick = () => jump(-1);
  q('.k-next').onclick = () => jump(1);
  const big = on => { box.classList.toggle('k-big', on); document.body.classList.toggle('k-lock', on); q('.k-full').textContent = on ? '닫기' : '크게 보기'; };
  q('.k-full').onclick = () => big(!box.classList.contains('k-big'));
  document.addEventListener('keydown', e => { if (e.key === 'Escape') big(false); });
  // 사례 표. 누르면 일봉으로 그 자리를 연다
  const table = () => {
  document.getElementById('cb-end-head').textContent = VOL ? '석 달 뒤' : '종료일';
  document.getElementById('cb-cases').innerHTML = D.signals.map(([a, e, r], i) => `<tr data-i="${i}"><td><button type="button">${D.date[a]}</button></td>`
    + `<td>${r == null ? '진행 중' : D.date[e]}</td><td>${e - a}거래일</td><td>${r == null ? '—' : pct(r)}</td><td>${r == null ? '—' : r > 0 ? '성공' : '실패'}</td></tr>`).reverse().join('');
  document.querySelectorAll('tr[data-i] button').forEach(b => {
    b.onclick = () => { if (tf !== 'D') setTf('D'); if (n > 260) n = 130; goDay(D.signals[b.closest('tr').dataset.i][0]); box.scrollIntoView(); };
  });
  };
  // 기법을 바꾸면 사례 [포착 위치, 끝 위치, 결과%] 를 다시 만든다. 아직 진행 중이면 결과가 null
  function use(i) {
    tech = TECHS[i]; VOL = tech.kind !== 'inst';
    D.signals = [...tech.cases.map(c => [at(c.d), at(c.e), c.r]), ...(tech.state?.on ? tech.state.open.map(d => [at(d), D.date.length - 1, null]) : [])]
      .filter(g => g[0] >= 0 && g[1] >= 0).sort((a, b) => a[0] - b[0]);
    SETS = {};
    M.onTech?.(i);
    table();
    if (S) { S = SETS[tf] = build(tf); show(); }
  }
  if (M.pick) M.pick[0] = use;
  use(0);
  q('.k-day').min = D.date[0];
  q('.k-day').max = D.date.at(-1);
  setTf('D');
  new ResizeObserver(paint).observe(cv);
  addEventListener('cb-theme', () => { skin(); paint(); });
  document.fonts?.ready.then(paint);
  const h = location.hash.match(/^#(\d{4}-\d\d-\d\d)$/);   // 주소 끝에 #날짜 를 붙이면 그날을 연다
  if (h) goDay(near(h[1]));
})();
