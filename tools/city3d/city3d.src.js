// Thronn · Agentenstadt in echtem 3D (three.js). Wird gebündelt nach lib/city3d.js (tools/city3d/build.sh).
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const TAU = Math.PI * 2, rnd = (a, b) => a + Math.random() * (b - a);
const M = {}; // Material-Cache
function mat(col, o = {}) {
  const key = col + JSON.stringify(o);
  if (!M[key]) M[key] = new THREE.MeshStandardMaterial(Object.assign({ color: col, roughness: .6, metalness: .1 }, o));
  return M[key];
}
const glow = (col, i = 2) => mat(col, { emissive: col, emissiveIntensity: i, roughness: .4 });
function box(w, h, d, m, x = 0, y = 0, z = 0, sh = true) {
  const o = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); o.position.set(x, y, z);
  o.castShadow = sh; o.receiveShadow = true; return o;
}
function cyl(rt, rb, h, m, seg = 16) { const o = new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, h, seg), m); o.castShadow = true; o.receiveShadow = true; return o; }
function canvasTex(w, h, draw) { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t; }
function sign(text, col, w = 8, h = 1.4) {
  const t = canvasTex(1024, 180, (c, W, H) => { c.fillStyle = 'rgba(0,0,0,0)'; c.fillRect(0, 0, W, H); c.font = '900 120px system-ui,sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.shadowColor = col; c.shadowBlur = 30; c.fillStyle = col; c.fillText(text, W / 2, H / 2); c.shadowBlur = 0; c.fillStyle = '#fff'; c.globalAlpha = .55; c.fillText(text, W / 2, H / 2); });
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: t, transparent: true, depthWrite: false })); return m;
}
function iconSprite(ic, col, size = .7) {
  const t = canvasTex(128, 128, (c) => { c.beginPath(); c.arc(64, 64, 54, 0, TAU); c.fillStyle = 'rgba(6,7,14,.85)'; c.fill(); c.lineWidth = 8; c.strokeStyle = col; c.stroke(); c.font = '64px system-ui'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(ic, 64, 70); });
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, depthTest: true, transparent: true })); s.scale.set(size, size, 1); return s;
}

/* ---------- Figuren: jeder sieht anders aus ---------- */
function makeChar(L, neon, robot) {
  const g = new THREE.Group(), P = {};
  const skin = mat(L.skin, { roughness: .7 }), shirt = mat(L.shirt, { roughness: .8 }), pants = mat(L.pants, { roughness: .8 });
  const hip = (x) => { const p = new THREE.Group(); p.position.set(x, .9, 0); g.add(p); return p; };
  const shoulder = (x) => { const p = new THREE.Group(); p.position.set(x, 1.42, 0); g.add(p); return p; };
  if (robot) {
    const metal = mat(['#aeb6c2', '#c9a15a', '#6f7d91'][L.robo || 0], { metalness: .8, roughness: .3 });
    P.legL = hip(-.13); P.legR = hip(.13);
    [P.legL, P.legR].forEach(l => l.add(box(.16, .9, .18, mat('#3b4250', { metalness: .6 }), 0, -.45, 0)));
    g.add(box(.62, .62, .4, metal, 0, 1.22, 0)); g.add(box(.64, .05, .42, glow(neon, 1.5), 0, 1.05, 0, false));
    const head = L.robo === 1 ? new THREE.Mesh(new THREE.SphereGeometry(.24, 20, 14), metal) : box(.42, .34, .36, metal); head.position.y = 1.78; head.castShadow = true; g.add(head);
    g.add(box(.34, .08, .05, glow('#00e5ff', 3), 0, 1.8, .19, false));
    const ant = cyl(.01, .01, .22, mat('#888')); ant.position.y = 2.05; g.add(ant);
    const tip = new THREE.Mesh(new THREE.SphereGeometry(.04, 8, 6), glow('#39ff88', 3)); tip.position.y = 2.17; g.add(tip);
    P.armL = shoulder(-.38); P.armR = shoulder(.38);
    [P.armL, P.armR].forEach(a => a.add(box(.12, .62, .12, metal, 0, -.3, 0)));
  } else {
    P.legL = hip(-.11); P.legR = hip(.11);
    [P.legL, P.legR].forEach(l => { l.add(box(.17, .86, .19, pants, 0, -.43, 0)); l.add(box(.19, .09, .3, mat('#111'), 0, -.86, .05)); });
    const torso = new THREE.Mesh(new THREE.CapsuleGeometry(.24, .38, 6, 14), shirt); torso.position.y = 1.2; torso.scale.set(1, 1, .72); torso.castShadow = true; g.add(torso);
    g.add(box(.5, .05, .36, glow(neon, 1.2), 0, 1.0, 0, false));
    const neck = cyl(.07, .08, .12, skin); neck.position.y = 1.56; g.add(neck);
    const head = new THREE.Mesh(new THREE.SphereGeometry(.17, 22, 16), skin); head.position.y = 1.74; head.scale.set(.92, 1.05, .95); head.castShadow = true; g.add(head); P.head = head;
    const hairM = mat(L.hair, { roughness: .9 }), H = new THREE.Group(); H.position.y = 1.74; g.add(H);
    const cap = (r, t, m) => { const s = new THREE.Mesh(new THREE.SphereGeometry(r, 22, 12, 0, TAU, 0, t), m); s.castShadow = true; return s; };
    switch (L.style) {
      case 0: { const c = cap(.18, 1.25, hairM); c.position.y = .015; c.rotation.x = -.25; H.add(c); break; }
      case 1: { const c = cap(.185, 1.35, hairM); c.rotation.x = -.2; H.add(c); H.add(box(.36, .42, .1, hairM, 0, -.16, -.12)); break; }
      case 2: { H.add(box(.07, .14, .32, hairM, 0, .2, 0)); const c = cap(.172, .9, mat(L.hair, { roughness: .9, transparent: true, opacity: .55 })); H.add(c); break; }
      case 3: { const c = cap(.18, 1.25, hairM); c.rotation.x = -.2; H.add(c); const b = new THREE.Mesh(new THREE.SphereGeometry(.09, 12, 10), hairM); b.position.set(0, .14, -.14); H.add(b); break; }
      case 4: { const cm = mat(L.cap || '#d4af37', { roughness: .6 }); const c = cap(.185, 1.3, cm); H.add(c); const brim = cyl(.16, .16, .02, cm, 20); brim.scale.set(1, 1, .7); brim.position.set(0, .05, .16); H.add(brim); break; }
      default: break; // Glatze
    }
    const eyeM = mat('#141414');
    [-.06, .06].forEach(x => { const e = new THREE.Mesh(new THREE.SphereGeometry(.022, 8, 6), eyeM); e.position.set(x, 1.76, .15); g.add(e); });
    if (L.acc === 1) [-.06, .06].forEach(x => { const r = new THREE.Mesh(new THREE.TorusGeometry(.04, .008, 6, 16), mat('#d4af37', { metalness: .9, roughness: .2 })); r.position.set(x, 1.76, .165); g.add(r); });
    if (L.acc === 4) g.add(box(.24, .06, .03, mat('#050505', { metalness: .6, roughness: .1 }), 0, 1.765, .17, false));
    if (L.acc === 3) { const b = new THREE.Mesh(new THREE.SphereGeometry(.15, 16, 10, 0, TAU, 1.7, 1.2), hairM); b.position.set(0, 1.74, .02); g.add(b); }
    if (L.acc === 2) { const hs = new THREE.Mesh(new THREE.TorusGeometry(.19, .015, 6, 20, Math.PI), mat('#222')); hs.position.y = 1.76; hs.rotation.y = Math.PI / 2; g.add(hs); g.add(box(.04, .04, .14, glow(neon, 2), .17, 1.68, .1, false)); }
    P.armL = shoulder(-.31); P.armR = shoulder(.31);
    [P.armL, P.armR].forEach(a => { a.add(box(.12, .5, .13, shirt, 0, -.22, 0)); const hnd = new THREE.Mesh(new THREE.SphereGeometry(.065, 10, 8), skin); hnd.position.y = -.52; a.add(hnd); });
  }
  g.userData.P = P;
  g.traverse(o => { if (o.isMesh) o.castShadow = true; });
  return g;
}
function pose(ch, mode, t) {
  const P = ch.userData.P, s = Math.sin(t * 6), f = Math.sin(t * 9);
  let lL = 0, lR = 0, aL = 0, aR = 0, azL = 0, azR = 0, bend = 0;
  if (mode === 'walk') { lL = s * .6; lR = -s * .6; aL = -s * .5; aR = s * .5; }
  else if (mode === 'bench' || mode === 'type') { aL = -1.25 + f * .1; aR = -1.25 - f * .1; }
  else if (mode === 'lift') { aL = -2.7 + s * .15; aR = -2.7 - s * .15; }
  else if (mode === 'pick') { bend = .45; aR = -1.4 + Math.sin(t * 3) * .7; aL = -.9; }
  else if (mode === 'spray') { aR = -1.5 + Math.sin(t * 2) * .2; aL = -.3; azR = Math.sin(t * 2) * .3; }
  else if (mode === 'carry') { aL = -1.1; aR = -1.1; lL = s * .5; lR = -s * .5; }
  else if (mode === 'boss') { aL = -1.35; aR = -1.35; azL = -.9; azR = .9; }
  P.legL.rotation.x = lL; P.legR.rotation.x = lR; P.armL.rotation.x = aL; P.armR.rotation.x = aR; P.armL.rotation.z = azL; P.armR.rotation.z = azR;
  ch.rotation.x = 0; if (ch.userData.body) ch.userData.body.rotation.x = bend;
  ch.userData.bend = bend;
}

