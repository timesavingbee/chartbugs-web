// 회원 등급에 따라 달라지는 부분: 메뉴, 사례 수, 댓글, 유료 전용 화면.
// 등급은 서버가 정하고 그 등급이 볼 수 있는 자료만 보낸다. 서버(CB_API)가 없으면 비회원 화면 그대로 둔다.
window.CB = (async () => {
  const $ = id => document.getElementById(id), A = window.CB_API, page = document.body.dataset.page, code = document.body.dataset.code;
  if (!A) return { tier: 'guest' };
  const get = async p => { const r = await fetch(A.base + p); if (!r.ok) throw new Error(r.status); return r.json(); };
  const el = (tag, text, cls) => { const x = document.createElement(tag); if (text) x.textContent = text; if (cls) x.className = cls; return x; };
  const button = (text, fn, cls = 'm-btn') => { const b = el('button', text, cls); b.type = 'button'; b.onclick = fn; return b; };
  const NAME = { guest: '비회원', free: '무료 회원', paid: '유료 회원' };
  let tier = 'guest';
  try { tier = (await get('/me')).tier; } catch { return { tier }; }

  // 1) 메뉴
  $('cb-paid').hidden = tier !== 'paid';
  $('cb-guide').hidden = tier === 'paid';
  $('cb-me').append(el('span', NAME[tier], 'chip'));
  if (tier === 'guest') $('cb-me').append(button('무료 회원 가입', A.join, 'cta'));
  $('cb-me').hidden = false;

  // 현재 상태 한 줄. 보유 구간 방식(inst)과 석 달 보유 방식의 말이 다르다
  const stateOf = t => {
    const s = t.state, inst = t.kind === 'inst';
    return {
      on: s.on, asof: `${s.asof} 자료 기준`,
      name: s.on ? (inst ? '보유 구간' : '포착 후 석 달 이내') : (inst ? '보유 구간 아님' : '포착 없음'),
      text: s.on ? `${s.since} 포착, ${s.days}거래일째입니다.` : inst ? `${s.last} 포착 구간이 ${s.ended}에 끝났습니다.` : `마지막 포착은 ${s.last}이고, 석 달이 지났습니다.`
    };
  };

  // 2) 유료 전용 화면. 서버가 거절하면 잠금 안내를 그대로 둔다
  if (['today', 'alerts', 'member'].includes(page)) {
    if (tier !== 'paid') return { tier, locked: true };
    let d;
    try { d = await get({ today: '/members/today', alerts: '/members/alerts', member: '/members/stocks/' + code }[page]); }
    catch { $('cb-lock').querySelector('h2').textContent = '자료를 불러오지 못했습니다'; return { tier, locked: true }; }
    $('cb-lock').remove();
    $('cb-body').hidden = false;
    if (page === 'today') {
      $('cb-today').append(...d.map(s => {
        const a = el('a', '', 'card today');
        a.href = `/members/stocks/${s.code}/`;
        a.append(el('h2', s.name), ...s.techs.map((t, i) => {
          const v = stateOf(t), row = el('div', '', 'today-row'), left = el('div');
          left.append(el('b', (s.techs.length > 1 ? `기법 ${i + 1} · ` : '') + t.title), el('span', v.text), el('span', v.asof, 'muted'));
          row.append(left, el('span', v.name, 'state' + (v.on ? ' on' : '')));
          return row;
        }));
        return a;
      }));
      return { tier };
    }
    if (page === 'alerts') {
      $('cb-alerts').append(...(d.length ? d.map(x => { const p = el('p'); p.append(el('b', x.at), document.createTextNode(' ' + x.text)); return p; })
        : [el('p', '아직 보낸 알림이 없습니다.')]));
      return { tier };
    }
    // 종목 상세: 기법을 고르면 왼쪽 요약과 차트가 함께 바뀐다 (차트는 chart.js 가 onTech 를 부른다)
    const onTech = i => {
      const t = d.techs[i], v = stateOf(t), s = t.stats, now = $('cb-state');
      $('cb-title').textContent = t.title;
      $('cb-why').textContent = t.why;
      now.className = 'now' + (v.on ? ' on' : '');
      now.replaceChildren(el('strong', v.name), el('span', v.text), el('span', v.asof, 'muted'));
      const dl = el('dl', '', 'stats');
      for (const [k, x] of [['포착', s.n + '번'], ['수익이 난 비율', Math.round(s.win / s.n * 100) + '%'], ['평균 결과', (s.avg > 0 ? '+' : '') + s.avg.toFixed(1) + '%'],
        ['손실', s.n - s.win + '번'], ['가장 큰 손실', s.worst.toFixed(1) + '%']]) {
        const row = el('div'); row.append(el('dt', k), el('dd', x)); dl.append(row);
      }
      $('cb-stats').replaceChildren(dl);
      $('cb-how').textContent = (t.kind === 'inst' ? '포착과 종료 다음 거래일 시가에 사고판 결과입니다.' : '포착 다음 거래일 시가에 사서 석 달 보유한 결과입니다.') + ` ${s.from}년부터 끝난 포착을 모두 셌고, 비용과 배당은 넣지 않았습니다.`;
      [...$('cb-techs').children].forEach((b, k) => b.setAttribute('aria-pressed', k === i));
    };
    const pick = [];
    if (d.techs.length > 1) d.techs.forEach((t, i) => $('cb-techs').append(button(`기법 ${i + 1} · ${t.title}`, () => pick[0]?.(i), '')));
    else $('cb-techs').remove(), document.body.append(Object.assign(el('div'), { id: 'cb-techs', hidden: true }));
    return { tier, techs: d.techs, onTech, pick };
  }
  if (page !== 'stock') return { tier };

  // 3) 종목 화면: 사례 수와 댓글
  let cases;
  try { cases = (await get('/stocks/' + code)).cases; } catch { return { tier }; }
  $('cb-more').textContent = {
    guest: '무료 회원은 실패 사례를 포함해 3건을 볼 수 있고 댓글을 쓸 수 있습니다.',
    free: '유료 회원은 종목의 모든 기법과 현재 상태를 볼 수 있습니다. 유료 회원은 준비 중입니다.',
    paid: ''
  }[tier];
  if (tier === 'paid') { const a = el('a', '유료 전용 화면에서 모든 기법과 현재 상태 보기'); a.href = `/members/stocks/${code}/`; $('cb-more').append(a); }

  // 댓글: 비회원은 읽기만, 무료 회원은 쓰기, 유료 회원은 댓글 없음
  if (tier === 'paid') return { tier, cases };
  const list = $('cb-talk'), foot = $('cb-write'), url = `${A.base}/stocks/${code}/comments`;
  $('talk').hidden = false;
  if ($('tab-talk')) $('tab-talk').hidden = false;
  const say = el('p', '', 'muted'); say.setAttribute('role', 'status');
  const draw = rows => {
    if ($('tab-talk')) $('tab-talk').textContent = `댓글 ${rows.length}`;
    list.replaceChildren(...rows.map(c => {
      const li = el('li'), head = el('div', '', 'c-head');
      head.append(el('b', c.name), el('time', c.at, 'muted'));
      if (tier === 'free') head.append(c.mine ? button('삭제', () => send({ action: 'delete', id: c.id }))
        : c.reported ? el('span', '신고함', 'muted') : button('신고', () => send({ action: 'report', id: c.id })));
      li.append(head, el('p', c.text));         // textContent 로만 넣어 글 속의 코드가 실행되지 않는다
      return li;
    }));
    if (!rows.length) list.append(el('li', '아직 댓글이 없습니다.', 'muted'));
  };
  async function send(body) {
    say.textContent = '';
    try {
      const r = await fetch(url, body && { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
      const d = await r.json();
      if (!r.ok) { say.textContent = d.error; return false; }
      draw(d);
      return true;
    } catch { say.textContent = '연결하지 못했습니다. 잠시 뒤 다시 시도하세요.'; return false; }
  }
  if (tier === 'free') {
    const form = el('form'), label = el('label', '댓글 쓰기'), text = el('textarea'), go = el('button', '등록', 'cta');
    text.maxLength = 500; text.rows = 3; text.required = true; text.id = 'cb-text'; label.htmlFor = 'cb-text';
    form.append(label, text, go);
    form.onsubmit = async e => {
      e.preventDefault();
      go.disabled = true;
      if (await send({ action: 'write', text: text.value })) text.value = '';
      go.disabled = false;
    };
    foot.append(form, el('p', '500자까지 쓸 수 있습니다. 매수·매도 권유, 광고, 개인정보는 올릴 수 없습니다. 유료 회원이 되면 댓글을 쓸 수 없습니다.', 'muted'));
  } else {
    const p = el('p', '댓글을 쓰려면 회원 가입이 필요합니다. ');
    p.append(button('무료 회원 가입', A.join));
    foot.append(p);
  }
  foot.append(say);
  send();
  return { tier, cases };
})();
