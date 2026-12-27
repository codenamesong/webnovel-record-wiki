(() => {
  'use strict';
  const wiki = window.WIKI_DATA;
  const pages = [
    { id: 'story', path: 'wiki/스토리/사건_흐름.md' },
    { id: 'people', path: 'wiki/인물/인물_관계.md' },
    { id: 'world', path: 'wiki/설정/세계관과_괴담.md' },
  ];

  function search(query) {
    const clean = String(query || '').trim();
    if (!clean) return { tool: 'wiki_search', query: clean, results: [] };

    const index = wiki.docs.index.text.toLocaleLowerCase();
    const endings = ['에서는', '에게는', '으로는', '이라고', '라고', '에게', '에서', '으로', '까지', '부터', '처럼', '보다', '과', '와', '은', '는', '이', '가', '을', '를', '의', '에', '도', '만'];
    const stopwords = new Set(['어떤', '무엇', '누구', '무슨', '설명', '알려줘', '알려', '인가', '인가요', '있나요', '있나', '어때', '해줘', '해주세요', '사람', '말', '가장', '최신', '최신화', '최근', '현재', '요즘', '상황', '전개', '진행']);
    const terms = [...new Set((clean.toLocaleLowerCase().match(/[\p{L}\p{N}]+/gu) || []).map(term => {
      const ending = endings.find(item => term.length > item.length + 1 && term.endsWith(item));
      return ending ? term.slice(0, -ending.length) : term;
    }))].filter(term => term.length > 1 && !stopwords.has(term));
    if (!terms.length) return { tool: 'wiki_search', query: clean, results: [] };
    const listedPages = pages.filter(({ id }) => index.includes(wiki.docs[id].title.toLocaleLowerCase()));
    const results = listedPages.map(({ id, path }) => {
      const doc = wiki.docs[id];
      const lower = doc.text.toLocaleLowerCase();
      const matched = terms.filter(term => lower.includes(term) || doc.title.toLocaleLowerCase().includes(term));
      const score = terms.reduce((sum, term) => sum + (lower.includes(term) ? 2 : 0) + (doc.title.toLocaleLowerCase().includes(term) ? 3 : 0), 0)
        + (lower.includes(clean.toLocaleLowerCase()) ? 4 : 0)
        + (id === 'people' && /관계|사람|누구|소속|정체|신분/u.test(clean) ? 4 : 0);
      if (matched.length < Math.min(2, terms.length)) return null;

      let position = 0;
      let bestCoverage = -1;
      for (const term of matched) {
        let candidate = lower.indexOf(term);
        while (candidate >= 0) {
          const coverage = matched.filter(other => {
            const nearby = lower.indexOf(other, Math.max(0, candidate - 180));
            return nearby >= Math.max(0, candidate - 180) && nearby <= candidate + 220;
          }).length;
          if (coverage > bestCoverage) { bestCoverage = coverage; position = candidate; }
          candidate = lower.indexOf(term, candidate + term.length);
        }
      }
      const start = Math.max(0, position - 32);
      const excerpt = (start ? '…' : '') + doc.text.slice(start, Math.min(doc.text.length, position + 100)).replace(/\s+/g, ' ').trim() + '…';
      return { id, title: doc.title, path, route: '#doc/' + id, content: doc.text, excerpt, score };
    }).filter(Boolean).sort((a, b) => b.score - a.score).slice(0, 1);

    return { tool: 'wiki_search', query: clean, results };
  }

  window.wikiTool = Object.freeze({ search });
})();
