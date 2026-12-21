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

/* V3.6: keyboard/touch friendly culture games. Basic forms also work without JS. */
(() => {
  const form = document.getElementById('culture-game');
  if (!form) return;
  const questions = Array.from(form.querySelectorAll('[data-question]'));
  let showStation = null;
  const isTea = form.dataset.game === 'tea';
  if (isTea) {
    const fallback = document.getElementById('tea-fallback');
    const enhanced = document.getElementById('tea-enhanced');
    const selects = Array.from(fallback.querySelectorAll('select[name=step]'));
    const bank = Array.from(document.querySelectorAll('#tea-bank [data-step]'));
    const slots = Array.from(document.querySelectorAll('#tea-slots [data-slot]'));
    const labels = new Map(bank.map(b => [b.dataset.step, b.dataset.label]));
    const status = document.getElementById('tea-status');
    const count = document.getElementById('tea-count');
    let selected = [];
    for (const s of selects) if (labels.has(s.value) && !selected.includes(s.value)) selected.push(s.value);
    function refresh() {
      selects.forEach((s,i) => s.value = selected[i] || '');
      bank.forEach(b => {
        b.disabled = selected.includes(b.dataset.step);
        b.setAttribute('aria-pressed', String(b.disabled));
      });
      slots.forEach((b,i) => {
        const id = selected[i];
        b.disabled = !id;
        b.querySelector('strong').textContent = id ? labels.get(id) : '等待放入';
        b.setAttribute('aria-label', id ? '移除第 ' + (i+1) + ' 步：' + labels.get(id) : '第 ' + (i+1) + ' 步尚未放入');
      });
      document.getElementById('tea-undo').disabled = selected.length===0;
      document.getElementById('tea-clear').disabled = selected.length===0;
      count.textContent = selected.length+' / '+slots.length+' 張';
      status.textContent = selected.length===slots.length ? '六張卡已排好，接著完成文化小測驗。' : '已選 '+selected.length+' 張，請放入下一張工序卡。';
    }
    bank.forEach(b => b.addEventListener('click', () => {
      if (!selected.includes(b.dataset.step) && selected.length < slots.length) {
        selected.push(b.dataset.step);refresh();
        const next=bank.find(btn=>!btn.disabled);
        if(next)next.focus();else document.getElementById('tea-undo').focus();
      }
    }));
    slots.forEach((b,i) => b.addEventListener('click', () => {
      const id=selected[i];selected.splice(i,1);refresh();bank.find(btn=>btn.dataset.step===id)?.focus();
    }));
    document.getElementById('tea-undo').addEventListener('click', () => {const id=selected.pop();refresh();bank.find(btn=>btn.dataset.step===id)?.focus();});
    document.getElementById('tea-clear').addEventListener('click', () => {selected=[];refresh();bank[0]?.focus();});
    fallback.hidden=true;enhanced.hidden=false;
    selects.forEach(s => s.required=false);
    form.addEventListener('submit',event => {
      if (selected.length !== slots.length) {
        event.preventDefault();status.textContent='請先排好全部六張工序卡。';
        bank.find(b=>!b.disabled)?.focus();
      }
    });
    refresh();
  } else {
    const nav=document.getElementById('trail-nav');
    const submit=document.getElementById('game-submit-box');
    const next=document.getElementById('trail-next');
    const back=document.getElementById('trail-back');
    const status=document.getElementById('trail-status');
    const meter=document.getElementById('trail-progress');
    let station=0;
    showStation=(i,focus=false)=>{
      station=Math.min(questions.length-1,Math.max(0,i));
      questions.forEach((q,j)=>q.hidden=j!==station);
      back.disabled=station===0;
      next.hidden=station===questions.length-1;
      submit.hidden=station!==questions.length-1;
      meter.value=station+1;
      document.getElementById('game-progress').textContent='第 '+(station+1)+' / '+questions.length+' 站';
      status.textContent='';
      if(focus)questions[station].querySelector('input')?.focus();
    };
    next.addEventListener('click',()=>{
      if(!questions[station].querySelector('input:checked')){
        status.textContent='請先選擇這一站的答案。';
        questions[station].querySelector('input')?.focus();return;
      }
      showStation(station+1,true);
    });
    back.addEventListener('click',()=>showStation(station-1,true));
    nav.hidden=false;
    const firstMissing=questions.findIndex(q=>!q.querySelector('input:checked'));
    showStation(firstMissing<0?0:firstMissing);
  }
  // Enhanced forms validate hidden sections ourselves so an unanswered radio
  // never triggers "invalid control is not focusable" on a hidden fieldset.
  form.noValidate=true;
  form.addEventListener('submit',event=>{
    if (event.defaultPrevented) return;
    const missing=questions.findIndex(q=>!q.querySelector('input:checked'));
    if(missing>=0){
      event.preventDefault();
      if(showStation)showStation(missing,true);
      const input=questions[missing].querySelector('input');
      input?.focus();
      input?.setCustomValidity('請先選擇答案。');
      input?.reportValidity();
      input?.setCustomValidity('');
    }
  });
})();

