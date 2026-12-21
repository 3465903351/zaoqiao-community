/* Standalone state-model regression: node tests/test_tea_pixel.cjs */
const assert=require('node:assert/strict');
const {actions,createModel}=require('../static/tea-pixel.js');
const m=createModel();
assert.equal(actions.length,11);
assert.equal(new Set(actions.map(x=>x.stage)).size,6);
assert.equal(m.locked('pulp'),true);
assert.equal(m.locked('filling'),true);
assert.equal(m.attempt('tea'),'wrong');
assert.equal(m.attempt('missing'),'wrong');
assert.equal(m.finish(),false);
assert.equal(m.index,0);
actions.forEach((a,i)=>{
  assert.equal(m.current.id,a.id);
  assert.equal(m.locked(a.id),false);
  assert.equal(m.attempt(a.id),'started');
  assert.equal(m.attempt(a.id),'inactive');
  assert.equal(m.index,i);
  assert.equal(m.finish(),true);
  assert.equal(m.finish(),false);
  assert.equal(m.index,i+1);
});
assert.equal(m.done,true);assert.equal(m.attempt('fruit'),'inactive');
m.reset();assert.equal(m.index,0);assert.equal(m.done,false);
assert.equal(m.attempt('fruit'),'started');m.reset();assert.equal(m.finish(),false);assert.equal(m.index,0);
console.log('PASS: 11 transitions, 6 stages, wrong/missing input, material locks, repeat prevention, completion and reset');