/* ---------- Sportwagen mit Bodykit ---------- */
function car(col, glowCol) {
  const g = new THREE.Group(), paint = mat(col, { metalness: .7, roughness: .25 }), black = mat('#0d0d0f', { roughness: .5 }), glass = mat('#0b1220', { metalness: .9, roughness: .05 });
  const ex = (pts, depth, m, z0) => { const s = new THREE.Shape(); pts.forEach((p, i) => i ? s.lineTo(p[0], p[1]) : s.moveTo(p[0], p[1])); const geo = new THREE.ExtrudeGeometry(s, { depth, bevelEnabled: true, bevelSize: .04, bevelThickness: .04, bevelSegments: 2 }); const o = new THREE.Mesh(geo, m); o.position.z = z0; o.castShadow = true; o.receiveShadow = true; return o; };
  g.add(ex([[-2.25, .32], [2.2, .32], [2.32, .55], [1.5, .82], [-2.3, .88]], 1.9, paint, -.95));
  g.add(ex([[1.5, .82], [.52, 1.22], [-.95, 1.27], [-1.95, .92], [-2.3, .88]], 1.62, glass, -.81));
  g.add(box(1.5, .05, 1.5, paint, -.2, 1.27, 0, false));
  [[1.45, 1], [-1.45, 1], [1.45, -1], [-1.45, -1]].forEach(([x, s]) => { g.add(box(1.05, .42, .16, paint, x, .58, s * 1.0)); });
  [1, -1].forEach(s => g.add(box(2.6, .12, .12, black, 0, .3, s * 1.0)));
  g.add(box(.3, .06, 2.15, black, 2.35, .26, 0));
  g.add(box(.08, .38, .08, black, -2.0, 1.05, .6)); g.add(box(.08, .38, .08, black, -2.0, 1.05, -.6));
  g.add(box(.45, .06, 2.1, black, -2.05, 1.25, 0)); g.add(box(.5, .22, .04, black, -2.05, 1.18, 1.05)); g.add(box(.5, .22, .04, black, -2.05, 1.18, -1.05));
  const wheelG = new THREE.CylinderGeometry(.37, .37, .3, 24), rimG = new THREE.CylinderGeometry(.25, .25, .32, 12), rimM = mat('#c9c9d0', { metalness: 1, roughness: .2 });
  [[1.45, 1], [-1.45, 1], [1.45, -1], [-1.45, -1]].forEach(([x, s]) => { const w = new THREE.Mesh(wheelG, black); w.rotation.x = Math.PI / 2; w.position.set(x, .37, s * .98); w.castShadow = true; g.add(w); const r = new THREE.Mesh(rimG, rimM); r.rotation.x = Math.PI / 2; r.position.set(x, .37, s * 1.0); g.add(r); });
  g.add(box(.05, .1, .4, glow('#fff6d0', 3), 2.3, .62, .6, false)); g.add(box(.05, .1, .4, glow('#fff6d0', 3), 2.3, .62, -.6, false));
  g.add(box(.05, .07, 1.5, glow('#ff1a2a', 3), -2.32, .78, 0, false));
  const ug = new THREE.Mesh(new THREE.PlaneGeometry(4.6, 2.2), new THREE.MeshBasicMaterial({ color: glowCol, transparent: true, opacity: .5, blending: THREE.AdditiveBlending, depthWrite: false })); ug.rotation.x = -Math.PI / 2; ug.position.y = .03; g.add(ug);
  return g;
}

/* ---------- Hanfpflanzen (instanziert, viele auf einmal) ---------- */
function hempField(scene, spots, hanging = false) {
  const leafShape = new THREE.Shape(); leafShape.moveTo(0, 0);
  for (let i = 0; i <= 8; i++) { const u = i / 8, w = Math.sin(u * Math.PI) * .045 * (i % 2 ? 1.25 : 1); leafShape.lineTo(u * .36, w); }
  for (let i = 8; i >= 0; i--) { const u = i / 8, w = Math.sin(u * Math.PI) * .045 * (i % 2 ? 1.25 : 1); leafShape.lineTo(u * .36, -w); }
  const leafG = new THREE.ShapeGeometry(leafShape), leafM = new THREE.MeshStandardMaterial({ color: '#3f9d3a', side: THREE.DoubleSide, roughness: .7 });
  const per = 4 * 2 * 7, n = spots.length * per, leaves = new THREE.InstancedMesh(leafG, leafM, n);
  const stems = new THREE.InstancedMesh(new THREE.CylinderGeometry(.018, .03, 1.5, 6), mat('#2f6b2a'), spots.length);
  const buds = new THREE.InstancedMesh(new THREE.SphereGeometry(.06, 8, 6), mat('#b6e08a', { roughness: .9 }), spots.length * 6);
  const pots = hanging ? null : new THREE.InstancedMesh(new THREE.CylinderGeometry(.2, .16, .26, 12), mat('#2b2b2b'), spots.length);
  const d = new THREE.Object3D(), col = new THREE.Color(); let li = 0, bi = 0;
  spots.forEach(([x, z, s = 1], pi) => {
    const sgn = hanging ? -1 : 1, base = hanging ? 3.6 : .26;
    d.position.set(x, base + sgn * .75 * s, z); d.rotation.set(hanging ? Math.PI : 0, 0, 0); d.scale.set(1, s, 1); d.updateMatrix(); stems.setMatrixAt(pi, d.matrix);
    if (pots) { d.position.set(x, .13, z); d.rotation.set(0, 0, 0); d.scale.set(1, 1, 1); d.updateMatrix(); pots.setMatrixAt(pi, d.matrix); }
    const yaw0 = Math.random() * TAU;
    [.35, .65, .95, 1.25].forEach((h, lv) => {
      [0, Math.PI].forEach(side => {
        for (let k = 0; k < 7; k++) {
          const a = (k - 3) * .38, len = (1 - Math.abs(k - 3) * .14) * (1.25 - lv * .18) * s;
          d.position.set(x, base + sgn * h * s, z); d.rotation.set(0, 0, 0); d.rotation.order = 'YZX';
          d.rotation.y = yaw0 + side + lv * .8 + a; d.rotation.z = sgn * (.35 + Math.abs(k - 3) * .08); d.scale.set(len * 1.6, len * 1.6, 1); d.updateMatrix();
          leaves.setMatrixAt(li, d.matrix); col.setHSL(.31 + Math.random() * .03, .5, .32 + Math.random() * .08); leaves.setColorAt(li, col); li++;
        }
      });
    });
    for (let k = 0; k < 6; k++) { d.position.set(x + Math.sin(k * 2.3) * .05, base + sgn * (1.42 + k * .06) * s, z + Math.cos(k * 1.7) * .05); d.rotation.set(0, 0, 0); d.scale.set(1, 1.3, 1); d.updateMatrix(); buds.setMatrixAt(bi++, d.matrix); }
  });
  leaves.castShadow = true; stems.castShadow = true;
  scene.add(leaves, stems, buds); if (pots) scene.add(pots);
  return leaves;
}

/* ---------- Hologramm-Tafel über dem Boss ---------- */
function holoTex(a, neon) {
  const col = a.status === 'fehler' ? '#ff4a3d' : a.status === 'warnung' ? '#f5c542' : neon;
  return canvasTex(256, 176, (c, W, H) => {
    c.fillStyle = 'rgba(0,0,0,0)'; c.fillRect(0, 0, W, H);
    const g = c.createLinearGradient(0, 0, 0, H); g.addColorStop(0, col + '55'); g.addColorStop(1, col + '22'); c.fillStyle = g;
    c.beginPath(); c.roundRect(8, 8, W - 16, H - 16, 18); c.fill(); c.lineWidth = 6; c.strokeStyle = col; c.shadowColor = col; c.shadowBlur = 18; c.stroke(); c.shadowBlur = 0;
    c.font = '64px system-ui'; c.textAlign = 'center'; c.fillText(a.ic, W / 2, 86);
    c.font = '700 24px system-ui'; c.fillStyle = '#fff'; c.fillText(a.n.length > 16 ? a.n.slice(0, 15) + '…' : a.n, W / 2, 130);
    c.font = '600 18px system-ui'; c.fillStyle = col; c.fillText('BERICHT ▸', W / 2, 154);
    c.fillStyle = 'rgba(255,255,255,.08)'; for (let y = 12; y < H; y += 6) c.fillRect(10, y, W - 20, 1);
  });
}

/* ---------- Umgebungen ---------- */
function floorAndWalls(scene, W, D, floorCol, wallCol, neon, wallH = 7) {
  const fl = new THREE.Mesh(new THREE.PlaneGeometry(W, D), mat(floorCol, { roughness: .35, metalness: .25 })); fl.rotation.x = -Math.PI / 2; fl.receiveShadow = true; scene.add(fl);
  const grid = new THREE.GridHelper(Math.max(W, D), Math.max(W, D) / 2, neon, '#000'); grid.material.transparent = true; grid.material.opacity = .08; grid.position.y = .01; scene.add(grid);
  const wm = mat(wallCol, { roughness: .9 });
  scene.add(box(W, wallH, .3, wm, 0, wallH / 2, -D / 2, false));
  scene.add(box(.3, wallH, D, wm, -W / 2, wallH / 2, 0, false));
  scene.add(box(.3, wallH, D, wm, W / 2, wallH / 2, 0, false));
  const strip = glow(neon, 2.5);
  scene.add(box(W, .08, .08, strip, 0, wallH, -D / 2 + .2, false));
  scene.add(box(.08, .08, D, strip, -W / 2 + .2, wallH, 0, false));
  scene.add(box(.08, .08, D, strip, W / 2 - .2, wallH, 0, false));
}
function shelf(scene, x, z, w, ry, items) {
  const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = ry; scene.add(g);
  const frame = mat('#3a3f4a', { metalness: .7, roughness: .4 });
  [-w / 2, w / 2].forEach(px => [-.4, .4].forEach(pz => g.add(box(.08, 3.2, .08, frame, px, 1.6, pz))));
  [.3, 1.2, 2.1, 3.0].forEach(y => g.add(box(w, .06, .9, frame, 0, y, 0)));
  [.3, 1.2, 2.1].forEach(y => { for (let k = 0; k < Math.floor(w / .7); k++) items(g, -w / 2 + .4 + k * .7, y); });
  return g;
}

