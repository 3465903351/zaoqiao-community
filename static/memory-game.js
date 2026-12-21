/* V3.7.4 Hakka memory game: no API or server-side score persistence. */
(function(){
'use strict';
function createMemory(cards){
 if(!Array.isArray(cards)||cards.length<2||cards.length%2)throw Error('Invalid cards');
 const groups=new Map();
 cards.forEach(c=>{if(!c||!['zh','hak'].includes(c.lang)||!Number.isInteger(c.pair)||typeof c.word!=='string'||!c.word)throw Error('Invalid card');const langs=groups.get(c.pair)||[];langs.push(c.lang);groups.set(c.pair,langs)});
 if([...groups.values()].some(l=>l.length!==2||new Set(l).size!==2))throw Error('Invalid pairs');
 const matched=new Set();let first=null,second=null,locked=false,moves=0,hits=0;
 return {
  cards,get first(){return first},get second(){return second},get locked(){return locked},get moves(){return moves},get hits(){return hits},get complete(){return hits===cards.length/2},get accuracy(){return moves?Math.round(hits/moves*100):null},
  state(i){return matched.has(i)?'matched':i===first||i===second?'open':'covered'},
  flip(i){if(!Number.isInteger(i)||i<0||i>=cards.length||locked||this.complete||matched.has(i)||first===i)return 'ignored';
   if(first===null){first=i;return 'first'}
   second=i;moves++;const a=cards[first],b=cards[second];
   if(a.pair===b.pair&&a.lang!==b.lang){matched.add(first);matched.add(second);hits++;first=second=null;return 'match'}
   locked=true;return 'miss'
  },
  hideMiss(){if(!locked)return false;first=second=null;locked=false;return true}
 }
}
if(typeof module!=='undefined'&&module.exports)module.exports={createMemory};
if(typeof document==='undefined')return;
const root=document.getElementById('memory-game');if(!root)return;
const $=id=>document.getElementById(id),data=JSON.parse($('mem-data').textContent),model=createMemory(data.cards);
const buttons=[...root.querySelectorAll('[data-card]')],total=data.cards.length/2,status=$('mem-status'),speaker=$('mem-speak');
let start=null,end=null,missTimer=null,spoken=null,audio=null;
const reduced=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
function setStatus(s,error=false){status.textContent=s;status.classList.toggle('error',error)}
function elapsed(){return start===null?0:Math.max(0,Math.floor(((end??performance.now())-start)/1000))}
function format(s){return String(Math.floor(s/60)).padStart(2,'0')+':'+String(s%60).padStart(2,'0')}
function stopAudio(){if(audio){audio.pause();audio=null}}
function spokenCard(card){stopAudio();spoken=card?.lang==='hak'&&card.audio?card:null;speaker.disabled=!spoken}
function fill(front,card){front.replaceChildren();front.classList.toggle('hak',card.lang==='hak');for(const [cl,val] of [['mem-lang',card.lang==='zh'?'華語':'客語'],['mem-word',card.word],['mem-roman',card.lang==='hak'?card.roman:''],['mem-match','✓ 已配對']]){if(!val)continue;let e=document.createElement('span');e.className=cl;e.textContent=val;if(cl==='mem-word'&&[...val].length>6)e.classList.add('is-long');if(card.lang==='hak'&&cl==='mem-word')e.lang='hak';if(cl==='mem-roman')e.lang='hak-Latn';front.append(e)}}
function render(){
 for(const [i,b] of buttons.entries()){let state=model.state(i),card=data.cards[i],front=b.querySelector('.mem-front'),shown=state!=='covered';b.classList.toggle('is-open',state==='open');b.classList.toggle('is-matched',state==='matched');b.classList.toggle('is-wrong',model.locked&&state==='open');
 b.disabled=state==='matched';b.setAttribute('aria-pressed',String(shown));b.setAttribute('aria-label',shown?'第 '+(i+1)+' 張，'+(card.lang==='zh'?'華語':'客語')+' '+card.word+(card.roman?'，'+card.roman:'')+(state==='matched'?'，已配對':''):'第 '+(i+1)+' 張，蓋牌');
 // Retain the just-closed face until the visual flip finishes; it is aria-hidden.
 if(shown)fill(front,card);
 }
 $('mem-count').textContent=model.hits+' / '+total;$('mem-progress').value=model.hits;$('mem-moves').textContent=model.moves;$('mem-accuracy').textContent=model.accuracy===null?'—':model.accuracy+'%';$('mem-time').textContent=format(elapsed());
}
function makeReview(){const list=$('mem-review');list.replaceChildren();for(const item of data.review){const div=document.createElement('article');div.className='mem-review-card';let name=document.createElement('strong');name.textContent=item.zh+' → '+item.word;let roman=document.createElement('small');roman.textContent=item.roman+'（'+item.notation+'）';div.append(name,roman);
 if(item.audio){let au=document.createElement('audio');au.controls=true;au.preload='none';au.src=item.audio;au.setAttribute('aria-label',item.word+' 官方發音');au.addEventListener('error',()=>{if(au.nextElementSibling?.className==='mem-audio-error')return;let msg=document.createElement('small');msg.className='mem-audio-error';msg.textContent='音檔暫時無法播放。';au.after(msg)});div.append(au)}
 let a=document.createElement('a');a.href=item.url;a.textContent='複習原詞卡 →';div.append(a);list.append(div)}}
function complete(){end=performance.now();render();setStatus('恭喜！所有華語與客語都配對成功。');$('mem-result-text').textContent='完成 '+total+' 對｜'+model.moves+' 次翻牌回合｜正確率 '+model.accuracy+'%｜用時 '+format(elapsed());makeReview();$('mem-result').hidden=false;const title=$('mem-result-title');title.focus({preventScroll:true});title.scrollIntoView({behavior:reduced?'instant':'smooth',block:'nearest'})}
function clickCard(i){const previous=model.first,outcome=model.flip(i);if(outcome==='ignored')return;if(start===null)start=performance.now();let card=data.cards[i],prior=previous===null?null:data.cards[previous];if(outcome==='first')spokenCard(card);else spokenCard(card.lang==='hak'?card:prior);
 render();
 if(outcome==='first'){setStatus('已翻開'+(card.lang==='zh'?'華語':'客語')+'「'+card.word+'」，找出對應的'+(card.lang==='zh'?'客語':'華語')+'卡。');return}
 if(outcome==='match'){setStatus('答對了！'+(card.lang==='zh'?card.word:prior.word)+' ↔ '+(card.lang==='hak'?card.word:prior.word)+'。');if(model.complete)complete();else if(root.contains(document.activeElement)&&document.activeElement?.disabled){let next=buttons.find(b=>!b.disabled);next?.focus({preventScroll:true})}return}
 setStatus('這兩張不是同一組，再想想位置。',true);missTimer=setTimeout(()=>{model.hideMiss();spokenCard(null);render();setStatus('再翻開兩張牌，繼續挑戰！');missTimer=null},1150);
}
buttons.forEach((b,i)=>b.addEventListener('click',()=>clickCard(i)));
speaker.addEventListener('click',()=>{if(!spoken)return;stopAudio();const a=new Audio(spoken.audio);audio=a;a.play().catch(()=>{if(audio===a)setStatus('音檔無法播放，仍可依客語文字與拼音配對。',true)})});
$('mem-reset').addEventListener('click',()=>{if(missTimer!==null)clearTimeout(missTimer);stopAudio();location.reload()});
setInterval(()=>{if(start!==null&&end===null)$('mem-time').textContent=format(elapsed())},250);
render();
})();
