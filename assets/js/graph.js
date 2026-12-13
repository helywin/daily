// Each step has a question, a small set of sibling projects and direct
// evidence. Dates and anchors come from Jekyll, never from guessed slugs.
(() => {
  const { load, url } = window.DailyIndex;
  const root = document.querySelector('.discovery');
  const domains = root.querySelector('#domains');
  const question = root.querySelector('#question');
  const chooser = root.querySelector('.questions');
  const alternatives = root.querySelector('#alternatives');
  const explore = root.querySelector('.explore');
  const branches = root.querySelector('.branches');
  const paths = root.querySelector('.paths');
  const works = root.querySelector('#works');
  const previous = root.querySelector('#previous-set');
  const next = root.querySelector('#next-set');
  const compare = root.querySelector('#compare');
  const evidence = root.querySelector('#evidence');
  const follow = root.querySelector('.follow');
  let catalog, topic, home, page, offset, selected, pinned;
  let stack = [];
  let revision = 0;
  let reading = 0;

  function element(tag, className, text) {
    const el = document.createElement(tag);
    if (className) el.className = className;
    if (text) el.textContent = text;
    return el;
  }

  function branchLink(row, title, item) {
    const link = element('a', null, title || row[2]);
    link.href = '?topic=' + row[0] + (item ? '&item=' + item : '');
    link.dataset.topic = row[0];
    if (row === topic) link.setAttribute('aria-current', 'true');
    return link;
  }

  function menu() {
    const fields = new Map();
    for (const row of catalog) {
      if (!fields.has(row[1])) fields.set(row[1], row);
    }
    fields.set(topic[1], topic);
    domains.replaceChildren(...Array.from(fields, ([name, row]) => branchLink(row, name)));
    question.textContent = topic[2];
    const others = catalog.filter(row => row[1] === topic[1] && row !== topic);
    alternatives.replaceChildren(...others.map(row => branchLink(row)));
    chooser.hidden = !others.length;
    chooser.open = false;
  }

  function draw() {
    const buttons = [...works.children];
    if (!buttons.length || !paths.clientWidth || !paths.clientHeight) return;
    paths.replaceChildren();
    const box = paths.getBoundingClientRect();
    const x = 10;
    const y = box.height * .5;
    const end = box.width - 6;
    function drawOne(tag, attrs, active) {
      const el = document.createElementNS('http://www.w3.org/2000/svg', tag);
      for (const [key, value] of Object.entries(attrs)) el.setAttribute(key, value);
      if (active) el.classList.add('lit');
      paths.append(el);
    }
    for (const button of buttons) {
      const rect = button.getBoundingClientRect();
      const target = rect.top + rect.height / 2 - box.top;
      const lit = button.getAttribute('aria-pressed') === 'true';
      const d = 'M' + x + ' ' + y + ' C' + end * .52 + ' ' + y + ' ' +
        end * .56 + ' ' + target + ' ' + end + ' ' + target;
      drawOne('path', { d }, lit);
      drawOne('circle', { cx: end, cy: target, r: lit ? 4.2 : 3.1 }, lit);
    }
    drawOne('circle', { cx: x, cy: y, r: 8.5 });
    drawOne('circle', { cx: x, cy: y, r: 3.5 }, true);
  }

  function detail(item, section) {
    const [, path, heading, body, , quote, source] = section;
    const article = element('article', 'extract');
    const date = element('time', null, item.date.replaceAll('-', '.'));
    date.dateTime = item.date;
    const byline = element('div', 'source-line');
    const anchor = pinned?.id === item.id && !works.querySelector(':disabled');
    byline.append(date, element('span', null, item.label + (anchor ? ' · 已固定' : '')));
    const title = heading.replace(/^(?:\d+\. |组件\s*\d+\s*[｜|]\s*)/, '');
    const sub = title.slice(item.label.length).replace(/^[：:｜\s]+/, '');
    const headline = element('h4', null, sub || title);
    const copy = element('p', null, quote || body.slice(0, 120) + (body.length > 120 ? '…' : ''));
    const read = element('a', 'jump', '读这一节');
    read.href = url(path);
    read.setAttribute('aria-label', '阅读 ' + item.label + ' 的日报原文');
    read.append(next.querySelector('svg').cloneNode(true));
    const links = element('div', 'read-links');
    links.append(read);
    if (source) {
      const citation = element('a', 'citation', source[0]);
      citation.href = source[1];
      citation.append(document.querySelector('.mast .external').cloneNode(true));
      links.append(citation);
    }
    article.append(byline, headline, copy, links);
    if (item.related) {
      const [name, peer, note] = item.related;
      const link = element('a', 'related-note', name + ' · ' + note);
      link.href = url(peer);
      article.append(link);
    }
    return article;
  }

  function neighbors(items) {
    const links = new Map();
    for (const item of items) {
      for (const key of Object.keys(item.cues)) {
        const row = catalog.find(x => x[0] === key && x[1] === topic[1]);
        if (row && row !== topic && !links.has(key)) {
          links.set(key, branchLink(row, item.label + ' · ' + row[2], item.id));
        }
      }
    }
    for (const row of catalog) {
      if (row[1] === topic[1] && row !== topic && !links.has(row[0])) {
        links.set(row[0], branchLink(row));
      }
    }
    follow.hidden = !links.size;
    follow.querySelector('nav').replaceChildren(...Array.from(links.values()).slice(0, 3));
  }

  const section = id => load('s/' + id.replace('-', '/'));

  // Keep the page still while replacing a topic and then its excerpt.
  function pending(message) {
    if (!evidence.hasAttribute('aria-busy')) explore.style.minHeight = explore.offsetHeight + 'px';
    evidence.setAttribute('aria-busy', 'true');
    evidence.replaceChildren(element('p', 'graph-progress', message));
  }

  function settled() {
    evidence.removeAttribute('aria-busy');
    explore.style.minHeight = '';
  }

  async function select(item, remember = true) {
    const token = ++reading;
    selected = item;
    if (remember && !root.hidden) {
      const state = '?topic=' + topic[0] + '&item=' + item.id + (pinned ? '&compare=' + pinned.id : '');
      try { history.replaceState(null, '', state); } catch {}
    }
    const items = pinned ? [pinned, item] : [item];
    for (const button of works.children) {
      button.setAttribute('aria-pressed', String(items.some(x => x.id === button.dataset.id)));
      button.disabled = pinned?.id === button.dataset.id;
    }
    root.classList.toggle('comparing', Boolean(pinned));
    compare.hidden = works.children.length < 2 && !pinned;
    compare.textContent = pinned ? '退出对照' : '对照阅读';
    draw();
    neighbors(items);
    pending('正在读取 ' + item.label + ' 的摘录…');
    try {
      const sections = await Promise.all(items.map(x => section(x.id)));
      if (token !== reading) return;
      const entries = items.map((x, i) => detail(x, sections[i]));
      if (pinned && topic[3]) entries.unshift(element('p', 'contrast-question', topic[3]));
      evidence.replaceChildren(...entries);
    } catch {
      if (token !== reading) return;
      const retry = element('button', 'jump', '原文摘录加载失败，点此重试');
      retry.onclick = () => select(item);
      evidence.replaceChildren(retry);
    } finally {
      if (token === reading) settled();
    }
  }

  function showSet(current, remember = true) {
    const visible = page.nodes.slice(offset, offset + 3);
    previous.hidden = !stack.length;
    next.hidden = offset + 3 >= page.nodes.length && page.older == null;
    works.replaceChildren(...visible.map(item => {
      const button = element('button');
      button.type = 'button';
      button.dataset.id = item.id;
      const lens = item.lenses[topic[0]];
      const cue = item.cues[topic[0]];
      const caption = lens || (cue.length <= 12 && cue !== item.label ? cue : item.date.replaceAll('-', '.'));
      button.append(element('span', null, item.label), element('small', null, caption));
      button.onclick = () => select(item);
      return button;
    }));
    const chosen = visible.find(x => x.id === current) || visible.find(x => x.id !== pinned?.id);
    return select(chosen, remember);
  }

  // Featured projects also live in the chronological pages. Remove only
  // those few duplicates, without keeping a growing set of every visited ID.
  async function archive(period) {
    if (period == null) return home;
    const data = await load('g/' + topic[0] + '-' + period);
    return {
      period, older: data.older,
      nodes: data.nodes.filter(x => !home.nodes.some(y => x.id === y.id)),
    };
  }

  async function move(back) {
    const version = ++revision;
    next.disabled = previous.disabled = true;
    try {
      let target = page;
      let start = offset + 3;
      if (back) {
        const [period, position] = stack.at(-1);
        target = await archive(period);
        start = position;
      } else if (start >= page.nodes.length) {
        start = 0;
        while (target.older != null) {
          target = await archive(target.older);
          if (version !== revision) return;
          if (target.nodes.length) break;
        }
        if (!target.nodes.length) {
          next.hidden = true;
          return;
        }
      }
      if (version !== revision) return;
      if (back) stack.pop();
      else stack.push([page.period, offset]);
      page = target;
      offset = start;
      await showSet();
    } catch {
      if (version !== revision) return;
      const retry = element('button', 'jump', '这一组加载失败，点此重试');
      retry.onclick = () => move(back);
      evidence.replaceChildren(retry);
    } finally {
      if (version === revision) next.disabled = previous.disabled = false;
    }
  }

  next.onclick = () => move(false);
  previous.onclick = () => move(true);
  compare.onclick = () => {
    if (pinned) {
      pinned = null;
      select(selected);
    } else {
      pinned = selected;
      select(page.nodes.slice(offset, offset + 3).find(x => x !== pinned));
    }
  };

  async function readTopic(key, params, avoid) {
    const data = await load('g/' + key);
    let id = params.get('item');
    const nodes = data.nodes.slice();
    // Two questions can share their top result. Only the question picker
    // seeks a fresh excerpt. Explicit article links keep their exact target.
    if (!id && avoid.includes(nodes[0].id)) {
      id = nodes.find(x => !avoid.includes(x.id))?.id;
    }
    async function locate(value) {
      if (!value || !/^\d{1,7}-\d{1,4}$/.test(value)) return;
      const local = nodes.find(x => x.id === value);
      if (local) return local;
      // A bookmark can refer to a much older project. Jump straight to its
      // dated page, including verified comparison notes, with no history scan.
      const period = Math.floor(Number(value.split('-')[0]) / 64);
      const past = await load('g/' + key + '-' + period).catch(() => null);
      return past?.nodes.find(x => x.id === value);
    }
    const [current, other] = await Promise.all([locate(id), locate(params.get('compare'))]);
    const anchor = current && other && other.id !== current.id ? other : null;
    for (const entry of [current, anchor]) {
      if (!entry) continue;
      const index = nodes.indexOf(entry);
      if (index < 0) nodes.unshift(entry);
      else if (index >= 3) nodes.unshift(...nodes.splice(index, 1));
    }
    if (anchor && !nodes.slice(0, 3).includes(current)) nodes.unshift(...nodes.splice(nodes.indexOf(current), 1));
    return { nodes, older: data.older, id, anchor };
  }

  async function open(params, avoid = []) {
    const version = ++revision;
    reading++;
    if (!catalog) {
      chooser.hidden = true;
      question.textContent = '正在打开问题图谱…';
      catalog = await load('g/index');
    }
    if (version !== revision) return;
    if (!catalog.length) {
      root.hidden = true;
      return;
    }
    // The catalog is already in memory when choosing a question. Reflect
    // the choice before waiting for the network and retire all old actions.
    topic = catalog.find(x => x[0] === params.get('topic')) || catalog[0];
    menu();
    pending('正在查找相关项目…');
    root.classList.remove('comparing');
    branches.hidden = follow.hidden = true;
    works.replaceChildren();
    paths.replaceChildren();
    try {
      const { nodes, older, id, anchor } = await readTopic(topic[0], params, avoid);
      if (version !== revision) return;
      pinned = anchor;
      home = page = { nodes, older };
      stack = [];
      offset = 0;
      next.disabled = previous.disabled = false;
      branches.hidden = false;
      await showSet(id, Boolean(id && !params.has('item')));
    } catch {
      if (version !== revision) return;
      settled();
      const retry = element('button', 'jump', '相关项目加载失败，点此重试');
      retry.onclick = () => open(params, avoid);
      evidence.replaceChildren(retry);
    }
  }

  root.addEventListener('click', event => {
    const link = event.target.closest('a[data-topic]');
    if (!link || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    const onDomain = domains.contains(link);
    const below = follow.contains(link);
    const avoid = chooser.contains(link) ? [selected?.id, pinned?.id] : [];
    const href = new URL(link.href);
    event.preventDefault();
    try { history.pushState(null, '', href); } catch {}
    open(href.searchParams, avoid);
    if (below) root.scrollIntoView({ block: 'start' });
    if (onDomain) domains.querySelector('[aria-current]')?.focus({ preventScroll: true });
    else chooser.querySelector('summary').focus({ preventScroll: true });
  });
  function closeOutside(event) {
    if (chooser.open && !chooser.contains(event.target)) chooser.open = false;
  }
  document.addEventListener('click', closeOutside);
  document.addEventListener('focusin', closeOutside);
  chooser.addEventListener('keydown', event => {
    if (event.key === 'Escape') {
      chooser.open = false;
      chooser.querySelector('summary').focus();
    }
  });
  new ResizeObserver(draw).observe(works);
  window.DailyGraph = { open };
})();
