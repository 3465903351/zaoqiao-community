
'use strict';
const data=[{"k":"bridge","title":"小橋","time":"01:15","yaw":-164,"pitch":-5,"focus":"木屋與窗格","description":"過橋後沿著水池邊的小徑左轉，就能看見驛站背面的木窗。","links":[[1,-38,-10]],"index":0,"B":{"w":3180,"h":512,"cy":226,"files":["右","左","正面"],"test":[1,1460,228,1231,212],"k":"bridge","rot":false,"pack":"assets/panoramas/bridge-b.js"},"narrow":-132,"walk":[-132.6,-10.12],"points":[[8,162.9,-5.62]],"thumb":"assets/thumbs/bridge.webp"},{"k":"back","title":"驛站背面","time":"01:37","yaw":-77,"pitch":3,"focus":"木窗與玻璃","description":"從木屋旁回到草地步道，沿著鐵道旁的小徑前往廣場。","links":[[0,35,-7],[2,-33,-9]],"index":1,"B":{"w":3096,"h":709,"cy":448,"files":["右","左","天空右","天空左"],"test":[0,442,251,951,506],"k":"back","rot":false,"pack":"assets/panoramas/back-b.js"},"narrow":-44,"points":[[10,-155.1,-3.11],[11,-50.1,-1.61]],"thumb":"assets/thumbs/back.webp"},{"k":"square","title":"驛站廣場","time":"02:05","yaw":143.3,"pitch":1.85,"focus":"廣場解說牌","description":"白色棚架下的通道通往造橋車站。轉身看向廣場解說牌，左側小徑可回到小橋，右側通往驛站入口與木屋。","links":[[5,150.25,-5.64,"前往造橋車站"],[1,-23,-8],[3,59,-7],[4,36,-10]],"index":2,"B":{"w":3100,"h":742,"cy":511,"files":["右","左","天空右","天空左","正面"],"test":[0,1242,288,1702,497],"k":"square","rot":true,"pack":"assets/panoramas/square-b.js"},"narrow":149,"points":[[9,18.6,-3.66]],"thumb":"assets/thumbs/square.webp"},{"k":"entry","title":"驛站入口","time":"02:19","yaw":-12,"pitch":2,"focus":"紅磚牆與磚縫","description":"從紅磚屋旁的通道出發，面向木造宿舍。點選「驛站門口」走近大門，也能向左環視，前往驛站廣場。","links":[[2,-71,-8],[4,-17,-8]],"index":3,"B":{"w":3140,"h":759,"cy":485,"files":["右","左","天空右","天空左","正面"],"test":[1,783,235,7,513],"k":"entry","rot":false,"pack":"assets/panoramas/entry-b.js"},"points":[[9,-51.6,-3.19]],"narrow":-15,"thumb":"assets/thumbs/entry.webp"},{"k":"door","title":"驛站門口","time":"02:27","yaw":0,"pitch":-2,"focus":"門簾與窗框","description":"木屋的正門是影片的終點。轉身可以看見解說牌和廣場。","links":[[2,-130,-9],[3,82,-9]],"index":4,"B":{"w":3124,"h":503,"cy":232,"files":["右","左","正面","門口近照"],"test":[0,210,254,1562,248],"k":"door","rot":false,"pack":"assets/panoramas/door-b.js"},"points":[[9,-111.3,-7.47]],"thumb":"assets/thumbs/door.webp"},{"k":"forecourt","title":"站前廣場","time":"","pitch":-3,"yaw":-30,"focus":"造橋車站站名","description":"站前廣場的綠色解說牌記錄了車站的修繕經過。點選「造橋車站介紹」可讀原牌，順著階梯就能走到正門。","links":[[6,-1.29,-5.96,"前往車站正門"],[2,67.44,-7.83,"返回驛站廣場"]],"points":[[0,-59.03,-11.69],[1,-31.21,-0.7]],"index":5,"B":{"k":"forecourt","w":3080,"h":416,"cy":184,"files":["右","左"],"rot":false,"test":[1,1815,145,1591,55],"pack":"assets/panoramas/forecourt-b.js"},"narrow":-4,"thumb":"assets/thumbs/forecourt.webp"},{"k":"gate","title":"車站正門","time":"","pitch":2,"yaw":30,"focus":"入口木匾","description":"大門上方懸著「造橋」木匾，右側為柱廊。點選相機標記看近照，或穿過綠色門框進入候車室。","links":[[7,0.69,-3.56,"進入候車室"],[5,-178.16,-6.77,"返回站前廣場"],[2,93.56,-8.38,"返回驛站廣場"]],"points":[[2,0.69,13.09],[4,53.7,1.8],[3,65.1,-4.5],[0,-154.29,-8.84],[1,-97.69,0.57]],"index":6,"B":{"k":"gate","w":3136,"h":851,"cy":622,"files":["右","左","天空右","天空左"],"rot":false,"test":[0,220,110,1575,514],"pack":"assets/panoramas/gate-b.js"},"narrow":0,"thumb":"assets/thumbs/gate.webp"},{"k":"hall","title":"候車室","time":"","pitch":19,"yaw":-55,"focus":"月台通道","description":"綠色門框上方是列車資訊看板，左側牆上可見造橋鄉旅遊景點圖。轉身面向街道，可經由大門回到站前。","links":[[6,-176.61,-8.88,"返回車站正門"]],"points":[[6,-75,22.97],[7,-36,19.07]],"index":7,"B":{"k":"hall","w":3082,"h":698,"cy":492,"files":["右","左","頂右","頂左"],"rot":false,"test":[0,201,213,1558,532],"pack":"assets/panoramas/hall-b.js"},"narrow":-49,"thumb":"assets/thumbs/hall.webp"}];
const tourOrder=[3,4,0,1,2,5,6,7];
const $=id=>document.getElementById(id),all=q=>[...document.querySelectorAll(q)],icon=i=>'<svg aria-hidden="true"><use href="#i-'+i+'"/></svg>',pad=i=>String(i).padStart(2,'0'),clamp=(v,a,b)=>Math.max(a,Math.min(b,v)),wrap=x=>((x+180)%360+360)%360-180,R=Math.PI/180;
let idx=tourOrder[0],scene,primary,steps=tourOrder,az=0,el=0,zoom=1,spin=false,last=0,needs=false,ready=false,loaded=0,timeout;
const P=$('pano'),gl=P.getContext('webgl2',{alpha:false,antialias:false,preserveDrawingBuffer:true}),cpu=gl?null:P.getContext('2d',{alpha:false});
let g,ua,ub,uc,ud,frame,va,vb,ww,hh,fx,sp,cp;
function shader(t,s){let v=gl.createShader(t);gl.shaderSource(v,s);gl.compileShader(v);if(!gl.getShaderParameter(v,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(v));gl.attachShader(g,v)}
if(gl){
g=gl.createProgram()
shader(gl.VERTEX_SHADER,`#version 300 es
out vec2 uv;
void main(){vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));uv=p;gl_Position=vec4(p*2.-1.,0.,1.);}`)
shader(gl.FRAGMENT_SHADER,`#version 300 es
precision highp float;
uniform sampler2D a;

uniform vec4 opt;
uniform vec2 crop;
uniform float heading;
in vec2 uv;out vec4 col;
void main(){
 vec2 d=(2.*uv-1.)*vec2(opt.y*opt.x,opt.y);
 float z=opt.w-d.y*opt.z;
 float incl=atan(opt.z+d.y*opt.w,length(vec2(d.x,z)));
 float u=.5+(heading+atan(d.x,z))*.159154943091895;
 col=texture(a,vec2(u,crop.x-incl*crop.y));
}`)
gl.linkProgram(g);gl.useProgram(g);gl.uniform1i(gl.getUniformLocation(g,'a'),0);
ua=gl.getUniformLocation(g,'opt');ub=gl.getUniformLocation(g,'crop');uc=gl.getUniformLocation(g,'heading')
}
function note(t,d=2600){clearTimeout(timeout);$('toast').textContent=t;$('toast').classList.add('visible');timeout=setTimeout(()=>$('toast').classList.remove('visible'),d)}
function picture(url){let a=new Image();a.src=url;return a.decode().then(()=>a)}
// Load the selected panorama only. Classic scripts also work on local files.
function loadPack(v){
 if(v.src)return Promise.resolve()
 return new Promise((resolve,reject)=>{
  const file=document.createElement('script')
  file.src=v.pack
  file.onload=()=>{file.remove();if(v.src)resolve();else reject(new Error(v.pack))}
  file.onerror=()=>{file.remove();reject(new Error(v.pack))}
  document.head.append(file)
 })
}
async function prepare(v){
 if(v.img)return v.img;
 if(v.pending)return v.pending;
 v.pending=loadPack(v).then(()=>picture(v.src)).then(img=>{
 if(gl){v.tex=gl.createTexture();gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,v.tex);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.REPEAT);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,img);gl.generateMipmap(gl.TEXTURE_2D)}
 else{let c=document.createElement('canvas');c.width=v.w;c.height=v.h;let ctx=c.getContext('2d');ctx.drawImage(img,0,0);v.pix=ctx.getImageData(0,0,c.width,c.height).data}
 v.img=img;return img}).catch(err=>{v.pending=null;throw err});return v.pending
}
function resize(){
 const ratio=Math.min(devicePixelRatio||1,gl?2:1.5,Math.sqrt((gl?6e6:1.85e6)/(innerWidth*innerHeight)))
 ww=P.clientWidth;hh=P.clientHeight;P.width=Math.round(ww*ratio);P.height=Math.round(hh*ratio);
 if(gl)gl.viewport(0,0,P.width,P.height);else frame=cpu.createImageData(P.width,P.height)
 request()
}
function projectCPU(a,ty){
 const w=P.width,h=P.height,Q=frame.data;
 const f=h/(2*ty),ang=.5+az/360;
 let i=0;
 for(let row=0;row<h;row++){
 let y=(h*.5-row-.5)/f,z=cp-y*sp,y0=sp+y*cp;
 for(let col=0;col<w;col++){
 let x=(col+.5-w*.5)/f,buf=a.pix;
 let u=(ang+Math.atan2(x,z)/(Math.PI*2)+1)*a.w-.5,v=clamp(a.cy-a.w*Math.atan2(y0,Math.sqrt(x*x+z*z))/(2*Math.PI)-.5,0,a.h-1.001);
 let x0=(u|0)%a.w,y1=v|0,dx=u-(u|0),dy=v-y1,id=4*(y1*a.w+x0),rr=x0==a.w-1?id-4*x0:id+4,b=a.w*4;
 for(let c=0;c<3;c++){Q[i++]=(1-dy)*(buf[id+c]*(1-dx)+buf[rr+c]*dx)+dy*(buf[id+b+c]*(1-dx)+buf[rr+b+c]*dx)}Q[i++]=255
 }}
 cpu.putImageData(frame,0,0)
}
function pose(){
 const p=primary;
 let low=(p.cy-p.h+2)*360/p.w,high=(p.cy-2)*360/p.w;
 let theta=Math.min(61,2*Math.atan(Math.tan(47*R)*hh/ww)/R,high-low-.35);
 let ty=Math.tan(theta*.5*R)/zoom,deg=Math.atan(ty)/R;
 el=clamp(el,low+deg,high-deg);az=wrap(az);sp=Math.sin(el*R);cp=Math.cos(el*R);fx=hh/(2*ty)
 return ty
}
function draw(){
 if(!ready||!ww||!hh)return;
 let p=primary,ty=pose();
 if(gl){
 gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,p.tex);
 gl.uniform4f(ua,ww/hh,ty,sp,cp);gl.uniform2f(ub,p.cy/p.h,p.w/(2*Math.PI*p.h));gl.uniform1f(uc,az*R);
 gl.drawArrays(gl.TRIANGLES,0,3)
 }else projectCPU(p,ty);

 const spots=[],short=hh<=580&&ww>hh,mobile=ww<=760
 let top=short?70:mobile?132:98,lower=short?hh-(ww<=660?79:100):mobile?hh-(hh<660?131:164):hh-(hh<=670?144:ww<926?202:174)
 let introInFrame=false
 for(let b of $('pins').children){
  const mark=(idx===7&&b.photo&&ww/hh<1.36)?-49+(b.yaw< -49?-1:1)*Math.min(13,Math.atan(.26*ww/(fx/zoom))/R):b.yaw
  let r=(mark-az)*R,t=b.pitch*R,z=Math.cos(r)*Math.cos(t),c=z*cp+sp*Math.sin(t)
  let x=ww*.5+fx*Math.sin(r)*Math.cos(t)/c,y=hh*.5-fx*(Math.sin(t)*cp-z*sp)/c
  let half=b.half-(short?8:mobile?5:0)
  if(idx===7&&b.photo){const compact=ww<470&&ww/hh<1.36;if(b.compact!==compact){b.compact=compact;b.innerHTML=icon("camera")+(compact?(b.yaw< -49?"造橋鄉景點":"車站景點"):(b.yaw< -49?gallery[6].title:gallery[7].title))}if(compact)half=53}
  let lift=short?29:mobile?38:47,flip=b.photo&&y-lift<top
  if(b.photo){
   let limit=short?hh-121:mobile?hh-(hh<660?213:256):hh-(hh<=670?234:ww<926?288:295)
   let safe=x<half+Math.min(ww*.4,312)?Math.max(limit,top+10):lower
   let extra=!flip&&y-lift>safe&&y-lift<safe+111
   b.classList.toggle('longStem',extra)
   if(extra){lift=y-safe;b.style.setProperty('--lead',(lift-(short?15:mobile?17:19))+'px')}
   b.classList.toggle('flip',flip);y+=flip?lift:-lift
  }
  const minX=half+7
  let shown=c>.12&&x>=minX&&x<=ww-minX&&y>top&&y<=lower&&zoom<=(b.photo||b.kind==='route'?2.2:1.75)
  if(shown&&spots.some(p=>Math.abs(x-p[0])<p[2]+half+6&&Math.abs(y-p[1])<(b.photo||p[3]?52:44)))shown=false
  b.hidden=!shown
  if(shown){spots.push([x,y,half,b.photo]);b.style.left=x+'px';b.style.top=y+'px';if(b.intro)introInFrame=true}
 }
 placeTurn()
 const albumLabel=idx===6?'車站轉角':idx<5?'解說廊道':idx===7?'站內地圖':idx===5&&!introInFrame?'造橋車站介紹':'車站相簿'
 if($('albumLabel').textContent!==albumLabel)$('albumLabel').textContent=albumLabel
 $('zoom').textContent=zoom.toFixed(1)+'×';$('minus').disabled=zoom<1.004;$('plus').disabled=zoom>=3.995
}
function tick(t){needs=false;if(spin&&last)az+=Math.min(65,t-last)*.005;last=t;draw();if(spin)request()}
function request(){if(!needs){needs=true;requestAnimationFrame(tick)}}
function setSpin(enabled=false){spin=!!enabled;last=0;$('play').classList.toggle('on',spin);$('play').title=spin?'暫停環視':'自動環視';$('play').setAttribute('aria-label',$('play').title);$('play').innerHTML=icon(spin?'stop':'auto');request()}
function reset(){setSpin();az=((ww/hh<1.6||ww<760)&&scene.narrow!=null)?scene.narrow:scene.yaw;el=scene.pitch;zoom=1;request()}
function putZoom(v){setSpin();zoom=clamp(v,1,4);request()}