/* V3.7 virtual market: original ingredient-selecting game. */
(() => {
  const form=document.getElementById('cooking-game');
  if(!form)return;
  const orders=Array.from(form.querySelectorAll('[data-cooking-order]'));
  const nav=document.getElementById('cooking-nav'), submit=document.getElementById('cooking-submit');
  const back=document.getElementById('cooking-back'), next=document.getElementById('cooking-next');
  const status=document.getElementById('cooking-status'), meter=document.getElementById('cooking-meter');
  let current=0;
  function items(order){return Array.from(order.querySelectorAll('input[type=checkbox]'));}
  function selected(order){return items(order).filter(x=>x.checked);}
  function refresh(order){
    const choices=selected(order),need=Number(order.dataset.count);
    order.querySelector('.kitchen-count').textContent=choices.length+' / '+need+' 種';
    order.querySelector('.basket-items').textContent=choices.length?choices.map(x=>x.dataset.label).join('、'):'食材籃還是空的。';
    items(order).forEach(el=>{el.disabled=!el.checked&&choices.length>=need;});
  }
  function show(i,focus=false){
    current=Math.min(orders.length-1,Math.max(0,i));
    orders.forEach((o,j)=>o.hidden=current!==j);
    back.disabled=current===0;next.hidden=current===orders.length-1;
    submit.hidden=current!==orders.length-1;meter.value=current+1;
    document.getElementById('cooking-progress').textContent='第 '+(current+1)+' / '+orders.length+' 道';
    status.textContent='';
    if(focus)orders[current].querySelector('input:not(:disabled)')?.focus();
  }
  function check(order){
    if(selected(order).length!==Number(order.dataset.count))return '請選滿指定數量的食材。';
    if(!order.querySelector('input[type=radio]:checked'))return '請回答這道料理的文化問題。';
    return '';
  }
  orders.forEach(order=>{
    refresh(order);
    order.addEventListener('change',()=>{refresh(order);status.textContent='';});
  });
  back.addEventListener('click',()=>show(current-1,true));
  next.addEventListener('click',()=>{const error=check(orders[current]);if(error){status.textContent=error;return;}show(current+1,true);});
  form.noValidate=true;
  form.addEventListener('submit',event=>{
    const missing=orders.findIndex(o=>check(o));
    if(missing>=0){
      event.preventDefault();show(missing,true);status.textContent=check(orders[missing]);
    }
  });
  nav.hidden=false;
  const missing=orders.findIndex(o=>check(o));
  show(missing<0?0:missing);
})();

/* V3.7 pairing: native selects are submitted and graded by Flask.
 * The enhanced buttons are keyboard-operable and never decide correctness.
 */
(() => {
  const form=document.getElementById('pair-game');
  if(!form)return;
  const rows=Array.from(form.querySelectorAll('[data-pair-row]'));
  const selects=rows.map(row=>row.querySelector('select'));
  const left=rows.map(row=>row.querySelector('[data-pair-left]'));
  const remove=rows.map(row=>row.querySelector('[data-pair-remove]'));
  const right=Array.from(form.querySelectorAll('[data-pair-right]'));
  const letters=right.map(b=>b.dataset.pairRight);
  const status=document.getElementById('pair-status'),meter=document.getElementById('pair-progress');
  const count=document.getElementById('pair-count'),reset=document.getElementById('pair-reset');
  let active=-1;
  const seen=new Set();
  selects.forEach(s=>{if(!letters.includes(s.value)||seen.has(s.value))s.value='';else seen.add(s.value);});
  function refresh(){
    const values=selects.map(s=>s.value),done=values.filter(Boolean).length;
    left.forEach((b,i)=>{
      b.setAttribute('aria-pressed',String(active===i));
      b.querySelector('.pair-assigned').textContent=values[i]?'已配 '+values[i]:'未配對';
      remove[i].disabled=!values[i];
    });
    right.forEach(b=>{
      const i=values.indexOf(b.dataset.pairRight);
      b.disabled=active<0||(i>=0&&i!==active);
      b.setAttribute('aria-pressed',String(active>=0&&i===active));
      b.textContent=i>=0?'已配第 '+(i+1)+' 張':'選擇 '+b.dataset.pairRight;
      b.closest('[data-pair-right-card]').classList.toggle('is-paired',i>=0);
    });
    meter.value=done;count.textContent=done+' / '+rows.length+' 組';
    reset.disabled=done===0&&active<0;
  }
  left.forEach((button,i)=>button.addEventListener('click',()=>{
    active=i;refresh();status.textContent='已選第 '+(i+1)+' 張華語卡，請選擇一張客語卡。';
  }));
  right.forEach(button=>button.addEventListener('click',()=>{
    if(active<0||button.disabled)return;
    const i=active;selects[i].value=button.dataset.pairRight;active=-1;refresh();
    status.textContent='已連接第 '+(i+1)+' 張與客語卡 '+button.dataset.pairRight+'。';
    left[i].focus();
    if(selects.every(s=>s.value))status.textContent='全部配對完成，可以提交答案。';
  }));
  remove.forEach((button,i)=>button.addEventListener('click',()=>{
    selects[i].value='';active=i;refresh();status.textContent='已解除第 '+(i+1)+' 張配對，請重新選擇。';left[i].focus();
  }));
  reset.addEventListener('click',()=>{
    selects.forEach(s=>s.value='');active=-1;refresh();status.textContent='已清空，請重新選擇華語卡。';left[0]?.focus();
  });
  rows.forEach(row=>row.querySelector('.pair-native').hidden=true);
  [...left,...remove,...right,reset].forEach(b=>b.hidden=false);
  selects.forEach(s=>s.required=false);form.noValidate=true;
  form.addEventListener('submit',event=>{
    const missing=selects.findIndex(s=>!s.value);
    if(missing>=0||new Set(selects.map(s=>s.value)).size!==selects.length){
      event.preventDefault();active=missing>=0?missing:0;refresh();
      status.textContent='請完成全部配對，每張客語卡只能配一次。';left[active].focus();
    }
  });
  refresh();
})();
