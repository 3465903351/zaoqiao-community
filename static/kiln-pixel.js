/* Original, dependency-free pixel workshop: input model, sprite art, and animation. */
(function () {
  'use strict';
  const actions = [
    [0,'log','認識相思木','將下方的相思木拖曳到窯場。','選好了造橋傳統製炭原料，相思木。'],
    [0,'transport','運送木料','拖曳木料推車，觀看木料運到窯前。','木料已送達，整備木料已解鎖。'],
    [1,'bundle','木料入窯','將整備木料拖曳到炭窯，觀看裝窯示意。','木料入窯完成。職人的工作需要經驗。'],
    [2,'door','認識窯口','拖曳窯門圖卡，觀看窯口整理示意。','窯口整理完成，接下來由師傅處理炭化。'],
    [3,'observe','觀察炭化','將炭化觀察卡拖到窯場，觀看木材變化示意。','認識了木材轉化為木炭的概念。'],
    [3,'time','等待炭化','將時間卡拖到窯場，觀看時間流逝。','炭化需要時間及專業照料。'],
    [4,'cool','等待冷卻','將冷卻卡拖到窯場，觀看冷卻示意。','完成冷卻示意，仍需由師傅確認。'],
    [4,'check','師傅安全確認','使用師傅確認牌，表示由專業人員確認安全。','師傅已確認安全，木炭已解鎖。'],
    [5,'charcoal','收集木炭','將木炭拖到窯場，觀看收炭示意。','木炭成品已收集。'],
    [5,'basket','炭籠運送','將竹炭籠拖到窯場，準備運送木炭。','六道製炭工序全部完成！']
  ].map(([stage,id,title,instruction,success])=>({stage,id,title,instruction,success}));
  const names={log:'相思木',bundle:'整備木料',charcoal:'木炭',transport:'木料推車',door:'窯門圖卡',observe:'炭化觀察卡',time:'時間卡',cool:'冷卻卡',check:'師傅確認牌',basket:'竹炭籠'};
  const raw=new Set(['log','bundle','charcoal']);
  const ids=new Set(Object.keys(names));
  function createModel(){
    let index=0, busy=false;
    return {
      get index(){return index},get busy(){return busy},get done(){return index===actions.length},
      get current(){return actions[index] || null},
      locked(id){return (id==='bundle'&&index<2)||(id==='charcoal'&&index<8)},
      attempt(id){if(busy||index===actions.length)return 'inactive';if(!ids.has(id)||this.locked(id)||id!==actions[index].id)return 'wrong';busy=true;return 'started'},
      finish(){if(!busy)return false;busy=false;index++;return true},
      reset(){index=0;busy=false}
    };
  }
  if(typeof module!=='undefined'&&module.exports) module.exports={actions,createModel};
  if(typeof document==='undefined')return;
  const root=document.getElementById('kiln-pixel-game');if(!root)return;
  const $=id=>document.getElementById(id);
  const ctx=$('kiln-scene').getContext('2d');
  if(!ctx){$('kiln-feedback').textContent='瀏覽器無法顯示像素畫面，請使用上方的文化複習與測驗。';return}
  ctx.imageSmoothingEnabled=false;
  const px=(g,x,y,w,h,col)=>{g.fillStyle=col;g.fillRect(Math.round(x),Math.round(y),Math.round(w),Math.round(h))};
  function ell(g,x,y,rx,ry,col){for(let yy=-ry;yy<=ry;yy++){let r=Math.floor(rx*Math.sqrt(Math.max(0,1-yy*yy/(ry*ry))));px(g,x-r,y+yy,2*r+1,1,col)}}
  function polygon(g,points,col){let min=Math.min(...points.map(p=>p[1])),max=Math.max(...points.map(p=>p[1]));for(let y=Math.ceil(min);y<=max;y++){let xs=[];for(let i=0;i<points.length;i++){let a=points[i],b=points[(i+1)%points.length];if((a[1]<=y&&b[1]>y)||(b[1]<=y&&a[1]>y))xs.push(a[0]+(y-a[1])*(b[0]-a[0])/(b[1]-a[1]));}xs.sort((a,b)=>a-b);for(let j=0;j+1<xs.length;j+=2)px(g,Math.ceil(xs[j]),y,Math.floor(xs[j+1])-Math.ceil(xs[j])+1,1,col)}}
  function line(g,x0,y0,x1,y1,col,w=1){x0=Math.round(x0);x1=Math.round(x1);y0=Math.round(y0);y1=Math.round(y1);let dx=Math.abs(x1-x0),sx=x0<x1?1:-1,dy=-Math.abs(y1-y0),sy=y0<y1?1:-1,e=dx+dy;while(true){px(g,x0,y0,w,w,col);if(x0===x1&&y0===y1)break;let e2=2*e;if(e2>=dy){e+=dy;x0+=sx}if(e2<=dx){e+=dx;y0+=sy}}}
  const sprites={};
  function sprite(id){
    if(sprites[id])return sprites[id];
    const cv=document.createElement('canvas');cv.width=cv.height=32;const g=cv.getContext('2d');g.imageSmoothingEnabled=false;
    const r=(x,y,w,h,c)=>px(g,x,y,w,h,c),e=(x,y,rx,ry,c)=>ell(g,x,y,rx,ry,c),l=(x,y,x2,y2,c,w)=>line(g,x,y,x2,y2,c,w),p=(pts,c)=>polygon(g,pts,c);
    const dark='#473d31',wood='#835b38',light='#d5aa6b',green='#55764b';
    function log(x,y,kind){const c=kind?'#343936':wood,b=kind?'#515650':'#b47c44',a=kind?'#69716a':'#e7ba7b';p([[x,y+7],[x+15,y],[x+24,y+4],[x+24,y+9],[x+8,y+17],[x,y+13]],dark);p([[x+2,y+7],[x+15,y+2],[x+22,y+5],[x+22,y+8],[x+7,y+15],[x+2,y+12]],c);l(x+6,y+7,x+18,y+2,b,2);l(x+7,y+13,x+19,y+7,b);e(x+20,y+6,4,5,dark);e(x+20,y+6,3,4,a);e(x+20,y+6,1,2,b)}
    function basket(full){e(16,13,14,5,dark);p([[2,13],[5,27],[10,30],[22,30],[27,27],[30,13]],dark);p([[4,14],[7,26],[12,28],[21,28],[25,26],[28,14]],'#b6884e');for(let x=7;x<=25;x+=4)l(x,15,x+(16-x)/3,27,'#82572e');for(let y=17;y<=25;y+=3)l(6,y,26,y,'#e5bd7a');e(16,13,13,5,'#ead4a0');e(16,13,11,3,'#745431');if(full){for(const [x,y] of [[6,8],[14,5],[20,8]]){p([[x,y],[x+5,y-3],[x+9,y],[x+8,y+6],[x+2,y+6]],'#303b37');r(x+2,y,3,2,'#69736c')}}}
    function card(color){r(5,3,23,27,dark);r(6,4,21,25,'#f0e6c8');r(8,6,17,20,color);r(9,26,15,1,'#b0a082')}
    if(id==='log'){log(3,9,false);r(7,4,2,7,green);p([[8,6],[13,2],[19,3],[16,8],[10,9]],green);l(10,8,16,4,'#a3b969')}
    else if(id==='bundle'){log(0,13,false);log(2,7,false);log(7,4,false);l(9,9,13,23,'#ead2a0',2);l(19,6,22,19,'#ead2a0',2)}
    else if(id==='charcoal'){log(0,12,true);log(5,6,true);log(9,11,true);r(6,11,2,2,'#a1a49a')}
    else if(id==='transport'||id==='cart-full'){r(3,18,25,4,dark);p([[3,10],[28,10],[26,20],[6,20]],'#b68649');r(5,10,22,2,'#e0b578');r(6,16,20,2,'#815a36');l(3,20,0,13,dark,2);e(9,25,5,5,dark);e(9,25,3,3,'#b2a68d');e(23,25,5,5,dark);e(23,25,3,3,'#b2a68d');if(id==='cart-full'){log(1,2,false);log(7,0,false)}}
    else if(id==='door'){card('#bc855d');r(10,16,13,9,'#594735');e(16,16,6,6,'#594735');e(16,15,4,4,'#8b6347');r(12,16,9,8,'#956e4e');for(let y=17;y<25;y+=3)r(12,y,9,1,'#caa47a')}
    else if(id==='observe'){card('#d1a26d');e(14,13,6,6,dark);e(14,13,4,4,'#b4c7aa');l(18,17,24,23,dark,3);r(11,10,3,2,'#e9e6bf')}
    else if(id==='time'){card('#e2cc98');e(16,16,9,9,dark);e(16,16,7,7,'#fff1ce');r(16,9,1,2,'#b58e58');r(21,16,2,1,'#b58e58');l(16,16,16,11,dark);l(16,16,20,19,dark,2)}
    else if(id==='cool'){card('#a5c5c2');for(let a=0;a<3;a++){let angle=a*Math.PI/3;let x=9*Math.cos(angle),y=9*Math.sin(angle);l(16-x,16-y,16+x,16+y,'#f5f3df',2)}e(16,16,2,2,'#65969c')}
    else if(id==='check'){card('#c5d5a1');e(16,16,8,8,'#55774f');l(11,16,15,20,'#f3efd6',2);l(15,20,22,11,'#f3efd6',2)}
    else if(id==='basket'||id==='basket-full')basket(id==='basket-full');
    sprites[id]=cv;return cv;
  }
  function item(id,x,y,s=2){ctx.drawImage(sprite(id),Math.round(x-16*s),Math.round(y-16*s),32*s,32*s)}
  root.querySelectorAll('canvas[data-sprite]').forEach(cv=>{const c=cv.getContext('2d');c.imageSmoothingEnabled=false;c.drawImage(sprite(cv.dataset.sprite),0,0)});
  function background(){
    const g=ctx,r=(x,y,w,h,c)=>px(g,x,y,w,h,c),e=(x,y,rx,ry,c)=>ell(g,x,y,rx,ry,c),l=(x,y,x2,y2,c,w)=>line(g,x,y,x2,y2,c,w),p=(pts,c)=>polygon(g,pts,c);
    // Original Hakka hillside scene, not a replica of an actual site.
    r(0,0,320,160,'#bfccb1');r(0,0,320,65,'#b8d4d0');e(253,19,10,10,'#f5e1a1');
    for(const [x,y] of [[32,15],[90,25],[205,9]]){e(x,y,15,3,'#e7e9ca');e(x+6,y-3,9,4,'#e7e9ca')}
    p([[0,49],[35,40],[70,25],[96,43],[132,23],[170,45],[205,27],[264,43],[286,22],[320,37],[320,105],[0,105]],'#89a887');
    p([[0,61],[45,47],[72,56],[100,39],[130,57],[170,47],[201,63],[226,40],[265,56],[290,48],[320,61],[320,112],[0,112]],'#698f68');
    p([[0,73],[22,65],[58,76],[112,61],[158,70],[197,60],[241,71],[287,60],[320,71],[320,124],[0,124]],'#557d54');
    function tree(x,y,s){r(x-2*s,y-10*s,4*s,21*s,'#68523a');l(x,y-4*s,x-5*s,y-11*s,'#68523a',2*s);l(x,y-6*s,x+6*s,y-13*s,'#68523a',2*s);e(x-5*s,y-13*s,10*s,8*s,'#3d6548');e(x+7*s,y-14*s,11*s,8*s,'#477a50');e(x,y-20*s,13*s,7*s,'#648b51');e(x-4*s,y-22*s,8*s,5*s,'#8ca05b');for(const [a,b] of [[-7,-13],[3,-20],[9,-14]])r(x+a*s,y+b*s,3*s,2*s,'#91a866')}
    tree(20,71,2);tree(76,71,1);tree(301,77,2);tree(263,69,1);
    r(0,91,320,69,'#a99b73');p([[0,99],[38,100],[83,113],[119,105],[200,107],[259,97],[320,110],[320,160],[0,160]],'#c9af80');p([[93,160],[112,119],[153,102],[191,103],[227,127],[252,160]],'#d9bf92');
    for(let i=0;i<64;i++){let x=(i*61+17)%320,y=104+(i*19)%51;r(x,y,2+(i%3),1,i%3===0?'#8a7f5d':'#b8a27b')}
    for(const [x,y] of [[17,108],[42,119],[290,122],[267,100],[62,141],[306,150]]){r(x,y,2,4,'#567447');l(x+2,y+4,x+5,y,'#789051');r(x-2,y+4,9,2,'#8d9364')}
    // Timber rack and rest shelter at either side of the kiln.
    r(10,95,49,7,'#705136');r(15,102,4,26,'#6b4f36');r(50,102,4,26,'#6b4f36');r(10,97,49,2,'#bd935e');r(12,119,43,4,'#946e48');
    item('bundle',35,87,1);item('bundle',48,91,1);
    r(252,77,4,48,'#725137');r(296,77,4,48,'#725137');p([[245,78],[251,67],[295,67],[306,78]],'#6a6254');r(245,76,61,4,'#514a40');for(let x=252;x<301;x+=9)r(x,71,2,5,'#928372');r(253,105,47,5,'#9f8157');r(257,110,4,20,'#705136');r(289,110,4,20,'#705136');item('basket',277,95,1);
  }
  const bg=document.createElement('canvas');bg.width=320;bg.height=160;background();bg.getContext('2d').drawImage($('kiln-scene'),0,0);
  function kiln(closed,filled,hot){
    const r=(x,y,w,h,c)=>px(ctx,x,y,w,h,c);
    ell(ctx,168,123,76,11,'#877857');
    // Hand-laid brick dome silhouette, intentionally schematic.
    for(let y=37;y<=118;y++){
      let d=(y-101)/65,rx=y<101?Math.round(69*Math.sqrt(Math.max(0,1-d*d))):68;
      const a=167-rx,b=167+rx, row=Math.floor((y-37)/8);
      r(a,y,2*rx+1,1,'#634936');
      if(rx>4&&y>38&&y<117){
        let start=a+2,end=b-2;
        for(let x=start;x<=end;x++){
          if((y-37)%8===0 || ((x+(row%2)*8)%16===0))r(x,y,1,1,'#8a7560');
          else {const n=(Math.floor((x+(row%2)*8)/16)+row*7)%5;let col=['#bd8761','#b17c59','#c58f67','#a97350','#bb845f'][n];if(x>b-12)col='#98694e';if(x<a+8)col='#ce9a74';r(x,y,1,1,col)}
        }
      }
    }
    // Arched front; the art does not indicate ventilation or dimensions.
    r(141,76,53,43,'#76533d');ell(ctx,167,77,26,19,'#76533d');r(146,79,43,37,'#423a30');ell(ctx,167,79,21,16,'#423a30');r(149,78,37,37,'#302d29');ell(ctx,167,78,18,13,'#302d29');
    if(filled&&!closed){item('bundle',167,96,1);item('log',158,105,1)}
    if(closed){for(let y=68;y<116;y++){let rx=y<79?Math.round(18*Math.sqrt(Math.max(0,1-(y-79)*(y-79)/121))):18;r(167-rx,y,rx*2+1,1,hot?'#9a7350':'#927d67');if(y%6===0)r(167-rx,y,rx*2+1,1,'#675743');else r(167+(Math.floor(y/6)%2?6:-5),y,1,1,'#6e5c47')}}
    r(133,115,68,4,'#76543c');r(132,119,70,4,'#4d4335');r(136,119,61,1,'#ca9c70');
  }
  function cutaway(charred,temperature,compact=false){
    // Educational card showing symbolic wood > charcoal, not kiln operating instructions.
    const x=compact?218:124,y=compact?15:52,w=compact?83:95,h=compact?42:50;
    px(ctx,x,y,w,h,'#4d4738');px(ctx,x+2,y+2,w-4,h-4,'#ece4c7');
    item('bundle',x+20,y+h/2,1);item(charred?'charcoal':'bundle',x+w-20,y+h/2,1);
    line(ctx,x+34,y+h/2,x+w-35,y+h/2,'#687b57',2);line(ctx,x+w-39,y+h/2-4,x+w-35,y+h/2,'#687b57',2);line(ctx,x+w-39,y+h/2+4,x+w-35,y+h/2,'#687b57',2);
    if(temperature)px(ctx,x+3,y+h-5,Math.round((w-6)*temperature),2,'#bc7c46');
  }
  const kilnScenes=new Map();
  function stage(n){
    const closed=n>=4&&n<9,filled=n===3||(n>=4&&n<9),hot=n>=5&&n<7,key=[closed,filled,hot].join(':');
    if(kilnScenes.has(key))ctx.drawImage(kilnScenes.get(key),0,0);
    else{
      ctx.drawImage(bg,0,0);kiln(closed,filled,hot);
      const scene=document.createElement('canvas');scene.width=320;scene.height=160;
      scene.getContext('2d').drawImage($('kiln-scene'),0,0);kilnScenes.set(key,scene);
    }
    if(n===1)item('log',117,124,2);
    if(n===2)item('cart-full',116,122,2);
    if(n===5)cutaway(false,.55,true);
    if(n===6)cutaway(true,1,true);
    if(n===7){cutaway(true,0,true);item('cool',217,72,1)}
    if(n===8){cutaway(true,0,true);item('check',217,72,1)}
    if(n===9)item('charcoal',168,122,2);
    if(n===10)item('basket-full',170,123,2);
  }
  const model=createModel();let selected=null,hinted=null,pointer=null,ghost=null,animation=null,frame=0,sound=false,audio=null,suppressClick=0;
  const drop=$('kiln-dropzone'),items=Array.from(root.querySelectorAll('[data-item]')),steps=Array.from(root.querySelectorAll('[data-pixel-stage]'));
  const reduced=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  function feedback(msg,error=false){const el=$('kiln-feedback');el.textContent=msg;el.classList.toggle('is-error',error)}
  function render(){
    const a=model.current,stageIndex=a?a.stage:6;
    $('kiln-total').textContent=model.index+' / '+actions.length+' 操作';
    $('kiln-stage-caption').textContent=a?'第 '+(a.stage+1)+' 道工序':'製炭完成';
    $('kiln-task-title').textContent=a?a.title:'木炭製作大功告成！';
    $('kiln-instruction').textContent=a?a.instruction:'你已完成木炭製作的所有操作。';
    $('kiln-stage-progress').textContent=a?'第 '+(a.stage+1)+' / 6 道':'6 / 6 道';
    steps.forEach((li,i)=>{li.classList.toggle('is-completed',i<stageIndex);li.classList.toggle('is-active',i===stageIndex);if(i===stageIndex)li.setAttribute('aria-current','step');else li.removeAttribute('aria-current');li.querySelector('.px-step-mark').textContent=i<stageIndex?'✓':i===stageIndex?'▶':'○'});
    items.forEach(b=>{const id=b.dataset.item;const locked=model.locked(id);b.disabled=locked||model.busy||model.done;b.classList.toggle('is-selected',selected===id);b.classList.toggle('is-suggested',hinted===id&&!b.disabled);b.setAttribute('aria-pressed',String(selected===id));b.querySelector('.pixel-item-note').textContent=locked?'待製作':raw.has(id)?'原料':'工具'});
    $('kiln-selected').textContent=selected?'已選取：'+names[selected]:'尚未選取道具';
    drop.disabled=model.busy||model.done;drop.classList.toggle('is-selected',!!selected&&!model.busy);drop.classList.toggle('is-busy',model.busy);
    $('kiln-drop-label').textContent=model.busy?'製作中…':model.done?'完成！':selected?'放下 '+names[selected]:'將道具拖曳至此處';
    $('kiln-hint').disabled=model.busy||model.done;$('kiln-complete-overlay').hidden=!model.done;
  }
  function tone(success){if(!sound||!audio)return;try{let t=audio.currentTime;for(const [i,hz] of (success?[440,659]:[220]).entries()){let osc=audio.createOscillator(),gain=audio.createGain();osc.type='triangle';osc.frequency.value=hz;gain.gain.setValueAtTime(.0001,t+i*.1);gain.gain.exponentialRampToValueAtTime(.045,t+i*.1+.015);gain.gain.exponentialRampToValueAtTime(.0001,t+i*.1+.14);osc.connect(gain);gain.connect(audio.destination);osc.start(t+i*.1);osc.stop(t+i*.1+.15)}}catch(_){}}
  function select(id){if(model.busy||model.done||model.locked(id))return;selected=id;hinted=null;feedback('已選取'+names[id]+'，拖曳或點擊窯場使用。');render()}
  function effect(id,t){
    const f=1-Math.pow(1-t,3),wave=Math.sin(t*Math.PI),n=model.index;
    stage(n+(t>.70?1:0));
    if(id==='log'&&t<.7){stage(0);item('log',Math.round(80+37*f),Math.round(150-26*f),2)}
    else if(id==='transport'&&t<.7){stage(0);item('cart-full',Math.round(32+84*f),121,2);for(let i=0;i<5;i++)px(ctx,32+84*f-i*7,140-i%2*3,3,1,'#dfc495')}
    else if(id==='bundle'&&t<.7){stage(0);item('bundle',Math.round(115+52*f),Math.round(121-25*f),2)}
    else if(id==='door'&&t<.7){item('door',Math.round(230-63*f),Math.round(62+22*f),2)}
    else if(id==='observe'){cutaway(t>.8,.2+.55*f);item('observe',Math.round(221-10*wave),42,1)}
    else if(id==='time'){cutaway(t>.50,.4+.6*f);item('time',224,42,1);for(let i=0;i<5;i++){let x=237+Math.cos(i*1.26+t*6.28)*16,y=40+Math.sin(i*1.26+t*6.28)*16;px(ctx,x,y,2,2,'#ffe7a5')}}
    else if(id==='cool'){cutaway(true,Math.max(0,1-f));item('cool',220,48,1);for(let i=0;i<6;i++){let x=139+i*11,y=70-Math.round((t*38+i*7)%25);px(ctx,x,y,2,2,'#d1e7df');px(ctx,x-1,y+1,4,1,'#f3f4da')}}
    else if(id==='check'){item('check',Math.round(217-12*wave),Math.round(70-12*wave),2)}
    else if(id==='charcoal'&&t<.7){item('charcoal',167,Math.round(92+30*f),2)}
    else if(id==='basket'&&t<.7){item('basket-full',Math.round(237-67*f),123,2)}
    for(let i=0;i<5;i++){let d=12+18*t,x=167+Math.cos(i*1.4)*d,y=95+Math.sin(i*1.4)*d;if(t>.35&&t<.95){px(ctx,x,y,2,5,'#f5e3ad');px(ctx,x-1,y+1,4,2,'#f5e3ad')}}
  }
  function tick(now){
    if(!animation)return;
    const t=Math.min(1,(now-animation.start)/animation.duration);effect(animation.id,t);
    if(t<1){frame=requestAnimationFrame(tick);return}
    const completed=animation;animation=null;frame=0;model.finish();stage(model.index);render();feedback(completed.success);tone(true);
    if(model.done)$('kiln-completion-heading').focus({preventScroll:true});
  }
  function attempt(id){
    const result=model.attempt(id);
    if(result==='inactive')return;
    if(result==='wrong'){feedback('還不是使用'+(names[id]||'這個道具')+'的時候。請依照上方工序，或點選提示。',true);tone(false);return}
    const a=model.current;selected=null;hinted=null;render();feedback(a.title+'中…');
    animation={id:a.id,success:a.success,start:performance.now(),duration:reduced?90:(['observe','time','cool'].includes(id)?1150:780)};frame=requestAnimationFrame(tick);
  }
  function clearPointer(){if(ghost){ghost.remove();ghost=null}if(pointer){try{if(pointer.button.hasPointerCapture(pointer.id))pointer.button.releasePointerCapture(pointer.id)}catch(_){}pointer=null}drop.classList.remove('is-over')}
  function inside(x,y){const r=drop.getBoundingClientRect();return x>=r.left&&x<=r.right&&y>=r.top&&y<=r.bottom}
  items.forEach(b=>{
    b.addEventListener('click',e=>{if(e.detail>0&&performance.now()<suppressClick)return;select(b.dataset.item)});
    b.addEventListener('pointerdown',e=>{if(b.disabled||e.button!==0||pointer)return;pointer={button:b,id:e.pointerId,x:e.clientX,y:e.clientY,drag:false};try{b.setPointerCapture(e.pointerId)}catch(_){}});
    b.addEventListener('pointermove',e=>{if(!pointer||pointer.id!==e.pointerId||pointer.button!==b)return;if(!pointer.drag&&Math.hypot(e.clientX-pointer.x,e.clientY-pointer.y)>7){pointer.drag=true;select(b.dataset.item);ghost=document.createElement('canvas');ghost.width=ghost.height=32;ghost.className='pixel-drag-ghost';ghost.getContext('2d').drawImage(sprite(b.dataset.item),0,0);document.body.appendChild(ghost)}if(pointer.drag){e.preventDefault();ghost.style.left=e.clientX+'px';ghost.style.top=e.clientY+'px';drop.classList.toggle('is-over',inside(e.clientX,e.clientY))}});
    b.addEventListener('pointerup',e=>{if(!pointer||pointer.id!==e.pointerId||pointer.button!==b)return;const dragged=pointer.drag,over=inside(e.clientX,e.clientY);clearPointer();if(dragged){suppressClick=performance.now()+250;if(over)attempt(b.dataset.item);else feedback('請將道具移到窯場的虛線區域。也可以點擊窯場使用。',true)}});
    b.addEventListener('pointercancel',()=>clearPointer());
    b.addEventListener('lostpointercapture',()=>{if(pointer&&pointer.button===b)clearPointer()});
  });
  drop.addEventListener('click',()=>selected?attempt(selected):feedback('請先從下方選取一項原物料或工具。',true));
  $('kiln-hint').addEventListener('click',()=>{if(!model.current||model.busy)return;hinted=model.current.id;feedback('提示：請使用「'+names[hinted]+'」。下方已標記正確道具。');render()});
  function restart(){if(frame)cancelAnimationFrame(frame);frame=0;animation=null;clearPointer();model.reset();selected=hinted=null;render();stage(0);feedback('從下方原物料選擇相思木，拖曳至窯場即可開始。')}
  $('kiln-restart').addEventListener('click',restart);$('kiln-play-again').addEventListener('click',()=>{restart();$('kiln-restart').focus({preventScroll:true})});
  $('kiln-sound').addEventListener('click',async()=>{if(sound){sound=false}else{try{const A=window.AudioContext||window.webkitAudioContext;if(!A)throw Error();audio=audio||new A();await audio.resume();sound=true;tone(true)}catch(_){sound=false;feedback('此瀏覽器暫時無法播放音效；遊戲仍可正常操作。',true)}}$('kiln-sound').setAttribute('aria-pressed',String(sound));$('kiln-sound').textContent='音效：'+(sound?'開':'關')});
  render();stage(0);
})();