function setClean(b){$('app').classList.toggle('clean',b);$('undohide').hidden=!b}
function buildRail(){
 const rail=$('sceneList');rail.replaceChildren()
 for(let i of steps){
 let s=data[i],b=document.createElement('button');b.className='station';b.dataset.id=i;b.setAttribute('aria-pressed',i===idx);b.setAttribute('aria-label',s.title)
 b.innerHTML='<span class="thumb"><img alt="" draggable="false" style="object-position:center"></span><span class="txt"><small>'+pad(tourOrder.indexOf(i)+1)+'</small>'+s.title+'</span>'
 b.querySelector('img').src=s.thumb;b.onclick=()=>choose(i);rail.append(b)
 }
 let pick=rail.querySelector('[aria-pressed=true]');rail.scrollLeft=pick.offsetLeft-(rail.clientWidth-pick.offsetWidth)/2
}
function placeTurn(){
 if(idx>4)return
 const btn=$('trail'),options={0:[8],1:[10,11],2:[9],3:[9],4:[9]}[idx]
 let obj=(scene.points||[]).filter(p=>options.includes(p[0])).sort((a,b)=>Math.abs(wrap(b[1]-az))-Math.abs(wrap(a[1]-az)))[0]
 if(!obj||Math.abs(wrap(obj[1]-az))<(ww/hh<1?16:32)){btn.hidden=true;return}
 const [n,y,p]=obj
 btn.hidden=false
 if(btn.jump===n)return
 btn.jump=n;btn.innerHTML=icon('auto')+'看'+gallery[n].title
 btn.title='轉向'+gallery[n].title+'解說牌'
 btn.onclick=()=>{setSpin();az=y;el=p;zoom=1;draw()}
}

