// Background city of the talk deck (inlined into slides/SENG331_RideSharing.html by tools/make_deck.py).
//
// One unit-square city at dusk with the cars of replication 0 (nearest dispatch). Every car moves
// exactly as the recorded event log says (the arrays of ridesim.replay.replay_data): it leaves when
// the log says, arrives at the logged event time, and is free, driving to a pickup or carrying a
// rider when the log says so. The model's travel time comes from the straight-line distance; the
// route is drawn along the street grid (an L-shaped street route) only for readability.
//
// The street grid, the lot layout and the window shader are adapted from src/ridesim/replay3d.py
// (branch feat/alparslan-T5.5-review-fixes, PR #29), so the deck and the 3D replay show the same city.
//
// API for the deck script: window.CITY = { shot(name, instant), setMotion(on), stats(), still(name) }.
(function () {
"use strict";
const DATA = JSON.parse(document.getElementById("city-data").textContent);
const canvas = document.getElementById("city");
const params = new URLSearchParams(location.search);
const STILL = params.has("still");
if (!window.THREE || !canvas) return;
let renderer;
try {
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance",
                                       preserveDrawingBuffer: STILL });
} catch (e) { document.documentElement.classList.add("no-webgl"); return; }

const P = DATA.policies[0];
const H = DATA.horizon;
const CITY = 100, CAR = 0.95;
const T_REQ = 0, X = 1, Y = 2, PAT = 3, T_ASG = 4, T_ABN = 5, T_PCK = 6;
const COL = { free: 0x8a93a8, pickup: 0xffb000, trip: 0xf2efe8, wait: 0xff5a4f };
let DPR = Math.min(window.devicePixelRatio || 1, 1.5);
renderer.setPixelRatio(DPR);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;

const scene = new THREE.Scene();
const FOG = 0x15142a;
scene.fog = new THREE.FogExp2(FOG, 0.0048);
const camera = new THREE.PerspectiveCamera(34, 16 / 9, 0.5, 2400);

// ---- dusk sky: a gradient dome, warm at the horizon, deep blue above --------------------------
const sky = new THREE.Mesh(new THREE.SphereGeometry(1200, 32, 16), new THREE.ShaderMaterial({
  side: 1 /* BackSide (not exported by the bundle) */, depthWrite: false, fog: false,
  uniforms: {},
  vertexShader: "varying vec3 vP; void main(){ vP = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }",
  fragmentShader: `varying vec3 vP;
    void main(){
      float h = vP.y;
      vec3 top = vec3(0.045, 0.060, 0.150);
      vec3 mid = vec3(0.150, 0.120, 0.250);
      vec3 hor = vec3(0.640, 0.300, 0.220);
      float sunSide = smoothstep(-0.2, 1.0, dot(normalize(vP.xz + 1e-4), normalize(vec2(0.5, -1.0))));
      vec3 fogc = vec3(0.070, 0.066, 0.130);              // the fog colour as it reaches the screen
      vec3 c = mix(hor * (0.45 + 0.55 * sunSide), mid, smoothstep(0.03, 0.24, h));
      c = mix(c, top, smoothstep(0.24, 0.75, h));
      c = mix(fogc, c, smoothstep(0.0, 0.05, h));
      gl_FragColor = vec4(c, 1.0);
    }`,
}));
scene.add(sky);

scene.add(new THREE.HemisphereLight(0x5a6a9a, 0x120d10, 0.85));
const dusk = new THREE.DirectionalLight(0xff9b6a, 0.55);
dusk.position.set(160, 60, -260);
scene.add(dusk);
const moon = new THREE.DirectionalLight(0x9fb4ff, 0.5);
moon.position.set(90, 160, 120);
scene.add(moon);

