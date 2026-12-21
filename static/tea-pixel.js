/* Original, dependency-free pixel workshop: input model, sprite art, and animation. */
(function () {
  'use strict';
  const actions = [
    [0,'fruit','挑選酸柑','將下方的酸柑拖曳到工作檯。','選好了酸柑！'],
    [1,'knife','分開果蓋','將分果刀拖到工作檯，觀看果蓋分離的動畫。','果蓋分開了，保留果殼。'],
    [1,'spoon','取出果肉','將取肉匙拖到工作檯，分離果肉與外殼。','果肉已取出，果殼要留著。'],
    [2,'pulp','放入果肉','將剛取得的果肉拖到混合碗。','果肉入碗了。'],
    [2,'tea','加入茶葉','將茶葉拖到工作檯，與果肉放在一起。','茶葉和果肉準備好了。'],
    [2,'stir','混合果茶','將攪拌匙拖到混合碗，觀看攪拌動畫。','茶果混合料完成！'],
    [3,'filling','填回果殼','將茶果混合料拖到果殼。','茶果混合料已裝回果殼。'],
    [4,'twine','綁繩整形','將綁繩拖到果實，讓果蓋與果殼固定。','酸柑已整形固定。'],
    [5,'steamer','蒸製模擬','將蒸籠拖到工作檯，觀察蒸氣動畫。','完成蒸製模擬。'],
    [5,'press','壓製模擬','將壓板拖到工作檯，觀看壓製動畫。','完成壓製模擬。'],
    [5,'rack','乾燥與熟成','將曬茶架拖到工作檯，觀察日曬與熟成動畫。','六道製茶工序全部完成！']
  ].map(([stage,id,title,instruction,success])=>({stage,id,title,instruction,success}));
  const names={fruit:'酸柑',pulp:'果肉',tea:'茶葉',filling:'茶果混合料',knife:'分果刀',spoon:'取肉匙',stir:'攪拌匙',twine:'綁繩',steamer:'蒸籠',press:'壓板',rack:'曬茶架'};
  const raw=new Set(['fruit','pulp','tea','filling']);
  const ids=new Set(Object.keys(names));
  function createModel(){
    let index=0, busy=false;
    return {
      get index(){return index},get busy(){return busy},get done(){return index===actions.length},
      get current(){return actions[index] || null},
      locked(id){return (id==='pulp'&&index<3)||(id==='filling'&&index<6)},
      attempt(id){if(busy||index===actions.length)return 'inactive';if(!ids.has(id)||this.locked(id)||id!==actions[index].id)return 'wrong';busy=true;return 'started'},
      finish(){if(!busy)return false;busy=false;index++;return true},
      reset(){index=0;busy=false}
    };
  }
  if(typeof module!=='undefined'&&module.exports) module.exports={actions,createModel};
  if(typeof document==='undefined')return;
  const root=document.getElementById('tea-pixel-game');if(!root)return;
  const $=id=>document.getElementById(id);
  const ctx=$('tea-scene').getContext('2d');
  if(!ctx){$('tea-feedback').textContent='瀏覽器無法顯示像素畫面，請使用上方的工序複習與測驗。';return}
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
    const dark='#513c2c',edge='#7a4827',green='#4b6137';
    function citrus(kind){
      let dry=kind==='finished'||kind==='pressed', color=dry?'#82522e':'#d88c2d', shade=dry?'#513924':'#a95b27', light=dry?'#aa7540':'#f5bf52';
      e(16,20,13,10,dark);e(16,19,12,10,color);e(12,17,7,7,light);e(22,22,5,6,shade);
      for(const [x,y] of [[7,20],[11,24],[17,13],[21,17],[24,21],[15,27],[9,16],[19,24]])r(x,y,1,1,shade);
      if(kind==='hollow'||kind==='filled'){
        e(16,12,12,5,edge);e(16,12,10,4,'#ffdc8a');e(16,12,8,3,kind==='filled'?'#5f6634':'#8c5928');
        if(kind==='filled'){for(const [x,y] of [[11,12],[15,10],[19,13],[21,11]])r(x,y,2,1,'#cba45a')}
        r(19,3,8,2,edge);r(17,4,10,2,light);r(20,2,3,2,green);
      }else if(kind==='cut'){
        e(16,12,11,4,edge);e(16,12,9,3,'#ffe19a');e(16,12,7,2,'#d99c37');l(9,12,22,12,'#efc669');
        r(19,3,8,2,edge);r(17,4,10,2,light);r(20,2,3,2,green);
      }else{
        e(16,11,10,4,light);r(15,6,3,5,edge);p([[16,7],[20,2],[27,3],[25,7],[19,9]],green);l(19,7,24,4,'#7f9c4d');
      }
      if(['tied','pressed','finished'].includes(kind)){
        l(7,12,24,27,'#4a3525',3);l(7,11,24,26,'#e8c48b',2);l(25,11,7,26,'#573a24',3);l(25,10,7,25,'#f4d49a',2);l(5,19,26,19,'#e8c48b',2);r(14,10,5,3,'#f2d39a');l(16,9,11,6,'#e8c48b');l(16,9,23,5,'#e8c48b');
      }
    }
    function bowl(contents){
      e(16,18,14,8,dark);p([[2,17],[5,26],[11,29],[21,29],[27,26],[30,17]],'#51483a');p([[4,18],[7,25],[12,27],[21,27],[25,25],[28,18]],'#97a6a0');
      r(8,23,16,2,'#d1e1cd');e(16,16,14,6,'#f7eed4');e(16,16,12,4,'#67564a');
      if(contents==='pulp'||contents==='loose'||contents==='mixed'){
        e(16,15,10,3,contents==='mixed'?'#786f32':'#de9b3c');for(const [x,y] of [[7,15],[11,14],[15,16],[20,14],[24,16]]){r(x,y,3,2,contents==='mixed'?'#a8984c':'#ffd078')}
        if(contents!=='pulp')for(const [x,y] of [[9,17],[13,13],[18,15],[23,14]])l(x,y,x+3,y-1,'#4f663a',2)
      }
    }
    if(['fruit','cut','hollow','filled','tied','pressed','finished'].includes(id))citrus(id);
    else if(id==='pulp'){e(16,21,14,7,dark);e(16,20,13,6,'#d7e5ce');e(16,19,10,4,'#f1ce8b');for(const [x,y] of [[6,16],[11,13],[17,16],[22,14],[13,19],[20,20]]){r(x,y,5,4,'#b3662c');r(x,y-1,4,3,'#f7b54d');r(x+1,y,2,1,'#ffe199')}}
    else if(id==='tea'){e(16,23,13,5,dark);e(16,22,12,4,'#e0c69a');for(const [x,y] of [[5,20],[9,15],[14,19],[17,12],[19,18],[23,15],[10,21],[20,22],[14,23]]){p([[x,y],[x+3,y-5],[x+6,y-3],[x+4,y+1]],'#344f31');l(x+1,y,x+4,y-3,'#8da35c')}}
    else if(id==='filling'||id==='bowl-mixed')bowl('mixed');
    else if(id==='bowl-pulp')bowl('pulp');
    else if(id==='bowl-loose')bowl('loose');
    else if(id==='bowl')bowl('');
    else if(id==='knife'){l(5,27,15,17,dark,5);l(5,27,15,17,'#925a3a',3);p([[13,18],[25,3],[29,3],[30,9],[18,22]],dark);p([[15,17],[25,5],[28,5],[28,9],[18,19]],'#b4c9c7');l(17,16,27,6,'#edf0dc')}
    else if(id==='spoon'||id==='stir'){const metal=id==='spoon';l(8,25,20,12,dark,4);l(8,25,20,12,metal?'#8a9e9c':'#a27037',2);e(22,9,6,7,dark);e(22,9,5,6,metal?'#b9ccca':'#c58b47');e(21,8,3,4,metal?'#e3ecdb':'#e7b568');l(6,27,9,24,metal?'#d6e4d7':'#eac486')}
    else if(id==='twine'){r(8,5,16,22,dark);r(5,4,22,4,'#b47b46');r(5,25,22,4,'#b47b46');r(9,8,14,17,'#e7c78d');for(let i=9;i<25;i+=3)l(9,i,22,i+1,'#b48b55');r(8,5,16,2,'#edbb7d');l(23,21,28,25,'#e5c18d',2);l(28,25,26,30,'#e5c18d')}
    else if(id==='steamer'){e(16,25,14,5,dark);r(2,11,29,13,'#78502c');r(3,12,27,12,'#d9a45e');for(let x=4;x<30;x+=4)r(x,13,1,10,'#b27d42');e(16,11,14,6,dark);e(16,10,13,5,'#edc78b');e(16,9,10,3,'#d6a464');r(13,3,7,3,dark);r(14,3,5,2,'#e7c18b');r(2,23,29,2,'#875a30')}
    else if(id==='press'){r(2,12,28,13,dark);r(3,12,26,11,'#b9844d');r(3,12,26,3,'#e3b87d');r(5,18,22,1,'#875630');r(1,8,30,5,dark);r(2,8,28,3,'#e4bf8b');r(5,3,22,4,'#7c5c3f');r(7,3,18,2,'#c8a271');r(6,12,3,13,'#775534');r(24,12,3,13,'#775534')}
    else if(id==='rack'){e(16,20,15,9,dark);e(16,19,14,8,'#c28c4c');for(let x=5;x<29;x+=4)l(x,14,x,24,'#81582f');for(let y=14;y<=24;y+=3)l(4,y,28,y,'#e9c487');e(16,18,12,5,'#d6a35e33');l(4,15,8,11,'#e8be7d',2);l(7,25,24,25,'#68452d',2)}
    sprites[id]=cv;return cv;
  }
  function item(id,x,y,s=2){ctx.drawImage(sprite(id),Math.round(x-16*s),Math.round(y-16*s),32*s,32*s)}
  root.querySelectorAll('canvas[data-sprite]').forEach(cv=>{const c=cv.getContext('2d');c.imageSmoothingEnabled=false;c.drawImage(sprite(cv.dataset.sprite),0,0)});
  function background(){
    const g=ctx,r=(x,y,w,h,c)=>px(g,x,y,w,h,c),e=(x,y,rx,ry,c)=>ell(g,x,y,rx,ry,c),l=(x,y,x2,y2,c,w)=>line(g,x,y,x2,y2,c,w);
    r(0,0,320,160,'#a78055');r(0,8,320,88,'#d9ba88');r(0,9,320,4,'#e9d1a1');
    for(let x=0;x<320;x+=35){r(x,45,18,1,'#c4a173');r(x+12,81,16,1,'#c4a173')}
    r(0,0,320,8,'#5d4330');r(0,6,320,3,'#805b3a');r(11,0,7,99,'#765138');r(15,8,2,89,'#a87947');r(303,0,7,102,'#765138');
    // Window over rural hills and citrus orchard.
    r(38,12,91,65,'#6a4c34');r(42,16,83,57,'#c8e0c5');r(42,16,83,20,'#a8cfd0');e(109,26,6,6,'#ffe6a2');
    polygon(g,[[42,56],[61,37],[75,46],[94,29],[115,46],[125,42],[125,73],[42,73]],'#87aa79');
    polygon(g,[[42,61],[62,49],[78,58],[98,43],[125,56],[125,73],[42,73]],'#5f8558');r(42,67,83,6,'#b4bd74');
    for(const [x,y] of [[51,58],[70,60],[112,57]]){r(x-1,y,2,12,'#77563b');e(x,y,10,7,'#537b43');e(x-3,y-2,6,5,'#86a65a');for(const [a,b] of [[-4,1],[4,-2],[1,3]])r(x+a,y+b,3,3,'#e8a253')}
    r(80,16,4,57,'#845c3d');r(42,42,83,3,'#845c3d');r(35,75,97,4,'#6b4c32');r(36,75,97,2,'#b48b56');
    // Central hanging cloth / tea sign, no small unreadable text.
    r(148,14,34,31,'#79583d');r(150,16,30,27,'#e9d6a7');r(153,19,24,21,'#c4cf9b');e(165,29,8,6,'#719052');l(159,35,170,23,'#f3ecd0');r(147,44,36,2,'#624931');
    // Shelves with clay vessels.
    r(216,18,78,4,'#8c603a');r(216,45,78,4,'#8c603a');r(216,73,78,4,'#8c603a');r(218,22,3,56,'#a2774a');r(289,22,3,56,'#a2774a');
    function pot(x,y,wide,c,hi){r(x-wide,y-2,wide*2,3,'#564331');e(x,y+10,wide,10,'#624531');e(x,y+10,wide-1,9,c);r(x-wide+2,y+6,3,10,hi);r(x-5,y,11,3,'#e9ce96')}
    pot(231,24,8,'#9b5d3b','#cd9064');pot(251,22,9,'#617b5c','#93ac7c');pot(276,26,7,'#b38245','#e1b16b');
    pot(235,51,11,'#91764d','#c4a56b');pot(263,52,9,'#985c40','#c98a62');pot(283,54,6,'#647b59','#9cb380');
    r(0,91,320,7,'#986d43');r(0,98,320,62,'#ba905d');for(let y=109;y<160;y+=15){r(0,y,320,1,'#9c784c');for(let x=(y%2)*18;x<320;x+=35)r(x,y,1,15,'#a47a51')}
    // Side basket of citrus and pottery.
    r(23,85,55,27,'#8a603d');r(25,85,51,4,'#ba8a56');r(28,90,45,18,'#a87545');r(30,94,16,10,'#77553b');r(50,94,18,10,'#77553b');r(20,109,6,22,'#674a34');r(73,109,6,22,'#674a34');
    e(49,82,24,10,'#5c4430');e(49,80,23,9,'#b88746');for(let x=29;x<70;x+=5)l(x,77,x,87,'#7e5a32');for(const [x,y] of [[34,76],[46,73],[58,77],[64,73]]){e(x,y,7,6,'#a9632c');e(x-1,y-1,5,4,'#e6a24a');r(x,y-7,2,3,'#607b42')}
    r(245,87,57,22,'#8f6340');r(245,87,57,4,'#c39459');r(249,108,5,23,'#674a34');r(292,108,5,23,'#674a34');pot(262,72,10,'#9a7148','#d9b571');pot(284,69,9,'#64805b','#a8b989');
    // Broad wooden workbench with linen and chopping board.
    r(86,102,149,9,'#513c2c');r(92,107,137,25,'#98683d');r(95,110,131,4,'#bf8f53');r(99,113,6,38,'#63472e');r(218,113,6,38,'#63472e');r(104,133,114,6,'#775134');r(92,128,137,3,'#68492e');
    polygon(g,[[89,96],[229,96],[240,119],[79,119]],'#d6aa6e');r(79,119,161,6,'#725034');r(82,116,156,3,'#edc58d');
    for(let x=92;x<226;x+=22)l(x,98,x-4,115,'#c08d53');r(109,98,102,17,'#f0dbad');r(106,100,108,13,'#f8e7bb');r(111,98,98,2,'#cdb78d');
    r(125,101,71,13,'#9b6b40');r(126,100,69,12,'#bd8b53');r(129,102,64,1,'#dab07a');r(129,109,64,1,'#9e6f43');
  }
  const bg=document.createElement('canvas');bg.width=320;bg.height=160;background();bg.getContext('2d').drawImage($('tea-scene'),0,0);
  function stage(n){
    ctx.drawImage(bg,0,0);
    if(n===0)return;
    if(n===1)item('fruit',160,88,3);
    if(n===2)item('cut',160,88,3);
    if(n===3){item('hollow',147,88,3);item('pulp',202,99,2)}
    if(n>=4&&n<=6){item('hollow',115,98,2);item(['bowl-pulp','bowl-loose','bowl-mixed'][n-4],168,90,3)}
    if(n===7)item('filled',160,88,3);
    if(n===8)item('tied',160,88,3);
    if(n===9){item('steamer',160,102,3);item('tied',160,79,2)}
    if(n===10)item('pressed',160,91,3);
    if(n===11){item('rack',160,106,3);item('finished',160,81,2)}
  }
  const model=createModel();let selected=null,hinted=null,pointer=null,ghost=null,animation=null,frame=0,sound=false,audio=null,suppressClick=0;
  const drop=$('tea-dropzone'),items=Array.from(root.querySelectorAll('[data-item]')),steps=Array.from(root.querySelectorAll('[data-pixel-stage]'));
  const reduced=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  function feedback(msg,error=false){const el=$('tea-feedback');el.textContent=msg;el.classList.toggle('is-error',error)}
  function render(){
    const a=model.current,stageIndex=a?a.stage:6;
    $('tea-total').textContent=model.index+' / '+actions.length+' 操作';
    $('tea-stage-caption').textContent=a?'第 '+(a.stage+1)+' 道工序':'製茶完成';
    $('tea-task-title').textContent=a?a.title:'酸柑茶大功告成！';
    $('tea-instruction').textContent=a?a.instruction:'你已完成酸柑茶製作的所有操作。';
    $('tea-stage-progress').textContent=a?'第 '+(a.stage+1)+' / 6 道':'6 / 6 道';
    steps.forEach((li,i)=>{li.classList.toggle('is-completed',i<stageIndex);li.classList.toggle('is-active',i===stageIndex);if(i===stageIndex)li.setAttribute('aria-current','step');else li.removeAttribute('aria-current');li.querySelector('.px-step-mark').textContent=i<stageIndex?'✓':i===stageIndex?'▶':'○'});
    items.forEach(b=>{const id=b.dataset.item;const locked=model.locked(id);b.disabled=locked||model.busy||model.done;b.classList.toggle('is-selected',selected===id);b.classList.toggle('is-suggested',hinted===id&&!b.disabled);b.setAttribute('aria-pressed',String(selected===id));b.querySelector('.pixel-item-note').textContent=locked?'待製作':raw.has(id)?'原料':'工具'});
    $('tea-selected').textContent=selected?'已選取：'+names[selected]:'尚未選取道具';
    drop.disabled=model.busy||model.done;drop.classList.toggle('is-selected',!!selected&&!model.busy);drop.classList.toggle('is-busy',model.busy);
    $('tea-drop-label').textContent=model.busy?'製作中…':model.done?'完成！':selected?'放下 '+names[selected]:'將道具拖曳至此處';
    $('tea-hint').disabled=model.busy||model.done;$('tea-complete-overlay').hidden=!model.done;
  }
  function tone(success){if(!sound||!audio)return;try{let t=audio.currentTime;for(const [i,hz] of (success?[440,659]:[220]).entries()){let osc=audio.createOscillator(),gain=audio.createGain();osc.type='triangle';osc.frequency.value=hz;gain.gain.setValueAtTime(.0001,t+i*.1);gain.gain.exponentialRampToValueAtTime(.045,t+i*.1+.015);gain.gain.exponentialRampToValueAtTime(.0001,t+i*.1+.14);osc.connect(gain);gain.connect(audio.destination);osc.start(t+i*.1);osc.stop(t+i*.1+.15)}}catch(_){}}
  function select(id){if(model.busy||model.done||model.locked(id))return;selected=id;hinted=null;feedback('已選取'+names[id]+'，拖曳或點擊工作檯使用。');render()}
  function effect(id,t){
    const f=1-Math.pow(1-t,3),wave=Math.sin(t*Math.PI);
    stage(model.index+(t>.66?1:0));
    if(id==='fruit'&&t<.66){stage(0);item('fruit',160,Math.round(150-62*f),3)}
    else if(id==='knife'){item('knife',Math.round(205-57*f),Math.round(55+30*wave),2)}
    else if(id==='spoon'){item('spoon',Math.round(175+23*wave),Math.round(68-16*wave),2)}
    else if(id==='pulp'){item('pulp',Math.round(203-38*f),Math.round(71+19*f),2)}
    else if(id==='tea'){item('tea',191,Math.round(57+10*wave),2);for(let i=0;i<7;i++)px(ctx,179-i*3,72+Math.round(((t*54+i*8)%27)),2,2,i%2?'#729251':'#bdab68')}
    else if(id==='stir'){item('stir',Math.round(168+16*Math.sin(t*6*Math.PI)),Math.round(73+7*Math.cos(t*6*Math.PI)),2)}
    else if(id==='filling'){if(t<.66)item('filling',Math.round(186-29*f),Math.round(65-9*wave),2)}
    else if(id==='twine'){if(t<.66)item('twine',Math.round(211-22*f),Math.round(105-30*wave),2);for(let i=0;i<3;i++)line(ctx,139,75+i*9,181,79+i*7,'#f4d9a0',1)}
    else if(id==='steamer'){item('steamer',160,103,3);item('tied',160,79,2);for(let i=0;i<6;i++){let h=27+Math.round((t*40+i*11)%24);let x=142+i*7+Math.round(3*Math.sin(t*11+i));ell(ctx,x,83-h,3,6,'#f7ecd0');px(ctx,x-1,75-h,2,4,'#f4f4dd')}}
    else if(id==='press'){item('press',160,Math.round(52+26*wave),3);if(t>.25&&t<.8){px(ctx,120,105,9,2,'#f8d68d');px(ctx,191,105,9,2,'#f8d68d')}}
    else if(id==='rack'){item('rack',160,106,3);item(t>.6?'finished':'pressed',160,81,2);for(let i=0;i<8;i++){let angle=i*Math.PI/4;let x=214+Math.cos(angle)*20,y=35+Math.sin(angle)*20;line(ctx,x,y,x+Math.cos(angle)*5*wave,y+Math.sin(angle)*5*wave,'#ffe6a2',2)}ell(ctx,214,35,9,9,'#f6cd69')}
    for(let i=0;i<5;i++){let d=12+18*t,x=160+Math.cos(i*1.4)*d,y=77+Math.sin(i*1.4)*d;if(t>.35&&t<.95){px(ctx,x,y,2,5,'#fff2ab');px(ctx,x-1,y+1,4,2,'#fff2ab')}}
  }
  function tick(now){
    if(!animation)return;
    const t=Math.min(1,(now-animation.start)/animation.duration);effect(animation.id,t);
    if(t<1){frame=requestAnimationFrame(tick);return}
    const completed=animation;animation=null;frame=0;model.finish();stage(model.index);render();feedback(completed.success);tone(true);
    if(model.done)$('tea-completion-heading').focus({preventScroll:true});
  }
  function attempt(id){
    const result=model.attempt(id);
    if(result==='inactive')return;
    if(result==='wrong'){feedback('還不是使用'+(names[id]||'這個道具')+'的時候。請依照上方工序，或點選提示。',true);tone(false);return}
    const a=model.current;selected=null;hinted=null;render();feedback(a.title+'中…');
    animation={id:a.id,success:a.success,start:performance.now(),duration:reduced?90:(['steamer','rack','stir'].includes(id)?1150:780)};frame=requestAnimationFrame(tick);
  }
  function clearPointer(){if(ghost){ghost.remove();ghost=null}if(pointer){try{if(pointer.button.hasPointerCapture(pointer.id))pointer.button.releasePointerCapture(pointer.id)}catch(_){}pointer=null}drop.classList.remove('is-over')}
  function inside(x,y){const r=drop.getBoundingClientRect();return x>=r.left&&x<=r.right&&y>=r.top&&y<=r.bottom}
  items.forEach(b=>{
    b.addEventListener('click',e=>{if(e.detail>0&&performance.now()<suppressClick)return;select(b.dataset.item)});
    b.addEventListener('pointerdown',e=>{if(b.disabled||e.button!==0||pointer)return;pointer={button:b,id:e.pointerId,x:e.clientX,y:e.clientY,drag:false};try{b.setPointerCapture(e.pointerId)}catch(_){}});
    b.addEventListener('pointermove',e=>{if(!pointer||pointer.id!==e.pointerId||pointer.button!==b)return;if(!pointer.drag&&Math.hypot(e.clientX-pointer.x,e.clientY-pointer.y)>7){pointer.drag=true;select(b.dataset.item);ghost=document.createElement('canvas');ghost.width=ghost.height=32;ghost.className='pixel-drag-ghost';ghost.getContext('2d').drawImage(sprite(b.dataset.item),0,0);document.body.appendChild(ghost)}if(pointer.drag){e.preventDefault();ghost.style.left=e.clientX+'px';ghost.style.top=e.clientY+'px';drop.classList.toggle('is-over',inside(e.clientX,e.clientY))}});
    b.addEventListener('pointerup',e=>{if(!pointer||pointer.id!==e.pointerId||pointer.button!==b)return;const dragged=pointer.drag,over=inside(e.clientX,e.clientY);clearPointer();if(dragged){suppressClick=performance.now()+250;if(over)attempt(b.dataset.item);else feedback('請將道具移到工作檯的虛線區域。也可以點擊工作檯使用。',true)}});
    b.addEventListener('pointercancel',()=>clearPointer());
    b.addEventListener('lostpointercapture',()=>{if(pointer&&pointer.button===b)clearPointer()});
  });
  drop.addEventListener('click',()=>selected?attempt(selected):feedback('請先從下方選取一項原物料或工具。',true));
  $('tea-hint').addEventListener('click',()=>{if(!model.current||model.busy)return;hinted=model.current.id;feedback('提示：請使用「'+names[hinted]+'」。下方已標記正確道具。');render()});
  function restart(){if(frame)cancelAnimationFrame(frame);frame=0;animation=null;clearPointer();model.reset();selected=hinted=null;render();stage(0);feedback('從下方原物料選擇酸柑，拖曳至工作檯即可開始。')}
  $('tea-restart').addEventListener('click',restart);$('tea-play-again').addEventListener('click',()=>{restart();$('tea-restart').focus({preventScroll:true})});
  $('tea-sound').addEventListener('click',async()=>{if(sound){sound=false}else{try{const A=window.AudioContext||window.webkitAudioContext;if(!A)throw Error();audio=audio||new A();await audio.resume();sound=true;tone(true)}catch(_){sound=false;feedback('此瀏覽器暫時無法播放音效；遊戲仍可正常操作。',true)}}$('tea-sound').setAttribute('aria-pressed',String(sound));$('tea-sound').textContent='音效：'+(sound?'開':'關')});
  render();stage(0);
})();
