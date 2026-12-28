(() => {
  'use strict';
  const data = window.WIKI_DATA;
  const main = document.getElementById('main');
  const search = document.getElementById('global-search');
  const escape = value => String(value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const fullWorkTitle = '괴담에 떨어져도 출근을 해야 하는구나';
  const displayedWorkTitle = '괴담에 ■■■■ 출근을 ■■ ■■구나';
  const maskWorkTitle = value => String(value || '').replaceAll(fullWorkTitle, displayedWorkTitle);
  const notesKey = 'gw-record-notes-v2';
  let journalNotes = readJournalNotes();
  let activeNoteId = journalNotes[0]?.id || null;

  function readJournalNotes() {
    try {
      const saved = localStorage.getItem(notesKey);
      if (saved !== null) {
        const parsed = JSON.parse(saved);
        if (Array.isArray(parsed)) return parsed;
      }
      const oldSaved = localStorage.getItem('gw-record-notes-v1');
      if (oldSaved !== null) {
        const parsed = JSON.parse(oldSaved);
        const kept = Array.isArray(parsed) ? parsed.filter(note => note.id !== 'imported-0' && note.episode !== '378화') : [];
        localStorage.setItem(notesKey, JSON.stringify(kept));
        localStorage.removeItem('gw-record-notes-v1');
        return kept;
      }
    } catch (_) {}
    return [];
  }

  function saveJournalStorage() {
    try {
      localStorage.setItem(notesKey, JSON.stringify(journalNotes));
      return true;
    } catch (_) {
      return false;
    }
  }
  const title = (eyebrow, heading, description) => `<div class="page-title"><div class="eyebrow">${eyebrow}</div><h1>${escape(heading)}</h1><p>${escape(description)}</p></div>`;
  const pageNames = {home:'시작하기',sources:'원문 보관함',questions:'검증 질문',search:'검색 결과',journal:'Story Notes'};
  function home() {
    return `<section class="wiki-home"><h1>괴담출근 Wiki</h1><nav aria-label="위키 문서"><a href="#doc/story">사건 흐름</a><a href="#doc/people">인물 관계</a><a href="#doc/world">세계관과 괴담</a><a href="#sources">원문 보관함</a><a href="#questions">검증 질문</a><a href="#journal">Story Notes</a></nav></section>`;
  }
  function reader(id) {
    const doc = data.docs[id];
    if (!doc) return empty('문서를 찾을 수 없습니다.');
    const subtitles = {story:'회차가 확인되는 사건과 원문의 빈 구간을 함께 읽습니다.',people:'소속과 잠입 신분, 협력과 계약의 변화를 따라갑니다.',world:'세력별 호칭, 괴담의 등급과 장비의 조건을 정리합니다.',sources:'보관 원문과 출처 확인 범위를 확인합니다.',log:'자료 수신과 문서 변경의 기록입니다.',index:'전체 문서, 대조 결과와 검증 질문을 확인합니다.'};
    return title(doc.category+' / DOCUMENT',doc.title,subtitles[id] || '') + `<div class="reader-layout"><article class="prose">${doc.html}</article><aside class="toc" aria-label="이 문서의 목차"><strong>이 문서의 기록</strong>${doc.sections.filter(s=>s.level<=3).map(s=>`<a class="${s.level===3?'sub':''}" href="#${escape(s.id)}">${escape(s.title)}</a>`).join('')}</aside></div>`;
  }
  function empty(message) { return `<div class="empty-state"><strong>${escape(message)}</strong><p>기록된 내용만 보여 드립니다. 다른 검색어로 찾아보세요.</p><a href="#home">처음으로 돌아가기 →</a></div>`; }
  function highlight(text,query) {
    const lower=text.toLocaleLowerCase(), needle=query.toLocaleLowerCase(); let start=0, result='', position;
    while((position=lower.indexOf(needle,start))!==-1){result+=escape(text.slice(start,position))+'<mark>'+escape(text.slice(position,position+query.length))+'</mark>';start=position+query.length;}
    return result+escape(text.slice(start));
  }
  function results(query) {
    if(!query.trim()) return title('SEARCH','위키 검색','인물 이름, 사건 이름, 설정의 용어를 입력해 보세요.')+empty('검색어를 입력해 주세요.');
    const hits=['story','people','world'].map(id=>data.docs[id]).map(doc=>({doc,index:doc.text.toLocaleLowerCase().indexOf(query.toLocaleLowerCase())})).filter(h=>h.index>=0).sort((a,b)=>Number(b.doc.title.includes(query))-Number(a.doc.title.includes(query)));
    return title('SEARCH','“'+query+'” 검색 결과','정리 문서 3개에서 검색합니다. 원문의 모든 문장을 검색하는 기능은 아닙니다.')+`<p class="search-summary" role="status">${hits.length}개 문서에서 기록을 찾았습니다.</p>`+(hits.length?hits.map(({doc,index})=>{const start=Math.max(0,index-65),snippet=(start?'…':'')+doc.text.slice(start,index+170)+'…';return `<a class="search-result" href="#doc/${doc.id}"><span class="result-kind">${doc.category}</span><h2>${highlight(doc.title,query)}</h2><p>${highlight(snippet,query)}</p></a>`}).join(''):empty('이 검색어에 해당하는 기록이 없습니다.'));
  }
  function sources() {
    return title('SOURCE ARCHIVE','원문 보관함','사용자가 제공한 RAW 5개를 보관했습니다. 요약과 원문을 직접 대조할 수 있습니다.')+`<section class="source-grid">${data.sources.map(s=>`<div class="source-card"><span class="tag">${s.id}  /  ${s.revision}</span><h2>${s.label} 문서</h2><p>${escape(s.title)}</p><p>${s.lines.toLocaleString()}행  /  출처 정보 및 RAW 포함</p><a href="#source/${s.id}">${s.label} 원문 열기 →</a></div>`).join('')}</section><p class="license-note">기본 라이선스 표시는 공개 HTML에서 확인했습니다. 웹 원본과의 전체 일치 / 버전 고정 주소 / 외부 인용의 개별 조건은 <a href="#doc/sources">출처 확인 기록</a>에서 확인하세요.</p>`;
  }
  function source(id) {
    const item=data.sources.find(s=>s.id===id); if(!item)return empty('원문을 찾을 수 없습니다.');
    return title('ORIGINAL SOURCE',item.label+' 원문',item.title)+`<div class="source-controls"><select aria-label="원문 문서 선택" id="source-select">${data.sources.map(s=>`<option value="${s.id}" ${s.id===id?'selected':''}>${s.label}  /  ${s.revision}  /  ${s.id}</option>`).join('')}</select><button id="download-source" data-id="${id}">텍스트 파일 내려받기 ↓</button></div><div class="source-meta"><span class="tag">${item.revision}</span><span class="tag">${item.lines}행</span><span class="tag">첨부 원문 보존 확인</span></div><form class="line-jump"><label for="line-input">근거 행으로 이동</label><input id="line-input" type="number" min="1" max="${item.lines}" value="1"><button type="submit">이동</button><span>각주에 적힌 파일 행 번호를 입력하세요.</span></form><div class="raw-view" tabindex="0" aria-label="보관된 원문"><div>${item.text.split(/\r?\n/).map((line,i)=>`<div class="source-line" id="line-${i+1}"><span class="line-number">${i+1}</span><span class="line-text">${escape(line)||' '}</span></div>`).join('')}</div></div><p class="license-note">RAW 본문 SHA-256: ${item.hash}</p>`;
  }
  function questions() {
    return title('READ  /  CHECK  /  VERIFY','질문으로 확인하기','위키에 답이 있는 질문 2개, 아직 답이 없는 질문 1개입니다.')+`<p class="q-intro">질문을 누르면 준비된 답변과 근거 문서가 펼쳐집니다. 이 화면은 위키에 기록된 검증 사례를 보여 줍니다.</p>${data.questions.map(q=>`<details class="question-card" id="question-${q.id}"><summary><span class="question-number">0${q.id}</span><span class="question-title">${escape(q.question)}</span><span class="answer-state ${q.known?'':'unknown'}">${q.known?'답 있음':'답 없음'}</span></summary><div class="question-answer"><article class="prose">${q.html}</article></div></details>`).join('')}`;
  }
  function journal() {
    return `<section class="vscode-window" aria-label="Story Notes">
      <header class="vs-titlebar"><strong>Story Notes</strong><span class="vs-project-name">${displayedWorkTitle}</span><a href="#home">Wiki 보기</a></header>
      <div class="vs-workbench">
        <aside class="vs-explorer"><div class="vs-panel-heading"><span>기록</span><button type="button" id="journal-new" class="vs-new-note">+ 새 기록</button></div><div id="journal-items" class="vs-note-files"></div></aside>
        <section class="vs-editor-area">
          <div class="vs-editor-top"><span>회차 기록</span><button type="button" id="journal-save">저장</button></div>
          <section class="vs-editor-content" aria-label="메모 편집">
            <div class="vs-note-heading"><label class="sr-only" for="note-title">작품</label><input id="note-title" value="${displayedWorkTitle}" autocomplete="off" aria-label="작품"><label class="sr-only" for="note-episode">회차</label><input id="note-episode" placeholder="회차" aria-label="회차" inputmode="numeric"></div>
            <textarea id="note-body" spellcheck="false" aria-label="감상 기록"></textarea><div id="legacy-summary" class="legacy-summary" hidden></div>
          </section>
        </section>
        <aside class="vs-wiki"><div class="vs-panel-heading">Wiki</div><form id="wiki-question-form"><label class="sr-only" for="wiki-question">질문</label><textarea id="wiki-question" rows="2" aria-label="Wiki 질문" required></textarea><button type="submit">검색</button></form><div id="wiki-tool-result" class="wiki-tool-result" aria-live="polite"></div></aside>
      </div>
    </section>`;
  }

  function noteList() {
    const list = document.getElementById('journal-items');
    if (!list) return;
    list.innerHTML = journalNotes.length ? journalNotes.map(note => `<div class="journal-row ${note.id === activeNoteId ? 'active' : ''}"><button type="button" class="journal-item ${note.id === activeNoteId ? 'active' : ''}" data-note-id="${escape(note.id)}"><strong>${escape(note.episode || '회차 미입력')}</strong><span>${escape(maskWorkTitle(note.title || ''))}</span></button><button type="button" class="journal-delete" data-delete-note-id="${escape(note.id)}" aria-label="${escape(note.episode || '회차 미입력')} 기록 삭제" title="기록 삭제">×</button></div>`).join('') : '<p class="journal-empty">아직 기록이 없습니다.</p>';
  }

  function showLegacySummary(note) {
    const box = document.getElementById('legacy-summary');
    if (!box) return;
    const summary = note?.summary;
    if (!summary || !['characters', 'content', 'review'].some(key => (summary[key] || []).length)) {
      box.hidden = true;
      box.innerHTML = '';
      return;
    }
    const sections = [['등장인물', summary.characters], ['내용 메모', summary.content], ['감상 키워드', summary.review]]
      .filter(([, items]) => items?.length)
      .map(([heading, items]) => `<section><strong>${heading}</strong><ul>${items.map(item => `<li>${escape(item)}</li>`).join('')}</ul></section>`).join('');
    box.hidden = false;
    box.innerHTML = `<div class="legacy-summary-title">가져온 AI 정리</div>${sections}`;
  }

  function loadJournalNote(id) {
    const note = journalNotes.find(item => item.id === id);
    if (!note) return;
    activeNoteId = id;
    document.getElementById('note-title').value = maskWorkTitle(note.title || '');
    document.getElementById('note-episode').value = note.episode || '';
    document.getElementById('note-body').value = note.body || '';
    showLegacySummary(note);
    noteList();
    updateNoteStatus();
  }

  function updateNoteStatus() {
    return;
  }

  function bindJournal() {
    if (!document.getElementById('journal-items')) return;
    noteList();
    if (activeNoteId && journalNotes.some(item => item.id === activeNoteId)) loadJournalNote(activeNoteId);
    else {
      document.getElementById('note-title').value = displayedWorkTitle;
      showLegacySummary(null);
      updateNoteStatus();
    }
  }

  function saveCurrentNote() {
    const titleValue = document.getElementById('note-title').value.trim() || '제목 없음';
    const episodeValue = document.getElementById('note-episode').value.trim();
    const bodyValue = document.getElementById('note-body').value;
    const id = activeNoteId || ('note-' + Date.now());
    const previous = journalNotes.find(item => item.id === id);
    const note = { id, title: titleValue, episode: episodeValue, body: bodyValue, updated: new Date().toISOString(), ...(previous?.summary ? { summary: previous.summary } : {}) };
    journalNotes = [note, ...journalNotes.filter(item => item.id !== id)].sort((a, b) => String(b.updated).localeCompare(String(a.updated)));
    activeNoteId = id;
    const stored = saveJournalStorage();
    noteList();
    const saveButton = document.getElementById('journal-save');
    saveButton.textContent = stored ? '저장됨' : '저장 실패';
    setTimeout(() => { if (saveButton.isConnected) saveButton.textContent = '저장'; }, 1600);
  }

  function deleteJournalNote(id) {
    const note = journalNotes.find(item => item.id === id);
    if (!note || !window.confirm('이 기록을 삭제할까요?')) return;
    const previousNotes = journalNotes;
    journalNotes = journalNotes.filter(item => item.id !== id);
    if (!saveJournalStorage()) {
      journalNotes = previousNotes;
      window.alert('기록을 삭제하지 못했습니다. 브라우저 저장 공간을 확인해 주세요.');
      return;
    }
    if (activeNoteId === id) {
      activeNoteId = journalNotes[0]?.id || null;
      if (activeNoteId) loadJournalNote(activeNoteId);
      else {
        document.getElementById('note-title').value = displayedWorkTitle;
        document.getElementById('note-episode').value = '';
        document.getElementById('note-body').value = '';
        showLegacySummary(null);
      }
    }
    noteList();
  }

  function startNewNote() {
    activeNoteId = 'note-' + Date.now();
    document.getElementById('note-title').value = displayedWorkTitle;
    document.getElementById('note-episode').value = '';
    document.getElementById('note-body').value = '';
    showLegacySummary(null);
    noteList();
    updateNoteStatus();
    document.getElementById('note-episode').focus();
  }

  function runWikiTool(question) {
    const result = window.wikiTool.search(question);
    const target = document.getElementById('wiki-tool-result');
    const requestId = `${Date.now()}-${Math.random()}`;
    target.dataset.requestId = requestId;
    const excerpts = result.results.map(item => `<article class="tool-result-card"><div class="tool-file">${escape(item.title)}</div><p>${escape(item.excerpt)}</p><a href="${escape(item.route)}">문서 열기</a></article>`).join('');
    target.innerHTML = `<div class="wiki-answer-loading" role="status"><span class="wiki-spinner" aria-hidden="true"></span><span>답변 생성 중</span></div>${excerpts}`;
    if (location.protocol === 'file:') {
      target.innerHTML = excerpts || '<div class="tool-empty">찾지 못했습니다.</div>';
      return;
    }
    fetch('/api/ask-wiki', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ question }) })
      .then(async response => {
        const payload = await response.json();
        if (!response.ok) throw new Error(payload.error || 'Wiki 모델 연결을 사용할 수 없습니다.');
        if (document.getElementById('wiki-tool-result') !== target || target.dataset.requestId !== requestId) return;
        const sourceLinks = (payload.documents || []).map(path => {
          const hit = result.results.find(item => item.path === path);
          const routes = {'wiki/스토리/사건_흐름.md':'#doc/story','wiki/인물/인물_관계.md':'#doc/people','wiki/설정/세계관과_괴담.md':'#doc/world'};
          const route = hit?.route || routes[path.replace(/^\.\//, '')] || '#doc/index';
          return `<a href="${escape(route)}">${escape(hit?.title || path.split('/').at(-1).replace(/\.md$/i, ''))}</a>`;
        }).join('  ');
        target.insertAdjacentHTML('afterbegin', `<article class="wiki-answer"><div class="wiki-answer-label">Wiki 답변</div><p>${escape(payload.answer || '답변을 만들지 못했습니다.').replace(/\n/g, '<br>')}</p><div class="wiki-answer-files">${sourceLinks}</div></article>`);
        target.querySelector('.wiki-answer-loading')?.remove();
      })
      .catch(error => {
        if (document.getElementById('wiki-tool-result') !== target || target.dataset.requestId !== requestId) return;
        target.querySelector('.wiki-answer-loading')?.remove();
        if (!result.results.length) target.innerHTML = '<div class="tool-empty">답변을 불러오지 못했습니다.</div>';
      });
  }

  function formatSelection(kind, marker) {
    const editor = document.getElementById('note-body');
    if (!editor) return;
    const start = editor.selectionStart;
    const end = editor.selectionEnd;
    const selected = editor.value.slice(start, end);
    let before = '', after = '', replacement = selected;
    if (kind === 'wrap') { before = marker; after = marker; }
    if (kind === 'heading') { before = '# '; }
    if (kind === 'bullet') { before = '- '; }
    if (kind === 'quote') { before = '> '; }
    if (kind !== 'wrap' && !selected) replacement = '내용';
    editor.setRangeText(before + replacement + after, start, end, 'select');
    editor.focus();
    updateNoteStatus();
  }
  function route() {
    const [path,queryString='']=(location.hash.slice(1)||'journal').split('?'); const params=new URLSearchParams(queryString); const [page,id]=path.split('/');
    document.body.classList.toggle('journal-mode',page==='journal');
    document.body.classList.toggle('wiki-mode',page!=='journal');
    document.querySelectorAll('[data-route]').forEach(a=>a.classList.toggle('active',a.dataset.route===path||(page==='source'&&a.dataset.route==='sources')));
    document.getElementById('sidebar').classList.remove('visible'); document.querySelector('.menu-toggle').setAttribute('aria-expanded','false');
    let name=pageNames[page]||'';
    if(page==='doc'){main.innerHTML=reader(id);name=data.docs[id]?.title||'문서';}
    else if(page==='sources')main.innerHTML=sources();
    else if(page==='source'){main.innerHTML=source(id);name='원문 보관함';}
    else if(page==='questions')main.innerHTML=questions();
    else if(page==='journal')main.innerHTML=journal();
    else if(page==='search'){const q=params.get('q')||'';search.value=q;main.innerHTML=results(q);}
    else main.innerHTML=home();
    if(page==='journal')bindJournal();
    document.getElementById('breadcrumb').textContent=name||'시작하기';document.title=(name?name+' - ':'')+'괴담출근 스토리 위키';window.scrollTo(0,0);
    if(params.get('anchor'))requestAnimationFrame(()=>document.getElementById(params.get('anchor'))?.scrollIntoView());
  }
  document.querySelector('.search-form').addEventListener('submit',e=>{e.preventDefault();const hash='#search?q='+encodeURIComponent(search.value.trim());if(location.hash===hash)route();else location.hash=hash;});
  document.addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();search.focus();}});
  document.querySelector('.menu-toggle').addEventListener('click',e=>{const open=document.getElementById('sidebar').classList.toggle('visible');e.currentTarget.setAttribute('aria-expanded',String(open));});
  document.addEventListener('click',e=>{
    const a=e.target.closest('a'); if(a){const href=a.getAttribute('href')||'';if(href.startsWith('#')&&!/^#(?:home|doc\/|source\/|sources$|questions$|search|journal$)/.test(href)){const target=document.getElementById(decodeURIComponent(href.slice(1)));if(target){e.preventDefault();target.scrollIntoView({behavior:'smooth',block:'start'});target.classList.add('highlight-target');setTimeout(()=>target.classList.remove('highlight-target'),2500);}}}
    const download=e.target.closest('#download-source');if(download){const item=data.sources.find(s=>s.id===download.dataset.id);const url=URL.createObjectURL(new Blob([item.text],{type:'text/plain;charset=utf-8'}));const link=document.createElement('a');link.href=url;link.download=item.filename;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
    const deleteNote=e.target.closest('[data-delete-note-id]');if(deleteNote){deleteJournalNote(deleteNote.dataset.deleteNoteId);return;}
    const note=e.target.closest('[data-note-id]');if(note)loadJournalNote(note.dataset.noteId);
    if(e.target.closest('#journal-save'))saveCurrentNote();
    if(e.target.closest('#journal-new'))startNewNote();
    const format=e.target.closest('[data-format]');if(format)formatSelection(format.dataset.format);
    const wrapped=e.target.closest('[data-wrap]');if(wrapped)formatSelection('wrap',wrapped.dataset.wrap);
  });
  document.addEventListener('change',e=>{if(e.target.id==='source-select')location.hash='#source/'+e.target.value;});
  document.addEventListener('keydown',e=>{if(e.target.id==='wiki-question'&&e.key==='Enter'&&!e.shiftKey&&!e.isComposing&&e.keyCode!==229){e.preventDefault();e.target.form?.requestSubmit();}});
  document.addEventListener('submit',e=>{
    if(e.target.matches('.line-jump')){e.preventDefault();document.querySelectorAll('.source-line.selected').forEach(el=>el.classList.remove('selected'));const row=document.getElementById('line-'+document.getElementById('line-input').value);if(row){row.classList.add('selected');row.scrollIntoView({behavior:'smooth',block:'center'});}}
    if(e.target.matches('#wiki-question-form')){e.preventDefault();runWikiTool(document.getElementById('wiki-question').value.trim());}
  });
  document.addEventListener('input',e=>{if(e.target.id==='note-body'||e.target.id==='note-episode')updateNoteStatus();if(e.target.id==='note-body'){const state=document.getElementById('note-state');if(state)state.textContent='수정 중. 저장을 눌러 보관';}if(e.target.id==='wiki-question'){e.target.style.height='auto';e.target.style.height=Math.min(Math.max(e.target.scrollHeight,86),140)+'px';}});
  document.addEventListener('keyup',e=>{if(e.target.id==='note-body')updateNoteStatus();});
  window.addEventListener('hashchange',route);route();
})();
