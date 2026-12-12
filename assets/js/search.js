(() => {
  const form = document.querySelector('.query');
  const input = document.getElementById('search-input');
  const summary = document.getElementById('search-summary');
  const results = document.getElementById('search-results');
  const showGraph = document.getElementById('show-graph');
  const more = document.getElementById('more');
  const discovery = document.querySelector('.discovery');
  const { load, url, search } = window.DailyIndex;
  let request = 0;
  let timer;
  let composing = false;
  const fold = value => value.normalize('NFKC').toLowerCase();

  function excerpt(body, terms) {
    const normalized = fold(body);
    const hits = terms.map(t => normalized.indexOf(t)).filter(i => i >= 0);
    const at = hits.length ? Math.min(...hits) : 0;
    const before = body.slice(0, at);
    const boundary = Math.max(before.lastIndexOf('。'), before.lastIndexOf('！'), before.lastIndexOf('？')) + 1;
    const cut = at - boundary > 72;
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

  function result([date, path, title, body, card, quote], terms, pattern) {
    const row = document.createElement('article');
    row.className = 'issue';
    row.innerHTML = '<time></time><div><h3><a></a></h3><p></p></div>';
    const time = row.querySelector('time');
    time.dateTime = date;
    time.textContent = date.replaceAll('-', '.');
    const link = row.querySelector('a');
    link.href = url(path);
    highlight(link, title.replace(/^\d+\. /, ''), pattern);
    const snippet = quote && terms.every(term => fold(title).includes(term)) ? quote : excerpt(body, terms);
    highlight(row.querySelector('p'), snippet, pattern);
    if (card) {
      const [key, id, question] = card;
      const explore = document.createElement('a');
      explore.className = 'explore-link';
      explore.textContent = '同题阅读 · ' + question;
      explore.href = '?topic=' + key + '&item=' + id;
      row.querySelector('div').append(explore);
    }
    return row;
  }

  function retry(id, action) {
    if (id !== request) return;
    summary.textContent = '这部分数据没能加载，请稍后重试。';
    more.textContent = '重新加载';
    more.hidden = false;
    more.disabled = false;
    more.onclick = action;
  }

  async function run() {
    const id = ++request;
    const query = input.value.trim().slice(0, 200);
    const here = new URL(location.href);
    if (query && !here.searchParams.has('q')) showGraph.href = here.href;
    if (query) here.searchParams.set('q', query);
    else here.searchParams.delete('q');
    if (query) {
      here.searchParams.delete('topic');
      here.searchParams.delete('item');
      here.searchParams.delete('compare');
    }
    try { history.replaceState(null, '', here); } catch {}
    results.replaceChildren();
    more.hidden = true;
    more.disabled = false;
    more.onclick = null;
    showGraph.hidden = !query;
    discovery.hidden = Boolean(query);
    summary.textContent = '';
    if (!query) {
      const loading = setTimeout(() => {
        if (request === id) summary.textContent = '正在打开问题图谱…';
      }, 400);
      try {
        await window.DailyGraph.open(here.searchParams);
        if (request === id) summary.textContent = '';
      } catch {
        if (id === request) discovery.hidden = true;
        retry(id, run);
      } finally {
        clearTimeout(loading);
      }
      return;
    }

    const terms = [...new Set(fold(query).split(/\s+/).filter(Boolean))];
    const pattern = new RegExp([...terms].sort((a, b) => b.length - a.length)
      .map(t => t.replace(/[.*+?^$(){}|[\]\\]/g, '\\$&')).join('|'), 'giu');
    let cursor;
    let hits = [];
    let shown = 0;

    async function page() {
      if (id !== request) return;
      more.disabled = true;
      summary.textContent = '正在搜索…';
      try {
        cursor ||= await search(terms);
        // Bound the work per interaction, including rare combinations that
        // have no common day in the latest time slice.
        for (let i = 0; i < 3 && !hits.length && cursor.more; i++) {
          if (id !== request) return;
          hits = await cursor.next();
        }
        if (id !== request) return;
        const data = await Promise.all(hits.slice(0, 8).map(hit => load('s/' + hit.day + '/' + hit.section)));
        if (id !== request) return;
        results.append(...data.map(section => result(section, terms, pattern)));
        shown += data.length;
        hits.splice(0, data.length);
        more.disabled = false;
        more.hidden = !hits.length && !cursor.more;
        more.textContent = hits.length ? '查看更多' : '继续查找更早的日报';
        if (shown) {
          summary.textContent = (more.hidden ? '共找到 ' : '已显示 ') + shown + ' 期，点击标题直达相关段落。';
        } else {
          summary.textContent = cursor.more ? '这段时间没有匹配项，可以继续往前查。' :
            '没有找到同时包含这些词的日报。试试减少关键词或换个说法。';
        }
      } catch {
        retry(id, page);
      }
    }
    more.onclick = page;
    await page();
  }

  function schedule() {
    clearTimeout(timer);
    if (!composing) timer = setTimeout(run, 200);
  }
  input.addEventListener('compositionstart', () => { composing = true; clearTimeout(timer); });
  input.addEventListener('compositionend', () => { composing = false; schedule(); });
  input.addEventListener('input', schedule);
  form.addEventListener('submit', event => {
    event.preventDefault();
    clearTimeout(timer);
    run();
  });
  function restore() {
    clearTimeout(timer);
    input.value = new URLSearchParams(location.search).get('q')?.slice(0, 200) || '';
    run();
  }
  window.addEventListener('popstate', restore);
  restore();
})();
