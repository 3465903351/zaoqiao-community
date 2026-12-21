/* Deterministic browser-side WAV / MIDI synthesis, no third-party calls. */
(() => {
  "use strict";
  const RATE = 22050, TAU = Math.PI * 2;
  const programs = {piano:0,guitar:24,flute:73,ukulele:24,strings:48};
  function wave(inst, phase, t, length) {
    const s=Math.sin, attack=inst==="strings" ? .09 : .009;
    const env=Math.min(1,t/attack,Math.max(0,(length-t)/.045));
    if (inst==="drums") {
      return env * Math.exp(-22*t)*(.67*s(TAU*(95*t-120*t*t))+.23*s(TAU*701*t)*s(TAU*1273*t));
    }
    if (inst==="piano") return env*Math.exp(-1.8*t)*(.72*s(phase)+.23*s(2*phase)+.08*s(3*phase));
    if (inst==="guitar") return env*Math.exp(-3.2*t)*(.62*s(phase)+.25*s(2*phase)+.12*s(3*phase)+.05*s(5*phase));
    if (inst==="ukulele") return env*Math.exp(-4.4*t)*(.7*s(phase)+.2*s(3*phase)+.12*s(4*phase));
    if (inst==="strings") return env*(.64*s(phase+.18*s(TAU*5*t))+.18*s(2*phase)+.1*s(3*phase));
    return env*(.84*s(phase+.1*s(TAU*4*t))+.12*s(2*phase));
  }
  function renderWav(score) {
    const spb=60/score.bpm, count=Math.ceil(score.beats*spb*RATE)+Math.round(RATE*.12);
    const mix=new Float32Array(count);
    for (const [start,dur,note,vel,inst] of score.events) {
      const offset=Math.round(start*spb*RATE), len=Math.min(count-offset,Math.round(dur*spb*RATE));
      const freq=440*2**((note-69)/12), gain=vel/127*.22;
      for(let j=0;j<len;j++){
        const t=j/RATE;
        mix[offset+j]+=wave(inst,TAU*freq*t,t,len/RATE)*gain;
      }
    }
    let peak=0; for (const v of mix) peak=Math.max(peak,Math.abs(v));
    const gain=peak>.92 ? .92/peak : 1;
    const bytes=new Uint8Array(44+2*count), view=new DataView(bytes.buffer);
    const ascii=(off,str)=>{for(let i=0;i<str.length;i++)bytes[off+i]=str.charCodeAt(i);};
    ascii(0,"RIFF");view.setUint32(4,bytes.length-8,true);ascii(8,"WAVE");ascii(12,"fmt ");
    view.setUint32(16,16,true);view.setUint16(20,1,true);view.setUint16(22,1,true);
    view.setUint32(24,RATE,true);view.setUint32(28,2*RATE,true);view.setUint16(32,2,true);
    view.setUint16(34,16,true);ascii(36,"data");view.setUint32(40,count*2,true);
    for(let i=0;i<count;i++)view.setInt16(44+i*2,Math.round(Math.max(-1,Math.min(1,mix[i]*gain))*32767),true);
    return bytes;
  }
  const vlq=n=>{ const b=[n&127];while((n>>=7)>0)b.unshift((n&127)|128);return b; };
  function renderMidi(score){
    const chan={piano:0,guitar:1,flute:2,ukulele:3,strings:4,drums:9}, ticks=480;
    const used=new Set(score.events.map(e=>e[4]));
    const track=[], timeline=[];
    const tempo=Math.round(60000000/score.bpm);
    track.push(0,255,81,3,(tempo>>16)&255,(tempo>>8)&255,tempo&255);
    track.push(0,255,88,4,4,2,24,8);
    for(const inst of used){if(inst!=="drums")track.push(0,192|chan[inst],programs[inst]);}
    // Separate simultaneous overlapping notes on the same channel/pitch by
    // counting active note-ons; only emit note-off when last interval ends.
    for(const [start,dur,pitch,vel,inst] of score.events){
      timeline.push([Math.round(start*ticks),1,chan[inst],pitch,vel]);
      timeline.push([Math.round((start+dur)*ticks),0,chan[inst],pitch,0]);
    }
    timeline.sort((a,b)=>a[0]-b[0]||a[1]-b[1]);
    let prev=0; const active=new Map();
    for(const [ts,on,ch,p,v] of timeline){
      const key=ch*128+p, n=active.get(key)||0;
      active.set(key,on?n+1:Math.max(0,n-1));
      if((on&&n===0)||(!on&&n===1)){
        track.push(...vlq(ts-prev),(on?144:128)|ch,p,v);prev=ts;
      }
    }
    track.push(...vlq(Math.max(0,score.beats*ticks-prev)),255,47,0);
    const l=track.length;
    return Uint8Array.from([77,84,104,100,0,0,0,6,0,0,0,1,1,224,77,84,114,107,(l>>>24)&255,(l>>>16)&255,(l>>>8)&255,l&255,...track]);
  }
  if(typeof module!=="undefined" && module.exports)module.exports={renderWav,renderMidi};
  if(typeof document==="undefined")return;
  const form=document.getElementById("music-form");
  if(!form)return;
  const lyricBtn=document.getElementById("music-lyrics-btn");
  lyricBtn.addEventListener("click",e=>{
    if(form.elements.zh_text.value.trim()&&!window.confirm("重新生成會取代目前華語歌詞，是否繼續？"))e.preventDefault();
  });
  const data=document.getElementById("music-score");
  if(!data)return;
  const score=JSON.parse(data.textContent),status=document.getElementById("music-status");
  const audio=document.getElementById("music-audio"),wavBtn=document.getElementById("music-wav");
  const midiBtn=document.getElementById("music-midi"),txtBtn=document.getElementById("music-text");
  let wavURL=null;
  function downloadURL(url,name){const a=document.createElement("a");a.href=url;a.download=name;document.body.append(a);a.click();a.remove();}
  function download(data,type,ext){const url=URL.createObjectURL(new Blob([data],{type}));downloadURL(url,"zaoqiao-music-"+score.seed+ext);setTimeout(()=>URL.revokeObjectURL(url),30000);}
  midiBtn.disabled=false;txtBtn.disabled=false;
  midiBtn.addEventListener("click",()=>download(renderMidi(score),"audio/midi",".mid"));
  txtBtn.addEventListener("click",()=>download("\uFEFF"+form.elements.title.value+"\n"+score.bpm+" BPM · "+score.key+"\n和弦："+score.chords.join(" | ")+"\n\n華語歌詞\n"+form.elements.zh_text.value+"\n\n客語歌詞（自行填寫）\n"+form.elements.hak_text.value,"text/plain;charset=utf-8",".txt"));
  wavBtn.addEventListener("click",()=>{if(wavURL)downloadURL(wavURL,"zaoqiao-music-"+score.seed+".wav");});
  setTimeout(()=>{
    try {
      wavURL=URL.createObjectURL(new Blob([renderWav(score)],{type:"audio/wav"}));
      audio.src=wavURL;wavBtn.disabled=false;status.textContent="音樂已生成，按播放開始試聽。";
    } catch(err) {status.textContent="這部裝置無法合成 WAV，仍可下載 MIDI 和文字。";}
  },80);
  // The browser cleans the preview Blob when this page is unloaded (including
  // back/forward cache); don't revoke prematurely during playback or download.
})();
