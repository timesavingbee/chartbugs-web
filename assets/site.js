// 좁은 화면에서는 메뉴를 접어 두고, 매크로 메뉴에 지금 보는 위치를 표시하고, 탭을 만든다.
(() => {
  // 다크(기본)·라이트 전환. 고른 값은 이 브라우저에만 저장한다
  const root = document.documentElement, btn = document.querySelector('.cb-theme');
  const name = () => { const t = (root.dataset.theme === 'light' ? '다크' : '라이트') + ' 모드로 바꾸기'; btn.title = t; btn.setAttribute('aria-label', t); };
  name();
  btn.addEventListener('click', () => {
    const t = root.dataset.theme === 'light' ? 'dark' : 'light';
    root.dataset.theme = t;
    try { localStorage.setItem('cb-theme', t); } catch { /* 저장이 막힌 브라우저에서는 이 화면에서만 바뀐다 */ }
    name();
    dispatchEvent(new Event('cb-theme'));        // 캔버스 차트는 이 신호를 받고 다시 그린다
  });

  const menu = document.querySelector('.cb-menu'), narrow = matchMedia('(max-width:1000px)');
  const fit = () => { menu.open = !narrow.matches; };
  fit();
  narrow.addEventListener('change', fit);
  menu.addEventListener('click', e => { if (narrow.matches && e.target.closest('a')) menu.open = false; });

  const links = [...menu.querySelectorAll('li a[href^="#"]')], targets = links.map(a => document.getElementById(a.hash.slice(1)));
  if (links.length) {
    const mark = () => {
      let now = 0;
      targets.forEach((t, i) => { if (t && t.getBoundingClientRect().top < 120) now = i; });
      if (innerHeight + scrollY >= document.documentElement.scrollHeight - 4 && scrollY > 0) now = links.length - 1;
      links.forEach((a, i) => a.classList.toggle('on', i === now));
    };
    for (const t of ['scroll', 'resize', 'hashchange']) addEventListener(t, mark, { passive: true });
    mark();
  }

  // 탭: 스크립트가 없으면 모든 내용이 차례로 보인다
  document.querySelectorAll('[data-tabs]').forEach(box => {
    const parts = [...box.children].filter(x => x.tagName === 'SECTION'), bar = document.createElement('div');
    bar.className = 'tabs'; bar.setAttribute('role', 'tablist');
    const tabs = parts.map(p => {
      const b = document.createElement('button');
      b.type = 'button'; b.textContent = p.querySelector('h2').textContent;
      b.id = 'tab-' + p.id; b.setAttribute('role', 'tab'); b.setAttribute('aria-controls', p.id);
      p.setAttribute('role', 'tabpanel'); p.setAttribute('aria-labelledby', b.id);
      p.querySelector('h2').classList.add('sr');
      b.hidden = p.hidden;                         // 댓글은 회원 서버가 있을 때만 보인다
      b.onclick = () => open(p);
      bar.append(b);
      return b;
    });
    const open = p => parts.forEach((x, i) => {
      const on = x === p;
      x.classList.toggle('off', !on);
      tabs[i].setAttribute('aria-selected', on); tabs[i].tabIndex = on ? 0 : -1;
    });
    bar.addEventListener('keydown', e => {
      const step = { ArrowLeft: -1, ArrowRight: 1 }[e.key], list = tabs.filter(b => !b.hidden);
      if (!step) return;
      const b = list[(list.indexOf(document.activeElement) + step + list.length) % list.length];
      b.focus(); b.click();
    });
    box.prepend(bar);
    const want = parts.find(p => '#' + p.id === location.hash && !p.hidden);
    open(want || parts[0]);
  });
})();
