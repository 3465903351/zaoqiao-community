const assert=require('node:assert/strict');
const {recipes,sequence,createKitchen}=require('../static/restaurant-pixel.js');
const k=createKitchen();
assert.equal(k.cook('steamer'),'need-food');assert.equal(k.serve(),false);
assert.equal(k.ingredient('tea'),'wrong');assert.equal(k.mistakes,1);
for(const [id,r] of Object.entries(recipes)){
 assert.equal(k.order.id,id);
 for(const food of r.food){assert.equal(k.ingredient(food),'started');assert.equal(k.ingredient(food),'inactive');assert.equal(k.finishIngredient(),true);if(k.phase==='ingredients')assert.equal(k.ingredient(food),'duplicate')}
 assert.equal(k.phase,'cook');assert.equal(k.cook(r.tool==='wok'?'pot':'wok'),'wrong');assert.equal(k.cook(r.tool),'started');assert.equal(k.serve(),false);assert.equal(k.finishCook(),true);assert.equal(k.serve(),true);assert.equal(k.finishServe(),true);
}
assert.equal(k.finished,true);assert.equal(k.score,460);assert.equal(k.served,4);assert.equal(k.best,4);
const order=sequence('rush',()=>.5);assert.equal(order.length,6);assert.equal(new Set(order.slice(0,4)).size,4);
const rush=createKitchen('rush',['herb','rice','oyster']);assert.equal(rush.tick(10),false);assert.equal(rush.seconds,40);assert.equal(rush.ingredient('sticky'),'started');assert.equal(rush.tick(100),false);assert.equal(rush.seconds,40);rush.finishIngredient();assert.equal(rush.tick(40),true);assert.equal(rush.order.id,'rice');assert.equal(rush.missed,1);assert.equal(rush.seconds,50);assert.deepEqual(rush.used,[]);
for(const food of rush.recipe.food){rush.ingredient(food);rush.finishIngredient()}rush.cook('pot');rush.finishCook();rush.serve();rush.finishServe();assert.equal(rush.score,150);assert.equal(rush.streak,1);assert.equal(rush.tick(51),true);assert.equal(rush.streak,0);assert.equal(rush.finished,true);assert.equal(rush.missed,2);
assert.equal(createKitchen().tick(200),false);assert.throws(()=>createKitchen('unknown'));assert.throws(()=>createKitchen('learn',['invalid']));
console.log('PASS: four recipes, wrong/duplicate inputs, phase locks, score, rush shuffle, countdown, busy pause, timeout, streak, restart');