function rng(seed) { return () => { seed |= 0; seed = (seed + 0x6D2B79F5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

// ---- ground: asphalt, blocks with kerbs, lane markings (from replay3d.py) -------------------------
const ST = 0.024, MAJOR = 0.034;
function streetWidth(k) { return k % 5 === 0 ? MAJOR : ST; }
function groundTexture() {
  const N = 2048, c = document.createElement("canvas");
  c.width = c.height = N;
  const g = c.getContext("2d");
  g.fillStyle = "#262c3c"; g.fillRect(0, 0, N, N);                    // streets
  const r = rng(7);
  for (let i = 0; i < 9000; i++) { g.fillStyle = `rgba(255,255,255,${0.01 + 0.015 * r()})`; g.fillRect(r() * N, r() * N, 1.5, 1.5); }
  for (let i = 0; i < 10; i++) for (let j = 0; j < 10; j++) {
    const x0 = i / 10 + streetWidth(i) / 2, x1 = (i + 1) / 10 - streetWidth(i + 1) / 2;
    const y0 = j / 10 + streetWidth(j) / 2, y1 = (j + 1) / 10 - streetWidth(j + 1) / 2;
    g.fillStyle = "#3a4152"; g.fillRect(x0 * N, (1 - y1) * N, (x1 - x0) * N, (y1 - y0) * N);   // kerb
    g.fillStyle = "#10131b"; g.fillRect(x0 * N + 6, (1 - y1) * N + 6, (x1 - x0) * N - 12, (y1 - y0) * N - 12);
  }
  for (let k = 0; k <= 10; k++) {
    const v = k / 10, major = k % 5 === 0;
    g.strokeStyle = major ? "rgba(255,176,0,0.4)" : "rgba(220,226,235,0.22)";
    g.lineWidth = major ? 3 : 2;
    g.setLineDash(major ? [] : [14, 16]);
    g.beginPath(); g.moveTo(v * N, 0); g.lineTo(v * N, N); g.moveTo(0, (1 - v) * N); g.lineTo(N, (1 - v) * N); g.stroke();
  }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  return t;
}
const groundTex = groundTexture();
const ground = new THREE.Mesh(new THREE.PlaneGeometry(CITY, CITY),
  new THREE.MeshStandardMaterial({ map: groundTex, emissiveMap: groundTex, emissive: 0xffffff, emissiveIntensity: 0.3,
                                   roughness: 0.9, metalness: 0 }));
ground.rotation.x = -Math.PI / 2;
scene.add(ground);
const outer = new THREE.Mesh(new THREE.PlaneGeometry(1600, 1600), new THREE.MeshStandardMaterial({ color: 0x0b0e15, roughness: 1 }));
outer.rotation.x = -Math.PI / 2; outer.position.y = -0.04;
scene.add(outer);

// Lots: the service zone (10 x 10 blocks) plus a ring of darker blocks outside it, so the zone is part of a city.
function lotsIn(i0, i1, seed, outside) {
  const r = rng(seed), lots = [];
  for (let i = i0; i < i1; i++) for (let j = i0; j < i1; j++) {
    const inside = i >= 0 && i < 10 && j >= 0 && j < 10;
    if (inside === outside) continue;
    const x0 = i / 10 + streetWidth(i) / 2 + 0.006, x1 = (i + 1) / 10 - streetWidth(i + 1) / 2 - 0.006;
    const y0 = j / 10 + streetWidth(j) / 2 + 0.006, y1 = (j + 1) / 10 - streetWidth(j + 1) / 2 - 0.006;
    const split = r(), nx = split < 0.18 ? 1 : 2, ny = split < 0.1 ? 1 : 2, gap = 0.006;
    const park = !outside && r() < 0.08;
    for (let a = 0; a < nx; a++) for (let b = 0; b < ny; b++) {
      const lx0 = x0 + (x1 - x0) * a / nx + (a ? gap / 2 : 0), lx1 = x0 + (x1 - x0) * (a + 1) / nx - (a < nx - 1 ? gap / 2 : 0);
      const ly0 = y0 + (y1 - y0) * b / ny + (b ? gap / 2 : 0), ly1 = y0 + (y1 - y0) * (b + 1) / ny - (b < ny - 1 ? gap / 2 : 0);
      const cx = (lx0 + lx1) / 2, cy = (ly0 + ly1) / 2;
      const d2 = (cx - 0.5) ** 2 + (cy - 0.52) ** 2;
      let h = 1.8 + 4.2 * r() ** 2 + 8.0 * Math.exp(-d2 / 0.05) * r();
      if (outside) h = 2.0 + 6.0 * r() ** 2 + 8 * Math.exp(-d2 / 0.4) * r();
      lots.push({ cx, cy, w: (lx1 - lx0) * (0.8 + 0.18 * r()), d: (ly1 - ly0) * (0.8 + 0.18 * r()), h: Math.min(h, 16),
                  park, roof: r() });
    }
  }
  return lots;
}
const LOTS = lotsIn(0, 10, 331, false).concat(lotsIn(-5, 15, 77, true));

// Windows: few lit, warm, low intensity, so the cars and riders stand out, not the buildings.
function buildingMaterial() {
  const m = new THREE.MeshStandardMaterial({ color: 0x1a202c, roughness: 0.85, metalness: 0.1 });
  m.onBeforeCompile = shader => {
    shader.vertexShader = "varying vec3 vBW; varying vec3 vBN;\n" + shader.vertexShader.replace("#include <begin_vertex>",
      `#include <begin_vertex>
       vec4 bwp = vec4(transformed, 1.0);
       vec3 bwn = objectNormal;
       #ifdef USE_INSTANCING
         bwp = instanceMatrix * bwp; bwn = mat3(instanceMatrix) * bwn;
       #endif
       bwp = modelMatrix * bwp; vBW = bwp.xyz; vBN = normalize(mat3(modelMatrix) * bwn);`);
    shader.fragmentShader = "varying vec3 vBW; varying vec3 vBN;\n" + shader.fragmentShader.replace(
      "#include <emissivemap_fragment>",
      `#include <emissivemap_fragment>
       if (abs(vBN.y) < 0.5) {
         float side = abs(vBN.x) > 0.5 ? sign(vBN.x) * 3.1 : sign(vBN.z) * 7.7;
         float hc = abs(vBN.x) > 0.5 ? vBW.z : vBW.x;
         vec2 cell = vec2(hc / 0.24, (vBW.y - 0.2) / 0.34);
         vec2 id = floor(cell), f = fract(cell);
         float win = step(0.25, f.x) * step(f.x, 0.75) * step(0.32, f.y) * step(f.y, 0.72) * step(0.0, vBW.y - 0.2);
         float h = fract(sin(dot(id + side, vec2(12.9898, 78.233))) * 43758.5453);
         float bld = fract(sin(dot(floor(vBW.xz / 4.0), vec2(39.3468, 11.135))) * 24634.6345);
         float lit = step(0.93 - 0.3 * bld * bld, h);           // some buildings busy, most quiet
         vec3 tint = mix(vec3(1.0, 0.70, 0.42), vec3(0.70, 0.80, 1.0), step(0.95, h));
         totalEmissiveRadiance += win * lit * tint * (0.10 + 0.20 * fract(h * 17.0));
         totalEmissiveRadiance += win * (1.0 - lit) * vec3(0.010, 0.014, 0.024);
       } else {
         totalEmissiveRadiance += vec3(0.010, 0.012, 0.018);
       }`);
  };
  return m;
}
const unitBox = new THREE.BoxGeometry(1, 1, 1);
unitBox.translate(0, 0.5, 0);
function wx(x) { return (x - 0.5) * CITY; }
function wz(y) { return -(y - 0.5) * CITY; }
{
  const solid = LOTS.filter(l => !l.park);
  const blds = new THREE.InstancedMesh(unitBox, buildingMaterial(), solid.length);
  const roofs = new THREE.InstancedMesh(unitBox, new THREE.MeshStandardMaterial({ color: 0x242b38, roughness: 0.7 }), solid.length);
  const o = new THREE.Object3D();
  let nRoof = 0;
  solid.forEach((l, i) => {
    o.position.set(wx(l.cx), 0, wz(l.cy)); o.scale.set(l.w * CITY, l.h, l.d * CITY); o.updateMatrix(); blds.setMatrixAt(i, o.matrix);
    if (l.roof < 0.55) {
      o.position.set(wx(l.cx) + (l.roof - 0.27) * 2, l.h, wz(l.cy) + (l.roof - 0.3));
      o.scale.set(l.w * CITY * 0.32, 0.28 + l.roof * 0.4, l.d * CITY * 0.3); o.updateMatrix(); roofs.setMatrixAt(nRoof++, o.matrix);
    }
  });
  roofs.count = nRoof;
  scene.add(blds, roofs);
  const parks = LOTS.filter(l => l.park);
  const trees = new THREE.InstancedMesh(new THREE.SphereGeometry(0.55, 10, 8),
    new THREE.MeshStandardMaterial({ color: 0x1b3329, roughness: 0.9 }), parks.length * 5);
  const grass = new THREE.InstancedMesh(unitBox, new THREE.MeshStandardMaterial({ color: 0x0f1a17, roughness: 1 }), parks.length);
  const tr = rng(17);
  let nt = 0;
  parks.forEach((l, i) => {
    o.position.set(wx(l.cx), 0, wz(l.cy)); o.scale.set(l.w * CITY, 0.06, l.d * CITY); o.updateMatrix(); grass.setMatrixAt(i, o.matrix);
    for (let k = 0; k < 5; k++) {
      const s = 0.7 + 0.6 * tr();
      o.position.set(wx(l.cx + (tr() - 0.5) * l.w * 0.8), 0.5 * s, wz(l.cy + (tr() - 0.5) * l.d * 0.8));
      o.scale.set(s, s * 1.1, s); o.updateMatrix(); trees.setMatrixAt(nt++, o.matrix);
    }
  });
  scene.add(grass, trees);
  const e = 0.5, pts = [[-e, -e], [CITY + e, -e], [CITY + e, CITY + e], [-e, CITY + e]].map(([a, b]) =>
    new THREE.Vector3(-CITY / 2 + a, 0.06, CITY / 2 - b));
  scene.add(new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints([pts[0], pts[1], pts[1], pts[2], pts[2], pts[3], pts[3], pts[0]]),
    new THREE.LineBasicMaterial({ color: 0xffb000, transparent: true, opacity: 0.35 })));
}

// Street lamps: a warm pool of light at every crossing of the zone, so the street grid reads at night.
{
  const lamps = new THREE.InstancedMesh(new THREE.PlaneGeometry(7, 7).rotateX(-Math.PI / 2),
    new THREE.MeshBasicMaterial({ map: (() => { const c = document.createElement("canvas"); c.width = c.height = 128;
      const g = c.getContext("2d"), gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
      gr.addColorStop(0, "rgba(255,200,140,0.8)"); gr.addColorStop(0.4, "rgba(255,170,90,0.22)"); gr.addColorStop(1, "rgba(255,160,80,0)");
      g.fillStyle = gr; g.fillRect(0, 0, 128, 128); return new THREE.CanvasTexture(c); })(),
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }), 121);
  const o = new THREE.Object3D();
  let n = 0;
  for (let i = 0; i <= 10; i++) for (let j = 0; j <= 10; j++) {
    o.position.set((i / 10 - 0.5) * CITY, 0.05, -(j / 10 - 0.5) * CITY); o.updateMatrix(); lamps.setMatrixAt(n++, o.matrix);
  }
  lamps.renderOrder = 1;
  scene.add(lamps);
}

// ---- street routes: the logged straight-line move, drawn along the street grid ----------------------
// A move from p0 to p1 runs on the vertical street next to p0, then along the horizontal street next
// to p1, then on the vertical street next to p1. It starts and ends exactly at the logged times.
function snap(v) { return Math.min(1, Math.max(0, Math.round(v * 10) / 10)); }
function route(x0, y0, x1, y1) {
  const a = snap(x0), b = snap(x1), yc = snap(y1);
  const pts = a === b ? [[a, y0], [a, y1]] : [[a, y0], [a, yc], [b, yc], [b, y1]];
  const cum = [0];
  for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.abs(pts[i][0] - pts[i - 1][0]) + Math.abs(pts[i][1] - pts[i - 1][1]));
  return { pts, cum, len: cum[cum.length - 1] };
}
function along(r, s) {      // point and direction at arc length s
  const { pts, cum } = r;
  let i = 1;
  while (i < pts.length - 1 && cum[i] < s) i++;
  const p = pts[i - 1], q = pts[i], seg = cum[i] - cum[i - 1];
  const f = seg > 0 ? Math.min(1, Math.max(0, (s - cum[i - 1]) / seg)) : 1;
  return [p[0] + f * (q[0] - p[0]), p[1] + f * (q[1] - p[1]), q[0] - p[0], q[1] - p[1]];
}
const DRIVERS = P.drivers.map(d => {
  const m = d[2], moves = [];
  let x = d[0], y = d[1];
  for (let b = 0; b < m.length; b += 5) {
    moves.push({ t0: m[b], t1: m[b + 1], kind: m[b + 4], r: route(x, y, m[b + 2], m[b + 3]) });
    x = m[b + 2]; y = m[b + 3];
  }
  return { x0: d[0], y0: d[1], moves, heading: 0, spin: 0 };
});
function lastStart(moves, t) {
  let lo = 0, hi = moves.length - 1, found = -1;
  while (lo <= hi) { const mid = (lo + hi) >> 1; if (moves[mid].t0 <= t) { found = mid; lo = mid + 1; } else hi = mid - 1; }
  return found;
}
// [x, y, dx, dy, state, speed]: state 0 free (parked), 1 driving to a pickup, 2 rider on board.
function driverAt(d, t) {
  const i = lastStart(d.moves, t);
  if (i < 0) { const a = snap(d.x0); return [a, d.y0, 0, 1, 0, 0]; }
  const mv = d.moves[i];
  if (t >= mv.t1) { const e = along(mv.r, mv.r.len); return [e[0], e[1], e[2], e[3], 0, 0]; }
  const f = mv.t1 > mv.t0 ? (t - mv.t0) / (mv.t1 - mv.t0) : 1;
  const g = 0.5 * f + 0.5 * f * f * (3 - 2 * f);           // soft start and stop, same arrival time
  const p = along(mv.r, g * mv.r.len);
  return [p[0], p[1], p[2], p[3], mv.kind, mv.r.len / Math.max(1e-6, mv.t1 - mv.t0)];
}

// ---- the car: a low-poly sedan built from two extruded side profiles ---------------------------------
function extrude(profile, half) {   // convex side profile (x along the car, y up), extruded +-half in z
  const pos = [];
  const n = profile.length;
  const push = (p, z) => pos.push(p[0], p[1], z);
  for (let i = 1; i < n - 1; i++) {           // the two sides (fans)
    push(profile[0], half); push(profile[i], half); push(profile[i + 1], half);
    push(profile[0], -half); push(profile[i + 1], -half); push(profile[i], -half);
  }
  for (let i = 0; i < n; i++) {               // the outline band
    const a = profile[i], b = profile[(i + 1) % n];
    push(a, half); push(a, -half); push(b, -half);
    push(a, half); push(b, -half); push(b, half);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(pos), 3));
  g.computeVertexNormals();
  return g;
}
// Counter-clockwise profiles, length 2 (x from -1 rear to +1 front), height in the same units.
const BODY = extrude([[-1.0, 0.14], [1.0, 0.14], [1.02, 0.34], [0.9, 0.44], [0.42, 0.5], [-0.62, 0.52], [-0.98, 0.44]], 0.44);
const CABIN = extrude([[-0.62, 0.5], [0.36, 0.5], [0.08, 0.8], [-0.46, 0.8]], 0.38);
const SIGN = new THREE.BoxGeometry(0.34, 0.1, 0.22);
const WHEEL = new THREE.CylinderGeometry(0.2, 0.2, 0.16, 14);
WHEEL.rotateX(Math.PI / 2);
const LAMP = new THREE.BoxGeometry(0.04, 0.07, 0.16);
const SHADOW = new THREE.PlaneGeometry(2.5, 1.3);
SHADOW.rotateX(-Math.PI / 2);
const BEAMG = new THREE.PlaneGeometry(3.6, 2.2);
BEAMG.rotateX(-Math.PI / 2);
BEAMG.translate(2.6, 0, 0);
function radial(inner, outer) {
  const c = document.createElement("canvas"); c.width = c.height = 128;
  const g = c.getContext("2d"), grad = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  grad.addColorStop(0, `rgba(255,255,255,${inner})`); grad.addColorStop(0.45, `rgba(255,255,255,${outer})`); grad.addColorStop(1, "rgba(255,255,255,0)");
  g.fillStyle = grad; g.fillRect(0, 0, 128, 128);
  return new THREE.CanvasTexture(c);
}
const SOFT = radial(1, 0.35);
const NC = DRIVERS.length;
const paintColors = [0x2b3442, 0x3a2f2c, 0x2d3a35, 0x3b3f49, 0x1f2633, 0x46403a, 0x2a3140, 0x3d3330];
const cars = {
  body: new THREE.InstancedMesh(BODY, new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.35, metalness: 0.55 }), NC),
  cabin: new THREE.InstancedMesh(CABIN, new THREE.MeshStandardMaterial({ color: 0x0b1018, roughness: 0.12, metalness: 0.7 }), NC),
  sign: new THREE.InstancedMesh(SIGN, new THREE.MeshBasicMaterial({ color: 0xffffff }), NC),
  wheel: new THREE.InstancedMesh(WHEEL, new THREE.MeshStandardMaterial({ color: 0x0a0b0d, roughness: 0.8 }), NC * 4),
  head: new THREE.InstancedMesh(LAMP, new THREE.MeshBasicMaterial({ color: 0xfff1d6 }), NC * 2),
  tail: new THREE.InstancedMesh(LAMP, new THREE.MeshBasicMaterial({ color: 0xff2a1a }), NC * 2),
  shadow: new THREE.InstancedMesh(SHADOW, new THREE.MeshBasicMaterial({ map: radial(0.75, 0.5), color: 0x000000, transparent: true,
                                                                        depthWrite: false, opacity: 0.9 }), NC),
  beam: new THREE.InstancedMesh(BEAMG, new THREE.MeshBasicMaterial({ map: radial(0.55, 0.18), color: 0xffe3b0, transparent: true,
                                                                     depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0.5 }), NC),
  glow: new THREE.InstancedMesh(new THREE.PlaneGeometry(8, 8).rotateX(-Math.PI / 2),
    new THREE.MeshBasicMaterial({ map: SOFT, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0.9 }), NC),
};
for (const k in cars) { cars[k].instanceMatrix.setUsage(THREE.DynamicDrawUsage); cars[k].frustumCulled = false; scene.add(cars[k]); }
cars.shadow.renderOrder = 1; cars.glow.renderOrder = 2; cars.beam.renderOrder = 2;
const tmpC = new THREE.Color();
for (let i = 0; i < NC; i++) cars.body.setColorAt(i, tmpC.setHex(paintColors[i % paintColors.length]));

