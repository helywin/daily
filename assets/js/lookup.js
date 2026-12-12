// The same immutable data format works on Pages and from a file: URL.
// A script carries only its own JSON value. Share concurrent reads and bound
// the cache, so visiting more topics cannot keep the entire archive in memory.
(() => {
  const base = new URL(document.querySelector('.query').dataset.index, document.baseURI);
  const cache = new Map();
  const pending = new Map();
  const queue = [];
  let active = 0;

  function start() {
    if (active >= 8 || !queue.length) return;
    const { name, resolve, reject } = queue.shift();
    const script = document.createElement('script');
    script.src = new URL(name + '.js', base);
    active++;
    script.onload = script.onerror = () => {
      script.remove();
      pending.delete(name);
      if (script.data === undefined) reject(new Error('Missing data: ' + name));
      else {
        cache.set(name, script.data);
        if (cache.size > 72) cache.delete(cache.keys().next().value);
        resolve(script.data);
      }
      active--;
      start();
    };
    document.head.append(script);
  }

  function load(name) {
    if (!/^[a-z0-9/-]+$/.test(name)) throw new Error('Invalid index path');
    if (cache.has(name)) {
      const value = cache.get(name);
      cache.delete(name);
      cache.set(name, value);
      return Promise.resolve(value);
    }
    if (!pending.has(name)) {
      pending.set(name, new Promise((resolve, reject) => {
        queue.push({ name, resolve, reject });
        start();
      }));
    }
    return pending.get(name);
  }

  function url(path) {
    if (base.protocol !== 'file:') return path;
    return new URL('..' + path.replace(/\/(?=#|$)/, '/index.html'), base).href;
  }

  // Mirror build_index.py. Each pair or quartet carries its position, so
  // overlapping pieces must line up, even with repeated letters or emoji.
  function pieces(term) {
    const chars = Array.from(term);
    const keys = [];
    for (let i = 0; i < chars.length;) {
      const end = Math.min(i + 4, chars.length);
      const quartet = chars.slice(Math.max(0, end - 4), end).join('');
      if (/^[a-z0-9]{4}$/.test(quartet)) {
        keys.push({ key: quartet, offset: end - 4 });
        i = end;
      } else {
        const offset = Math.min(i, Math.max(0, chars.length - 2));
        keys.push({ key: chars.slice(offset, offset + 2).join(''), offset });
        i += 2;
      }
    }
    return keys;
  }

  function hash(key) {
    let value = 2166136261;
    for (const ch of key) value = Math.imul(value ^ ch.codePointAt(0), 16777619);
    return value >>> 0;
  }

  async function head(key) {
    const code = hash(key);
    const bucket = code % 512;
    let shard = 'h/' + bucket;
    let page = await load(shard);
    for (let shift = 9; Array.isArray(page); shift += 4) {
      shard += '-' + ((code >>> shift) & 15);
      page = await load(shard);
    }
    return { key, bucket, period: page[key] };
  }

  const STRIDE = 2 ** 24;
  function slots(parts, data, day) {
    let matches;
    for (const { key, offset } of parts) {
      const keep = new Set();
      let position = 0;
      for (const delta of data.get(key)[1][day]) {
        position += delta;
        if (position % STRIDE >= offset && (!matches || matches.has(position - offset))) {
          keep.add(position - offset);
        }
      }
      if (!keep.size) return [];
      matches = keep;
    }
    return new Set(Array.from(matches, n => Math.floor(n / STRIDE)));
  }

  // The AND condition applies to a whole issue. Rank its best heading for
  // a deep link, even when other query terms occur elsewhere in the issue.
  function rank(day, terms, data) {
    const scores = new Map();
    for (const parts of terms) {
      const weights = new Map();
      for (const slot of slots(parts, data, day)) {
        const section = Math.floor(slot / 2);
        const weight = !section ? 1 : (slot % 2 ? 2 : 6) - (section === 1 ? 1 : 0);
        weights.set(section, Math.max(weight, weights.get(section) || 0));
      }
      if (!weights.size) return null;
      for (const [section, w] of weights) scores.set(section, (scores.get(section) || 0) + w);
    }
    let best = 0;
    for (const [section, score] of scores) {
      if (score > (scores.get(best) || 0)) best = section;
    }
    return { day, section: best, score: scores.get(best) };
  }

  async function search(terms) {
    const patterns = terms.map(pieces);
    const keys = [...new Set(patterns.flat().map(x => x.key))];
    const heads = await Promise.all(keys.map(head));
    let pivot = heads.some(x => x.period == null) ? null :
      heads.reduce((a, b) => a.period <= b.period ? a : b);

    // Only follow periods that have evidence. One step always reads at
    // most 64 issue dates, regardless of how many years have been archived.
    async function next() {
      if (!pivot) return [];
      const { period } = pivot;
      const data = new Map(await Promise.all(heads.map(async ({ key, bucket }) => {
        const page = await load('p/' + period + '/' + bucket);
        return [key, page[key]];
      })));
      let earlier;
      let shortest;
      let complete = true;
      for (const [key, record] of data) {
        if (!record) {
          complete = false;
          continue;
        }
        const days = Object.keys(record[1]);
        if (!shortest || days.length < shortest.length) shortest = days;
        if (!earlier || (record[0] ?? -1) < (earlier.period ?? -1)) {
          earlier = { key, period: record[0] };
        }
      }
      if (!data.has(pivot.key) || !data.get(pivot.key)) throw new Error('Index out of sync');
      pivot = earlier.period == null ? null : earlier;
      if (!complete) return [];
      return shortest.filter(day => keys.every(key => data.get(key)[1][day]))
        .map(day => rank(day, patterns, data)).filter(Boolean)
        .sort((a, b) => b.score - a.score || b.day - a.day);
    }
    return { next, get more() { return pivot !== null; } };
  }

  window.DailyIndex = { load, url, search };
})();
