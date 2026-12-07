import assert from 'node:assert/strict';
import test from 'node:test';
import { demoState, sequenceAngles } from '../sources/gar-servo-pet/simulation/panel/components/demo-model.mjs';
import { channelPulse } from '../sources/gar-servo-pet/simulation/panel/components/servo-model.mjs';
import { PanelTransport } from '../sources/gar-servo-pet/simulation/panel/components/panel-transport.js';

test('demo outputs only four bounded 50 Hz channels; off clears all output', () => {
  const state = demoState([-10, 90, 200, NaN]);
  const pulses = state.channels.map(c => channelPulse(c, state.frequencyHz));
  assert.equal(pulses.filter(p => p.active).length, 4);
  assert.ok(Math.abs(pulses[1].pulseUs - 1500) < 3);
  for (const pulse of pulses.slice(0, 4)) assert.ok(pulse.pulseUs >= 495 && pulse.pulseUs <= 2505);
  assert.ok(demoState([90, 90, 90, 90], false).channels.every(c => c.fullOff));
});

test('diagonal sequence moves opposing pairs within the preview amplitude', () => {
  for (let t = 0; t < 20; t += .07) {
    const q = sequenceAngles('diagonal', t);
    assert.equal(q[0], q[3]);
    assert.equal(q[1], q[2]);
    assert.ok(Math.abs(q[0] + q[1] - 180) < 1e-8);
    assert.ok(q.every(v => v >= 65 && v <= 115));
  }
});

test('live mode is read only, disconnect clears state, demo closes subscription', () => {
  const previousLocation = globalThis.location;
  const previousWebSocket = globalThis.WebSocket;
  const sockets = [];
  globalThis.location = { protocol: 'http:', host: 'localhost:8766' };
  globalThis.WebSocket = class {
    constructor(url) { this.url = url; sockets.push(this); }
    close() { this.closed = true; }
    send() { assert.fail('Panel must never send hardware commands'); }
  };
  const transport = new PanelTransport();
  try {
    transport.select('demo');
    assert.equal(sockets.length, 0);
    transport.select('live');
    assert.equal(sockets.length, 1);
    const socket = sockets[0];
    socket.onopen();
    assert.equal(transport.connected, true);
    socket.onmessage({ data: JSON.stringify({type:'init',state:{i2c:{pca9685:demoState([30,60,90,120])}}}) });
    const observed = transport.state;
    transport.publish([180,180,180,180]);
    assert.equal(transport.state, observed);
    socket.onclose();
    assert.equal(transport.state, null);
    assert.equal(transport.connected, false);
    transport.select('demo');
    assert.equal(socket.closed, true);
    assert.equal(socket.onmessage, null);
    assert.equal(transport.state.i2c.pca9685.frequencyHz, 50);
  } finally {
    transport.select('demo');
    globalThis.location = previousLocation;
    globalThis.WebSocket = previousWebSocket;
  }
});