// ---- light trails: the last stretch of each car's logged route, amber to a pickup, white with a rider
const TN = 16, TSTEP = 0.07, TW = 0.75;                 // points per trail, minutes between points, width
const trailPos = new Float32Array(NC * TN * 2 * 3), trailCol = new Float32Array(NC * TN * 2 * 3);
const trailIdx = [];
for (let i = 0; i < NC; i++) for (let k = 0; k < TN - 1; k++) {
  const a = (i * TN + k) * 2;
  trailIdx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2);
}
const trailGeo = new THREE.BufferGeometry();
trailGeo.setAttribute("position", new THREE.BufferAttribute(trailPos, 3).setUsage(THREE.DynamicDrawUsage));
trailGeo.setAttribute("color", new THREE.BufferAttribute(trailCol, 3).setUsage(THREE.DynamicDrawUsage));
trailGeo.setIndex(trailIdx);
const trails = new THREE.Mesh(trailGeo, new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, depthWrite: false,
                                                                     blending: THREE.AdditiveBlending, side: THREE.DoubleSide }));
trails.frustumCulled = false; trails.renderOrder = 2;
scene.add(trails);
const trailRGB = [[0, 0, 0], [1.0, 0.5, 0.0], [0.55, 0.6, 0.72]];
function lanePoint(d, t) {
  const s = driverAt(d, t), len = Math.hypot(s[2], s[3]) || 1, hx = s[2] / len, hy = s[3] / len, lane = s[4] ? 0.62 : 0.95;
  return [wx(s[0]) + hy * lane, wz(s[1]) + hx * lane, s[4]];
}
function updateTrails(t) {
  DRIVERS.forEach((d, i) => {
    const pts = [];
    for (let k = 0; k < TN; k++) pts.push(lanePoint(d, t - k * TSTEP));
    for (let k = 0; k < TN; k++) {
      const p = pts[k], q = pts[Math.min(TN - 1, k + 1)], r = pts[Math.max(0, k - 1)];
      let dx = r[0] - q[0], dz = r[1] - q[1];
      const l = Math.hypot(dx, dz);
      if (l < 1e-5) { dx = 0; dz = 0; } else { dx /= l; dz /= l; }
      const w = TW * 0.5 * (1 - k / TN), b = ((i * TN + k) * 2) * 3;
      trailPos[b] = p[0] - dz * w; trailPos[b + 1] = 0.12; trailPos[b + 2] = p[1] + dx * w;
      trailPos[b + 3] = p[0] + dz * w; trailPos[b + 4] = 0.12; trailPos[b + 5] = p[1] - dx * w;
      const f = Math.pow(1 - k / TN, 1.6) * (l < 1e-5 ? 0 : 1) * 0.6, c = trailRGB[p[2]];
      for (const o of [0, 3]) { trailCol[b + o] = c[0] * f; trailCol[b + o + 1] = c[1] * f; trailCol[b + o + 2] = c[2] * f; }
    }
  });
  trailGeo.attributes.position.needsUpdate = true; trailGeo.attributes.color.needsUpdate = true;
}

