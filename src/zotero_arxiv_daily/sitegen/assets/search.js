/* 全站检索：按月加载索引分片，在标题、作者与机构中匹配关键词 */
(() => {
  'use strict';

  const $ = (selector, scope = document) => scope.querySelector(selector);
  const form = $('[data-global-search]');
  const input = form ? $('input[name="q"]', form) : null;
  const codeBtn = $('[data-search-code]');
  const statusEl = $('[data-search-status]');
  const resultsEl = $('[data-search-results]');
  const manifestEl = $('#search-manifest');
  if (!form || !input || !statusEl || !resultsEl || !manifestEl) return;

  let manifest;
  try {
    manifest = JSON.parse(manifestEl.textContent);
  } catch (error) {
    return;
  }

  const MAX_RESULTS = 200;
  const WEEKDAYS = ['周日', '周一', '周二', '周三', '周四', '周五', '周六'];
  const weekdayOf = (day) => WEEKDAYS[new Date(`${day}T00:00:00Z`).getUTCDay()];

  let papers = null;
  let loading = null;
  let timer = null;
  let codeOnly = false;

  const setStatus = (text) => {
    statusEl.textContent = text;
  };

  /* 索引分片：每篇论文是 [日期, 名次, 标题, 作者, 机构, 相似度, 是否含代码] */
  const loadIndex = () => {
    if (loading) return loading;
    loading = Promise.all(
      manifest.months.map((month) =>
        fetch(`assets/search/${month}.json`)
          .then((response) => {
            if (!response.ok) throw new Error(`HTTP ${response.status}`);
            return response.json();
          })
          .then((shard) => shard.papers || []),
      ),
    )
      .then((shards) => {
        papers = shards.flat();
        for (const paper of papers) {
          paper.searchText = `${paper[2]} ${paper[3]} ${paper[4]}`.toLowerCase();
        }
      })
      .catch((error) => {
        loading = null;
        throw error;
      });
    return loading;
  };

  /* 把命中的关键词包进 <mark>，全程用文本节点，不拼 HTML */
  const highlight = (parent, text, terms) => {
    const lower = text.toLowerCase();
    let cursor = 0;
    while (cursor < text.length) {
      let hit = -1;
      let hitTerm = '';
      for (const term of terms) {
        const at = lower.indexOf(term, cursor);
        if (at >= 0 && (hit < 0 || at < hit)) {
          hit = at;
          hitTerm = term;
        }
      }
      if (hit < 0) {
        parent.appendChild(document.createTextNode(text.slice(cursor)));
        break;
      }
      if (hit > cursor) parent.appendChild(document.createTextNode(text.slice(cursor, hit)));
      const mark = document.createElement('mark');
      mark.textContent = text.slice(hit, hit + hitTerm.length);
      parent.appendChild(mark);
      cursor = hit + hitTerm.length;
    }
  };

  const resultItem = (paper, terms) => {
    const [day, rank, title, authors, affiliations, score] = paper;
    const item = document.createElement('li');
    item.className = 'result-item';

    const rankEl = document.createElement('span');
    rankEl.className = 'result-rank';
    rankEl.textContent = `#${String(rank).padStart(2, '0')}`;

    const body = document.createElement('div');
    const link = document.createElement('a');
    link.className = 'result-title';
    link.href = `daily/${day}.html#paper-${rank}`;
    link.lang = 'en';
    highlight(link, title, terms);
    const meta = document.createElement('p');
    meta.className = 'result-meta';
    highlight(meta, [authors, affiliations].filter(Boolean).join(' · '), terms);
    body.append(link, meta);

    const scoreEl = document.createElement('span');
    scoreEl.className = 'result-score';
    scoreEl.textContent = score;

    item.append(rankEl, body, scoreEl);
    return item;
  };

  const render = (matches, terms) => {
    resultsEl.replaceChildren();
    let currentDay = null;
    let list = null;
    for (const paper of matches.slice(0, MAX_RESULTS)) {
      if (paper[0] !== currentDay) {
        currentDay = paper[0];
        const section = document.createElement('section');
        section.className = 'result-day';
        const heading = document.createElement('h2');
        const dayLink = document.createElement('a');
        dayLink.href = `daily/${currentDay}.html`;
        dayLink.textContent = currentDay;
        const weekday = document.createElement('span');
        weekday.textContent = weekdayOf(currentDay);
        heading.append(dayLink, weekday);
        list = document.createElement('ol');
        list.className = 'result-list';
        section.append(heading, list);
        resultsEl.appendChild(section);
      }
      list.appendChild(resultItem(paper, terms));
    }
  };

  const syncUrl = (query) => {
    try {
      const url = new URL(window.location.href);
      if (query) url.searchParams.set('q', query);
      else url.searchParams.delete('q');
      window.history.replaceState(null, '', url);
    } catch (error) {
      /* 本地文件打开时部分浏览器不允许改写地址，忽略 */
    }
  };

  const run = () => {
    const query = input.value.trim();
    const terms = query.toLowerCase().split(/\s+/).filter(Boolean);
    syncUrl(query);
    if (!terms.length && !codeOnly) {
      resultsEl.replaceChildren();
      setStatus(
        manifest.papers
          ? `已收录 ${manifest.months.length} 个月共 ${manifest.papers} 篇，输入关键词开始检索。`
          : '暂无已归档的论文。',
      );
      return;
    }
    if (!papers) setStatus('正在加载索引…');
    loadIndex()
      .then(() => {
        if (input.value.trim() !== query) return;
        const matches = papers.filter(
          (paper) =>
            (!codeOnly || paper[6] === 1) &&
            terms.every((term) => paper.searchText.includes(term)),
        );
        render(matches, terms);
        setStatus(
          matches.length > MAX_RESULTS
            ? `匹配 ${matches.length} 篇，显示最近 ${MAX_RESULTS} 篇`
            : `匹配 ${matches.length} 篇`,
        );
      })
      .catch(() => setStatus('索引加载失败，请稍后重试。'));
  };

  form.addEventListener('submit', (event) => {
    event.preventDefault();
    window.clearTimeout(timer);
    run();
  });

  input.addEventListener('input', () => {
    window.clearTimeout(timer);
    timer = window.setTimeout(run, 160);
  });

  if (codeBtn) {
    codeBtn.addEventListener('click', () => {
      codeOnly = !codeOnly;
      codeBtn.setAttribute('aria-pressed', String(codeOnly));
      run();
    });
  }

  document.addEventListener('keydown', (event) => {
    if (event.defaultPrevented || event.metaKey || event.ctrlKey || event.altKey) return;
    const target = event.target;
    const typing =
      target instanceof HTMLElement &&
      (target.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName));
    if (typing) {
      if (event.key === 'Escape' && target === input) {
        input.value = '';
        run();
        input.blur();
      }
      return;
    }
    if (event.key === '/') {
      event.preventDefault();
      input.focus();
    }
  });

  const initial = new URLSearchParams(window.location.search).get('q');
  if (initial) input.value = initial;
  else input.focus();
  run();
})();
