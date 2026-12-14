/* 每日 arXiv 精选 · 阅读端交互
   主题切换 · 本期筛选 · 大纲联动 · 键盘导航 · 阅读进度 · 相似度曲线 · 移动端大纲 */
(() => {
  'use strict';

  const root = document.documentElement;
  const $ = (selector, scope = document) => scope.querySelector(selector);
  const $$ = (selector, scope = document) => Array.from(scope.querySelectorAll(selector));
  const reducedMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const scrollBehavior = () => (reducedMotion() ? 'auto' : 'smooth');
  /* 吸顶页眉与工具栏的总高度：滚动定位和大纲高亮都以它为基准 */
  const stickyOffset = () => parseFloat(getComputedStyle(root).getPropertyValue('--sticky-offset')) || 76;

  /* ── 主题：默认跟随系统，手动切换后记住选择 ── */
  const THEME_KEY = 'zotero-arxiv-theme';
  const THEME_COLORS = { light: '#f7fbfd', dark: '#12131e' };
  const themeBtn = $('[data-theme-toggle]');
  const themeMeta = $('meta[name="theme-color"]');
  const systemDark = window.matchMedia ? window.matchMedia('(prefers-color-scheme: dark)') : null;

  const applyTheme = (theme) => {
    root.dataset.theme = theme;
    if (themeMeta) themeMeta.setAttribute('content', THEME_COLORS[theme]);
    if (themeBtn) {
      const label = theme === 'dark' ? '切换到浅色模式' : '切换到深色模式';
      themeBtn.setAttribute('aria-label', label);
      themeBtn.setAttribute('title', label);
    }
  };

  const storedTheme = () => {
    try {
      return localStorage.getItem(THEME_KEY);
    } catch (error) {
      return null;
    }
  };

  applyTheme(root.dataset.theme === 'dark' ? 'dark' : 'light');
  if (themeBtn) {
    themeBtn.addEventListener('click', () => {
      const next = root.dataset.theme === 'dark' ? 'light' : 'dark';
      try {
        localStorage.setItem(THEME_KEY, next);
      } catch (error) {
        /* 隐私模式下无法写入，忽略 */
      }
      applyTheme(next);
    });
  }
  if (systemDark && systemDark.addEventListener) {
    systemDark.addEventListener('change', (event) => {
      if (!storedTheme()) applyTheme(event.matches ? 'dark' : 'light');
    });
  }

  /* ── 本期论文与筛选 ── */
  const cards = $$('[data-paper-card]');
  const outlineItems = $$('[data-outline-item]');
  const outlineLinks = $$('[data-outline-link]');
  const outlineList = $('.outline-list');
  const searchInput = $('[data-paper-search]');
  const codeBtn = $('[data-code-only]');
  const expandBtn = $('[data-expand-abstracts]');
  const statusEl = $('[data-filter-status]');
  const emptyEl = $('[data-filter-empty]');
  const abstractBoxes = $$('.abstract-box');

  const linkById = new Map(outlineLinks.map((link) => [link.dataset.outlineLink, link]));
  const searchBlobs = new Map(
    cards.map((card) => [
      card,
      $$('.paper-title, .paper-byline, .overview dd', card)
        .map((el) => el.textContent)
        .join(' ')
        .toLowerCase(),
    ]),
  );

  let codeOnly = false;
  let curve = null;

  /* ── 大纲高亮：记录落在阅读带内的论文，取最靠上的一篇 ── */
  const inBand = new Set();
  let activeId = null;

  const revealInOutline = (link) => {
    if (!outlineList) return;
    const pad = 24;
    const top = link.offsetTop;
    const bottom = top + link.offsetHeight;
    if (top < outlineList.scrollTop + pad) {
      outlineList.scrollTop = Math.max(0, top - pad);
    } else if (bottom > outlineList.scrollTop + outlineList.clientHeight - pad) {
      outlineList.scrollTop = bottom - outlineList.clientHeight + pad;
    }
  };

  const setActive = (id) => {
    if (!id || id === activeId) return;
    activeId = id;
    for (const link of outlineLinks) {
      link.classList.toggle('is-active', link.dataset.outlineLink === id);
    }
    const current = linkById.get(id);
    if (current) revealInOutline(current);
    if (curve) curve.setActive(id);
  };

  const topmost = () => {
    let best = null;
    for (const card of inBand) {
      if (!best || card.getBoundingClientRect().top < best.getBoundingClientRect().top) best = card;
    }
    return best;
  };

  /* 滚到页尾时最后一篇够不到阅读带，直接把它标为当前 */
  const syncActive = () => {
    const atBottom =
      window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 2;
    if (atBottom) {
      const visible = cards.filter((card) => !card.hidden);
      if (visible.length) setActive(visible[visible.length - 1].id);
      return;
    }
    const best = topmost();
    if (best) setActive(best.id);
  };

  if ('IntersectionObserver' in window && cards.length) {
    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting && !entry.target.hidden) inBand.add(entry.target);
          else inBand.delete(entry.target);
        }
        syncActive();
      },
      { rootMargin: `-${stickyOffset() + 8}px 0px -55% 0px`, threshold: 0 },
    );
    for (const card of cards) observer.observe(card);
  }

  const applyFilter = () => {
    const terms = (searchInput ? searchInput.value : '')
      .trim()
      .toLowerCase()
      .split(/\s+/)
      .filter(Boolean);
    const visibleIds = new Set();
    for (const card of cards) {
      const show =
        (!codeOnly || card.dataset.hasCode === '1') &&
        terms.every((term) => searchBlobs.get(card).includes(term));
      card.hidden = !show;
      if (show) visibleIds.add(card.id);
    }
    for (const item of outlineItems) {
      const link = $('[data-outline-link]', item);
      item.hidden = !visibleIds.has(link ? link.dataset.outlineLink : '');
    }
    const visible = visibleIds.size;
    if (statusEl) {
      statusEl.textContent =
        terms.length || codeOnly ? `匹配 ${visible} / ${cards.length} 篇` : `共 ${cards.length} 篇`;
    }
    if (emptyEl) emptyEl.hidden = visible > 0;

    for (const card of [...inBand]) if (card.hidden) inBand.delete(card);
    const best = topmost();
    if (best) setActive(best.id);
    else if (visible) setActive(visibleIds.values().next().value);
    else activeId = null;
    if (!visible) {
      for (const link of outlineLinks) link.classList.remove('is-active');
      if (curve) curve.setActive(null);
    }

    /* 列表长度变了，滚动位置会漂：原位置的论文还在就留在那里，否则回到第一条匹配 */
    const anchor = cards.find((card) => card.id === activeId);
    const target = anchor && !anchor.hidden ? anchor : cards.find((card) => !card.hidden);
    if (target) target.scrollIntoView({ behavior: 'auto', block: 'start' });
  };

  if (searchInput) searchInput.addEventListener('input', applyFilter);
  if (codeBtn) {
    codeBtn.addEventListener('click', () => {
      codeOnly = !codeOnly;
      codeBtn.setAttribute('aria-pressed', String(codeOnly));
      applyFilter();
    });
  }

  /* ── 摘要：全部展开/收起；打印时临时展开 ── */
  if (expandBtn) {
    if (!abstractBoxes.length) expandBtn.hidden = true;
    expandBtn.addEventListener('click', () => {
      const open = expandBtn.getAttribute('aria-pressed') !== 'true';
      expandBtn.setAttribute('aria-pressed', String(open));
      const label = $('[data-expand-label]', expandBtn);
      if (label) label.textContent = open ? '收起摘要' : '展开摘要';
      for (const box of abstractBoxes) box.open = open;
    });
  }

  let closedForPrint = [];
  window.addEventListener('beforeprint', () => {
    closedForPrint = abstractBoxes.filter((box) => !box.open);
    for (const box of abstractBoxes) box.open = true;
  });
  window.addEventListener('afterprint', () => {
    for (const box of closedForPrint) box.open = false;
  });

  /* ── 键盘：/ 筛选，J/K 逐篇，C 仅看代码，E 摘要，T 主题 ── */
  const moveFocus = (delta) => {
    const visible = cards.filter((card) => !card.hidden);
    if (!visible.length) return;
    const line = stickyOffset() + 8;
    let current = -1;
    for (let i = 0; i < visible.length; i += 1) {
      if (visible[i].getBoundingClientRect().top <= line) current = i;
      else break;
    }
    const last = visible.length - 1;
    const atBottom =
      window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 2;
    let next;
    if (delta > 0) next = atBottom ? last : Math.min(last, current + 1);
    else next = atBottom ? Math.max(0, last - 1) : Math.max(0, current - 1);

    const card = visible[next];
    card.scrollIntoView({ behavior: scrollBehavior(), block: 'start' });
    const target = $('.paper-title a', card) || card;
    target.focus({ preventScroll: true });
    setActive(card.id);
  };

  const rail = $('.right-rail');
  const sheetBtn = $('[data-outline-open]');
  const backdrop = $('[data-sheet-backdrop]');
  const sheetClose = $('[data-sheet-close]');

  const setSheet = (open) => {
    if (!rail) return;
    rail.classList.toggle('is-open', open);
    if (backdrop) backdrop.classList.toggle('is-open', open);
    document.body.classList.toggle('is-locked', open);
    if (sheetBtn) sheetBtn.setAttribute('aria-expanded', String(open));
    if (open && sheetClose) sheetClose.focus();
    if (!open && sheetBtn && document.activeElement === sheetClose) sheetBtn.focus();
  };

  document.addEventListener('keydown', (event) => {
    if (event.defaultPrevented || event.metaKey || event.ctrlKey || event.altKey) return;
    const target = event.target;
    const typing =
      target instanceof HTMLElement &&
      (target.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName));
    if (typing) {
      if (event.key === 'Escape' && target === searchInput) {
        searchInput.value = '';
        applyFilter();
        searchInput.blur();
      }
      return;
    }
    if (event.key === 'Escape') {
      setSheet(false);
      return;
    }
    if (!cards.length) return;
    switch (event.key) {
      case '/':
        if (searchInput) {
          event.preventDefault();
          searchInput.focus();
        }
        break;
      case 'j':
      case 'J':
        event.preventDefault();
        moveFocus(1);
        break;
      case 'k':
      case 'K':
        event.preventDefault();
        moveFocus(-1);
        break;
      case 'c':
      case 'C':
        if (codeBtn) {
          event.preventDefault();
          codeBtn.click();
        }
        break;
      case 'e':
      case 'E':
        if (expandBtn && !expandBtn.hidden) {
          event.preventDefault();
          expandBtn.click();
        }
        break;
      case 't':
      case 'T':
        if (themeBtn) {
          event.preventDefault();
          themeBtn.click();
        }
        break;
      default:
    }
  });

  /* ── 移动端大纲抽屉 ── */
  if (sheetBtn) {
    sheetBtn.addEventListener('click', () => setSheet(!rail.classList.contains('is-open')));
  }
  if (backdrop) backdrop.addEventListener('click', () => setSheet(false));
  if (sheetClose) sheetClose.addEventListener('click', () => setSheet(false));
  for (const link of outlineLinks) {
    link.addEventListener('click', () => {
      if (rail && rail.classList.contains('is-open')) setSheet(false);
    });
  }
  const narrow = window.matchMedia ? window.matchMedia('(max-width: 1140px)') : null;
  if (narrow && narrow.addEventListener) {
    narrow.addEventListener('change', (event) => {
      if (!event.matches) setSheet(false);
    });
  }

  /* ── 阅读进度与回到顶部 ── */
  const progressEl = $('[data-progress]');
  const toTop = $('[data-to-top]');
  let scrollQueued = false;

  const onScroll = () => {
    if (scrollQueued) return;
    scrollQueued = true;
    requestAnimationFrame(() => {
      scrollQueued = false;
      const max = document.documentElement.scrollHeight - window.innerHeight;
      const ratio = max > 0 ? Math.min(1, Math.max(0, window.scrollY / max)) : 0;
      if (progressEl) progressEl.style.transform = `scaleX(${ratio.toFixed(4)})`;
      if (toTop) toTop.classList.toggle('is-visible', window.scrollY > 640);
      if (ratio >= 1 && cards.length) syncActive();
    });
  };

  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();
  if (toTop) toTop.addEventListener('click', () => window.scrollTo(0, 0));

  /* ── 相似度曲线：圆点跟随当前论文；悬停或聚焦可逐篇查看，点击跳转 ── */
  const curveEl = $('[data-score-curve]');
  if (curveEl && cards.length) {
    const points = (curveEl.dataset.points || '').split(' ').map((pair) => pair.split(',').map(Number));
    const scores = (curveEl.dataset.scores || '').split(',').map(Number);
    const [x0, y0, x1, y1] = (curveEl.dataset.plot || '0,0,200,48').split(',').map(Number);
    const hit = $('.curve-hit', curveEl);
    const tip = $('.curve-tip', curveEl);
    const tipValue = tip ? $('b', tip) : null;
    const tipLabel = tip ? $('span', tip) : null;
    const dot = $('.curve-dot', curveEl);
    const cross = $('.curve-cross', curveEl);
    const count = Math.min(points.length, scores.length, cards.length);
    let index = 0;
    let pinned = false;

    const activeIndex = () => {
      const found = cards.findIndex((card) => card.id === activeId);
      return found >= 0 && found < count ? found : index;
    };

    const show = (i, detail) => {
      index = Math.min(count - 1, Math.max(0, i));
      const [x, y] = points[index];
      if (dot) {
        dot.setAttribute('cx', x);
        dot.setAttribute('cy', y);
        dot.toggleAttribute('hidden', false);
      }
      if (cross) {
        cross.setAttribute('x1', x);
        cross.setAttribute('x2', x);
        cross.toggleAttribute('hidden', !detail);
      }
      if (tip && tipValue && tipLabel) {
        tip.hidden = !detail;
        tipValue.textContent = scores[index].toFixed(3);
        tipLabel.textContent = `第 ${index + 1} 篇`;
        tip.style.left = `${Math.min(72, Math.max(28, ((x - x0) / (x1 - x0)) * 100))}%`;
        tip.style.top = `${((y - y0) / (y1 - y0)) * 100}%`;
      }
      if (hit) {
        hit.setAttribute('aria-valuenow', String(index + 1));
        hit.setAttribute('aria-valuetext', `第 ${index + 1} 篇，相似度 ${scores[index].toFixed(3)}`);
      }
    };

    const jump = () => {
      const card = cards[index];
      if (card && !card.hidden) card.scrollIntoView({ behavior: 'auto', block: 'start' });
    };

    if (hit) {
      hit.addEventListener('pointermove', (event) => {
        const rect = hit.getBoundingClientRect();
        const viewX = ((event.clientX - rect.left) / rect.width) * (x1 + x0);
        pinned = true;
        show(Math.round(((viewX - x0) / (x1 - x0)) * (count - 1)), true);
      });
      hit.addEventListener('pointerleave', () => {
        pinned = false;
        show(activeIndex(), false);
      });
      hit.addEventListener('focus', () => {
        pinned = true;
        show(index, true);
      });
      hit.addEventListener('blur', () => {
        pinned = false;
        show(activeIndex(), false);
      });
      hit.addEventListener('keydown', (event) => {
        if (event.key === 'ArrowLeft' || event.key === 'ArrowDown') {
          event.preventDefault();
          show(index - 1, true);
        } else if (event.key === 'ArrowRight' || event.key === 'ArrowUp') {
          event.preventDefault();
          show(index + 1, true);
        } else if (event.key === 'Enter' || event.key === ' ') {
          event.preventDefault();
          jump();
        }
      });
      hit.addEventListener('click', jump);
    }

    curve = {
      setActive(id) {
        if (pinned) return;
        const found = cards.findIndex((card) => card.id === id);
        show(found >= 0 ? found : index, false);
      },
    };
  }

  /* ── 手机：把当前日期滚进横向归档条的可视范围 ── */
  const activeArchive = $('.archive-link.is-active');
  const archiveNav = activeArchive ? activeArchive.closest('.archive-nav') : null;
  if (activeArchive && archiveNav && window.matchMedia('(max-width: 880px)').matches) {
    const offset =
      activeArchive.getBoundingClientRect().left - archiveNav.getBoundingClientRect().left;
    archiveNav.scrollLeft += offset - (archiveNav.clientWidth - activeArchive.offsetWidth) / 2;
  }

  /* ── 左右侧栏拖拽拉升宽度（双击恢复默认） ── */
  const setupRailResize = (railEl, cssVar, storageKey, defaultWidth, isLeft) => {
    if (!railEl) return;
    const rootEl = document.documentElement;
    try {
      const saved = Number(localStorage.getItem(storageKey) || '');
      if (saved >= 140 && saved <= 380) rootEl.style.setProperty(cssVar, `${saved}px`);
    } catch { /* ignore */ }
    const handle = document.createElement('div');
    handle.className = 'rail-resizer';
    handle.title = '拖动调整侧栏宽度（双击恢复默认）';
    railEl.appendChild(handle);
    handle.addEventListener('dblclick', () => {
      rootEl.style.setProperty(cssVar, `${defaultWidth}px`);
      try { localStorage.setItem(storageKey, String(defaultWidth)); } catch { /* ignore */ }
    });
    handle.addEventListener('pointerdown', (e) => {
      if (e.button !== 0) return;
      e.preventDefault();
      const startX = e.clientX;
      const startW = railEl.getBoundingClientRect().width;
      handle.classList.add('is-resizing');
      document.body.classList.add('is-resizing-rail');
      const onMove = (ev) => {
        const delta = isLeft ? (ev.clientX - startX) : (startX - ev.clientX);
        const next = Math.round(Math.min(380, Math.max(140, startW + delta)));
        rootEl.style.setProperty(cssVar, `${next}px`);
      };
      const onUp = () => {
        handle.classList.remove('is-resizing');
        document.body.classList.remove('is-resizing-rail');
        window.removeEventListener('pointermove', onMove);
        window.removeEventListener('pointerup', onUp);
        const current = Math.round(railEl.getBoundingClientRect().width);
        try { localStorage.setItem(storageKey, String(current)); } catch { /* ignore */ }
      };
      window.addEventListener('pointermove', onMove);
      window.addEventListener('pointerup', onUp);
    });
  };
  setupRailResize($('.archive-sidebar'), '--rail-left', 'za-rail-left', 184, true);
  setupRailResize($('.right-rail'), '--rail-right', 'za-rail-right', 210, false);
})();