// ---- riders: a small figure on the kerb with a ring that shrinks with their patience -----------------
const MAXR = 80;
const riderMat = new THREE.MeshBasicMaterial({ color: 0xffffff });
const riders = {
  pin: new THREE.InstancedMesh(new THREE.CylinderGeometry(0.22, 0.28, 1.1, 10).translate(0, 0.55, 0), riderMat, MAXR),
  headM: new THREE.InstancedMesh(new THREE.SphereGeometry(0.24, 12, 10).translate(0, 1.35, 0), riderMat, MAXR),
  ring: new THREE.InstancedMesh(new THREE.RingGeometry(0.85, 1.0, 48).rotateX(-Math.PI / 2),
    new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.9, depthWrite: false, side: THREE.DoubleSide }), MAXR),
  halo: new THREE.InstancedMesh(new THREE.PlaneGeometry(5, 5).rotateX(-Math.PI / 2),
    new THREE.MeshBasicMaterial({ map: SOFT, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0.45 }), MAXR),
};
for (const k in riders) { riders[k].instanceMatrix.setUsage(THREE.DynamicDrawUsage); riders[k].frustumCulled = false; scene.add(riders[k]); }
riders.ring.renderOrder = 3; riders.halo.renderOrder = 2;
function kerb(x, y) { return [wx(snap(x)) + 2.2, wz(y)]; }   // riders wait on the kerb of the street their car uses