function buildGarage(scene, neon) {
  const W = 46, D = 32; floorAndWalls(scene, W, D, '#24262c', '#1b1d22', neon);
  // Linien auf dem Boden
  const yl = glow('#ffd200', .4); [-1, 1].forEach(s => scene.add(box(W - 4, .02, .12, yl, 0, .02, s * 1.8, false)));
  // Rolltore hinten
  [-14, 14].forEach(x => { for (let y = .3; y < 6; y += .35) scene.add(box(7, .26, .1, mat('#2e3139', { metalness: .6 }), x, y, -D / 2 + .25, false)); scene.add(box(7.4, .14, .2, glow(neon, 2), x, 6.1, -D / 2 + .3, false)); });
  const s1 = sign('THRONN GARAGE', neon, 12, 2); s1.position.set(-W / 2 + .2, 5.4, -2); s1.rotation.y = Math.PI / 2; scene.add(s1);
  // Hebebühnen mit Autos
  const lift = (x, z, up, col, gc) => { const red = mat('#c21d2a', { metalness: .4 }); [-1.6, 1.6].forEach(dz => { scene.add(box(.35, 3.4, .35, red, x - 1.5, 1.7, z + dz)); }); scene.add(box(.15, .15, 3.6, red, x - 1.5, 3.4, z));
    const c = car(col, gc); c.rotation.y = -Math.PI / 2; c.position.set(x, up ? 1.75 : 0, z); scene.add(c); if (up) { scene.add(box(2.4, .12, 3.2, mat('#555a66', { metalness: .7 }), x, 1.68, z)); } return c; };
  lift(-17, -9, true, '#ff3b5c', '#ff3b5c'); lift(-9.5, -9, false, '#39ff88', '#39ff88');
  // Lackierkabine
  const glass = new THREE.MeshStandardMaterial({ color: '#9fd8ff', transparent: true, opacity: .14, roughness: .05, metalness: .2, depthWrite: false });
  const booth = new THREE.Group(); booth.position.set(11, 0, -9); scene.add(booth);
  booth.add(box(7, 4, .08, glass, 0, 2, -3.5, false)); booth.add(box(.08, 4, 7, glass, -3.5, 2, 0, false)); booth.add(box(.08, 4, 7, glass, 3.5, 2, 0, false));
  booth.add(box(7.2, .2, 7.2, mat('#2e3139', { metalness: .6 }), 0, 4.1, 0)); booth.add(box(6, .06, .4, glow('#e8f4ff', 3), 0, 3.95, -1.5, false)); booth.add(box(6, .06, .4, glow('#e8f4ff', 3), 0, 3.95, 1.5, false));
  const pc = car('#ffffff', '#00e5ff'); pc.rotation.y = -Math.PI / 2; booth.add(pc);
  const s2 = sign('PAINT', '#00e5ff', 3, .7); s2.position.set(0, 3.5, 3.52); booth.add(s2);
  // Prüfstand
  const dyno = car('#2f9bff', '#2f9bff'); dyno.rotation.y = -Math.PI / 2; dyno.position.set(19.5, .15, -9); scene.add(dyno);
  const rollers = []; [-1.45, 1.45].forEach(dz => { const r = cyl(.3, .3, 2.4, glow('#ff9a1f', .8), 20); r.rotation.z = Math.PI / 2; r.position.set(19.5, .12, -9 + dz); scene.add(r); rollers.push(r); });
  const scr = box(2.6, 1.5, .1, glow('#0b1830', .4), 16.4, 1.9, -6.3); scene.add(scr); scr.add(box(2.3, .06, .02, glow('#39ff88', 2), 0, -.2, .06, false)); scene.add(box(.1, 1.2, .1, mat('#333'), 16.4, .6, -6.3));
  // Werkbänke vorne links
  [-19, -14, -9].forEach(x => { scene.add(box(3.4, .9, 1.1, mat('#b31d26', { metalness: .4, roughness: .4 }), x, .45, 9)); scene.add(box(3.6, .08, 1.2, mat('#9aa0aa', { metalness: .9, roughness: .3 }), x, .94, 9)); scene.add(box(1.1, .7, .06, glow('#0b1830', .5), x + .8, 1.4, 9.4)); for (let k = 0; k < 3; k++) scene.add(box(.06, .06, .06, glow('#39ff88', 3), x - 1.4 + k * .1, .7, 8.44, false)); });
  // Reifenwand
  const tg = new THREE.TorusGeometry(.36, .14, 10, 24), tm = mat('#111', { roughness: .85 }), tires = new THREE.InstancedMesh(tg, tm, 40), d = new THREE.Object3D(); let ti = 0;
  for (let c = 0; c < 8; c++) for (let r = 0; r < 5; r++) { d.position.set(-4 + c * .85, .15 + r * .3, D / 2 - 1); d.rotation.set(Math.PI / 2, 0, 0); d.updateMatrix(); tires.setMatrixAt(ti++, d.matrix); }
  tires.castShadow = true; scene.add(tires); scene.add(box(7.6, .06, 1.3, mat('#3a3f4a'), -1.0, 1.7, D / 2 - 1));
  // Teilelager
  shelf(scene, 9, D / 2 - 1.2, 6, 0, (g, x, y) => g.add(box(.5, .4, .6, mat(['#6b5530', '#3a6ea5', '#7a2a2a'][Math.floor(Math.abs(x * 7)) % 3]), x, y + .23, 0)));
  // Analyse-Tisch rund mit Hologramm
  const tbl = cyl(1.6, 1.6, .1, mat('#2a2d35', { metalness: .6, roughness: .3 }), 36); tbl.position.set(17, 1.0, 9); scene.add(tbl); const leg = cyl(.2, .4, 1, mat('#1b1d22')); leg.position.set(17, .5, 9); scene.add(leg);
  const beam = new THREE.Mesh(new THREE.ConeGeometry(1, 2.2, 24, 1, true), new THREE.MeshBasicMaterial({ color: neon, transparent: true, opacity: .16, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide })); beam.position.set(17, 2.2, 9); beam.rotation.x = Math.PI; scene.add(beam);
  const bars = []; for (let k = 0; k < 5; k++) { const b = box(.18, 1, .18, glow(neon, 2), 16.4 + k * .3, 2, 9, false); scene.add(b); bars.push(b); }
  // Geparkte Autos vorne
  const p1 = car('#ffd447', '#ffd447'); p1.position.set(2, 0, 9); p1.rotation.y = .35; scene.add(p1);
  const anim = (t) => { rollers.forEach(r => r.rotation.x = t * 12); bars.forEach((b, k) => { const h = .4 + (Math.sin(t * 2.4 + k) + 1) * .6; b.scale.y = h; b.position.y = 1.1 + h / 2; }); };
  const stations = [
    { x: -15.2, z: -5, ry: Math.PI, type: 'lift', n: 'Hebebühne 1' }, { x: -7.8, z: -5, ry: Math.PI, type: 'bench', n: 'Hebebühne 2' },
    { x: 11, z: -4.8, ry: Math.PI, type: 'spray', n: 'Lackierkabine' }, { x: 16.4, z: -5.2, ry: Math.PI, type: 'type', n: 'Prüfstand' },
    { x: -19, z: 7.6, ry: 0, type: 'bench', n: 'Werkbank' }, { x: -14, z: 7.6, ry: 0, type: 'bench', n: 'Werkbank' }, { x: -9, z: 7.6, ry: 0, type: 'bench', n: 'Werkbank' },
    { x: -1.5, z: 13.6, ry: 0, type: 'lift', n: 'Reifenwand' }, { x: 9, z: 13.6, ry: 0, type: 'carry', n: 'Teilelager' },
    { x: 15.2, z: 7.4, ry: .6, type: 'type', n: 'Analyse-Tisch' }, { x: 18.8, z: 7.4, ry: -.6, type: 'type', n: 'Analyse-Tisch' }, { x: 2, z: 6.6, ry: 0, type: 'bench', n: 'Auto vorne' }];
  return { W, D, aisle: 1, stations, anim, podium: [0, -9] };
}

