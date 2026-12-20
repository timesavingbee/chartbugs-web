// 캔들 차트: 기간별 그림을 바꿔 보여 주고, 고른 날짜의 요약을 적는다.
(async () => {
  const box = document.getElementById('cb-chart');
  if (!box) return;
  const q = s => box.querySelector(s), base = box.dataset.base, name = box.dataset.name;
  const D = await (await fetch(`${base}chart.json?v=${box.dataset.v}`)).json();
  const img = q('img'), line = q('.c-line'), info = q('.c-info'), day = q('input'), sel = q('select');
  const plot = D.width - D.left - D.right;
  const LEVEL = ['평소보다 적음', '평소와 비슷', '평소보다 많음', '평소보다 크게 많음'];
  const full = (v, i) => `${v.year}-${v.days[i][0]}`;
  const label = k => `${k.slice(0, 4)}년 ${k[5] === '1' ? '상반기' : '하반기'}`;
  let view = null, at = 0;          // view 가 null 이면 10년 월봉

  sel.append(new Option('10년 전체 (월봉)', 'all'));
  [...D.views].reverse().forEach(v => sel.append(new Option(label(v.key), v.key)));
  day.min = full(D.views[0], 0); day.max = D.asof;

  function picture(key) {
    img.src = `${base}${key}.webp?v=${box.dataset.v}`;
    img.alt = `${name} ${key === 'all' ? '10년 월봉' : label(key) + ' 일봉'} 캔들 차트`;
    sel.value = key;
    const i = view ? D.views.indexOf(view) : D.views.length;
    q('.c-prev').disabled = i === 0;
    q('.c-next').disabled = !view || i === D.views.length - 1;
  }
  function show() {
    if (!view) {
      line.hidden = true;
      info.textContent = '차트에서 보고 싶은 때를 누르면 그 기간의 일봉으로 들어갑니다.';
      return;
    }
    const [, chg, vol, side] = view.days[at], date = full(view, at);
    line.hidden = false;
    line.style.left = (D.left + (at + 0.5) * plot / view.days.length) / D.width * 100 + '%';
    day.value = date;
    const wrap = q('.c-scroll');   // 좁은 화면에서는 고른 날짜가 보이게 옮긴다
    if (wrap.scrollWidth > wrap.clientWidth) wrap.scrollLeft = line.offsetLeft - wrap.clientWidth / 2;
    const week = '일월화수목금토'[new Date(date + 'T00:00:00').getDay()];
    info.replaceChildren();
    const add = (t, v, c) => { const d = document.createElement('div'), a = document.createElement('dt'), b = document.createElement('dd'); a.textContent = t; b.textContent = v; if (c) b.className = c; d.append(a, b); info.append(d); };
    const tone = v => v > 0 ? 'c-up' : v < 0 ? 'c-dn' : '';
    add('날짜', `${date} (${week})`);
    add('주가', chg == null ? '자료 없음' : chg === 0 ? '거의 그대로' : `약 ${chg > 0 ? '+' : '−'}${Math.abs(chg)}%`, tone(chg));
    add('거래량', vol == null ? '자료 없음' : LEVEL[vol]);
    ['개인', '외국인', '기관'].forEach((t, i) => add(t, side[i] == null ? '자료 없음' : side[i] > 0 ? '순매수' : side[i] < 0 ? '순매도' : '같음', tone(side[i])));
  }
  function open(v, i) { const change = v !== view || !img.src; view = v; at = i; if (change) picture(v ? v.key : 'all'); show(); }
  // 그 날짜, 또는 휴장일이면 바로 앞 거래일
  function go(date) {
    let best = [D.views[0], 0];
    for (const v of D.views) for (let i = 0; i < v.days.length; i++) { if (full(v, i) > date) return open(...best); best = [v, i]; }
    open(...best);
  }
  const step = n => {
    if (!view) return;
    const k = D.views.indexOf(view), i = at + n;
    if (i >= 0 && i < view.days.length) open(view, i);
    else if (D.views[k + n]) open(D.views[k + n], n > 0 ? 0 : D.views[k + n].days.length - 1);
  };
  const turn = n => { const v = D.views[D.views.indexOf(view) + n]; if (v) open(v, 0); };

  q('.c-stage').addEventListener('click', e => {
    const r = img.getBoundingClientRect(), x = (e.clientX - r.left) / r.width * D.width - D.left;
    const n = view ? view.days.length : D.months.length, i = Math.max(0, Math.min(n - 1, Math.floor(x / plot * n)));
    if (view) open(view, i); else go(D.months[i] + '-31');
  });
  q('.c-stage').addEventListener('keydown', e => { const n = { ArrowLeft: -1, ArrowRight: 1 }[e.key]; if (n) { e.preventDefault(); step(n); } });
  q('.c-prev').onclick = () => turn(-1);
  q('.c-next').onclick = () => turn(1);
  sel.onchange = () => { const v = D.views.find(x => x.key === sel.value); open(v || null, 0); };
  day.onchange = () => { if (day.value) go(day.value); };
  document.querySelectorAll('[data-day]').forEach(b => b.addEventListener('click', () => { go(b.dataset.day); box.scrollIntoView({ block: 'start' }); }));
  go(D.asof);
})();