// ---- per-frame update ---------------------------------------------------------------------------------
const o = new THREE.Object3D(), w = new THREE.Object3D();
const stateCol = [new THREE.Color(COL.free), new THREE.Color(COL.pickup), new THREE.Color(COL.trip)];
const glowCol = [new THREE.Color(COL.free).multiplyScalar(0.12), new THREE.Color(0xff9a00).multiplyScalar(1.1),
                 new THREE.Color(0xc8d4ff).multiplyScalar(0.55)];
let stats = { t: 0, busy: 0, waiting: 0, served: 0, abandoned: 0 };
function place(mesh, i, x, y, z, yaw, sx, sy, sz) {
  o.position.set(x, y, z); o.rotation.set(0, yaw, 0); o.scale.set(sx, sy, sz); o.updateMatrix(); mesh.setMatrixAt(i, o.matrix);
}
function child(mesh, i, base, lx, ly, lz, spin) {
  w.position.set(lx, ly, lz); w.rotation.set(0, 0, spin || 0); w.scale.set(1, 1, 1); w.updateMatrix();
  w.matrix.premultiply(base); mesh.setMatrixAt(i, w.matrix);
}
const base = new THREE.Matrix4();
function update(t, dt) {
  let busy = 0;
  DRIVERS.forEach((d, i) => {
    const s = driverAt(d, t);
    const state = s[4];
    if (state) busy++;
    const len = Math.hypot(s[2], s[3]);
    if (len > 1e-6) {
      const target = Math.atan2(s[3], s[2]);            // model y runs to -z
      let diff = target - d.heading;
      diff = Math.atan2(Math.sin(diff), Math.cos(diff));
      d.heading += diff * Math.min(1, dt * 8);
    }
    const hx = Math.cos(d.heading), hy = Math.sin(d.heading);
    const lane = state ? 0.62 : 0.95;                      // keep right; parked cars at the kerb
    const px = wx(s[0]) + hy * lane * CITY / 100, pz = wz(s[1]) + hx * lane * CITY / 100;
    const yaw = d.heading;                                 // local +x = front; world x = model x, world z = -model y
    d.spin -= s[5] * rate * CITY * dt / (0.2 * CAR);   // wheels roll with the car's speed
    o.position.set(px, 0, pz); o.rotation.set(0, yaw, 0); o.scale.setScalar(CAR); o.updateMatrix(); base.copy(o.matrix);
    cars.body.setMatrixAt(i, base);
    cars.cabin.setMatrixAt(i, base);
    child(cars.sign, i, base, -0.14, 0.86, 0);
    cars.sign.setColorAt(i, stateCol[state]);
    let k = 0;
    for (const fx of [-0.62, 0.62]) for (const fz of [-0.4, 0.4]) child(cars.wheel, i * 4 + k++, base, fx, 0.2, fz, d.spin);
    child(cars.head, i * 2, base, 1.02, 0.3, -0.28); child(cars.head, i * 2 + 1, base, 1.02, 0.3, 0.28);
    child(cars.tail, i * 2, base, -1.0, 0.38, -0.3); child(cars.tail, i * 2 + 1, base, -1.0, 0.38, 0.3);
    child(cars.shadow, i, base, 0, 0.03, 0);
    child(cars.beam, i, base, 0, 0.04, 0);
    child(cars.glow, i, base, -0.1, 0.05, 0);
    cars.glow.setColorAt(i, glowCol[state]);
  });
  // riders who wait (red ring shrinking with patience) or wait for their assigned car (amber)
  let n = 0, waiting = 0, served = 0, abandoned = 0;
  for (const r of P.riders) {
    if (r[T_REQ] > t) break;
    const leave = r[T_ASG] !== null ? r[T_ASG] : (r[T_ABN] !== null ? r[T_ABN] : Infinity);
    if (r[T_ABN] !== null && r[T_ABN] <= t) abandoned++;
    if (r[T_PCK] !== null && r[T_PCK] <= t) served++;
    const isWaiting = t < leave;
    const isAssigned = r[T_ASG] !== null && r[T_ASG] <= t && (r[T_PCK] === null || t < r[T_PCK]);
    if (isWaiting) waiting++;
    if (!(isWaiting || isAssigned) || n >= MAXR) continue;
    const [kx, kz] = kerb(r[X], r[Y]);
    const pulse = 1 + 0.08 * Math.sin(t * 9 + r[X] * 40);
    const left = isWaiting && r[PAT] ? Math.max(0.12, 1 - (t - r[T_REQ]) / r[PAT]) : 1;
    const c = isWaiting ? COL.wait : COL.pickup;
    place(riders.pin, n, kx, 0, kz, 0, 1, 1, 1);
    place(riders.headM, n, kx, 0, kz, 0, 1, 1, 1);
    place(riders.ring, n, kx, 0.08, kz, 0, 1.3 * left * pulse, 1, 1.3 * left * pulse);
    place(riders.halo, n, kx, 0.06, kz, 0, 1, 1, 1);
    tmpC.setHex(c);
    riders.ring.setColorAt(n, tmpC); riders.halo.setColorAt(n, tmpC); riders.pin.setColorAt(n, tmpC);
    riders.headM.setColorAt(n, tmpC);
    n++;
  }
  for (const k in riders) { riders[k].count = n; riders[k].instanceMatrix.needsUpdate = true; if (riders[k].instanceColor) riders[k].instanceColor.needsUpdate = true; }
  for (const k in cars) { cars[k].instanceMatrix.needsUpdate = true; if (cars[k].instanceColor) cars[k].instanceColor.needsUpdate = true; }
  updateTrails(t);
  stats = { t, busy, waiting, served, abandoned };
}

