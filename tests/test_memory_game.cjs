const assert=require('node:assert/strict'),{createMemory}=require('../static/memory-game.js');
for(const pairs of [3,6,9,12]){
 const cards=Array.from({length:pairs},(_,i)=>[{pair:i,lang:'zh',word:'華'+i},{pair:i,lang:'hak',word:'客'+i}]).flat();
 const m=createMemory(cards);assert.equal(m.accuracy,null);assert.equal(m.state(0),'covered');
 assert.equal(m.flip(-1),'ignored');assert.equal(m.flip(0),'first');assert.equal(m.flip(0),'ignored');assert.equal(m.moves,0);
 assert.equal(m.flip(2),'miss');assert.equal(m.locked,true);assert.equal(m.flip(1),'ignored');assert.equal(m.state(2),'open');assert.equal(m.accuracy,0);
 assert.equal(m.hideMiss(),true);assert.equal(m.hideMiss(),false);assert.equal(m.state(0),'covered');assert.equal(m.state(2),'covered');
 for(let i=0;i<pairs;i++){assert.equal(m.flip(2*i+1),'first');assert.equal(m.flip(2*i),'match');assert.equal(m.state(2*i),'matched');assert.equal(m.state(2*i+1),'matched');assert.equal(m.flip(2*i),'ignored')}
 assert.equal(m.complete,true);assert.equal(m.moves,pairs+1);assert.equal(m.hits,pairs);assert.equal(m.accuracy,Math.round(pairs/(pairs+1)*100));assert.equal(m.flip(0),'ignored');
}
assert.throws(()=>createMemory([{pair:0,lang:'zh',word:'a'},{pair:0,lang:'zh',word:'b'}]));
console.log('PASS: all four sizes, closed cards, same-card guard, mismatch lock, auto-hide state, correct pairs in either order, completion and accuracy');