function buildHemp(scene, neon) {
  const W = 50, D = 34; floorAndWalls(scene, W, D, '#1a1e16', '#151a13', neon);
  const s1 = sign('HANFLAGER', neon, 10, 1.8); s1.position.set(0, 5.6, -D / 2 + .25); scene.add(s1);
  // Zwei Felder, Reihen quer zum Gang
  const spots = [], lights = [];
  const field = (x0, x1) => { for (let x = x0; x <= x1; x += 2.4) { for (let z = -3.4; z >= -15; z -= 1.15) spots.push([x + rnd(-.08, .08), z, rnd(.9, 1.15)]); const lb = box(.25, .1, 12.2, glow('#e9b6ff', 3), x, 4.3, -9.2, false); scene.add(lb); lights.push(lb); scene.add(box(.04, 2.6, .04, mat('#444'), x, 5.6, -9.2, false)); } };
  field(-22, -8); field(8, 22);
  hempField(scene, spots);
  const purple = new THREE.PointLight('#d07cff', 30, 16, 2); purple.position.set(-15, 4, -9); scene.add(purple); const p2 = purple.clone(); p2.position.x = 15; scene.add(p2);
  // Trocknungsraum mit hängenden Pflanzen
  const glass = new THREE.MeshStandardMaterial({ color: '#cfe9c0', transparent: true, opacity: .12, depthWrite: false });
  scene.add(box(12, 3.8, .08, glass, -16, 1.9, 4, false)); scene.add(box(.08, 3.8, 11, glass, -10, 1.9, 9.5, false));
  const lines = []; for (let x = -21; x <= -11; x += 1.7) { scene.add(box(.03, .03, 10, mat('#888'), x, 3.75, 9.5, false)); for (let z = 5.2; z < 14.5; z += 1.3) lines.push([x, z, .6]); }
  hempField(scene, lines, true);
  const s2 = sign('TROCKNUNG', '#b6e08a', 4, .8); s2.position.set(-16, 3.3, 3.95); scene.add(s2);
  // Verpackung mit Förderband
  const belt = box(14, .2, 1.1, mat('#22252b', { metalness: .5 }), 0, .9, 9.6); scene.add(belt); [-6.5, 6.5].forEach(x => scene.add(box(.15, .9, 1, mat('#3a3f4a'), x, .45, 9.6)));
  const parcels = []; for (let k = 0; k < 6; k++) { const p = box(.6, .45, .6, mat('#8a6a3a'), -6 + k * 2.2, 1.23, 9.6); scene.add(p); parcels.push(p); }
  [-4, 0, 4].forEach(x => { scene.add(box(2.6, .9, 1.2, mat('#d9d9d9', { roughness: .5 }), x, .45, 6.6)); scene.add(box(.5, .1, .5, glow('#39ff88', .6), x + .7, .95, 6.6, false)); for (let k = 0; k < 4; k++) { const j = cyl(.1, .1, .22, mat('#4f9a3f', { transparent: true, opacity: .8 })); j.position.set(x - .8 + k * .3, 1.02, 6.5); scene.add(j); } });
  // Lager mit Paletten und Stapler
  for (let x = 12; x <= 22; x += 2.5) for (let z = 11; z <= 15; z += 2) { scene.add(box(1.8, .15, 1.6, mat('#7a6038'), x, .08, z)); for (let k = 0; k < 2 + ((x + z) % 2); k++) scene.add(box(1.6, .6, 1.4, mat(['#8a6a3a', '#6b5530'][k % 2]), x, .45 + k * .62, z)); }
  const fork = new THREE.Group(); scene.add(fork); fork.add(box(1.4, .8, 2.2, mat('#ffb000', { metalness: .3 }), 0, .7, 0)); fork.add(box(1.3, 1.2, .1, glass, 0, 1.7, .3)); [-.5, .5].forEach(x => fork.add(box(.1, 2.6, .1, mat('#333'), x, 1.3, 1.15))); fork.add(box(1, .08, 1.2, mat('#333'), 0, .35, 1.8)); fork.add(box(1, .6, 1, mat('#8a6a3a'), 0, .7, 1.8));
  const anim = (t) => { parcels.forEach((p, k) => { p.position.x = -6.8 + ((t * 1.2 + k * 2.2) % 13.4); }); fork.position.set(17 + Math.sin(t * .35) * 4.5, 0, 8.2); fork.rotation.y = Math.cos(t * .35) > 0 ? Math.PI / 2 : -Math.PI / 2; lights.forEach((l, k) => l.material.emissiveIntensity = 2.6 + Math.sin(t * 3 + k) * .2); };
  const stations = [];
  [-20.8, -18.4, -16, -13.6, -11.2, 9.2, 11.6, 14, 16.4, 18.8].forEach((x, i) => stations.push({ x, z: i % 2 ? -6 : -11, ry: Math.PI / 2, type: 'pick', n: 'Hanffeld' }));
  stations.push({ x: -16, z: 3, ry: 0, type: 'lift', n: 'Trocknung' }, { x: -4, z: 5.4, ry: 0, type: 'bench', n: 'Verpackung' }, { x: 0, z: 5.4, ry: 0, type: 'bench', n: 'Verpackung' }, { x: 4, z: 5.4, ry: 0, type: 'bench', n: 'Verpackung' }, { x: 13, z: 6, ry: 0, type: 'carry', n: 'Lager' });
  return { W, D, aisle: 1, stations, anim, podium: [0, -9], fieldX: true };
}

function buildOffice(scene, neon) {
  const W = 42, D = 30; floorAndWalls(scene, W, D, '#151821', '#10131d', neon, 7.5);
  // Fensterfront mit Skyline
  const sky = canvasTex(1024, 256, (c, w, h) => { const g = c.createLinearGradient(0, 0, 0, h); g.addColorStop(0, '#0b0820'); g.addColorStop(1, '#22104a'); c.fillStyle = g; c.fillRect(0, 0, w, h); for (let i = 0; i < 60; i++) { const x = Math.random() * w, bw = 20 + Math.random() * 40, bh = 60 + Math.random() * 170; c.fillStyle = '#07061a'; c.fillRect(x, h - bh, bw, bh); for (let k = 0; k < 18; k++) { c.fillStyle = ['#00e5ff', '#ff2bd6', '#ffe14d', '#ffffff'][k % 4]; c.globalAlpha = Math.random() * .8; c.fillRect(x + 3 + Math.random() * (bw - 6), h - bh + 6 + Math.random() * (bh - 10), 3, 3); } c.globalAlpha = 1; } });
  const win = new THREE.Mesh(new THREE.PlaneGeometry(W - 2, 5.5), new THREE.MeshBasicMaterial({ map: sky })); win.position.set(0, 3.6, -D / 2 + .2); scene.add(win);
  for (let x = -W / 2 + 1; x <= W / 2 - 1; x += 4) scene.add(box(.12, 5.8, .12, mat('#2a2f3c', { metalness: .8 }), x, 3.6, -D / 2 + .3, false));
  const desk = (x, z, ry) => { const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = ry; scene.add(g);
    g.add(box(1.8, .06, .9, mat('#e8ecf2', { roughness: .3 }), 0, 1.05, 0)); [-.8, .8].forEach(px => g.add(box(.06, 1.05, .8, mat('#2a2f3c', { metalness: .8 }), px, .52, 0)));
    [-.42, .42].forEach(px => { const m = box(.78, .46, .04, mat('#0d0f14'), px, 1.55, -.3); g.add(m); m.add(box(.72, .4, .01, glow(neon === '#ffd447' ? '#1b1606' : '#0b1830', .9), 0, 0, .03, false)); for (let k = 0; k < 4; k++) m.add(box(.2 + Math.random() * .4, .025, .01, glow(neon, 1.6), -.2 + Math.random() * .1, .12 - k * .08, .04, false)); });
    g.add(box(.5, .02, .18, mat('#222'), 0, 1.09, .15)); };
  [[-18, -9], [-14, -9], [-10, -9], [-16, -4.5], [-12, -4.5], [-8, -4.5]].forEach(([x, z]) => desk(x, z, 0));
  // Serverraum
  const glass = new THREE.MeshStandardMaterial({ color: '#9fb8ff', transparent: true, opacity: .12, depthWrite: false });
  scene.add(box(2, 3.6, .08, glass, 9, 1.8, -3.5, false)); scene.add(box(8, 3.6, .08, glass, 16, 1.8, -3.5, false)); scene.add(box(.08, 3.6, 11, glass, 8, 1.8, -9, false)); scene.add(box(2, .15, .1, glow(neon, 2), 11, 3.5, -3.5, false));
  const leds = new THREE.InstancedMesh(new THREE.BoxGeometry(.06, .04, .02), new THREE.MeshBasicMaterial({ color: '#ffffff' }), 6 * 36), d = new THREE.Object3D(), c = new THREE.Color(); let li = 0;
  for (let r = 0; r < 6; r++) { const x = 10 + r * 1.6; scene.add(box(1, 2.6, 1, mat('#14161c', { metalness: .6 }), x, 1.3, -11)); for (let k = 0; k < 36; k++) { d.position.set(x - .3 + (k % 4) * .2, .4 + Math.floor(k / 4) * .24, -10.48); d.updateMatrix(); leds.setMatrixAt(li, d.matrix); leds.setColorAt(li, c.set(Math.random() > .4 ? '#39ff88' : neon)); li++; } }
  scene.add(leds);
  // Besprechungsraum
  scene.add(box(3, 3.2, .08, glass, -17.5, 1.6, 4.5, false)); scene.add(box(5, 3.2, .08, glass, -11.5, 1.6, 4.5, false)); scene.add(box(.08, 3.2, 9, glass, -9, 1.6, 9, false)); scene.add(box(2, .15, .1, glow(neon, 2), -15, 3.1, 4.5, false));
  scene.add(box(6, .08, 2.4, mat('#2a2230', { roughness: .3 }), -14, .95, 9.5)); scene.add(box(1, .9, 1, mat('#1b1d22'), -14, .45, 9.5));
  const big = box(5, 2.6, .1, mat('#0d0f14'), -14, 2.2, 13.8); scene.add(big); big.add(box(4.8, 2.4, .01, glow('#0b1830', .7), 0, 0, .06, false)); const chart = []; for (let k = 0; k < 6; k++) { const b = box(.4, 1, .02, glow(neon, 2), -1.6 + k * .64, -.4, .07, false); big.add(b); chart.push(b); }
  // Lounge mit Pflanzen
  [[-1, 9], [3, 9]].forEach(([x, z]) => { scene.add(box(2.6, .45, 1, mat('#3a2f4a', { roughness: .9 }), x, .3, z)); scene.add(box(2.6, .6, .25, mat('#3a2f4a', { roughness: .9 }), x, .7, z + .45)); });
  [[-4, 12], [6, 12], [-6, -12], [6, -12]].forEach(([x, z]) => { const p = cyl(.35, .28, .6, mat('#2b2b2b')); p.position.set(x, .3, z); scene.add(p); for (let k = 0; k < 7; k++) { const l = new THREE.Mesh(new THREE.SphereGeometry(.35, 10, 8), mat('#1f6b3a')); l.position.set(x + Math.cos(k) * .3, 1 + k * .12, z + Math.sin(k * 2) * .3); l.scale.set(1, .5, 1); scene.add(l); } });
  // Whiteboard
  const wb = box(4, 2, .08, mat('#f4f6f8', { roughness: .2 }), 13, 1.8, 14.6); scene.add(wb); for (let k = 0; k < 5; k++) wb.add(box(1 + Math.random() * 1.6, .04, .01, mat(['#2f9bff', '#ff3b5c', '#111'][k % 3]), -.6 + Math.random() * .4, .6 - k * .3, .05, false));
  [[11, 8], [15, 8], [19, 8]].forEach(([x, z]) => desk(x, z, Math.PI));
  let tick = 0; const anim = (t) => { chart.forEach((b, k) => { const h = .3 + (Math.sin(t * 1.5 + k) + 1) * .6; b.scale.y = h; b.position.y = -1 + h / 2; }); if ((tick++) % 12 === 0) { for (let k = 0; k < 20; k++) { const i = Math.floor(Math.random() * li); leds.setColorAt(i, c.set(Math.random() > .3 ? '#39ff88' : (Math.random() > .5 ? neon : '#111'))); } leds.instanceColor.needsUpdate = true; } };
  const stations = [
    { x: -18, z: -7.9, ry: Math.PI, type: 'type', n: 'Schreibtisch' }, { x: -14, z: -7.9, ry: Math.PI, type: 'type', n: 'Schreibtisch' }, { x: -10, z: -7.9, ry: Math.PI, type: 'type', n: 'Schreibtisch' },
    { x: -16, z: -3.4, ry: Math.PI, type: 'type', n: 'Schreibtisch' }, { x: -12, z: -3.4, ry: Math.PI, type: 'type', n: 'Schreibtisch' }, { x: -8, z: -3.4, ry: Math.PI, type: 'type', n: 'Schreibtisch' },
    { x: 10.5, z: -8.6, ry: Math.PI, type: 'type', n: 'Serverraum' }, { x: 11.5, z: -8.6, ry: Math.PI, type: 'lift', n: 'Serverraum' },
    { x: -15.6, z: 7.4, ry: 0, type: 'type', n: 'Besprechung' }, { x: -14.4, z: 7.4, ry: 0, type: 'type', n: 'Besprechung' },
    { x: 1, z: 6.6, ry: 0, type: 'type', n: 'Lounge' }, { x: 13, z: 13.2, ry: 0, type: 'lift', n: 'Whiteboard' },
    { x: 11, z: 6.9, ry: 0, type: 'type', n: 'Schreibtisch' }, { x: 15, z: 6.9, ry: 0, type: 'type', n: 'Schreibtisch' }, { x: 19, z: 6.9, ry: 0, type: 'type', n: 'Schreibtisch' }];
  return { W, D, aisle: 1, stations, anim, podium: [0, -9] };
}

