/* zotero-arxiv-daily 轻量交互：深浅主题切换、论文关键词筛选与代码仓过滤 */
(() => {
  const THEME_KEY = 'zotero-arxiv-theme';
  const root = document.documentElement;
  const toggleBtn = document.querySelector('[data-theme-toggle]');

  if (toggleBtn) {
    const syncLabel = (theme) => {
      const label = theme === 'dark' ? '切换到浅色模式' : '切换到深色模式';
      toggleBtn.setAttribute('aria-label', label);
      toggleBtn.setAttribute('title', label);
    };
    syncLabel(root.dataset.theme || 'light');
    toggleBtn.addEventListener('click', () => {
      const next = root.dataset.theme === 'dark' ? 'light' : 'dark';
      localStorage.setItem(THEME_KEY, next);
      root.dataset.theme = next;
      syncLabel(next);
    });
  }

  const searchInput = document.querySelector('[data-paper-search]');
  const codeToggle = document.querySelector('[data-code-only]');
  const cards = Array.from(document.querySelectorAll('[data-paper-card]'));
  const outlineItems = Array.from(document.querySelectorAll('[data-outline-item]'));
  const outlineLinks = Array.from(document.querySelectorAll('[data-outline-link]'));
  const statusEl = document.querySelector('[data-filter-status]');
  const emptyEl = document.querySelector('[data-filter-empty]');

  if (cards.length > 0) {
    let codeOnly = false;
    const applyFilter = () => {
      const q = searchInput ? searchInput.value.trim().toLowerCase() : '';
      let visible = 0;
      for (const card of cards) {
        const hasCode = card.dataset.hasCode === '1';
        const textOk = !q || (card.dataset.search || '').toLowerCase().includes(q);
        const show = (!codeOnly || hasCode) && textOk;
        card.classList.toggle('is-hidden', !show);
        if (show) visible += 1;
      }
      for (const item of outlineItems) {
        const hasCode = item.dataset.hasCode === '1';
        const textOk = !q || (item.dataset.search || '').toLowerCase().includes(q);
        item.classList.toggle('is-hidden', !((!codeOnly || hasCode) && textOk));
      }
      if (statusEl) {
        statusEl.textContent = (q || codeOnly) ? `匹配 ${visible} / ${cards.length} 篇` : `共 ${cards.length} 篇`;
      }
      if (emptyEl) {
        emptyEl.classList.toggle('is-hidden', visible > 0);
      }
    };

    if (searchInput) searchInput.addEventListener('input', applyFilter);
    if (codeToggle) {
      codeToggle.addEventListener('click', () => {
        codeOnly = !codeOnly;
        codeToggle.classList.toggle('is-active', codeOnly);
        codeToggle.setAttribute('aria-pressed', codeOnly ? 'true' : 'false');
        applyFilter();
      });
    }

    /* 右侧大纲滚动高亮（Scrollspy） */
    if ('IntersectionObserver' in window && outlineLinks.length > 0) {
      const linkMap = new Map(outlineLinks.map((a) => [a.dataset.outlineLink, a]));
      let activeId = null;
      const setActive = (id) => {
        if (!id || id === activeId) return;
        activeId = id;
        for (const a of outlineLinks) {
          a.classList.toggle('is-active', a.dataset.outlineLink === id);
        }
        const cur = linkMap.get(id);
        if (cur) cur.scrollIntoView({ block: 'nearest' });
      };
      const io = new IntersectionObserver(
        (entries) => {
          const vis = entries.filter((e) => e.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
          if (vis.length > 0) setActive(vis[0].target.id);
        },
        { rootMargin: '-80px 0px -65% 0px', threshold: 0 }
      );
      for (const card of cards) io.observe(card);
    }
  }
})();