// ---- camera shots (one per slide) and eased moves between them ---------------------------------------
// pos/target in world units; "follow" tracks the car of one rider request.
const SHOTS = {
  establish: { pos: [-260, 190, 330], target: [0, 0, -10], fov: 34 },
  title: { pos: [-66, 44, 70], target: [18, 0, -12], fov: 36 },
  follow: { pos: [-14, 16, 22], target: [0, 1, 0], fov: 40, follow: true },
  district: { pos: [10, 120, 52], target: [6, 0, -4], fov: 36 },
  graph: { pos: [0, 175, 60], target: [0, 0, -6], fov: 38 },
  code: { pos: [-60, 30, 70], target: [-10, 4, 0], fov: 36 },
  inputs: { pos: [70, 60, 90], target: [0, 0, 0], fov: 36 },
  street: { pos: [-2, 7, 58], target: [-2, 3, -40], fov: 42 },
  shift: { pos: [62, 40, 66], target: [-4, 0, -14], fov: 36 },
  busy: { pos: [34, 52, 60], target: [4, 0, -2], fov: 36 },
  busy2: { pos: [-40, 46, 62], target: [2, 0, -4], fov: 36 },
  busy3: { pos: [58, 38, 30], target: [6, 0, -6], fov: 36 },
  busy4: { pos: [-20, 62, 70], target: [10, 0, 0], fov: 36 },
  demo: { pos: [0, 220, 1], target: [0, 0, 0], fov: 36 },
  wide: { pos: [130, 90, 150], target: [0, 4, -10], fov: 34 },
  close: { pos: [-40, 26, 78], target: [34, 6, -50], fov: 38 },
};
let motion = !matchMedia("(prefers-reduced-motion: reduce)").matches;
let simT = 150, rate = 0.9;                         // minutes of the shift per second of the talk
const cam = { pos: new THREE.Vector3(...SHOTS.establish.pos), target: new THREE.Vector3(...SHOTS.establish.target), fov: 34 };
let move = null, shotName = "establish", followDriver = -1;
function shotOf(name) {
  const s = SHOTS[name] || SHOTS.wide;
  if (!s.follow) return { pos: new THREE.Vector3(...s.pos), target: new THREE.Vector3(...s.target), fov: s.fov };
  const d = DRIVERS[followDriver >= 0 ? followDriver : 0], p = driverAt(d, simT);
  const x = wx(p[0]), z = wz(p[1]);
  const hx = Math.cos(d.heading), hz = -Math.sin(d.heading);
  return { pos: new THREE.Vector3(x - hx * 20 + hz * 10, 13, z - hz * 20 - hx * 10), target: new THREE.Vector3(x + hx * 4, 1, z + hz * 4), fov: s.fov };
}
function pickFollow() {   // the car that will be driving to its rider the longest from now
  let best = 0, bestLeft = -1;
  DRIVERS.forEach((d, i) => {
    const k = lastStart(d.moves, simT + 0.3);
    if (k < 0) return;
    const mv = d.moves[k];
    if (mv.kind === 1 && mv.t1 - simT > bestLeft && mv.r.len > 0.25) { best = i; bestLeft = mv.t1 - simT; }
  });
  followDriver = best;
}
const ease = f => f < 0.5 ? 4 * f * f * f : 1 - Math.pow(-2 * f + 2, 3) / 2;
function shot(name, instant, dur) {
  if (name === shotName && !instant) return;
  shotName = name;
  if (SHOTS[name] && SHOTS[name].follow) pickFollow();
  if (instant || !motion) { const s = shotOf(name); cam.pos.copy(s.pos); cam.target.copy(s.target); cam.fov = s.fov; move = null; return; }
  move = { from: { pos: cam.pos.clone(), target: cam.target.clone(), fov: cam.fov }, name, t0: performance.now(), dur: dur || 1300 };
}
function setMid(fromName, toName, f) {   // for checking a mid-transition frame
  const a = shotOf(fromName), b = shotOf(toName), e = ease(f);
  cam.pos.copy(a.pos).lerp(b.pos, e); cam.target.copy(a.target).lerp(b.target, e); cam.fov = a.fov + (b.fov - a.fov) * e;
  shotName = toName; move = null;
}