function buildPins(){
 $('pins').replaceChildren()

 function add(label,yaw,pitch,kind,action){
  let b=document.createElement('button')
  b.className='pin '+kind;b.yaw=yaw;b.pitch=pitch;b.photo=kind==='photoPin';b.kind=kind;b.intro=label==='造橋車站介紹'
  b.innerHTML=icon(b.photo?'camera':'up')+label;b.setAttribute('aria-label',label)
  if(b.photo){b.setAttribute('aria-haspopup','dialog');b.title='點開「'+label+'」原照'}
  b.hidden=true;b.onclick=action
  b.half=Math.ceil((label.length*(kind==='route'?16:14)+63)/2)
  $('pins').append(b)
 }
 if(idx===0)add('走進解說廊道',...scene.walk,'route',()=>openWalk(0))
 for(let [i,yaw,pitch,label] of scene.links){
  add(label||data[i].title,yaw,pitch,i===5&&idx===2?'route':'',()=>choose(i))
 }
 for(let [i,yaw,pitch] of scene.points||[]){
  add(idx===2&&i===9?'背面・驛長宿舍':gallery[i].title,yaw,pitch,'photoPin',()=>viewPhoto(i))
 }
}
async function choose(i){
 const tag=++loaded;ready=false;setSpin()
 if(!steps.includes(i))i=tourOrder[0];
 idx=i;scene=data[idx];primary=scene.B;reset();
 P.classList.toggle('bridgeLight',i===0);P.style.cursor='';$('trail').jump=null;$('trail').title='';const station=i>=5;$('app').classList.toggle('stationTour',true)
 $('number').textContent=pad(tourOrder.indexOf(i)+1)+'　/　'+pad(data.length)
 $('stamp').hidden=station;$('album').hidden=false;$('album').title=station?(i===7?'查看候車室地圖':i===6?'查看轉角的迎龍詩作與苗栗縣全區導覽圖':'開啟車站相簿'):'走進解說廊道';$('trail').hidden=!station
 $('brandLine').textContent=(station?'車站散步':'驛站散步')+'　／　360°'
 if(station){
  let dest=i===5?2:i-1
  $('trail').innerHTML=icon('left')+'返回'+data[dest].title
  $('trail').onclick=()=>choose(dest)
 }else $('stamp').textContent=(i===3?'影片遠景 ':'影片 ')+scene.time
 $('title').textContent=scene.title
 $('sub').innerHTML=icon(station?'camera':'hand')+(station?(i===7?'點選兩張地圖　·　拖曳環視':'點選相機標記看原照　·　拖曳環視'):i===0?'點箭頭走進廊道　·　拖曳環視':i===1?'左右環視，找找戶袋和緣側':'拖曳環視　·　滾輪或雙指縮放')
 buildPins();buildRail();
 try{await prepare(primary)}
 catch(err){if(tag===loaded){console.error(err);note('無法載入環景，請重新點選下方景點。',5500)}return}
 if(tag!==loaded)return
 ready=true;draw()
}
function step(d){choose(steps[(steps.indexOf(idx)+d+steps.length)%steps.length])}
const pts=new Map()
let startD=1,startZ=1
// 點在環景實物上時，以相同投影反算回相片位置。兩指或拖曳不觸發開圖。
const zones={
 0:[[8,1128,91,1162,120],['walk',137,94,177,138]],
 1:[[10,76,177,91,192],[11,424,170,442,188]],
 2:[[9,628,191,696,233]],
 3:[[9,414,179,444,212]],
 4:[[9,216,92,244,139]],
 6:[[2,549,177,662,211],[4,767,220,790,242],[3,791,209,873,272],[0,79,255,95,283],[1,254,207,288,296]],
 7:[[6,268,57,437,169],[7,437,81,521,180]]
}
let pressedObject=null
function panoHit(e){
 if(!ready||!zones[idx]||!fx)return null
 const r=P.getBoundingClientRect(),dx=(e.clientX-r.left-ww/2)/fx,dy=(hh/2-e.clientY+r.top)/fx
 const z=cp-sp*dy,u=(.5+az/360+Math.atan2(dx,z)/(2*Math.PI)+1)%1*1200
 const v=(primary.cy/primary.w-Math.atan2(sp+cp*dy,Math.hypot(dx,z))/(2*Math.PI))*1200
 return zones[idx].find(([obj,l,t,r,b])=>u>=l&&u<r&&v>=t&&v<b)?.[0]??null
}
P.onpointerdown=e=>{
 if(!ready)return
 P.focus({preventScroll:true});setSpin();P.setPointerCapture(e.pointerId)
 const match=panoHit(e)
 pressedObject=(!pts.size&&e.button===0&&match!==null)?{x:e.clientX,y:e.clientY,match}:null
 pts.set(e.pointerId,[e.clientX,e.clientY])
 if(pts.size===2){let [a,b]=[...pts.values()];startD=Math.max(1,Math.hypot(a[0]-b[0],a[1]-b[1]));startZ=zoom}
}
P.onpointermove=e=>{
 if(!pts.has(e.pointerId)){P.style.cursor=panoHit(e)!==null?'pointer':'';return}
 if(pressedObject&&Math.hypot(pressedObject.x-e.clientX,pressedObject.y-e.clientY)<7)return
 pressedObject=null
 let [x,y]=pts.get(e.pointerId);pts.set(e.pointerId,[e.clientX,e.clientY])
 if(pts.size===2){let [a,b]=[...pts.values()];putZoom(startZ*Math.hypot(a[0]-b[0],a[1]-b[1])/startD);return}
 az-=(e.clientX-x)/(R*fx*Math.max(.5,cp));el+=(e.clientY-y)/(R*fx);request()
}
P.onpointerup=e=>{
 const a=pressedObject;pressedObject=null;pts.delete(e.pointerId)
 if(!a||Math.hypot(a.x-e.clientX,a.y-e.clientY)>7||panoHit(e)!==a.match)return
 if(a.match==='walk')openWalk(0);else return viewPhoto(a.match)
}
P.onpointercancel=P.onlostpointercapture=e=>{pressedObject=null;pts.delete(e.pointerId)}
P.ondblclick=()=>putZoom(zoom>1.1?1:2)
P.addEventListener('wheel',e=>{e.preventDefault();putZoom(zoom*Math.exp(-clamp(e.deltaY*(e.deltaMode?20:1),-180,180)*.0016))},{passive:false})



