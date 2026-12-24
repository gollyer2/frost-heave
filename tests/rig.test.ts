import assert from 'node:assert/strict';
import { test } from 'node:test';
import * as THREE from 'three';
import { limb } from '../src/draw/rig.ts';

/** Shoulder, elbow and hand, a little bent, somewhere in the world. */
function arm() {
  const root = new THREE.Object3D(), up = new THREE.Object3D(), low = new THREE.Object3D(), hand = new THREE.Object3D();
  root.position.set(1, 1.4, -3); root.rotation.set(0.2, 1.1, -0.3); up.quaternion.setFromEuler(new THREE.Euler(0.4, 0.1, 2.2)); low.position.set(0, 0.285, 0); low.quaternion.setFromEuler(new THREE.Euler(0.9, 0.2, 0.1)); hand.position.set(0, 0.255, 0);
  root.add(up); up.add(low); low.add(hand); root.updateMatrixWorld(true); return { root, up, low, hand };
}
const at = (o: THREE.Object3D) => new THREE.Vector3().setFromMatrixPosition(o.matrixWorld);

test('a limb reaches every place that is not too far away, whether it has to open or to fold', () => {
  for (let k = 0; k < 60; k++) {
    const a = arm(), s = at(a.up), far = 0.08 + (k / 59) * 0.45, d = new THREE.Vector3(Math.sin(k * 1.7), Math.cos(k * 2.3), Math.sin(k * 0.9 + 1)).normalize(), to = s.clone().addScaledVector(d, far);
    limb(a.up, a.low, a.hand, to);
    assert.ok(at(a.hand).distanceTo(to) < 1e-3, `off by ${at(a.hand).distanceTo(to).toFixed(3)} m at ${far.toFixed(2)} m`);
  }
});

test('a limb that is too short stretches out straight towards the place', () => {
  const a = arm(), s = at(a.up), to = s.clone().add(new THREE.Vector3(2, 0.3, 0)); limb(a.up, a.low, a.hand, to);
  assert.ok(at(a.hand).distanceTo(s) > 0.535); assert.ok(at(a.hand).sub(s).normalize().dot(to.sub(s).normalize()) > 0.9999);
});
