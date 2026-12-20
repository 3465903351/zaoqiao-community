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
