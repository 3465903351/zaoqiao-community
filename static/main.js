(() => {
  const root = document.documentElement;
  for (const [id, cls] of [['theme', 'dark'], ['font', 'large']]) {
    const button = document.getElementById(id);
    if (!button) continue;
    let enabled = false;
    try { enabled = localStorage.getItem('zaoqiao-' + cls) === 'true'; } catch (_) {}
    const apply = (on) => {
      root.classList.toggle(cls, on);
      button.setAttribute('aria-pressed', String(on));
      if (id === 'theme') button.textContent = on ? '淺色' : '深色';
      if (id === 'font') button.textContent = on ? '原字級' : '大字';
    };
    apply(enabled);
    button.addEventListener('click', () => {
      enabled = !enabled;
      apply(enabled);
      try { localStorage.setItem('zaoqiao-' + cls, String(enabled)); } catch (_) {}
    });
  }
  document.querySelectorAll('form[data-confirm]').forEach((form) => {
    form.addEventListener('submit', (event) => {
      if (!window.confirm(form.dataset.confirm)) event.preventDefault();
    });
  });
})();

(() => {
  const editor = document.getElementById('creative-editor');
  if (!editor) return;
  const title = document.getElementById('work-title');
  const kind = document.getElementById('work-kind');
  const topic = document.getElementById('work-topic');
  const dialect = document.getElementById('work-dialect');
  const hak = document.getElementById('work-hakka');
  const zh = document.getElementById('work-chinese');
  const hint = document.getElementById('work-save-hint');
  const search = document.getElementById('work-vocab-search');
  let dirty = false;
  function count() {
    document.querySelectorAll('[data-count-for]').forEach(label => {
      const field = document.getElementById(label.dataset.countFor);
      label.textContent = Array.from(field.value).length + ' / ' + field.maxLength + ' 字';
    });
  }
  function refresh() {
    document.querySelectorAll('[data-prompt-topic]').forEach(el => el.hidden = el.dataset.promptTopic !== topic.value);
    document.querySelectorAll('[data-kind-guide]').forEach(el => el.hidden = el.dataset.kindGuide !== kind.value);
    document.querySelectorAll('[data-vocab-dialect]').forEach(el => el.hidden = el.dataset.vocabDialect !== dialect.value);
    document.querySelectorAll('[data-vocab-text]').forEach(el => {
      const query = search.value.trim().toLowerCase();
      const current = el.querySelector('[data-vocab-dialect="' + dialect.value + '"]');
      const haystack = el.dataset.vocabText + ' ' + (current?.textContent || '');
      el.hidden = !haystack.toLowerCase().includes(query);
    });
    count();
  }
  function edited() {
    dirty = true;
    hint.textContent = '有尚未儲存的修改，請先儲存。';
    count();
  }
  editor.addEventListener('input', edited);
  editor.addEventListener('change', () => { edited(); refresh(); });
  search.addEventListener('input', refresh);
  editor.addEventListener('submit', () => { dirty = false; });
  // Inform the student when leaving; don't cache their creative text on the device.
  window.addEventListener('beforeunload', (event) => {
    if (dirty) { event.preventDefault(); event.returnValue = ''; }
  });
  document.querySelectorAll('[data-insert-word]').forEach(button => {
    button.addEventListener('click', () => {
      const text = button.dataset.insertWord;
      const start = hak.selectionStart;
      const end = hak.selectionEnd;
      if (hak.value.length - (end - start) + text.length > hak.maxLength) {
        hint.textContent = '客語作品已達字數上限。'; return;
      }
      hak.setRangeText(text, start, end, 'end');
      edited();
      hak.focus();
    });
  });
  document.getElementById('work-preview-button').addEventListener('click', () => {
    const preview = document.getElementById('work-preview');
    document.getElementById('preview-title').textContent = title.value.trim() || '未命名作品';
    document.getElementById('preview-label').textContent = kind.options[kind.selectedIndex]?.text + ' · ' + dialect.options[dialect.selectedIndex]?.text;
    document.getElementById('preview-hak').textContent = hak.value || '（尚未填寫）';
    document.getElementById('preview-zh').textContent = zh.value || '（未填）';
    preview.hidden = false;
    preview.scrollIntoView({block:'nearest'});
  });
  refresh();
})();

(() => {
  // Browser fetches the selected official file only on demand. No microphone or proxy.
  const players = [...document.querySelectorAll('.audio-word audio')];
  players.forEach(player => {
    const message = player.closest('.audio-word').querySelector('.audio-error');
    player.addEventListener('error', () => { if (message) message.hidden = false; });
    player.addEventListener('play', () => {
      if (message) message.hidden = true;
      players.forEach(other => { if (other !== player && !other.paused) other.pause(); });
    });
  });
  document.querySelectorAll('.flip-card').forEach(card => {
    card.addEventListener('toggle', () => {
      if (!card.open) card.querySelectorAll('audio').forEach(player => player.pause());
    });
  });
})();