/* ---------- Hauptfunktion ---------- */
export function open(container, data, api) {
  const neon = data.neon, scene = new THREE.Scene();
  scene.background = new THREE.Color('#05060f'); scene.fog = new THREE.Fog('#05060f', 60, 120);
  const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.6)); renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.4;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  container.appendChild(renderer.domElement);
  const cam = new THREE.PerspectiveCamera(50, 1, .1, 200);
  scene.add(new THREE.HemisphereLight('#c3ccff', '#2a2030', 1.7)); scene.add(new THREE.AmbientLight('#ffffff', .35));
  const sun = new THREE.DirectionalLight('#fff4e0', 2.2); sun.position.set(14, 26, 12); sun.castShadow = true; sun.shadow.mapSize.set(1024, 1024);
  Object.assign(sun.shadow.camera, { left: -30, right: 30, top: 24, bottom: -24, near: 1, far: 70 }); scene.add(sun);
  const nl = new THREE.PointLight(neon, 40, 26, 2); nl.position.set(0, 7, -9); scene.add(nl);

  const env = data.theme === 'shop' ? buildGarage(scene, neon) : data.theme === 'hemp' ? buildHemp(scene, neon) : buildOffice(scene, neon);
  const [px, pz] = env.podium;

  // Boss-Podest
  const pod = new THREE.Group(); pod.position.set(px, 0, pz); scene.add(pod);
  { const base = cyl(3, 3.4, .5, mat('#1d1f28', { metalness: .6, roughness: .3 }), 40); base.position.y = .25; pod.add(base); }
  const col = cyl(1.1, 1.3, 4.6, mat('#262a36', { metalness: .7, roughness: .3 }), 32); col.position.y = 2.8; pod.add(col);
  for (let k = 0; k < 6; k++) { const s = box(.06, 4.4, .06, glow(neon, 2.5), Math.cos(k / 6 * TAU) * 1.2, 2.8, Math.sin(k / 6 * TAU) * 1.2, false); pod.add(s); }
  const top = cyl(2.1, 1.9, .35, mat('#2b2f3c', { metalness: .7, roughness: .25 }), 40); top.position.y = 5.25; pod.add(top);
  const ring = new THREE.Mesh(new THREE.TorusGeometry(2.1, .05, 8, 64), glow(neon, 3)); ring.rotation.x = Math.PI / 2; ring.position.y = 5.43; pod.add(ring);
  const bossD = data.agents.find(a => a.boss);
  const pick = [], chars = [];
  let bossCh = null;
  if (bossD) { bossCh = makeChar(bossD.L, neon, bossD.robot); bossCh.scale.setScalar(1.15); bossCh.position.y = 5.42; bossCh.userData.k = bossD.k; pod.add(bossCh); pose(bossCh, 'boss', 0); pick.push(bossCh); }
  // Hologramme
  const holos = new THREE.Group(); holos.position.set(px, 7.6, pz); scene.add(holos);
  const HA = data.agents, hm = [];
  HA.forEach((a, i) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(1.7, 1.17), new THREE.MeshBasicMaterial({ map: holoTex(a, neon), transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending })); m.userData.k = a.k; m.userData.i = i; holos.add(m); hm.push(m); pick.push(m); });
  const beamM = new THREE.LineBasicMaterial({ color: neon, transparent: true, opacity: .35 });

  // Arbeiter: wechseln zwischen Stationen
  const st = env.stations.map(s => Object.assign({ busy: null }, s));
  const workers = data.agents.filter(a => !a.boss).concat(data.workers);
  const ringSel = new THREE.Mesh(new THREE.TorusGeometry(.55, .04, 8, 40), glow('#ffd447', 3)); ringSel.rotation.x = Math.PI / 2; ringSel.visible = false; scene.add(ringSel);
  workers.forEach((a, i) => {
    const ch = makeChar(a.L, neon, a.robot); ch.userData.k = a.k; scene.add(ch); pick.push(ch);
    const ic = iconSprite(a.ic, neon, .6); ic.position.y = 2.45; ch.add(ic);
    const free = st.filter(s => !s.busy), s0 = free[i % Math.max(1, free.length)] || st[i % st.length];
    ch.position.set(s0.x, 0, s0.z); ch.rotation.y = s0.ry; if (s0) s0.busy = a.k;
    const w = { a, ch, s: s0, path: [], mode: s0.type, t: rnd(4, 12), sp: rnd(1.3, 1.9), carry: null };
    chars.push(w);
  });
  function goNext(w) {
    w.prev = w.s ? w.s.type : null; if (w.s) w.s.busy = null;
    const free = st.filter(s => !s.busy && s !== w.s); const n = free[Math.floor(Math.random() * free.length)] || w.s; n.busy = w.a.k; w.s = n;
    const A = env.aisle, p = w.ch.position;
    if (env.fieldX && Math.abs(p.z - A) > 3) w.path = [[p.x, A], [n.x, A], [n.x, n.z]];
    else w.path = [[p.x, A], [n.x, A], [n.x, n.z]];
    w.mode = 'walk';
  }

  // Kamera + Steuerung
  const ctl = new OrbitControls(cam, renderer.domElement);
  ctl.enableDamping = true; ctl.dampingFactor = .08; ctl.minDistance = 5; ctl.maxDistance = 62; ctl.maxPolarAngle = 1.38; ctl.minPolarAngle = .15;
  ctl.screenSpacePanning = false; ctl.panSpeed = .9; ctl.rotateSpeed = .6;
  ctl.touches = { ONE: THREE.TOUCH.ROTATE, TWO: THREE.TOUCH.DOLLY_PAN };
  { const wide = container.clientWidth > container.clientHeight * 1.2; if (wide) cam.position.set(env.W * .3, 19, env.D * .42 + 9); else cam.position.set(env.W * .42, 28, env.D * .5 + 14); } ctl.target.set(-2, 0, -1); ctl.update();
  const lim = new THREE.Vector3();
  ctl.addEventListener('change', () => { lim.copy(ctl.target); ctl.target.x = THREE.MathUtils.clamp(ctl.target.x, -env.W / 2 + 2, env.W / 2 - 2); ctl.target.z = THREE.MathUtils.clamp(ctl.target.z, -env.D / 2 + 2, env.D / 2 - 2); ctl.target.y = THREE.MathUtils.clamp(ctl.target.y, 0, 8); if (!lim.equals(ctl.target)) cam.position.add(ctl.target.clone().sub(lim)); });
  let focus = null;

  // Antippen
  const ray = new THREE.Raycaster(), ndc = new THREE.Vector2(); let down = null, sel = null;
  const el = renderer.domElement;
  el.addEventListener('pointerdown', e => { down = { x: e.clientX, y: e.clientY, t: performance.now() }; });
  el.addEventListener('pointerup', e => {
    if (!down) return; const dx = e.clientX - down.x, dy = e.clientY - down.y, dt = performance.now() - down.t; down = null;
    if (dx * dx + dy * dy > 81 || dt > 400) return;
    const r = el.getBoundingClientRect(); ndc.set((e.clientX - r.left) / r.width * 2 - 1, -(e.clientY - r.top) / r.height * 2 + 1); ray.setFromCamera(ndc, cam);
    const hit = ray.intersectObjects(pick, true)[0];
    if (!hit) { // Toleranz: nächste Figur im Umkreis von 34 px
      let best = null, bd = 34; const px = e.clientX - r.left, py = e.clientY - r.top, v = new THREE.Vector3();
      chars.forEach(c => { v.copy(c.ch.position); v.y += 1.1; v.project(cam); const d = Math.hypot((v.x + 1) / 2 * r.width - px, (1 - v.y) / 2 * r.height - py); if (v.z < 1 && d < bd) { bd = d; best = c; } });
      if (best) { setSel(best.a.k); api.pick(best.a.k); } return; }
    let o = hit.object; while (o && o.userData.k == null) o = o.parent; if (!o) return;
    setSel(o.userData.k); api.pick(o.userData.k);
  });
  function setSel(k) { sel = k; const w = chars.find(c => c.a.k === k); focus = w ? w.ch : (bossCh && bossD && bossD.k === k ? null : null); if (w) { focus = w.ch; } }

  // Grösse
  const resize = () => { const w = container.clientWidth || 1, h = container.clientHeight || 1; renderer.setSize(w, h, false); renderer.domElement.style.width = '100%'; renderer.domElement.style.height = '100%'; cam.aspect = w / h; cam.fov = w < h ? 68 : 50; cam.updateProjectionMatrix(); };
  resize(); const ro = new ResizeObserver(resize); ro.observe(container);

  // Schleife
  const clock = new THREE.Clock(); let run = true, t = 0, lines = null;
  const tmp = new THREE.Vector3();
  function loop() {
    if (!run) return; requestAnimationFrame(loop);
    if (document.hidden) return;
    const dt = Math.min(.05, clock.getDelta()); t += dt;
    env.anim && env.anim(t);
    chars.forEach(w => {
      const ch = w.ch;
      if (w.mode === 'walk') {
        const [tx, tz] = w.path[0], dx = tx - ch.position.x, dz = tz - ch.position.z, d = Math.hypot(dx, dz);
        if (d < .08) { w.path.shift(); if (!w.path.length) { w.mode = w.s.type; w.t = rnd(6, 13); ch.rotation.y = w.s.ry; } }
        else { const s = Math.min(d, w.sp * dt); ch.position.x += dx / d * s; ch.position.z += dz / d * s; const ry = Math.atan2(dx, dz); let diff = ry - ch.rotation.y; diff = Math.atan2(Math.sin(diff), Math.cos(diff)); ch.rotation.y += diff * Math.min(1, dt * 10); }
        pose(ch, w.prev === 'carry' ? 'carry' : 'walk', t + ch.id);
      } else { w.t -= dt; pose(ch, w.mode === 'carry' ? 'bench' : w.mode, t + ch.id); if (w.t <= 0) goNext(w); }
    });
    if (bossCh) { bossCh.rotation.y = Math.sin(t * .25) * 1.1; }
    holos.children.forEach((m, i) => { const n = holos.children.length, a = t * .18 + i / n * TAU, R = n === 1 ? 0 : 2.6 + n * .12; m.position.set(Math.cos(a) * R, Math.sin(t * 1.3 + i) * .12 + (n > 5 ? (i % 2) * .7 : 0), Math.sin(a) * R); m.lookAt(cam.position.x, holos.position.y + m.position.y, cam.position.z); const on = sel === m.userData.k; m.scale.setScalar(on ? 1.25 : 1); });
    if (lines) { scene.remove(lines); lines.geometry.dispose(); }
    const pts = []; holos.children.forEach(m => { pts.push(new THREE.Vector3(px, 6.4, pz)); tmp.copy(m.position).add(holos.position); pts.push(tmp.clone()); });
    lines = new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(pts), beamM); scene.add(lines);
    const fs = sel && chars.find(c => c.a.k === sel); if (fs) { ringSel.visible = true; ringSel.position.set(fs.ch.position.x, .04, fs.ch.position.z); } else ringSel.visible = false;
    if (focus) { tmp.set(focus.position.x, 1.2, focus.position.z); const delta = tmp.clone().sub(ctl.target).multiplyScalar(.06); ctl.target.add(delta); cam.position.add(delta); if (delta.length() < .01) focus = null; }
    ctl.update(); renderer.render(scene, cam);
  }
  loop();
  return {
    select(k) { setSel(k); },
    dispose() { run = false; ro.disconnect(); ctl.dispose(); scene.traverse(o => { if (o.geometry) o.geometry.dispose(); if (o.material) { (Array.isArray(o.material) ? o.material : [o.material]).forEach(m => { if (m.map) m.map.dispose(); m.dispose(); }); } }); Object.keys(M).forEach(k => delete M[k]); renderer.dispose(); renderer.forceContextLoss && renderer.forceContextLoss(); renderer.domElement.remove(); }
  };
}

