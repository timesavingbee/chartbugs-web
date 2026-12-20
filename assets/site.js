// 좁은 화면에서는 메뉴를 접어 두고, 지금 보는 항목을 메뉴에 표시한다.
(() => {
  const menu = document.querySelector('.cb-menu');
  const narrow = matchMedia('(max-width:1000px)');
  const fit = () => { menu.open = !narrow.matches; };
  fit();
  narrow.addEventListener('change', fit);
  const links = [...menu.querySelectorAll('a[href^="#"]')];
  const targets = links.map(a => document.getElementById(a.hash.slice(1)));
  links.forEach(a => a.addEventListener('click', () => { if (narrow.matches) menu.open = false; }));
  const mark = () => {
    let now = 0;
    targets.forEach((t, i) => { if (t && t.getBoundingClientRect().top < 120) now = i; });
    if (innerHeight + scrollY >= document.documentElement.scrollHeight - 4 && scrollY > 0) now = links.length - 1;
    links.forEach((a, i) => a.classList.toggle('on', i === now));
  };
  addEventListener('scroll', mark, { passive: true });
  addEventListener('resize', mark);
  addEventListener('hashchange', mark);
  mark();
})();
