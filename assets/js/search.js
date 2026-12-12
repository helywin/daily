(() => {
  const form = document.querySelector('.query');
  const input = document.getElementById('search-input');
  const summary = document.getElementById('search-summary');
  const results = document.getElementById('search-results');
  const examples = document.getElementById('examples');
  const more = document.getElementById('more');
  const help = summary.textContent;
  const decoder = document.createElement('textarea');
  let index;
  let request = 0;
  let timer;
  let composing = false;

  function text(value) {
    decoder.innerHTML = value;
    return decoder.value.replace(/\s+/g, ' ').trim();
  }
  const fold = value => value.normalize('NFKC').toLowerCase();
  function prepare(post) {
    const content = text(post.content);
    let offset = 0;
    const sections = [];
    for (const [id, heading] of post.sections || []) {
      const title = text(heading);
      const start = content.indexOf(title, offset);
      if (start < 0) continue;
      sections.push({ id, title, start, key: fold(title) });
      offset = start + title.length;
    }
    return {
      url: post.url, date: post.date, sections, content,
      title: text(post.title), description: text(post.description),
      body: fold(content),
      info: fold([post.date, post.tags, post.title, post.description].join(' ')),
    };
  }
  async function load() {
    const offline = document.getElementById('offline-index');
    if (offline) return JSON.parse(offline.textContent).map(prepare);
    const response = await fetch(form.dataset.index);
    if (!response.ok) throw new Error('HTTP ' + response.status);
    return (await response.json()).map(prepare);
  }

  function match(post, terms) {
    if (!terms.every(term => post.body.includes(term) || post.info.includes(term))) return;
    // Score the sections within a matching issue. An AND search may span sections.
    let best;
    let score = 0;
    for (const [i, section] of post.sections.entries()) {
      const body = post.body.slice(section.start, post.sections[i + 1]?.start);
      const weight = terms.reduce((sum, term) =>
        sum + (section.key.includes(term) ? 6 : body.includes(term) ? 2 : 0), 0);
      if (!weight) continue;
      const rank = weight - (/^(摘要|参考资料|今日结论)$/.test(section.title) ? 1 : 0);
      if (rank > score) {
        score = rank;
        best = section;
      }
    }
    return { post, best, score: score + terms.filter(t => post.info.includes(t)).length };
  }

  function excerpt({ post, best }, terms) {
    if (!best) return post.description;
    const start = best.start + best.title.length;
    const end = post.sections[post.sections.indexOf(best) + 1]?.start;
    const body = post.content.slice(start, end);
    const normalized = fold(body);
    const hits = terms.map(t => normalized.indexOf(t)).filter(i => i >= 0);
    const at = hits.length ? Math.min(...hits) : 0;
    const before = body.slice(0, at);
    const boundary = Math.max(before.lastIndexOf('。'), before.lastIndexOf('！'), before.lastIndexOf('？')) + 1;
    const cut = at - boundary > 75;
    const from = cut ? at - 38 : boundary;
    let snippet = body.slice(from, from + 155).trim();
    if (body.length > from + 155) {
      const end = snippet.lastIndexOf('。');
      snippet = end > Math.max(at - from, 65) ? snippet.slice(0, end + 1) : snippet + '…';
    }
    return (cut ? '…' : '') + snippet;
  }
  function highlight(node, value, pattern) {
    let start = 0;
    for (const hit of value.matchAll(pattern)) {
      const mark = document.createElement('mark');
      mark.textContent = hit[0];
      node.append(value.slice(start, hit.index), mark);
      start = hit.index + hit[0].length;
    }
    node.append(value.slice(start));
  }
  function render(matches, terms) {
    const pattern = new RegExp(terms.sort((a,b) => b.length - a.length)
      .map(term => term.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|'), 'giu');
    let offset = 0;
    function page() {
      const rows = document.createDocumentFragment();
      for (const hit of matches.slice(offset, offset + 12)) {
        const { post, best } = hit;
        const row = document.createElement('article');
        row.className = 'issue';
        row.innerHTML = '<time></time><div><h3><a></a></h3><p></p></div>';
        const date = row.querySelector('time');
        date.dateTime = post.date;
        date.textContent = post.date.replaceAll('-', '.');
        const link = row.querySelector('a');
        link.href = post.url + (best ? '#' + best.id : '');
        const lead = post.sections.find(s => /^1\. /.test(s.title));
        highlight(link, (best || lead || post).title.replace(/^\d+\. /, ''), pattern);
        highlight(row.querySelector('p'), excerpt(hit, terms), pattern);
        rows.append(row);
      }
      results.append(rows);
      offset += 12;
      more.hidden = offset >= matches.length;
    }
    page();
    more.onclick = page;
  }

  async function run() {
    const id = ++request;
    const query = input.value.trim().slice(0, 200);
    const url = new URL(location.href);
    if (query) url.searchParams.set('q', query);
    else url.searchParams.delete('q');
    try { history.replaceState(null, '', url); } catch {}
    results.replaceChildren();
    more.hidden = true;
    examples.hidden = Boolean(query);
    if (!query) {
      summary.textContent = help;
      return;
    }
    const terms = [...new Set(fold(query).split(/\s+/))];
    summary.textContent = '正在搜索…';
    try {
      index ||= load();
      const posts = await index;
      if (id !== request) return;
      const matches = posts.map(post => match(post, terms)).filter(Boolean)
        .sort((a, b) => b.score - a.score || b.post.date.localeCompare(a.post.date));
      summary.textContent = matches.length
        ? '找到 ' + matches.length + ' 期，点击标题可阅读相关内容。'
        : '没有找到同时包含这些词的日报。试试减少关键词或换个说法。';
      render(matches, terms);
    } catch {
      index = null;
      if (id === request) summary.textContent = '搜索索引未能加载。请重新搜索，或按日期查看归档。';
    }
  }

  function schedule() {
    clearTimeout(timer);
    if (!composing) timer = setTimeout(run, 220);
  }
  input.addEventListener('compositionstart', () => { composing = true; clearTimeout(timer); });
  input.addEventListener('compositionend', () => { composing = false; schedule(); });
  input.addEventListener('input', schedule);
  form.addEventListener('submit', event => {
    event.preventDefault();
    clearTimeout(timer);
    run();
  });
  input.value = new URLSearchParams(location.search).get('q')?.slice(0, 200) || '';
  if (input.value) run();
})();