/* =====================================================================
   Agentenstadt aussen: realistische 3D-Stadt (Strassen, Fassaden, Bäume,
   Laternen, Autos, Fussgänger). Jedes Viertel = ein Häuserblock mit Hauptsitz.
   ===================================================================== */
const SC = { ok: '#3ecf6e', neu: '#8fa3b0', warnung: '#f5c542', fehler: '#ff4a3d' };
const FT = {};
function facadeTex(base, seed, style) {
  const fk = base + '|' + (seed % 9) + '|' + style; if (FT[fk]) return FT[fk]; seed = seed % 9 + 1;
  let s = seed * 9301 + 49297; const r = () => ((s = (s * 9301 + 49297) % 233280) / 233280);
  const make = (lit) => canvasTex(256, 512, (c, W, H) => {
    if (!lit) { const g = c.createLinearGradient(0, 0, 0, H); g.addColorStop(0, base); g.addColorStop(1, shade(base, .78)); c.fillStyle = g; c.fillRect(0, 0, W, H); }
    else { c.fillStyle = '#000'; c.fillRect(0, 0, W, H); }
    const cols = style === 'glass' ? 6 : 4, rows = style === 'glass' ? 16 : 10, mx = style === 'glass' ? 4 : 18, my = style === 'glass' ? 4 : 15;
    const cw = W / cols, rh = H / rows; s = seed * 9301 + 49297;
    for (let y = 0; y < rows; y++) for (let x = 0; x < cols; x++) {
      const on = r() < (style === 'glass' ? .2 : .26), tone = r();
      const X = x * cw + mx, Y = y * rh + my, w = cw - mx * 2, h = rh - my * 2;
      if (lit) { if (on) { c.fillStyle = tone < .5 ? '#ffd9a0' : tone < .8 ? '#fff1cf' : '#cfe3ff'; c.globalAlpha = .55 + tone * .45; c.fillRect(X, Y, w, h); c.globalAlpha = 1; } }
      else {
        const g = c.createLinearGradient(X, Y, X + w, Y + h); g.addColorStop(0, on ? '#8a7454' : '#3a4a5c'); g.addColorStop(1, on ? '#5a4a34' : '#1c2733');
        c.fillStyle = g; c.fillRect(X, Y, w, h);
        if (style !== 'glass') { c.fillStyle = 'rgba(255,255,255,.08)'; c.fillRect(X, Y, w, 2); c.fillStyle = 'rgba(0,0,0,.35)'; c.fillRect(X - 2, Y + h, w + 4, 3); }
      }
    }
    if (!lit && style === 'glass') { c.fillStyle = 'rgba(255,255,255,.05)'; for (let x = 0; x <= cols; x++) c.fillRect(x * cw - 1, 0, 2, H); }
  });
  return (FT[fk] = { map: make(false), em: make(true) });
}
function shade(hex, f) { const c = new THREE.Color(hex); c.multiplyScalar(f); return '#' + c.getHexString(); }
function tower(w, h, d, base, seed, style) {
  const T = facadeTex(base, seed, style), mats = [];
  const side = (rx, ry) => { const m = T.map.clone(), e = T.em.clone(); [m, e].forEach(t => { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(rx, ry); t.needsUpdate = true; });
    return new THREE.MeshStandardMaterial({ map: m, emissiveMap: e, emissive: '#ffcf8a', emissiveIntensity: .6, roughness: style === 'glass' ? .25 : .85, metalness: style === 'glass' ? .55 : .05 }); };
  const sx = Math.max(1, Math.round(w / 4)), sz = Math.max(1, Math.round(d / 4)), sy = Math.max(1, Math.round(h / (style === 'glass' ? 8 : 6)));
  const roof = mat('#2a2c30', { roughness: .9 });
  const o = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), [side(sz, sy), side(sz, sy), roof, roof, side(sx, sy), side(sx, sy)]);
  o.position.y = h / 2; o.castShadow = true; o.receiveShadow = true; return o;
}
function textPlate(text, col) {
  const t = canvasTex(1024, 200, (c, W, H) => { c.fillStyle = 'rgba(12,13,16,.92)'; c.fillRect(0, 0, W, H); c.fillStyle = col; c.fillRect(0, H - 14, W, 14);
    c.font = '800 112px system-ui,Segoe UI,sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillStyle = '#f2f2f2'; c.fillText(text.toUpperCase(), W / 2, H / 2 - 6); });
  return new THREE.Mesh(new THREE.PlaneGeometry(5.2, 1), new THREE.MeshStandardMaterial({ map: t, emissiveMap: t, emissive: '#ffffff', emissiveIntensity: .35, roughness: .6 }));
}
function skyDome() {
  const t = canvasTex(16, 512, (c, W, H) => { const g = c.createLinearGradient(0, 0, 0, H); g.addColorStop(0, '#0e1a33'); g.addColorStop(.42, '#2c3e66'); g.addColorStop(.62, '#8a6a7a'); g.addColorStop(.72, '#e39a62'); g.addColorStop(.8, '#3a3340'); g.addColorStop(1, '#1a1a20'); c.fillStyle = g; c.fillRect(0, 0, W, H); });
  return new THREE.Mesh(new THREE.SphereGeometry(400, 32, 16), new THREE.MeshBasicMaterial({ map: t, side: THREE.BackSide, fog: false, depthWrite: false }));
}
function roadTex(horizontal) {
  const t = canvasTex(64, 512, (c, W, H) => { c.fillStyle = '#2b2d31'; c.fillRect(0, 0, W, H);
    for (let i = 0; i < 600; i++) { c.fillStyle = `rgba(255,255,255,${Math.random() * .04})`; c.fillRect(Math.random() * W, Math.random() * H, 2, 2); }
    c.fillStyle = '#e8e2c8'; for (let y = 10; y < H; y += 64) c.fillRect(W / 2 - 1.5, y, 3, 30); c.fillStyle = '#cfcfcf'; c.fillRect(3, 0, 2, H); c.fillRect(W - 5, 0, 2, H); });
  t.wrapS = t.wrapT = THREE.RepeatWrapping; return t;
}

export function openCity(container, data, api) {
  const scene = new THREE.Scene();
  scene.fog = new THREE.Fog('#3b3442', 140, 300); scene.add(skyDome());
  const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5)); renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.25;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  container.appendChild(renderer.domElement);
  const cam = new THREE.PerspectiveCamera(40, 1, .5, 900);
  scene.add(new THREE.HemisphereLight('#c4cff0', '#4a3f34', 1.6));
  const sun = new THREE.DirectionalLight('#ffbf86', 2.4); sun.position.set(85, 50, 25); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -.0004;
  Object.assign(sun.shadow.camera, { left: -60, right: 60, top: 60, bottom: -60, near: 10, far: 220 }); scene.add(sun);
  const fill = new THREE.DirectionalLight('#9fb4ff', .7); fill.position.set(-40, 50, 80); scene.add(fill);

  // Boden, Strassen, Trottoirs
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(2400, 2400), mat('#262628', { roughness: 1 })); ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; scene.add(ground);
  const R = [-60, -36, -12, 12, 36, 60], RW = 7, L = 150;
  R.forEach(p => {
    [true, false].forEach(h => { const tx = roadTex(); tx.repeat.set(1, L / 12); const m = new THREE.Mesh(new THREE.PlaneGeometry(RW, L), new THREE.MeshStandardMaterial({ map: tx, roughness: .85 }));
      m.rotation.x = -Math.PI / 2; if (h) { m.rotation.z = Math.PI / 2; m.position.set(0, .02, p); } else m.position.set(p, .021, 0); m.receiveShadow = true; scene.add(m); });
  });
  const blocks = []; [-24, 0, 24].forEach(x => [-24, 0, 24].forEach(z => blocks.push([x, z])));
  const curb = mat('#8a8780', { roughness: .95 }), grass = mat('#36502c', { roughness: 1 });
  blocks.forEach(([x, z]) => { const s = box(24 - RW, .25, 24 - RW, curb, x, .125, z, false); scene.add(s); });

  // Viertel → Block
  const POS = { lumeno: [-24, 0], trading: [24, -24], nova: [-24, 24], clip: [24, 24], drop: [24, 0], kontrolle: [0, 0] };
  const STY = { lumeno: ['#a35a48', 'brick', 13], trading: ['#7d8ea3', 'glass', 24], nova: ['#6a7088', 'glass', 27], clip: ['#9a8668', 'brick', 8], drop: ['#8a8f84', 'concrete', 11], kontrolle: ['#5c6478', 'glass', 32] };
  const pick = [], heads = {}, beacons = [], seedR = (n) => { let s = n; return () => ((s = (s * 16807) % 2147483647) / 2147483647); };
  data.districts.forEach((d, di) => {
    const [bx, bz] = POS[d.id] || [0, 0], [col, style, h] = STY[d.id] || ['#555', 'concrete', 14];
    const g = new THREE.Group(); g.position.set(bx, .25, bz); g.userData.dist = d.id; scene.add(g);
    const W = d.id === 'clip' ? 12 : d.id === 'kontrolle' ? 8 : 8, D = d.id === 'clip' ? 9 : 8;
    const hq = tower(W, h, D, col, di * 7 + 3, style); hq.position.x = -1.5; hq.position.z = -1.5; g.add(hq);
    // Dachkante + Akzentband in Viertel-Farbe (dezent)
    g.add(box(W + .3, .5, D + .3, mat('#1c1d21', { roughness: .7 }), -1.5, h + .25, -1.5));
    g.add(box(W + .32, .18, D + .32, mat(d.accent, { emissive: d.accent, emissiveIntensity: .55, roughness: .5 }), -1.5, h - .3, -1.5, false));
    // Dachaufbauten
    const rr = seedR(di * 13 + 5);
    for (let k = 0; k < 3; k++) g.add(box(1 + rr() * 1.5, .9, 1 + rr(), mat('#5b5e63', { roughness: .8 }), -1.5 + (rr() - .5) * (W - 3), h + .9, -1.5 + (rr() - .5) * (D - 3)));
    // Statuslampe
    const bc = new THREE.Mesh(new THREE.SphereGeometry(.45, 16, 12), new THREE.MeshStandardMaterial({ color: SC[d.status] || SC.neu, emissive: SC[d.status] || SC.neu, emissiveIntensity: 2 }));
    bc.position.set(-1.5, h + 1.8, -1.5); g.add(bc); beacons.push(bc); g.add(box(.08, 1.2, .08, mat('#777'), -1.5, h + 1, -1.5, false));
    // Schild über dem Eingang (zur Kamera)
    const pl = textPlate(d.name, d.accent); pl.position.set(-1.5, 3.6, -1.5 + D / 2 + .06); g.add(pl);
    const pl2 = textPlate(d.name, d.accent); pl2.position.set(-1.5 + W / 2 + .06, 3.6, -1.5); pl2.rotation.y = Math.PI / 2; g.add(pl2);
    // Eingang
    g.add(box(3, 2.6, .3, mat('#0d1117', { metalness: .6, roughness: .2 }), -1.5, 1.3, -1.5 + D / 2 + .05, false));
    // Nebengebäude
    const sat = [[6.5, 6.5], [6.5, -6], [-7, 6.5]];
    sat.forEach(([sx, sz], k) => { const hh = 4 + rr() * (h * .4), ww = 3.6 + rr() * 1.4; const b = tower(ww, hh, ww, ['#7d766c', '#6d5a4d', '#5a6470', '#857b6a'][(k + di) % 4], di * 31 + k, k === 1 ? 'glass' : 'brick'); b.position.set(sx, 0, sz); g.add(b); });
    g.traverse(o => { if (o.isMesh) { o.userData.dist = d.id; pick.push(o); } });
    heads[d.id] = new THREE.Vector3(bx - 1.5, h + 4.5, bz - 1.5);
  });
  // Leere Blöcke: Park und Plätze
  [[-24, -24], [0, -24], [0, 24]].forEach(([x, z], k) => {
    if (k === 0) { scene.add(box(15, .3, 15, grass, x, .3, z, false)); const pond = new THREE.Mesh(new THREE.CircleGeometry(3.6, 32), mat('#2c4a63', { metalness: .4, roughness: .15 })); pond.rotation.x = -Math.PI / 2; pond.position.set(x + 2, .47, z + 2); scene.add(pond); }
    else { const rr = seedR(77 + k); for (let i = 0; i < 4; i++) { const hh = 6 + rr() * 14; const b = tower(5, hh, 5, ['#6f6a62', '#5b6168', '#7a6c5c', '#646a5e'][i], 300 + k * 10 + i, i % 2 ? 'glass' : 'brick'); b.position.set(x + (i % 2 ? 4 : -4), .25, z + (i < 2 ? -4 : 4)); scene.add(b); } }
  });

  // Äussere Blocks: die Stadt geht weiter
  { const rr = seedR(4242), cols = ['#7d766c', '#6d5a4d', '#5a6470', '#857b6a', '#6a6e74', '#8a7d6b'];
    [-48, -24, 0, 24, 48].forEach(x => [-48, -24, 0, 24, 48].forEach(z => { if (Math.max(Math.abs(x), Math.abs(z)) < 48) return;
      scene.add(box(24 - RW, .25, 24 - RW, curb, x, .125, z, false));
      for (let i = 0; i < 4; i++) { const hh = 5 + rr() * 16, ww = 5 + rr() * 2; const b = tower(ww, hh, ww, cols[(i + Math.abs(x + z)) % 6], i + 2, rr() < .4 ? 'glass' : 'brick'); b.position.set(x + (i % 2 ? 4.2 : -4.2), .25, z + (i < 2 ? -4.2 : 4.2)); scene.add(b); } })); }
  // Bäume (instanziert) und Laternen
  const treeSpots = [];
  blocks.forEach(([x, z]) => { for (let i = -1; i <= 1; i += 2) for (let t = -7; t <= 7; t += 7) { treeSpots.push([x + t, z + i * 8.1]); treeSpots.push([x + i * 8.1, z + t]); } });
  for (let i = 0; i < 14; i++) treeSpots.push([-24 + (Math.random() - .5) * 12, -24 + (Math.random() - .5) * 12]);
  const trunks = new THREE.InstancedMesh(new THREE.CylinderGeometry(.14, .2, 2.2, 6), mat('#4a3626'), treeSpots.length);
  const crowns = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1.25, 1), new THREE.MeshStandardMaterial({ roughness: .95, flatShading: true }), treeSpots.length * 2);
  const o3 = new THREE.Object3D(), tc = new THREE.Color();
  treeSpots.forEach(([x, z], i) => { const s = .8 + Math.random() * .5; o3.position.set(x, 1.35, z); o3.scale.set(1, s, 1); o3.rotation.set(0, 0, 0); o3.updateMatrix(); trunks.setMatrixAt(i, o3.matrix);
    for (let k = 0; k < 2; k++) { o3.position.set(x + (k ? .4 : -.2), 2.6 * s + k * .8, z + (k ? -.3 : .2)); o3.scale.setScalar(s * (k ? .8 : 1.05)); o3.rotation.set(Math.random(), Math.random(), 0); o3.updateMatrix(); crowns.setMatrixAt(i * 2 + k, o3.matrix); tc.setHSL(.24 + Math.random() * .06, .38, .2 + Math.random() * .08); crowns.setColorAt(i * 2 + k, tc); } });
  trunks.castShadow = crowns.castShadow = true; scene.add(trunks, crowns);
  const lampM = mat('#2b2d30', { metalness: .6, roughness: .4 }), bulbM = new THREE.MeshStandardMaterial({ color: '#fff0c8', emissive: '#ffd89a', emissiveIntensity: 3 });
  R.slice(1, 3).forEach(p => [-30, -18, -6, 6, 18, 30].forEach(q => { [[p + 4.2, q], [q, p + 4.2]].forEach(([x, z]) => { scene.add(box(.14, 5, .14, lampM, x, 2.5, z, false)); scene.add(box(1.2, .1, .14, lampM, x - .55, 5, z, false)); const b = new THREE.Mesh(new THREE.SphereGeometry(.2, 10, 8), bulbM); b.position.set(x - 1.1, 4.85, z); scene.add(b); }); }));
  const lp = [[12, 12], [-12, -12], [12, -12], [-12, 12]]; lp.forEach(([x, z]) => { const l = new THREE.PointLight('#ffd08a', 30, 18, 2); l.position.set(x + 3, 4.5, z + 3); scene.add(l); });

  // Autos auf den Strassen
  const cars = []; const CC = ['#c9ccd1', '#1d1f24', '#7a1d22', '#2d4a73', '#e8e8e8', '#3d3f44', '#8a7a5c'];
  for (let i = 0; i < 12; i++) { const c = car(CC[i % CC.length], '#000000'); c.scale.setScalar(.75); c.traverse(o => { if (o.material && o.material.blending === THREE.AdditiveBlending) o.visible = false; });
    const lane = R[1 + (i % 2)], horiz = i % 4 < 2, dir = i % 3 ? 1 : -1; scene.add(c); cars.push({ c, lane: lane + dir * 1.7, horiz, dir, p: (Math.random() - .5) * 80, sp: 5 + Math.random() * 4 }); }

  // Fussgänger (die Bewohner der Viertel)
  const chars = [];
  (data.people || []).forEach((p, i) => {
    const [bx, bz] = POS[p.d] || [0, 0], ch = makeChar(p.L, '#3a3c42', false); ch.scale.setScalar(1.15); ch.userData.k = 'p' + i; scene.add(ch);
    const r = 9.6, loop = [[bx - r, bz - r], [bx + r, bz - r], [bx + r, bz + r], [bx - r, bz + r]]; let k = i % 4;
    if (p.d === 'kontrolle') loop.forEach(q => { q[0] = bx + (q[0] - bx) * .95; });
    ch.position.set(loop[k][0] + (Math.random() - .5) * 6, .25, loop[k][1]);
    chars.push({ ch, loop, k: (k + 1) % 4, sp: 1.1 + Math.random() * .6, wait: Math.random() * 4, i });
    ch.traverse(o => { if (o.isMesh) { o.userData.person = i; pick.push(o); } });
  });

  // Kamera
  const ctl = new OrbitControls(cam, renderer.domElement);
  ctl.enableDamping = true; ctl.dampingFactor = .08; ctl.minDistance = 25; ctl.maxDistance = 170; ctl.maxPolarAngle = 1.25; ctl.minPolarAngle = .35; ctl.rotateSpeed = .55;
  ctl.touches = { ONE: THREE.TOUCH.ROTATE, TWO: THREE.TOUCH.DOLLY_PAN };
  ctl.target.set(7, 0, 7);
  const resize = () => { const w = container.clientWidth || 1, h = container.clientHeight || 1; renderer.setSize(w, h, false); renderer.domElement.style.width = '100%'; renderer.domElement.style.height = '100%'; cam.aspect = w / h; cam.fov = w < h ? 58 : 38; cam.updateProjectionMatrix(); };
  resize(); const ro = new ResizeObserver(resize); ro.observe(container);
  { const port = container.clientWidth < container.clientHeight, dist = port ? 190 : 150; const dir = new THREE.Vector3(1, .9, 1).normalize(); cam.position.copy(dir.multiplyScalar(dist)).add(ctl.target); ctl.update(); }
  ctl.addEventListener('change', () => { ctl.target.x = THREE.MathUtils.clamp(ctl.target.x, -45, 45); ctl.target.z = THREE.MathUtils.clamp(ctl.target.z, -45, 45); ctl.target.y = THREE.MathUtils.clamp(ctl.target.y, 0, 20); });

  // Antippen: Figur (mit Toleranz) oder Häuserblock
  const ray = new THREE.Raycaster(), ndc = new THREE.Vector2(), tmp = new THREE.Vector3(); let down = null;
  const el = renderer.domElement;
  el.addEventListener('pointerdown', e => { down = { x: e.clientX, y: e.clientY, t: performance.now() }; });
  el.addEventListener('pointerup', e => {
    if (!down) return; const dx = e.clientX - down.x, dy = e.clientY - down.y, dt = performance.now() - down.t; down = null;
    if (dx * dx + dy * dy > 81 || dt > 450) return;
    const r = el.getBoundingClientRect(), px = e.clientX - r.left, py = e.clientY - r.top;
    let best = null, bd = 28; chars.forEach(c => { tmp.copy(c.ch.position); tmp.y += 1.2; tmp.project(cam); const sx = (tmp.x + 1) / 2 * r.width, sy = (1 - tmp.y) / 2 * r.height, d = Math.hypot(sx - px, sy - py); if (tmp.z < 1 && d < bd) { bd = d; best = c; } });
    if (best) { api.person(best.i); return; }
    ndc.set(px / r.width * 2 - 1, -py / r.height * 2 + 1); ray.setFromCamera(ndc, cam);
    const hit = ray.intersectObjects(pick, false)[0]; if (!hit) { api.empty && api.empty(); return; }
    if (hit.object.userData.person != null) { api.person(hit.object.userData.person); return; }
    if (hit.object.userData.dist) api.enter(hit.object.userData.dist);
  });

  // Schleife
  const clock = new THREE.Clock(); let run = true, t = 0, fr = 0;
  function loop() {
    if (!run) return; requestAnimationFrame(loop); if (document.hidden) return;
    const dt = Math.min(.05, clock.getDelta()); t += dt; fr++;
    cars.forEach(v => { v.p += v.sp * v.dir * dt; if (v.p > 42) v.p = -42; if (v.p < -42) v.p = 42;
      if (v.horiz) { v.c.position.set(v.p, .06, v.lane); v.c.rotation.y = v.dir > 0 ? 0 : Math.PI; } else { v.c.position.set(v.lane, .06, v.p); v.c.rotation.y = v.dir > 0 ? -Math.PI / 2 : Math.PI / 2; } });
    chars.forEach(w => { const ch = w.ch; if (w.wait > 0) { w.wait -= dt; pose(ch, 'idle', t); return; }
      const [tx, tz] = w.loop[w.k], dx = tx - ch.position.x, dz = tz - ch.position.z, d = Math.hypot(dx, dz);
      if (d < .2) { w.k = (w.k + 1) % 4; if (Math.random() < .35) w.wait = 1 + Math.random() * 3; return; }
      const s = Math.min(d, w.sp * dt); ch.position.x += dx / d * s; ch.position.z += dz / d * s; ch.rotation.y = Math.atan2(dx, dz); pose(ch, 'walk', t + w.i); });
    beacons.forEach((b, i) => { b.material.emissiveIntensity = 1.2 + Math.sin(t * 3 + i) * .8; });
    ctl.update(); renderer.render(scene, cam);
    if (fr % 2 === 0 && api.labels) { const r = el.getBoundingClientRect(), out = [];
      Object.entries(heads).forEach(([id, v]) => { tmp.copy(v).project(cam); out.push({ id, x: (tmp.x + 1) / 2 * 100, y: (1 - tmp.y) / 2 * 100, vis: tmp.z < 1 && Math.abs(tmp.x) < 1.1 && Math.abs(tmp.y) < 1.1 }); });
      api.labels(out); }
  }
  loop();
  return {
    status(id, s) { const i = data.districts.findIndex(d => d.id === id); if (i >= 0 && beacons[i]) { beacons[i].material.color.set(SC[s] || SC.neu); beacons[i].material.emissive.set(SC[s] || SC.neu); } },
    dispose() { run = false; ro.disconnect(); ctl.dispose(); scene.traverse(o => { if (o.geometry) o.geometry.dispose(); if (o.material) { (Array.isArray(o.material) ? o.material : [o.material]).forEach(m => { if (m.map) m.map.dispose(); if (m.emissiveMap) m.emissiveMap.dispose(); m.dispose(); }); } }); Object.keys(M).forEach(k => delete M[k]); Object.keys(FT).forEach(k => delete FT[k]); renderer.dispose(); renderer.forceContextLoss && renderer.forceContextLoss(); renderer.domElement.remove(); }
  };
}
