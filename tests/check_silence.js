const assert=require('assert'),Gate=require('../direct/intake_voice/silence.js');
const g=new Gate(0);assert.equal(g.check(2999),'');g.activity(500);assert.equal(g.check(3499),'');assert.equal(g.check(3500),'silence');
const h=new Gate(0);h.activity(100);h.activity(2800);assert.equal(h.check(5799),'');assert.equal(h.check(5800),'silence');
assert.equal(new Gate(0).check(12000),'empty');assert.equal(new Gate(0).check(90000),'limit');
console.log('Silence timing: PASS (3 seconds, reset, no-speech and maximum timeouts)');
