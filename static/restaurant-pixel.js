/* V3.7.3 — original dependency-free restaurant game. */
(function(){
'use strict';
const ingredients={
  sticky:'糯米糰',mugwort:'艾草',radish:'蘿蔔絲',noodles:'粄條',pork:'豬肉丁',sprouts:'豆芽',chives:'韭菜',
  rice:'白飯',sauce:'滷汁',shallot:'油蔥',oyster:'鮮蚵',egg:'雞蛋',starch:'地瓜粉漿',greens:'青菜',tea:'茶葉',tofu:'豆干'
};
const tools={steamer:'蒸籠',wok:'炒鍋',pot:'滷鍋',griddle:'煎盤',serve:'完成餐點'};
const recipes={
  herb:{name:'客家草粿（艾草粄）',short:'客家草粿',cuisine:'客家風味',food:['sticky','mugwort','radish'],tool:'steamer',story:'艾草和糯米製成的粄食，常見鹹香蘿蔔餡；不同地方與家庭也有甜餡等版本。'},
  noodles:{name:'客家炒粄條',short:'炒粄條',cuisine:'客家風味',food:['noodles','pork','sprouts','chives'],tool:'wok',story:'粄條是米製的寬麵條，能炒也能煮；搭配配菜呈現客庄米食文化。'},
  rice:{name:'閩南風味滷肉飯',short:'滷肉飯',cuisine:'閩南風味',food:['rice','pork','sauce','shallot'],tool:'pot',story:'白飯配上香濃的豬肉滷汁，是臺灣常見的庶民小吃，各地名稱與風味不盡相同。'},
  oyster:{name:'閩南風味蚵仔煎',short:'蚵仔煎',cuisine:'閩南風味',food:['oyster','egg','starch','greens'],tool:'griddle',story:'鮮蚵、蛋、粉漿和青菜的組合，是臺灣夜市常見的海味小吃，也是地方農漁食材的展現。'}
};
const people=[{name:'阿婆',color:'#84659b',skin:'#e3b38b',hair:'#d6d3c5',style:0},{name:'小安',color:'#5b8d88',skin:'#f1c49b',hair:'#463b35',style:1},{name:'阿伯',color:'#b98a51',skin:'#bd926d',hair:'#625145',style:2},{name:'小晴',color:'#c16d71',skin:'#e5b991',hair:'#44392d',style:3},{name:'阿良',color:'#729650',skin:'#d8ad84',hair:'#504038',style:1},{name:'小茵',color:'#547b9f',skin:'#f0c5a1',hair:'#694e38',style:3}];
const keys=Object.keys(recipes);
function shuffle(xs,rng=Math.random){const a=[...xs];for(let i=a.length-1;i>0;i--){let j=Math.floor(rng()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a}
function sequence(mode,rng=Math.random){let a=mode==='rush'?shuffle(keys,rng):[...keys];return mode==='rush'?a.concat(shuffle(keys,rng).slice(0,2)):a}
function createKitchen(mode='learn',ids=sequence(mode)){
 if(!['learn','rush'].includes(mode)||!Array.isArray(ids)||!ids.length||ids.some(id=>!recipes[id]))throw Error('Invalid shift');
 const orders=ids.map((id,index)=>({id,number:index+1,person:people[index%people.length]}));
 let index=0,done=0,score=0,streak=0,best=0,missed=0,phase='ingredients',seconds=50,busy='',used=new Set(),mistakes=0;
 function arrive(){index++;phase=index>=orders.length?'complete':'ingredients';seconds=50;used=new Set();busy=''}
 return {
  mode,orders,get index(){return index},get order(){return orders[index]||null},get recipe(){return orders[index]?recipes[orders[index].id]:null},
  get phase(){return phase},get busy(){return busy},get served(){return done},get missed(){return missed},get score(){return score},get streak(){return streak},get best(){return best},get seconds(){return seconds},get mistakes(){return mistakes},get finished(){return phase==='complete'},get used(){return [...used]},
  ingredient(id){if(busy||phase!=='ingredients')return 'inactive';if(!this.recipe.food.includes(id)){mistakes++;return 'wrong'}if(used.has(id))return 'duplicate';used.add(id);busy='ingredient';return 'started'},
  finishIngredient(){if(busy!=='ingredient')return false;busy='';if(used.size===this.recipe.food.length)phase='cook';return true},
  cook(id){if(busy||phase==='complete')return 'inactive';if(phase!=='cook')return phase==='ingredients'?'need-food':'inactive';if(this.recipe.tool!==id){mistakes++;return 'wrong'}busy='cook';return 'started'},
  finishCook(){if(busy!=='cook')return false;busy='';phase='serve';return true},
  serve(){if(busy||phase!=='serve')return false;busy='serve';return true},
  finishServe(){if(busy!=='serve')return false;done++;streak++;best=Math.max(best,streak);score+=100+Math.max(0,streak-1)*10+(mode==='rush'?Math.floor(seconds):0);arrive();return true},
  tick(delta){if(mode!=='rush'||busy||this.finished||!Number.isFinite(delta)||delta<=0)return false;seconds=Math.max(0,seconds-delta);if(seconds>0)return false;missed++;streak=0;arrive();return true}
 };
}
if(typeof module!=='undefined'&&module.exports)module.exports={ingredients,tools,recipes,people,sequence,createKitchen};
if(typeof document==='undefined')return;
const root=document.getElementById('rest-game');if(!root)return;
const $=id=>document.getElementById(id);
const canv=$('rest-canvas'),ctx=canv.getContext('2d');if(!ctx){$('rest-feedback').textContent='此瀏覽器無法顯示像素畫面，請使用舊版料理測驗。';return}ctx.imageSmoothingEnabled=false;
const px=(g,x,y,w,h,c)=>{g.fillStyle=c;g.fillRect(Math.round(x),Math.round(y),Math.round(w),Math.round(h))};
function ell(g,x,y,rx,ry,c){for(let dy=-ry;dy<=ry;dy++){let r=Math.floor(rx*Math.sqrt(Math.max(0,1-dy*dy/(ry*ry))));px(g,x-r,y+dy,2*r+1,1,c)}}
function line(g,x0,y0,x1,y1,c,w=1){x0=Math.round(x0);y0=Math.round(y0);x1=Math.round(x1);y1=Math.round(y1);const dx=Math.abs(x1-x0),sx=x0<x1?1:-1,dy=-Math.abs(y1-y0),sy=y0<y1?1:-1;let e=dx+dy;while(true){px(g,x0,y0,w,w,c);if(x0===x1&&y0===y1)break;let e2=2*e;if(e2>=dy){e+=dy;x0+=sx}if(e2<=dx){e+=dx;y0+=sy}}}
function poly(g,points,c){let lo=Math.min(...points.map(p=>p[1])),hi=Math.max(...points.map(p=>p[1]));for(let y=lo;y<=hi;y++){let xs=[];for(let i=0;i<points.length;i++){const a=points[i],b=points[(i+1)%points.length];if((a[1]<=y&&b[1]>y)||(b[1]<=y&&a[1]>y))xs.push(a[0]+(y-a[1])*(b[0]-a[0])/(b[1]-a[1]));}xs.sort((a,b)=>a-b);for(let j=0;j+1<xs.length;j+=2)px(g,Math.ceil(xs[j]),y,Math.max(0,Math.floor(xs[j+1])-Math.ceil(xs[j])+1),1,c)}}
const art=new Map();
function sprite(id){
 if(art.has(id))return art.get(id);
 let cv=document.createElement('canvas');cv.width=cv.height=32;const g=cv.getContext('2d'),r=(x,y,w,h,c)=>px(g,x,y,w,h,c),e=(x,y,rx,ry,c)=>ell(g,x,y,rx,ry,c),l=(x,y,a,b,c,w)=>line(g,x,y,a,b,c,w),p=(ps,c)=>poly(g,ps,c);
 const ink='#45392d',cream='#e7e1cb',ivory='#fff3d8',green='#5b8b50',darkgreen='#386342',orange='#df9a48',meat='#b66b51';
 function plate(){e(16,23,14,6,ink);e(16,21,14,6,'#8dafa3');e(16,20,12,5,ivory);e(16,20,9,3,'#d2d1ba')}
 function bowl(fill){e(16,19,14,6,ink);p([[2,18],[5,26],[11,30],[23,29],[28,24],[30,18]],'#526f66');p([[4,19],[7,25],[12,27],[22,27],[26,23],[28,19]],'#a5c4ad');e(16,17,13,5,ivory);e(16,17,11,4,fill)}
 function herb(x,y,color=green){l(x,y+9,x+6,y,color,2);p([[x+1,y+5],[x-3,y],[x+2,y-2],[x+5,y+4]],color);p([[x+4,y+3],[x+9,y-4],[x+13,y-2],[x+10,y+4]],color);l(x+5,y+1,x+10,y-2,'#9cb870')}
 function pork(x,y){r(x,y,6,5,ink);r(x+1,y,5,4,meat);r(x+2,y,3,2,'#e0a88c')}
 function noodles(x,y,color=ivory){for(let i=0;i<5;i++){l(x+i*2,y,x+i*2-3,y+5,ink,2);l(x+i*2,y-1,x+i*2-3,y+4,color,2);l(x+i*2-3,y+4,x+i*2+3,y+8,color,2)}}
 function oyster(x,y){e(x,y,5,4,ink);e(x,y,4,3,'#8a9d97');e(x-1,y-1,3,2,'#c7d1b9')}
 if(id.startsWith('person-')){let q=people[Number(id.split('-')[1])%people.length];r(6,21,20,9,ink);r(8,21,16,9,q.color);r(12,20,8,4,q.skin);e(16,13,10,10,ink);e(16,13,9,9,q.skin);e(16,7,10,5,q.hair);r(7,7,3,11,q.hair);r(23,7,3,11,q.hair);if(q.style===3){r(4,11,4,15,q.hair);r(24,11,4,15,q.hair)}if(q.style===2){r(6,3,21,4,'#697560');r(5,7,24,2,'#8c9c79')}r(11,13,2,2,ink);r(19,13,2,2,ink);r(14,18,4,1,'#8a5849');if(q.style===0){r(9,12,5,1,ink);r(18,12,5,1,ink);r(14,13,4,1,ink)}r(14,23,4,7,'#eee0bc')}
 else if(['sticky','rice','radish','sprouts','shallot','starch','sauce'].includes(id)){bowl(id==='sauce'?'#6e442c':id==='shallot'?'#8c653b':'#f6ecd4');
  if(id==='rice'||id==='sticky'){e(16,14,10,5,ivory);for(let i=0;i<12;i++){let x=8+(i*5)%17,y=12+(i*3)%6;r(x,y,2,1,'#d9c9a8')}}
  if(id==='radish'||id==='sprouts')for(let i=0;i<6;i++){let x=7+i*3;l(x,13+(i%3),x+3,17+(i%2),id==='radish'?'#d2995a':'#f4ecd0',2);if(id==='sprouts')r(x,13+(i%3),2,2,'#d0ae54')}
  if(id==='shallot')for(let i=0;i<7;i++)r(7+i*3,13+(i%3)*2,3,2,'#c29250');
  if(id==='starch')e(16,16,9,3,'#d7d9cd');if(id==='sauce')e(16,16,9,3,'#996337');
 }
 else if(id==='mugwort'||id==='chives'||id==='greens'||id==='tea'){plate();if(id==='chives'){for(let i=0;i<7;i++)l(7+i*2,22,12+i*2,6+i%3,darkgreen,2)}else{herb(8,12,green);herb(14,9,darkgreen);herb(20,13,green)}}
 else if(id==='noodles'){plate();noodles(11,12);noodles(20,10)}
 else if(id==='pork'){plate();pork(6,14);pork(15,11);pork(19,17);pork(10,20)}
 else if(id==='oyster'){plate();oyster(9,18);oyster(16,13);oyster(23,18)}
 else if(id==='egg'){e(12,19,8,10,ink);e(12,18,7,9,'#d7b28b');e(10,15,4,6,'#f4debd');e(21,17,8,10,ink);e(21,16,7,9,'#f0d6ac');e(19,13,4,6,ivory)}
 else if(id==='tofu'){plate();r(5,10,12,10,ink);r(6,11,10,8,'#b98b56');r(7,12,8,2,'#ebc588');r(17,13,11,10,ink);r(18,14,9,8,'#c59a60')}
 else if(id==='steamer'){e(16,25,14,5,ink);r(2,12,28,12,'#9a703f');r(3,13,26,10,'#cfa063');for(let x=5;x<30;x+=4)r(x,13,1,10,'#ab7c46');e(16,12,14,6,ink);e(16,11,13,5,'#e0bb7b');e(16,10,10,3,'#c39b5d');r(13,4,6,3,ink);r(14,4,4,2,'#efcd92')}
 else if(id==='wok'||id==='griddle'){e(13,18,12,9,ink);e(13,16,11,7,'#7b8881');e(13,16,9,5,'#3c4944');e(13,16,7,3,'#596761');l(24,13,30,8,ink,4);l(24,12,30,7,'#bd915e',2);if(id==='griddle')r(4,22,22,3,'#465047')}
 else if(id==='pot'){r(3,10,26,15,ink);r(5,10,22,14,'#777e73');r(6,14,3,9,'#b4bea9');e(16,10,13,5,'#b8c3b1');e(16,10,9,3,'#637269');r(13,4,6,3,ink);r(1,13,4,5,ink);r(27,13,4,5,ink)}
 else if(id==='dish-herb'){plate();for(const [x,y] of [[9,19],[21,19],[15,12]]){e(x,y,7,5,ink);e(x,y-1,6,4,'#5f8451');e(x-1,y-2,4,2,'#9db36b');l(x-3,y+1,x+4,y+1,'#b4c07c')}}
 else if(id==='dish-noodles'){plate();noodles(10,10,'#f2e3bb');noodles(18,11,'#dfc89d');for(const [x,y] of [[9,17],[15,15],[22,19]])pork(x,y);l(5,18,12,20,green,2);l(17,12,23,17,green,2)}
 else if(id==='dish-rice'){bowl(ivory);e(16,14,10,5,'#f8ebcf');e(17,13,9,4,'#9c623a');for(let i=0;i<8;i++)r(10+(i*3)%15,11+i%4,3,2,i%2?'#c18a55':'#7c472c');r(9,19,4,1,'#eee0b7')}
 else if(id==='dish-oyster'){plate();e(16,17,12,7,ink);e(16,16,11,6,'#e8b765');e(12,15,6,5,'#f8cc7a');for(const [x,y] of [[9,16],[17,12],[21,18]])oyster(x,y);l(7,18,14,20,green,2);l(19,14,24,17,green,2);l(8,13,22,19,'#c66c43')}
 else if(id==='serve'){plate();e(16,14,9,5,'#caa96b');l(10,14,22,14,'#f9dfa0',2);r(14,7,4,2,ink)}
 art.set(id,cv);return cv;
}
function drawAt(id,x,y,s=2){ctx.drawImage(sprite(id),Math.round(x-16*s),Math.round(y-16*s),32*s,32*s)}
function canvasArt(id,cv){const g=cv.getContext('2d');g.clearRect(0,0,32,32);g.imageSmoothingEnabled=false;g.drawImage(sprite(id),0,0)}
function makeArt(id){let cv=document.createElement('canvas');cv.width=cv.height=32;cv.setAttribute('aria-hidden','true');canvasArt(id,cv);return cv}
function backdrop(){
 const g=ctx,r=(x,y,w,h,c)=>px(g,x,y,w,h,c),e=(x,y,a,b,c)=>ell(g,x,y,a,b,c),l=(x,y,a,b,c,w)=>line(g,x,y,a,b,c,w),p=(ps,c)=>poly(g,ps,c);
 r(0,0,320,160,'#d4ad79');r(0,0,320,65,'#e3cb99');r(0,0,320,8,'#584332');r(0,8,320,3,'#96704a');
 // Original market shop: window, hills, timber and red/cream awning.
 r(14,15,150,43,'#754c36');r(18,19,142,35,'#a9cfc7');e(140,26,7,7,'#f2df9c');p([[18,49],[37,34],[53,43],[76,28],[99,44],[122,33],[160,48],[160,54],[18,54]],'#72946a');p([[18,53],[51,43],[85,49],[112,39],[160,51],[160,55],[18,55]],'#9aaa69');r(88,19,4,35,'#79563a');r(18,35,142,3,'#79563a');r(11,56,156,4,'#a27a4d');
 r(177,11,133,12,'#895540');for(let x=177;x<310;x+=19){r(x,10,12,12,'#c77b5b');r(x,22,12,3,'#e1a580')}r(173,25,140,3,'#624330');
 r(170,28,4,49,'#76513a');r(304,28,5,48,'#76513a');r(181,31,119,40,'#f2dbac');r(187,36,107,5,'#dfbd87');r(183,70,119,5,'#a57246');
 // Shelf with condiments and cups.
 r(4,65,75,4,'#805839');r(6,57,68,8,'#b38752');for(let x=8;x<70;x+=12){r(x,49,7,11,'#806244');r(x+1,50,5,9,x%3?'#699477':'#cda267');r(x+1,47,5,3,'#594b38');r(x+2,53,3,3,'#e9d4aa')}
 r(0,77,320,83,'#b98a56');for(let y=79;y<160;y+=11){r(0,y,320,1,'#a47a4c');for(let x=(y%2)*14;x<320;x+=30)r(x,y,1,11,'#a17b51')}
 // Back service counter, foreground work counter, tiled kitchen.
 r(178,70,135,8,'#6c4832');r(179,70,133,4,'#e0b47b');r(185,78,122,15,'#98653e');r(190,80,112,3,'#b98651');r(213,83,65,7,'#784a31');
 r(6,82,308,49,'#664e39');r(9,82,302,7,'#dbc18e');r(9,89,302,39,'#a97b4d');for(let x=13;x<302;x+=25){r(x,92,19,33,'#b98b58');r(x,122,19,2,'#805836')}r(9,127,302,5,'#735338');
 // Cooking counter top in perspective and separate serving ledge.
 p([[10,83],[303,83],[318,123],[2,123]],'#e6cda0');r(2,122,316,5,'#9d7346');for(let x=12;x<305;x+=26)l(x,87,x-4,119,'#cfad79');
 r(102,88,112,30,'#6b7b73');r(104,90,108,26,'#9ba39a');r(108,92,100,22,'#494f4a');r(112,95,92,16,'#6d746d');
 // Ingredient bins and condiment jar at left, dishes at right.
 for(let i=0;i<3;i++){r(11+i*26,91,24,19,'#785b42');r(13+i*26,92,20,15,'#b6b9a1');r(15+i*26,94,16,11,'#e0d4b2')}
 drawAt('greens',23,99,1);drawAt('rice',49,99,1);drawAt('pork',75,99,1);drawAt('serve',264,106,1);
 r(228,88,75,5,'#967653');r(231,93,69,2,'#be9a68');r(0,147,320,13,'#74604b');
}
const bg=document.createElement('canvas');bg.width=320;bg.height=160;backdrop();bg.getContext('2d').drawImage(canv,0,0);
let model=createKitchen(),selected=null,hinted=null,pointer=null,ghost=null,animation=null,raf=0,sound=false,audio=null,suppress=0,stamp=performance.now(),lastTimer=-1;
const reduced=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const itemButtons=new Map(),prep=$('rest-prep-zone'),serveZone=$('rest-serve-zone');
function itemCard(id,name,kind){let b=document.createElement('button');b.type='button';b.className='rest-item';b.dataset.item=id;b.setAttribute('aria-pressed','false');b.setAttribute('aria-label',name);b.append(makeArt(id));let strong=document.createElement('strong');strong.textContent=name;b.append(strong);let sm=document.createElement('small');sm.textContent=kind;b.append(sm);itemButtons.set(id,b);return b}
Object.entries(ingredients).forEach(([id,name])=>$('rest-foods').append(itemCard(id,name,'食材')));
Object.entries(tools).forEach(([id,name])=>$('rest-tools').append(itemCard(id,name,id==='serve'?'出餐':'工具')));
for(const [id,r] of Object.entries(recipes)){let box=document.createElement('div');box.className='rest-menu-card';box.append(makeArt('dish-'+id));let d=document.createElement('div'),a=document.createElement('strong'),b=document.createElement('small');a.textContent=r.short;b.textContent=r.cuisine;d.append(a,b);box.append(d);$('rest-menu').append(box)}
function feedback(msg,error=false){$('rest-feedback').textContent=msg;$('rest-feedback').classList.toggle('is-error',error)}
function drawScene(anim=null,t=0){
 ctx.drawImage(bg,0,0);
 const order=model.order,queue=model.orders.slice(model.index,model.index+3);
 // queue of patrons outside counter, active guest on the right at the service hatch.
 queue.slice().reverse().forEach((o,j)=>{let i=queue.length-1-j;drawAt('person-'+(o.number-1),258-i*39,49,1.6)});
 if(order){
   let r=model.recipe,tool=r.tool;
   if(model.phase==='serve'||model.busy==='serve')drawAt('dish-'+order.id,158,102,2.7);
   else {drawAt(tool,158,101,2.6);
     const shown=model.used.slice(-4);
     shown.forEach((id,i)=>{if(anim?.kind==='ingredient'&&id===anim.id&&t<.72)return;drawAt(id,128+i*19,99+(i%2)*4,1.15)});
   }
   if(anim?.kind==='ingredient'&&t<.72){let f=1-Math.pow(1-t/.72,3);drawAt(anim.id,70+88*f,146-46*f,1.5)}
   if(anim?.kind==='cook'){const w=Math.sin(t*Math.PI);drawAt(t>.72?'dish-'+order.id:tool,158,101,2.6);for(let i=0;i<6;i++){let y=93-(t*37+i*7)%31,x=136+i*8+Math.round(Math.sin(t*9+i)*3);ell(ctx,x,y,3,4,'#fff0cc');px(ctx,x-1,y-4,2,4,'#e9e6cc')}if(w>.4){px(ctx,125,105,3,3,'#e6b76c');px(ctx,188,100,3,3,'#f9e6a3')}}
   if(anim?.kind==='serve'){const f=1-Math.pow(1-t,3);ctx.drawImage(bg,0,0);queue.slice().reverse().forEach((o,j)=>{let i=queue.length-1-j;drawAt('person-'+(o.number-1),258-i*39,49,1.6)});drawAt('dish-'+order.id,158+94*f,102-42*f,2);if(t>.65){px(ctx,249,27,13,10,'#fff0c9');line(ctx,251,31,255,34,'#608953',2);line(ctx,255,34,260,29,'#608953',2)}}
 }
}
function renderQueue(){const q=$('rest-customers');q.replaceChildren();const upcoming=model.orders.slice(model.index,model.index+3);if(!upcoming.length){const card=document.createElement('div');card.className='rest-customer';card.textContent='所有顧客已離開，今天辛苦了！';q.append(card)}
 for(const [i,o] of upcoming.entries()){let c=document.createElement('div');c.className='rest-customer'+(i===0?' is-current':'');c.append(makeArt('person-'+(o.number-1)));let d=document.createElement('div'),a=document.createElement('strong'),small=document.createElement('small'),badge=document.createElement('span');a.textContent=o.person.name+' · #'+String(o.number).padStart(2,'0');small.textContent=recipes[o.id].short;badge.className='cust-status';badge.textContent=i===0?'點餐中':'等候中';d.append(a,small);c.append(d,badge);q.append(c)}
 $('rest-queue-count').textContent=model.finished?'本輪結束':'剩餘 '+(model.orders.length-model.index)+' 位顧客';
}
function renderTimer(){let s=Math.ceil(model.seconds);if(lastTimer===s)return;lastTimer=s;$('rest-timer').textContent=model.mode==='rush'&&!model.finished?s+' 秒':'不限時';$('rest-patience-bar').value=model.seconds}
function render(){
 renderQueue();lastTimer=-1;renderTimer();$('rest-count').textContent=model.served+' / '+model.orders.length;$('rest-score').textContent=model.score;$('rest-combo').textContent=model.streak;
 root.querySelectorAll('[data-mode]').forEach(b=>{let y=b.dataset.mode===model.mode;b.classList.toggle('is-active',y);b.setAttribute('aria-pressed',String(y))});
 let o=model.order,r=model.recipe;
 $('rest-phase').textContent={ingredients:'備料中',cook:'等待烹調',serve:'可出餐',complete:'營業結束'}[model.phase];
 $('rest-order-num').textContent=o?'#'+String(o.number).padStart(2,'0'):'—';
 $('rest-dish-name').textContent=r?r.name:'今日營業結束';$('rest-cuisine').textContent=r?r.cuisine:'完成';$('rest-cuisine').classList.toggle('south',r?.cuisine==='閩南風味');
 $('rest-customer-line').textContent=o?o.person.name+'：麻煩一份，謝謝！':'已完成本輪訂單。';canvasArt(o?'dish-'+o.id:'serve',$('rest-dish-art'));
 $('rest-culture').textContent=r?r.story:'兩種飲食文化的地方風味都學到了！';$('rest-patience').hidden=model.mode!=='rush'||model.finished;
 $('rest-ingredient-count').textContent=r?model.used.length+' / '+r.food.length:'—';const list=$('rest-checklist');list.replaceChildren();
 if(r)for(const id of r.food){let li=document.createElement('li'),checked=model.used.includes(id);li.classList.toggle('done',checked);li.append(makeArt(id));let name=document.createElement('span');name.textContent=ingredients[id];let c=document.createElement('span');c.className='r-check';c.textContent=checked?'✓':'○';li.append(name,c);list.append(li)}
 $('rest-tool').textContent=!r?'辛苦了！':model.phase==='serve'?'將完成餐點送至出餐口。':model.phase==='cook'?'使用'+tools[r.tool]+'烹調。':'備齊食材後，使用'+tools[r.tool]+'。';
 for(const [id,b] of itemButtons){let disabled=model.finished||!!model.busy||(id==='serve'&&model.phase!=='serve');b.disabled=disabled;b.classList.toggle('is-selected',selected===id);b.classList.toggle('is-suggested',hinted===id&&!disabled);b.setAttribute('aria-pressed',String(selected===id));if(id==='serve'){canvasArt(model.phase==='serve'&&o?'dish-'+o.id:'serve',b.querySelector('canvas'));b.querySelector('small').textContent=model.phase==='serve'?'可以出餐':'待烹調'}}
 $('rest-selected').textContent=selected?'已選取：'+(ingredients[selected]||tools[selected]):'尚未選取道具';
 prep.classList.toggle('is-selected',!!selected&&selected!=='serve');serveZone.classList.toggle('is-selected',selected==='serve');serveZone.classList.toggle('is-ready',model.phase==='serve'&&!model.busy);
 prep.disabled=serveZone.disabled=model.finished||!!model.busy;$('rest-hint').disabled=model.finished||!!model.busy;
 $('rest-result').hidden=!model.finished;if(model.finished){canvasArt('dish-herb',$('rest-result-art'));$('rest-result-text').textContent='出餐 '+model.served+'/'+model.orders.length+' 份　得分 '+model.score+'　最佳連續 '+model.best+'　錯誤 '+model.mistakes+(model.missed?'　離開 '+model.missed+' 位':'');}
}
function select(id){if(model.finished||model.busy||itemButtons.get(id)?.disabled)return;selected=id;hinted=null;render();feedback('已選取'+(ingredients[id]||tools[id])+'，'+(id==='serve'?'送至出餐口。':'拖到備料／烹調區。'))}
function tone(ok){if(!sound||!audio)return;try{const t=audio.currentTime,o=audio.createOscillator(),g=audio.createGain();o.type='triangle';o.frequency.value=ok?660:260;g.gain.setValueAtTime(.001,t);g.gain.exponentialRampToValueAtTime(.035,t+.015);g.gain.exponentialRampToValueAtTime(.001,t+.16);o.connect(g);g.connect(audio.destination);o.start();o.stop(t+.17)}catch(_){}}
function finish(kind){let old=model.order?.person.name;animation=null;raf=0;if(kind==='ingredient'){model.finishIngredient();feedback(model.phase==='cook'?'食材備齊了！選擇訂單中的烹調工具。':'食材加入成功！')}
 else if(kind==='cook'){model.finishCook();feedback('料理完成！將完成餐點拖到出餐口。')}
 else if(kind==='serve'){model.finishServe();feedback(model.finished?'今天的營業完成，辛苦了！':old+'：真好吃，謝謝小廚神！下一位顧客到了。')}
 tone(true);render();drawScene();if(model.finished)$('rest-result-title').focus({preventScroll:true});stamp=performance.now();
}
function animate(now){if(!animation)return;let t=Math.min(1,(now-animation.start)/animation.duration);drawScene(animation,t);if(t<1)raf=requestAnimationFrame(animate);else finish(animation.kind)}
function start(kind,id){selected=hinted=null;render();feedback(kind==='cook'?'料理烹調中…':kind==='serve'?'正在為顧客出餐…':'食材加入中…');animation={kind,id,start:performance.now(),duration:reduced?90:kind==='ingredient'?410:kind==='cook'?1350:700};raf=requestAnimationFrame(animate)}
function use(id,zone){if(!id||model.busy||model.finished)return;if(id==='serve'){if(zone!=='serve'){feedback('完成餐點要送至上方出餐口。',true);return}if(model.serve())start('serve',id);return}
 if(zone!=='prep'){feedback('請先將食材或工具放到備料／烹調區。',true);return}
 if(ingredients[id]){let res=model.ingredient(id);if(res==='started')start('ingredient',id);else{feedback(res==='duplicate'?'這份食材已加入，不必重複。':res==='inactive'?'食材已備妥，請烹調或出餐。':'這不是本張訂單的食材，請看看食材清單！',true);tone(false)}}
 else{let res=model.cook(id);if(res==='started')start('cook',id);else{feedback(res==='need-food'?'先把所有訂單食材備齊。':res==='wrong'?'選另一項烹調工具，請查看訂單。':'目前請將餐點出餐。',true);tone(false)}}}
function hint(){if(model.busy||model.finished)return;hinted=model.phase==='ingredients'?model.recipe.food.find(x=>!model.used.includes(x)):model.phase==='cook'?model.recipe.tool:'serve';feedback('提示：選取「'+(ingredients[hinted]||tools[hinted])+'」，再拖到對應區域。');render()}
function cleanPointer(){if(ghost){ghost.remove();ghost=null}const p=pointer;pointer=null;if(p)try{if(p.b.hasPointerCapture(p.id))p.b.releasePointerCapture(p.id)}catch(_){}prep.classList.remove('is-over');serveZone.classList.remove('is-over')}
function hit(x,y){for(const [id,z] of [['serve',serveZone],['prep',prep]]){const r=z.getBoundingClientRect();if(x>=r.left&&x<=r.right&&y>=r.top&&y<=r.bottom)return id}return null}
for(const [id,b] of itemButtons){b.addEventListener('click',e=>{if(e.detail>0&&performance.now()<suppress)return;select(id)});b.addEventListener('pointerdown',e=>{if(b.disabled||pointer||e.button!==0)return;pointer={b,id:e.pointerId,x:e.clientX,y:e.clientY,drag:false};try{b.setPointerCapture(e.pointerId)}catch(_){}});b.addEventListener('pointermove',e=>{if(!pointer||pointer.b!==b||pointer.id!==e.pointerId)return;if(!pointer.drag&&Math.hypot(e.clientX-pointer.x,e.clientY-pointer.y)>7){pointer.drag=true;select(id);ghost=makeArt(id==='serve'&&model.order?'dish-'+model.order.id:id);ghost.className='rest-ghost';document.body.append(ghost)}if(pointer.drag){e.preventDefault();ghost.style.left=e.clientX+'px';ghost.style.top=e.clientY+'px';let z=hit(e.clientX,e.clientY);prep.classList.toggle('is-over',z==='prep');serveZone.classList.toggle('is-over',z==='serve')}});b.addEventListener('pointerup',e=>{if(!pointer||pointer.b!==b||pointer.id!==e.pointerId)return;let drag=pointer.drag,z=hit(e.clientX,e.clientY);cleanPointer();if(drag){suppress=performance.now()+250;if(z)use(id,z);else feedback('請放到畫面中的虛線操作區。',true)}});b.addEventListener('pointercancel',cleanPointer);b.addEventListener('lostpointercapture',()=>{if(pointer?.b===b)cleanPointer()})}
prep.addEventListener('click',()=>selected?use(selected,'prep'):feedback('先選取食材或烹調工具。',true));serveZone.addEventListener('click',()=>selected?use(selected,'serve'):feedback('選取完成餐點後再送出。',true));$('rest-hint').addEventListener('click',hint);
function restart(mode=model.mode){if(raf)cancelAnimationFrame(raf);raf=0;animation=null;cleanPointer();model=createKitchen(mode);selected=hinted=null;stamp=performance.now();render();drawScene();feedback(mode==='rush'?'尖峰挑戰開始！每張訂單有 50 秒，注意顧客耐心。':'歡迎營業！查看第一位顧客的訂單，拖曳所需食材。')}
root.querySelectorAll('[data-mode]').forEach(b=>b.addEventListener('click',()=>{if(b.dataset.mode!==model.mode)restart(b.dataset.mode)}));$('rest-reset').addEventListener('click',()=>restart());$('rest-repeat').addEventListener('click',()=>{restart();$('rest-reset').focus({preventScroll:true})});
$('rest-sound').addEventListener('click',async()=>{if(sound)sound=false;else try{const A=window.AudioContext||window.webkitAudioContext;if(!A)throw Error();audio=audio||new A();await audio.resume();sound=true;tone(true)}catch(_){sound=false;feedback('瀏覽器不支援音效，仍可繼續遊戲。',true)}$('rest-sound').textContent='音效：'+(sound?'開':'關');$('rest-sound').setAttribute('aria-pressed',String(sound))});
document.addEventListener('visibilitychange',()=>stamp=performance.now());
setInterval(()=>{let now=performance.now(),delta=Math.min(1.2,(now-stamp)/1000);stamp=now;if(document.hidden||model.mode!=='rush'||model.finished||model.busy)return;let person=model.order.person.name;if(model.tick(delta)){selected=hinted=null;cleanPointer();render();drawScene();feedback(person+'等候時間到了，下一位顧客請進！',true);if(model.finished)$('rest-result-title').focus({preventScroll:true})}else renderTimer()},200);
restart('learn');
})();