// ---- adaptive quality: lower the pixel ratio when frames get slow ----------------------------------------
const qualities = [Math.min(window.devicePixelRatio || 1, 1.5), 1.0, 0.8, 0.6];
let qi = 0, slow = 0, frames = 0, acc = 0, paused = false, skip = 1, tick = 0;
const fpsLog = [];
function adapt(dtMs) {
  frames++; acc += dtMs;
  if (acc > 1500) {
    const fps = 1000 * frames / acc;
    fpsLog.push(Math.round(fps));
    if (fps < 50 && qi < qualities.length - 1) { slow++; if (slow >= 2) { qi++; DPR = qualities[qi]; resize(); slow = 0; } } else slow = 0;
    if (qi >= 2) { cars.beam.visible = false; }
    // last resort (no GPU): draw the city at a third of the frame rate so the slides stay smooth
    if (qi === qualities.length - 1 && fps < 24) skip = 3;
    frames = 0; acc = 0;
  }
}
function resize() {
  renderer.setPixelRatio(DPR);
  renderer.setSize(innerWidth, innerHeight, false);
  camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix();
}
addEventListener("resize", resize);
resize();

let last = performance.now();
function frame(now) {
  const dtMs = Math.min(100, now - last); last = now;
  const dt = dtMs / 1000;
  if (!paused) {
    if (motion) { simT += dt * rate; if (simT > H - 2) simT = 30; }
    update(simT, motion ? dt : 1);
    if (move) {
      const f = Math.min(1, (now - move.t0) / move.dur), e = ease(f), to = shotOf(move.name);
      cam.pos.copy(move.from.pos).lerp(to.pos, e); cam.target.copy(move.from.target).lerp(to.target, e);
      cam.fov = move.from.fov + (to.fov - move.from.fov) * e;
      if (f >= 1) move = null;
    } else if (SHOTS[shotName] && SHOTS[shotName].follow) {
      const to = shotOf(shotName);
      cam.pos.lerp(to.pos, Math.min(1, dt * 2.2)); cam.target.lerp(to.target, Math.min(1, dt * 3));
    } else if (motion) {
      const a = dt * 0.018;                                   // a slow drift around the target
      const dx = cam.pos.x - cam.target.x, dz = cam.pos.z - cam.target.z;
      cam.pos.x = cam.target.x + dx * Math.cos(a) - dz * Math.sin(a);
      cam.pos.z = cam.target.z + dx * Math.sin(a) + dz * Math.cos(a);
    }
    camera.position.copy(cam.pos); camera.fov = cam.fov; camera.updateProjectionMatrix(); camera.lookAt(cam.target);
    if (++tick % skip === 0) renderer.render(scene, camera);
    adapt(dtMs);
  }
  requestAnimationFrame(frame);
}
function still(name, t) {   // render one frame of a shot at a fixed minute and return it as an image
  simT = t; update(simT, 1); shotName = ""; shot(name, true);
  for (let k = 0; k < 30; k++) update(simT, 0.1);         // settle the headings
  if (SHOTS[name] && SHOTS[name].follow) { const s = shotOf(name); cam.pos.copy(s.pos); cam.target.copy(s.target); }
  camera.position.copy(cam.pos); camera.fov = cam.fov; camera.updateProjectionMatrix(); camera.lookAt(cam.target);
  renderer.render(scene, camera);
  return canvas.toDataURL("image/jpeg", 0.86);
}
window.CITY = {
  shot, setMid, still, stats: () => stats, fps: () => fpsLog.slice(), quality: () => ({ dpr: DPR, level: qi }),
  setMotion(on) { motion = on; if (!on && move) { shot(move.name, true); } },
  motion: () => motion,
  pause(on) { paused = on; if (!on) last = performance.now(); },
  setTime(t) { simT = t; },
};
update(simT, 1);
requestAnimationFrame(frame);
})();