window.addEventListener('keydown',e=>{
 if(document.querySelector('dialog[open]')||e.ctrlKey||e.metaKey||e.altKey)return
 const f={ArrowLeft:()=>az-=5/zoom,ArrowRight:()=>az+=5/zoom,ArrowUp:()=>el+=4/zoom,ArrowDown:()=>el-=4/zoom,Home:reset,'+':()=>putZoom(zoom*1.25),'=':()=>putZoom(zoom*1.25),'-':()=>putZoom(zoom/1.25),Escape:()=>setClean(false),h:()=>setClean($('undohide').hidden)}[e.key]
 if(f){setSpin();e.preventDefault();f();request()}
})
for(let b of all('[data-icon]')){b.innerHTML=icon(b.dataset.icon);b.setAttribute('aria-label',b.title)}

$('play').onclick=()=>setSpin(!spin);$('home').onclick=reset;$('minus').onclick=()=>putZoom(zoom/1.25);$('plus').onclick=()=>putZoom(zoom*1.25)
$('prev').onclick=()=>step(-1);$('next').onclick=()=>step(1);$('hide').onclick=()=>setClean(true);$('undohide').onclick=()=>setClean(false)
$('full').hidden=!document.fullscreenEnabled;$('full').onclick=async()=>{try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen()}catch{note('請在瀏覽器分頁中開啟全螢幕')}}
document.onfullscreenchange=()=>{$('full').innerHTML=icon(document.fullscreenElement?'exit':'full');$('full').title=document.fullscreenElement?'結束全螢幕':'全螢幕';resize()}
for(let el of all('.close'))el.onclick=()=>el.closest('dialog').close()
for(let el of all('dialog'))el.onclick=e=>{let r=el.getBoundingClientRect();if(e.target===el&&(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom))el.close()}
$('help').onclick=()=>{
 setSpin();$('infotitle').textContent=scene.title;$('context').textContent=scene.description
 $('method').textContent='將原始分張照片對齊接合為高畫質環景，共八個地點，包含車站的站前廣場、正門與候車室。原始分張保留在「檢查細節」內。'
 $('info').showModal()
}
$('download').onclick=()=>{if(!ready)return;let link=document.createElement('a');link.href=primary.src;link.download=scene.title+'_360.webp';link.click()}
function detail(c,img,x,y,w,h,repeat){
 c.width=w;c.height=h;let ctx=c.getContext('2d',{alpha:false});ctx.imageSmoothingEnabled=false
 for(let k of (repeat?[-1,0,1]:[0]))ctx.drawImage(img,Math.round(w/2-x)+img.width*k,Math.round(h/2-y))
}
async function original(a,i){
 let im=$('fullPhoto');im.className='';im.src=a.orig[i];let turn=a.rot&&i===a.files.indexOf('正面')
 if(turn){
 let raw=await picture(im.src),tmp=document.createElement('canvas');tmp.width=raw.height;tmp.height=raw.width;let ctx=tmp.getContext('2d');ctx.translate(0,tmp.height);ctx.rotate(-Math.PI/2);ctx.drawImage(raw,0,0);im.src=tmp.toDataURL()
 }
 $('photoTitle').textContent=scene.title+'・'+a.files[i]+'　｜　點圖切換原尺寸';$('photo').showModal();im.parentNode.scrollTo(0,0)
}
$('fullPhoto').onclick=e=>{let im=e.target,r=im.getBoundingClientRect(),v=im.parentNode,rx=(e.clientX-r.left)/r.width,ry=(e.clientY-r.top)/r.height;im.classList.toggle('large');v.scrollLeft=im.offsetWidth*rx-v.clientWidth/2;v.scrollTop=im.offsetHeight*ry-v.clientHeight/2}
$('check').onclick=async()=>{
 setSpin();if(!ready)return;
 let a=primary;
 let [i,x,y,cx,cy]=a.test,im=await picture(a.orig[i])
 let w=300,h=176;
 $('testTitle').innerHTML=scene.title+'<span>'+scene.focus+'</span>'
 $('cap1').innerHTML=('輸入原圖・'+a.files[i])+'<span>'+w+' × '+h+' px</span>'
 $('cap2').innerHTML='原圖直拼環景'+'<span>'+w+' × '+h+' px</span>'
 detail($('detail1'),im,x,y,w,h,false);detail($('detail2'),a.img,cx,cy,w,h,true)
 $('explain').textContent='兩張都擷取相同像素數，並以相同比例顯示。對位會讓物件的位置和形狀略有改變。'
 $('options').replaceChildren()
 for(let j=0;j<a.files.length;j++){let b=document.createElement('button');b.textContent=a.files[j];b.onclick=()=>original(a,j);$('options').append(b)}
 $('compare').showModal()
}
const gallery=[{"title":"造橋車站介紹","tag":"百年驛站","caption":"站前解說牌記載了車站的建築特色與修繕歷程。","src":"assets/photos/01.webp"},{"title":"造橋鄉迎賓標誌","tag":"站前廣場","caption":"綠色山丘前，南瓜和小火車迎接來到造橋的旅人。","src":"assets/photos/02.webp"},{"title":"造橋站名木匾","tag":"車站正門","caption":"木匾上的「造橋」由右向左讀，綠色門框內就是候車室。","src":"assets/photos/03.webp"},{"title":"車站轉角廊道","tag":"車站正門","caption":"點白色詩牌或綠色導覽牌，查看兩張原照。","src":"assets/photos/04.webp"},{"title":"迎龍","tag":"造橋車站外牆","caption":"車站外牆的〈迎龍〉詩作與民俗活動照片。","note":"李源發的〈迎龍〉從過年寫到元宵。由右向左讀，可以跟著鑼鼓聲、龍珠與鞭炮，想像舞龍隊伍走過山城的情景。","src":"assets/photos/05.webp"},{"title":"苗栗縣全區導覽圖","tag":"車站轉角綠色導覽牌","caption":"車站轉角的縣內旅遊地圖。","note":"從地圖中上方找到造橋鄉，再沿著鐵路看竹南與苗栗的位置。圖面四周的照片依各區旅遊主題排列。","src":"assets/photos/06.webp"},{"title":"造橋鄉旅遊景點圖","tag":"候車室左圖","caption":"候車室左圖，標出車站、聚落與口山步道。","note":"先找圖面中央偏下的造橋車站和日式舊宿舍，再往左看觀景台和周生橋。右下角圖例區分各段步道、休憩點和站前環境工程。","src":"assets/photos/07.webp"},{"title":"造橋火車站景點圖","tag":"候車室右圖","caption":"候車室右圖，可放大查看步道與沿線景點。","note":"口山步道在圖面左上方，往下可以看到劍潭古道與明德水庫。右下角圖例將景點分成自然景觀、休閒農業、自然步道及人文歷史據點。","src":"assets/photos/08.webp"},{"title":"助驛宿舍","tag":"小橋旁的造橋文史解說牌","caption":"造橋文史解說牌，介紹第一官舍與鐵路文化。","note":"依牌上記載，第一官舍建於 1910 年。助驛宿舍的屋頂向前後兩面排水，和驛長宿舍的四面落水不同。兩棟宿舍之間有驛池與拱橋，形成「驛池劇場」。","src":"assets/photos/09.webp"},{"title":"驛長宿舍","tag":"宿舍旁木框解說牌","caption":"驛長宿舍的建築與沿革。","note":"1938 年，原來的網球場改建為驛長宿舍，第一官舍則交給副站長使用。解說牌提到宿舍使用臺灣檜木，設有日式談話室，屋後還有浴場。","src":"assets/photos/10.webp"},{"title":"戶袋","tag":"木造宿舍外牆","caption":"戸袋（とぶくろ）｜收納推拉雨戶。","note":"下雨時可拉出雨戶遮擋風雨。打開雨戶後，門板會收進屋外這個從外側看不到內部的空間，稱作「戶袋」。","src":"assets/photos/11.webp"},{"title":"緣側","tag":"木造宿舍廊下","caption":"緣側（えんがわ）｜連接室內與庭院的木廊。","note":"沿著日式住宅外圍鋪設的木板通道稱為「緣側」。人在這裡可以沿屋走動，也能在進出室內時稍作停留。","src":"assets/photos/12.webp"},{"title":"日人的台灣鐵路建設","tag":"解說廊道第 1 面展板","caption":"縱貫鐵路與各地支線。","note":"展板以鐵路路線圖說明日治時期的建設。1908 年，基隆至高雄的縱貫鐵路全線通車，南北交通時間大幅縮短。各地後來也陸續興建支線和產業鐵路。","src":"assets/photos/13.webp"},{"title":"造橋火車站","tag":"解說廊道第 2 面展板","caption":"從早期小站到現存站房。","note":"造橋於 1903 年 10 月 7 日設站。依展板記載，現有站房於 1935 年 5 月 16 日建成。照片中的平屋頂、圓柱與入口木匾，今天仍能在站前看到。","src":"assets/photos/14.webp"},{"title":"五分車鐵道與造橋","tag":"解說廊道第 3 面展板","caption":"錦水礦場、糖業與輕便鐵道。","note":"錦水礦場開發後，輕便軌道往來造橋、大西與錦水，運送人員與物資。展板也介紹運送甘蔗的五分車，照片右下方可看到車頭。","src":"assets/photos/15.webp"},{"title":"造橋族群歷史與分布","tag":"解說廊道第 4 面展板","caption":"從聚落分布看造橋的族群與語言。","note":"展板記錄客家先民在造橋開墾與遷居的歷程，也介紹閩南人、原住民族和其他居民的分布。圓餅圖呈現製牌時的資料，現況可能已有變化。","src":"assets/photos/16.webp"},{"title":"造橋產業歷史","tag":"解說廊道第 5 面展板","caption":"從油氣、木炭、磚瓦到酪農。","note":"錦水的油氣開採、相思木燒炭和磚瓦窯，曾帶動地方發展與車站貨運。隨著燃料和建材改變，傳統產業逐漸轉型，丘陵地也發展出酪農業。","src":"assets/photos/17.webp"},{"title":"古井與水塔","tag":"解說廊道第 6 面展板","caption":"從挑水、鑿井到過濾供水。","note":"早期居民到山泉挑水，人口增加後才鑿井。展板推測古井約在 1916 年前後開挖，後來井水改作清潔與農用。1936 年，當地建成過濾式供水塔。","src":"assets/photos/18.webp"}];
const exhibit=$('exhibit'),mat=$('photoMat'),photo=$('artifact'),hands=new Map()
let picNo=0,token=0,fw=0,fh=0,scale=1,fit=1,tx=0,ty=0,previousTap=null,tip=null
function showNote(value){
 $('story').hidden=!value;$('summaryBtn').setAttribute('aria-expanded',value?'true':'false')
 if(value){$('story').scrollTop=0;$('story').focus({preventScroll:true})}
}
function arrange(){
 if(!fw||!fh)return
 tx=clamp(tx,-Math.max(0,(fw*scale-mat.clientWidth)/2),Math.max(0,(fw*scale-mat.clientWidth)/2))
 ty=clamp(ty,-Math.max(0,(fh*scale-mat.clientHeight)/2),Math.max(0,(fh*scale-mat.clientHeight)/2))
 photo.style.width=(fw*scale)+'px';photo.style.height=(fh*scale)+'px'
 photo.style.transform='translate('+Math.round(tx-fw*scale/2)+'px,'+Math.round(ty-fh*scale/2)+'px)'
 positionCorner()
 mat.classList.toggle('magnified',scale>fit+.001)
 $('picPercent').textContent=Math.round(100*scale)+'%'
 $('picMinus').disabled=scale<=fit+.001;$('picPlus').disabled=scale>=3.999
 $('fitPic').classList.toggle('focused',scale<=fit+.001)
 $('nativePic').classList.toggle('focused',Math.abs(scale-1)<.001)
}
function fitPhoto(){
 if(!fw||!fh||!mat.clientWidth||!mat.clientHeight)return
 fit=Math.min(1,mat.clientWidth/fw,mat.clientHeight/fh)
 scale=fit;tx=ty=0;arrange()
}
function toScale(value,x=0,y=0){
 if(!fw)return
 let next=clamp(value,fit,4),r=next/scale
 tx=x-(x-tx)*r;ty=y-(y-ty)*r;scale=next;arrange()
}
async function viewPhoto(n){
 const id=++token
 setSpin();pts.clear();hands.clear();tip=previousTap=null;showNote(false)
 picNo=(n+gallery.length)%gallery.length
 let item=gallery[picNo]
 $('galleryNo').textContent=pad(picNo+1)+'  /  '+pad(gallery.length)
 $('photoName').textContent=item.title
 $('picCaption').textContent=item.caption;$('summaryBtn').hidden=picNo!==0&&!item.note
 $('originalNote').hidden=picNo!==0;$('extraNote').hidden=!item.note;$('noteTitle').textContent=item.title;$('noteBody').textContent=item.note||''
 $('cornerTools').hidden=picNo!==3&&picNo!==4&&picNo!==5;$('backCorner').hidden=picNo===3;$('cornerPair').hidden=picNo!==3;$('cornerPins').hidden=true
 fw=fh=0;photo.hidden=true;photo.alt=item.title+'，'+item.tag
 if(!exhibit.open)exhibit.showModal()
 try{
  let src=await picture(item.src)
  if(id!==token||!exhibit.open)return
  fw=src.naturalWidth||src.width;fh=src.naturalHeight||src.height
  photo.src=item.src;fitPhoto();photo.hidden=false
 }catch(e){if(id===token)$('photoName').textContent='照片未能顯示，請重新開啟下載的檔案。'}
}
$('summaryBtn').onclick=()=>showNote($('story').hidden)
$('dismissNote').onclick=()=>{showNote(false);$('summaryBtn').focus()}
$('beforePic').onclick=()=>viewPhoto(picNo-1);$('afterPic').onclick=()=>viewPhoto(picNo+1)
$('album').onclick=()=>idx<5?openWalk(0):viewPhoto(idx===7?6:idx===6?3:0)
$('fitPic').onclick=fitPhoto
$('nativePic').onclick=()=>{tx=ty=0;toScale(1)}
$('picMinus').onclick=()=>toScale(scale/1.4);$('picPlus').onclick=()=>toScale(scale*1.4)
exhibit.addEventListener('cancel',e=>{if(!$('story').hidden){e.preventDefault();showNote(false);$('summaryBtn').focus()}})
exhibit.addEventListener('close',()=>{++token;hands.clear();fw=fh=0;showNote(false)})
exhibit.addEventListener('keydown',e=>{
 if(e.ctrlKey||e.altKey||e.metaKey)return
 let f={ArrowLeft:()=>viewPhoto(picNo-1),ArrowRight:()=>viewPhoto(picNo+1),'+':()=>toScale(scale*1.4),'=':()=>toScale(scale*1.4),'-':()=>toScale(scale/1.4),'0':fitPhoto,'1':()=>toScale(1)}[e.key]
 if(f){e.preventDefault();f()}
})
function localXY(e){
 let b=mat.getBoundingClientRect();return [e.clientX-b.left-b.width/2,e.clientY-b.top-b.height/2]
}
function pinch(){
 let [a,b]=[...hands.values()]
 return [(a[0]+b[0])/2,(a[1]+b[1])/2,Math.max(1,Math.hypot(a[0]-b[0],a[1]-b[1]))]
}
mat.onpointerdown=e=>{
 if(e.target.closest('button'))return
 if(e.button!==0||!fw)return
 if(!$('story').hidden){showNote(false);return}
 mat.setPointerCapture(e.pointerId)
 let now=localXY(e);hands.set(e.pointerId,now)
 tip=hands.size===1?[...now,e.timeStamp]:null
 if(!tip)previousTap=null
}
mat.onpointermove=e=>{
 if(!hands.has(e.pointerId))return
 let old=hands.get(e.pointerId),now=localXY(e),before=hands.size===2?pinch():null
 hands.set(e.pointerId,now)
 if(before){
  let after=pinch()
  tx+=after[0]-before[0];ty+=after[1]-before[1];toScale(scale*after[2]/before[2],after[0],after[1])
 }else if(hands.size===1){
  if(tip&&Math.hypot(tip[0]-now[0],tip[1]-now[1])>6)tip=null
  tx+=now[0]-old[0];ty+=now[1]-old[1];arrange()
 }
}
mat.onpointerup=e=>{
 if(!hands.delete(e.pointerId))return
 if(tip&&e.timeStamp-tip[2]<330){
  if(previousTap&&e.timeStamp-previousTap[2]<390&&Math.hypot(previousTap[0]-tip[0],previousTap[1]-tip[1])<29){
   if(scale>fit+.001)fitPhoto();else toScale(Math.max(1,fit*2),tip[0],tip[1])
   previousTap=null
  }else previousTap=tip
 }
 tip=null
}
mat.onpointercancel=mat.onlostpointercapture=e=>{if(hands.delete(e.pointerId))tip=null}
mat.addEventListener('wheel',e=>{e.preventDefault();toScale(scale*Math.exp(-clamp(e.deltaY*(e.deltaMode?18:1),-180,180)*.0024),...localXY(e))},{passive:false})
window.addEventListener('resize',()=>{if(exhibit.open)fitPhoto()})
// 車站轉角的兩面解說牌跟著原照一起縮放、移動。
function positionCorner(){
 const layer=$('cornerPins')
 layer.hidden=picNo!==3
 if(layer.hidden)return
 for(let [key,x,y,w,h] of [['dragon',840,125,102,117],['county',980,149,112,194]]){
  let btn=$(key)
  btn.style.left=(mat.clientWidth/2+Math.round(tx-fw*scale/2)+x*scale)+'px'
  btn.style.top=(mat.clientHeight/2+Math.round(ty-fh*scale/2)+y*scale)+'px'
  btn.style.width=(w*scale)+'px';btn.style.height=(h*scale)+'px'
 }
}
$('dragon').onclick=$('toDragon').onclick=()=>viewPhoto(4)
$('county').onclick=$('toCounty').onclick=()=>viewPhoto(5)
$('backCorner').onclick=()=>viewPhoto(3)
for(const key of ['toDragon','toCounty','backCorner'])$(key).innerHTML=icon(key==='backCorner'?'left':'camera')+$(key).textContent

