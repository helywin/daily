(() => {
  const root = document.documentElement;
  const rail = document.querySelector('.rail');
  const menu = rail.querySelector('.contents');
  const settings = rail.querySelector('.reader-options');
  const toc = document.getElementById('toc');
  const report = document.getElementById('article-content');
  const headings = Array.from(report.querySelectorAll('h2'));
  const links = Array.from(toc.children);
  const wide = matchMedia('(min-width: 68.01rem)');
  let active = -1;

  // This tiny per-issue list is the only graph data the reader needs.
  const template = document.getElementById('topic-link');
  for (const [anchor, end, topic, id, question] of document.getElementById('related-works')?.data || []) {
    const heading = document.getElementById(anchor);
    const boundary = end && document.getElementById(end);
    if (!report.contains(heading) || (end && !report.contains(boundary))) continue;
    const link = template.content.firstElementChild.cloneNode(true);
    link.href += '?topic=' + topic + '&item=' + id;
    link.children[1].textContent = question;
    if (boundary) boundary.before(link);
    else report.append(link);
  }

  function setActive() {
    let next = headings.findLastIndex(heading => heading.getBoundingClientRect().top <= 106);
    if (window.scrollY + innerHeight >= document.documentElement.scrollHeight - 2) next = headings.length - 1;
    if (active === next) return;
    links[active]?.removeAttribute('aria-current');
    active = next;
    const link = links[next];
    if (!link) return;
    link.setAttribute('aria-current', 'location');
    if (wide.matches && menu.open) {
      const box = link.getBoundingClientRect();
      const view = toc.getBoundingClientRect();
      if (box.top < view.top || box.bottom > view.bottom) toc.scrollTop += box.top - view.top - view.height / 3;
    }
  }

  function layout() {
    menu.open = wide.matches;
    active = -1;
    links.forEach(link => link.removeAttribute('aria-current'));
    setActive();
  }
  layout();
  wide.addEventListener('change', layout);
  addEventListener('scroll', setActive, { passive: true });
  addEventListener('pageshow', setActive);

  toc.addEventListener('click', event => {
    if (event.target.closest('a') && !wide.matches) menu.open = false;
  });
  menu.addEventListener('toggle', () => {
    if (!menu.open) return;
    if (!wide.matches) settings.open = false;
    const here = links[active];
    if (here) toc.scrollTop = here.offsetTop - toc.offsetTop - toc.clientHeight / 3;
  });
  settings.addEventListener('toggle', () => {
    if (!wide.matches && settings.open) menu.open = false;
  });
  document.addEventListener('click', event => {
    if (!settings.contains(event.target)) settings.open = false;
    if (!wide.matches && !rail.contains(event.target)) menu.open = false;
  });
  document.addEventListener('keydown', event => {
    if (event.key !== 'Escape') return;
    const panel = settings.open ? settings : !wide.matches && menu.open ? menu : null;
    if (panel) {
      panel.open = false;
      panel.querySelector('summary').focus();
    }
  });

  settings.querySelectorAll('[data-preference]').forEach(group => {
    const key = group.dataset.preference;
    const update = () => {
      const value = root.dataset[key] || (key === 'size' ? 'normal' : 'serif');
      for (const button of group.children) {
        button.setAttribute('aria-pressed', String(button.dataset.value === value));
      }
    };
    update();
    group.addEventListener('click', event => {
      const value = event.target.dataset.value;
      if (!value) return;
      const body = report.getBoundingClientRect();
      const point = document.elementFromPoint(body.left + body.width / 2, innerHeight / 3);
      const current = report.contains(point) ? point : headings[active];
      const top = current?.getBoundingClientRect().top;
      root.dataset[key] = value;
      try { localStorage.setItem('daily-' + key, value); } catch {}
      update();
      if (current) window.scrollBy(0, current.getBoundingClientRect().top - top);
      setActive();
    });
  });

  if (navigator.clipboard) report.querySelectorAll('pre').forEach(pre => {
    const wrap = document.createElement('div');
    wrap.className = 'code-wrap';
    const button = document.createElement('button');
    button.className = 'copy';
    button.type = 'button';
    button.setAttribute('aria-live', 'polite');
    button.textContent = '复制代码';
    button.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(pre.textContent);
        button.textContent = '已复制';
      } catch {
        button.textContent = '请手动复制';
      }
      setTimeout(() => { button.textContent = '复制代码'; }, 1800);
    });
    pre.replaceWith(wrap);
    wrap.append(pre, button);
  });
})();
