import assert from 'node:assert/strict';
import test from 'node:test';
import { stick, GamepadReader } from '../sources/gar-servo-pet/simulation/panel/components/gamepad-model.mjs';
import { gamepadAngles, gamepadMotion } from '../sources/gar-servo-pet/simulation/panel/components/demo-model.mjs';

function pad(axes = [0, 0], pressed = []) {
  return { connected:true, mapping:'standard', axes,
    buttons:Array.from({length:16}, (_, i) => ({pressed:pressed.includes(i)})) };
}
test('deadzone removes drift and extreme or invalid axes are bounded', () => {
  assert.deepEqual(stick(.05, -.05), [0,0]);
  assert.deepEqual(stick(NaN, Infinity), [0,0]);
  assert.deepEqual(stick(2, 0), [1,0]);
  const q = stick(1,1);
  assert.ok(Math.hypot(...q) <= 1.01);
});
test('newly enabled input requires released controls before movement', () => {
  const reader = new GamepadReader();
  assert.deepEqual(reader.sample(pad([1,0], [0])), []);
  assert.equal(reader.ready, false);
  assert.deepEqual(reader.sample(pad()), []);
  assert.equal(reader.ready, true);
  assert.deepEqual(reader.sample(pad([1,0])), [{type:'axes',axes:[1,0]}]);
  assert.deepEqual(reader.sample(pad([1,0])), []);
  assert.deepEqual(reader.sample(pad()), [{type:'axes',axes:[0,0]}]);
});
test('button edges fire once and the shared B input stays ordinary', () => {
  const reader = new GamepadReader(); reader.sample(pad());
  assert.deepEqual(reader.sample(pad([0,0],[2])), [{type:'button',button:'x'}]);
  assert.deepEqual(reader.sample(pad([0,0],[2])), []);
  assert.deepEqual(reader.sample(pad([1,0],[0,1,2])), [{type:'axes',axes:[1,0]}, {type:'button',button:'a'}, {type:'button',button:'b'}]);
  assert.equal(reader.ready, true);
  assert.deepEqual(reader.sample(pad([1,0])), []);
  reader.sample(pad());
  assert.deepEqual(reader.sample(pad([0,0],[0])), [{type:'button',button:'a'}]);
});
test('D-pad is normalized and disconnect or unknown mapping resets input', () => {
  const reader = new GamepadReader(); reader.sample(pad());
  assert.deepEqual(reader.sample(pad([0,0],[12])), [{type:'axes',axes:[0,-1]}]);
  assert.deepEqual(reader.sample(null), [{type:'stop'}]);
  assert.equal(reader.ready, false);
  reader.sample(pad());
  assert.deepEqual(reader.sample({...pad([1,0]),mapping:''}), [{type:'stop'}]);
});
test('preview mapping respects four servo bounds and neutral', () => {
  assert.deepEqual(gamepadAngles(0,0), [90,90,90,90]);
  assert.deepEqual(gamepadAngles(0,-1), [115,65,65,115]);
  assert.deepEqual(gamepadAngles(NaN,Infinity), [90,90,90,90]);
  for (const x of [-100,-1,0,1,100]) for (const y of [-100,-1,0,1,100]) {
    assert.ok(gamepadAngles(x,y).every(q => q >= 50 && q <= 130));
  }
});

test('Product mapping gives B priority over simultaneous axes and other buttons', () => {
  assert.equal(gamepadMotion({type:'axes', axes:[1,0], pressedButtons:['a','b','x']}), 'stop');
  assert.equal(gamepadMotion({type:'button', button:'a', pressedButtons:['a','b']}), 'stop');
  assert.equal(gamepadMotion({type:'button', button:'x'}), 'diagonal');
  assert.equal(gamepadMotion({type:'axes', axes:[1,0], pressedButtons:[]}), undefined);
  assert.equal(gamepadMotion({type:'stop'}), 'stop');
});