// 每一組座標都以該張實拍原照的像素為單位，依右至左排列。
const walkImages=["assets/walk/section-1.webp","assets/walk/section-2.webp","assets/walk/section-3.webp"];
const stops=[
 {name:'鐵路與車站',h:1024,center:[1310,479],next:[422,714],panels:[
  [1420,261,1776,333,1779,609,1421,675],[842,322,1063,267,1271,252,1269,682,1056,665,845,626],
  [601,417,694,382,696,583,606,557],[550,442,594,425,597,551,553,539],
  [515,461,534,451,536,534,515,526],[500,472,513,465,514,524,500,519]]},
 {name:'五分車與族群',h:851,center:[1140,373],next:[146,655],back:[1720,611],panels:[
  [1576,338,1599,352,1599,420,1576,428],[1530,311,1572,337,1572,430,1530,446],
  [1280,174,1474,273,1475,471,1279,541],[664,151,787,112,938,92,1061,100,1184,129,1185,571,1067,593,912,602,778,590,663,567],
  [333,309,447,255,441,492,334,449],[282,336,322,316,323,445,283,430]]},
 {name:'產業與水源',h:1193,center:[562,533],back:[1500,746],panels:[
  [1386,497,1409,504,1409,567,1386,571],[1345,486,1381,495,1381,570,1346,577],
  [1244,457,1312,473,1312,582,1244,591],[1110,418,1228,448,1224,594,1106,609],
  [646,326,786,344,951,376,944,628,793,642,640,645],[176,337,535,322,530,642,184,623]]}
]
const walk=$('walk'),stage=$('walkStage'),wallHands=new Map()
let walkNo=0,frameBoxes=[],wallScale=1,wallMin=1,wallX=0,wallY=0,touchStart=null,wasDrag=false
function measurePanel(points){
 let xx=[],yy=[]
 for(let i=0;i<points.length;i+=2){xx.push(points[i]);yy.push(points[i+1])}
 let x=Math.min(...xx),y=Math.min(...yy),w=Math.max(...xx)-x,h=Math.max(...yy)-y
 const shape=xx.map((p,i)=>((p-x)*100/w)+'% '+((yy[i]-y)*100/h)+'%').join(',')
 return {x,y,w,h,clip:'polygon('+shape+')'}
}
function makeFrames(){
 $('frames').replaceChildren();$('frameNames').replaceChildren();$('pairNames').replaceChildren()
 frameBoxes=stops[walkNo].panels.map((polygon,i)=>{
  let box=measurePanel(polygon),frame=document.createElement('button'),title=gallery[i+12].title
  frame.title=title;frame.style.clipPath=box.clip;frame.setAttribute('aria-label','查看第 '+(i+1)+' 面展板「'+title+'」')
  frame.setAttribute('aria-haspopup','dialog')
  const read=e=>{if(e&&e.detail&&wasDrag)return;return viewPhoto(12+i)}
  frame.onclick=read
  frame.onfocus=()=>{if(frame.matches(':focus-visible'))centerFrame(i)}
  $('frames').append(frame);box.frame=frame
  if((i>>1)===walkNo){
   let label=document.createElement('button'),quick=document.createElement('button')
   label.className='pin photoPin';label.tabIndex=-1;label.innerHTML=icon('camera')+title
   label.setAttribute('aria-label',title);label.setAttribute('aria-haspopup','dialog')
   label.onclick=read;label.onmouseenter=()=>frame.classList.add('lit');label.onmouseleave=()=>frame.classList.remove('lit')
   $('frameNames').append(label);box.label=label
   quick.innerHTML=icon('camera')+title;quick.setAttribute('aria-label',title);quick.setAttribute('aria-haspopup','dialog')
   quick.onclick=()=>viewPhoto(i+12);$('pairNames').append(quick)
  }
  return box
 })
}
function centerFrame(i){
 const v=frameBoxes[i]
 wallX=stage.clientWidth/2-(v.x+v.w/2)*wallScale;wallY=stage.clientHeight/2-(v.y+v.h/2)*wallScale
 placeWall()
}
function placeWall(){
 if(!walk.open)return
 const w=stage.clientWidth,h=stage.clientHeight,s=wallScale,stop=stops[walkNo]
 const bound=(pos,span)=>span>0?span/2:clamp(pos,span,0)
 wallX=bound(wallX,w-2048*s);wallY=bound(wallY,h-stop.h*s)
 function place(el,x,y,bw,bh){
  el.style.left=x+'px';el.style.top=y+'px'
  if(bw!==undefined){el.style.width=bw+'px';el.style.height=bh+'px'}
 }
 place($('walkImage'),wallX,wallY,2048*s,stop.h*s)
 let lastLabel=null
 for(let v of frameBoxes){
  let x=wallX+v.x*s,y=wallY+v.y*s,dx=v.w*s,dy=v.h*s
  place(v.frame,x,y,dx,dy)
  if(!v.label)continue
  const half=(v.label.offsetWidth||138)/2+6,cx=x+dx/2
  v.label.hidden=dx<30||x+dx<35||x>w-35||y>h-15||y+dy<40
  if(v.label.hidden)continue
  let lx=clamp(cx,half,w-half),ly=clamp(y+dy*.64,23,h-45)
  if(lastLabel&&Math.abs(lx-lastLabel[0])<half+lastLabel[2]&&Math.abs(ly-lastLabel[1])<52)ly=ly>92?ly-61:ly+62
  lastLabel=[lx,ly,half]
  place(v.label,lx,ly)
 }
 for(const [k,point] of [['moveOn',stop.next],['moveBack',stop.back]]){
  const btn=$(k)
  btn.hidden=!point
  if(!point)continue
  const x=wallX+point[0]*s,y=wallY+point[1]*s
  btn.hidden=x<0||x>w||y<0||y>h||h<170
  if(btn.hidden)continue
  place(btn,clamp(x,78,w-78),clamp(y,28,x>w-225?h-89:h-36))
 }
 $('wallLess').disabled=s<=wallMin+.0001;$('wallMore').disabled=s>=3.999
}
function fitWall(full=false){
 const v=stops[walkNo],w=stage.clientWidth,h=stage.clientHeight
 if(!w||!h)return
 const sx=w/2048,sy=h/v.h
 wallMin=Math.min(sx,sy)
 wallScale=full?wallMin:Math.min(Math.max(sx,sy),w/(w<600?872:1035),sy*1.36)
 if(w/h>1.25&&walkNo===1)wallScale=Math.min(wallScale,w/1880);wallX=w/2-(w/h>1.25&&walkNo===1?1024:v.center[0])*wallScale;wallY=h/2-v.center[1]*wallScale
 placeWall()
}
function zoomWall(factor,x=stage.clientWidth/2,y=stage.clientHeight/2){
 const next=clamp(wallScale*factor,wallMin,4),ratio=next/wallScale
 wallX=x-(x-wallX)*ratio;wallY=y-(y-wallY)*ratio;wallScale=next;placeWall()
}
function openWalk(n=0){
 setSpin();pts.clear();wallHands.clear();wasDrag=false;touchStart=null
 walkNo=clamp(n,0,2)
 const v=stops[walkNo]
 if(!walk.open)walk.showModal()
 $('walkImage').alt='解說牌導覽 '+(walkNo+1)+'，'+v.name
 $('walkImage').src=walkImages[walkNo]
 $('where').textContent='第 '+(walkNo+1)+' 段　／　點牆上圖框看大圖'
 for(let i=0;i<3;i++)$('stop'+i).setAttribute('aria-current',i===walkNo?'step':'false')
 $('walkPrev').innerHTML=icon('left')+(walkNo?'上一段':'返回小橋')
 $('walkNext').innerHTML=(walkNo===2?'走回小橋':'下一段')+icon('right')
 $('moveOn').innerHTML=icon('up')+'前往第 '+(walkNo+2)+' 段'
 $('moveBack').innerHTML=icon('up')+'回第 '+walkNo+' 段'
 makeFrames();fitWall()
 stage.classList.remove('arrive');void stage.offsetWidth;stage.classList.add('arrive')
}
function exitAtBridge(){
 walk.close()
 if(idx!==0)return choose(0)
 reset();draw()
}
for(let i=0;i<3;i++)$('stop'+i).onclick=()=>openWalk(i)
$('walkPrev').onclick=$('moveBack').onclick=()=>walkNo>0?openWalk(walkNo-1):exitAtBridge()
$('walkNext').onclick=$('moveOn').onclick=()=>walkNo<2?openWalk(walkNo+1):exitAtBridge()
$('wallFit').onclick=()=>fitWall(true);$('wallReset').onclick=()=>fitWall()
$('wallLess').onclick=()=>zoomWall(1/1.3);$('wallMore').onclick=()=>zoomWall(1.3)
walk.addEventListener('close',()=>{wallHands.clear();stage.classList.remove('dragging')})
walk.addEventListener('keydown',e=>{
 if(e.ctrlKey||e.metaKey||e.altKey||exhibit.open)return
 const actions={ArrowRight:()=>$('walkNext').click(),ArrowLeft:()=>$('walkPrev').click(),Home:()=>fitWall(),'0':()=>fitWall(true),'+':()=>zoomWall(1.25),'=':()=>zoomWall(1.25),'-':()=>zoomWall(.8)}
 const f=actions[e.key];if(f){e.preventDefault();f()}
})
function wallPos(e){let r=stage.getBoundingClientRect();return [e.clientX-r.left,e.clientY-r.top]}
function wallFingers(){
 const [a,b]=[...wallHands.values()]
 return b?[(a[0]+b[0])/2,(a[1]+b[1])/2,Math.max(1,Math.hypot(a[0]-b[0],a[1]-b[1]))]:[a[0],a[1],1]
}
stage.onpointerdown=e=>{
 if(e.button!==0||e.target.closest('#walkZoom,#moveOn,#moveBack'))return
 const el=e.target.closest('button')||stage
 el.setPointerCapture(e.pointerId);wallHands.set(e.pointerId,wallPos(e))
 wasDrag=wallHands.size>1;touchStart=wallPos(e)
}
stage.onpointermove=e=>{
 if(!wallHands.has(e.pointerId))return
 let p=wallPos(e),a=wallFingers()
 if(!wasDrag&&Math.hypot(p[0]-touchStart[0],p[1]-touchStart[1])<6)return
 wasDrag=true;stage.classList.add('dragging');wallHands.set(e.pointerId,p)
 let b=wallFingers();wallX+=b[0]-a[0];wallY+=b[1]-a[1]
 zoomWall(b[2]/a[2],b[0],b[1])
}
stage.onpointercancel=stage.onpointerup=stage.onlostpointercapture=e=>{
 wallHands.delete(e.pointerId)
 if(!wallHands.size)stage.classList.remove('dragging')
}
stage.addEventListener('wheel',e=>{e.preventDefault();zoomWall(Math.exp(clamp(-e.deltaY*.0014,-.45,.45)),...wallPos(e))},{passive:false})
window.addEventListener('resize',()=>{if(walk.open)fitWall()})

window.addEventListener('resize',resize);resize();choose(idx).catch(e=>{console.error(e);note('照片載入失敗，請確認網站檔案完整並重新整理。',15000)})
