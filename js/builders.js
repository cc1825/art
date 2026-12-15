// builders.js — 로툰다 · 5개 컨셉 룸 · 야외 정원을 로컬 좌표로 짓는다.
import * as THREE from '../vendor/three.module.js';
import { TEX } from './textures.js';

const D2R = Math.PI / 180;
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const CORRIDOR_W = 4.6;
const CORRIDOR_H = 5.0;
const DOOR_W = 4.6;
const DOOR_H = 4.6;

/* ── 공용 재질 ─────────────────────────────────────────────── */
export function createMaterials() {
  const std = (o) => new THREE.MeshStandardMaterial(o);
  const frames = {
    gold: std({ color: '#c9a558', metalness: 0.7, roughness: 0.38 }),
    dark: std({ color: '#3a2b20', metalness: 0.15, roughness: 0.55 }),
    thin: std({ color: '#1d1d1d', roughness: 0.7 }),
    white: std({ color: '#f2f2ef', roughness: 0.65 }),
    woodRod: std({ color: '#4a3826', roughness: 0.6 })
  };
  return {
    frames,
    stone: std({ color: '#cfc6b4', roughness: 0.85 }),
    wood: std({ color: '#8a6240', roughness: 0.65 }),
    woodDark: std({ color: '#5a3f29', roughness: 0.7 }),
    metal: std({ color: '#2c2f33', metalness: 0.8, roughness: 0.4 }),
    bronze: std({ color: '#6f5a3a', metalness: 0.85, roughness: 0.38 }),
    glass: new THREE.MeshStandardMaterial({
      color: '#cfe6ee', transparent: true, opacity: 0.16, roughness: 0.08,
      metalness: 0.0, side: THREE.DoubleSide, depthWrite: false
    }),
    black: std({ color: '#17181a', roughness: 0.7 }),
    cloth: std({ color: '#e8e2d4', roughness: 0.9 })
  };
}

function box(w, h, d, mat, x = 0, y = 0, z = 0) {
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
  mesh.position.set(x, y, z);
  return mesh;
}
function cyl(rt, rb, h, mat, x = 0, y = 0, z = 0, seg = 20) {
  const mesh = new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, h, seg), mat);
  mesh.position.set(x, y, z);
  return mesh;
}

// 접지 그림자
let _blobTex = null;
export function blobShadow(radius = 1, opacity = 0.34) {
  if (!_blobTex) {
    const c = document.createElement('canvas'); c.width = c.height = 128;
    const x = c.getContext('2d');
    const g = x.createRadialGradient(64, 64, 2, 64, 64, 62);
    g.addColorStop(0, 'rgba(0,0,0,0.85)'); g.addColorStop(0.55, 'rgba(0,0,0,0.32)'); g.addColorStop(1, 'rgba(0,0,0,0)');
    x.fillStyle = g; x.fillRect(0, 0, 128, 128);
    _blobTex = new THREE.CanvasTexture(c);
  }
  const mesh = new THREE.Mesh(
    new THREE.PlaneGeometry(radius * 2, radius * 2),
    new THREE.MeshBasicMaterial({ map: _blobTex, transparent: true, opacity, depthWrite: false })
  );
  mesh.rotation.x = -Math.PI / 2;
  mesh.position.y = 0.015;
  return mesh;
}

function signTexture(text, sub = '', o = {}) {
  const w = o.w || 512, h = o.h || 160;
  const bg = o.bg || '#22262b', fg = o.fg || '#f0e8d8', border = o.border || 'rgba(255,255,255,0.25)';
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  const x = c.getContext('2d');
  x.fillStyle = bg; x.fillRect(0, 0, w, h);
  x.strokeStyle = border; x.lineWidth = 3; x.strokeRect(10, 10, w - 20, h - 20);
  x.fillStyle = fg; x.textAlign = 'center';
  x.font = `600 ${Math.round(h * 0.27)}px "Apple SD Gothic Neo","Malgun Gothic",system-ui,sans-serif`;
  x.fillText(text, w / 2, h * 0.5);
  if (sub) {
    x.fillStyle = fg; x.globalAlpha = 0.6;
    x.font = `400 ${Math.round(h * 0.14)}px system-ui,sans-serif`;
    x.fillText(sub, w / 2, h * 0.76);
    x.globalAlpha = 1;
  }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

// 벽에 붙는 명판 (plane 1장)
function signPlane(text, sub, wM = 2.0, hM = 0.62, y = 1.5) {
  const mat = new THREE.MeshBasicMaterial({ map: signTexture(text, sub), toneMapped: false });
  const plane = new THREE.Mesh(new THREE.PlaneGeometry(wM, hM), mat);
  plane.position.y = y;
  return plane;
}

/* ── 액자 ─────────────────────────────────────────────────── */
export function buildArtworkFrame(art, style, heightM, mats) {
  const ratio = art.ratio || 0.8;
  const group = new THREE.Group();
  const planeMat = new THREE.MeshStandardMaterial({
    map: TEX.labelCard(art.title, art.artist, art.cardColor || '#33383d', '이미지 불러오는 중'),
    roughness: 0.92, metalness: 0.0
  });
  const plane = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), planeMat);
  plane.position.z = 0.004;
  group.add(plane);

  const parts = new THREE.Group();
  group.add(parts);
  let currentH = heightM;

  const build = (h) => {
    const w = h * ratio;
    plane.scale.set(w, h, 1);
    parts.clear();
    if (style === 'scroll') {
      const mount = new THREE.Mesh(new THREE.PlaneGeometry(w * 1.3, h * 1.14), mats.cloth);
      mount.position.z = -0.014;
      parts.add(mount);
      const rodTop = cyl(0.032, 0.032, w * 1.4, mats.frames.woodRod, 0, h * 0.57, 0.03, 10);
      rodTop.rotation.z = Math.PI / 2;
      const rodBot = cyl(0.042, 0.042, w * 1.4, mats.frames.woodRod, 0, -h * 0.57, 0.03, 10);
      rodBot.rotation.z = Math.PI / 2;
      const cord = cyl(0.005, 0.005, 0.2, mats.frames.woodRod, 0, h * 0.67, 0.01, 6);
      parts.add(rodTop, rodBot, cord);
    } else {
      const fm = mats.frames[style] || mats.frames.gold;
      const t = style === 'thin' ? 0.028 : 0.06;
      const d = style === 'thin' ? 0.04 : 0.08;
      parts.add(box(w + t * 2, t, d, fm, 0, h / 2 + t / 2, d / 2 - 0.01));
      parts.add(box(w + t * 2, t, d, fm, 0, -h / 2 - t / 2, d / 2 - 0.01));
      parts.add(box(t, h, d, fm, -w / 2 - t / 2, 0, d / 2 - 0.01));
      parts.add(box(t, h, d, fm, w / 2 + t / 2, 0, d / 2 - 0.01));
      parts.add(box(w + t * 2, h + t * 2, 0.012, mats.cloth, 0, 0, -0.012));
    }
  };
  build(heightM);

  group.userData = {
    kind: 'artwork',
    artId: art.id,
    title: art.title,
    plane,
    planeMat,
    placeholder: planeMat.map,
    setSize: (h) => { currentH = h; build(h); },
    setTexture(tex) { planeMat.map = tex; planeMat.needsUpdate = true; },
    get height() { return currentH; }
  };
  return group;
}

/* ── 벤치 ─────────────────────────────────────────────────── */
function buildBench(len = 3.2, { back = false, wood = '#8a6240', metal = false } = {}, mats) {
  const g = new THREE.Group();
  const mat = metal ? mats.stone : new THREE.MeshStandardMaterial({ color: wood, roughness: 0.6 });
  g.add(box(len, 0.12, 0.62, mat, 0, 0.46, 0));
  g.add(blobShadow(len * 0.46, 0.28));
  const legMat = metal ? mats.metal : mats.woodDark;
  for (const s of [-1, 1]) g.add(box(0.1, 0.46, 0.5, legMat, s * (len / 2 - 0.25), 0.23, 0));
  if (back) {
    const backRest = box(len, 0.36, 0.08, mat, 0, 0.8, -0.28);
    backRest.rotation.x = -0.12;
    g.add(backRest);
    for (const s of [-1, 1]) g.add(box(0.08, 0.42, 0.08, legMat, s * (len / 2 - 0.3), 0.68, -0.27));
  }
  return g;
}

/* ── 벽면 위 작품 좌표 ────────────────────────────────────── */
export function wallPlacement(room, wall, u, v, height) {
  const W = room.width, D = room.depth, H = room.height || 6;
  const inset = 0.1;
  let z1 = -D / 2 + inset, x3 = -W / 2 + inset, x2 = W / 2 - inset, z4 = D / 2 - inset;
  if (room.preset === 'pavilion') {
    const parts = room.partitions || [];
    if (parts[0]) z1 = parts[0].pos[1] + 0.13;
    if (parts[1]) x3 = parts[1].pos[0] + 0.13;
  }
  const y = Math.min(H - 0.55, Math.max(1.4, v * H));
  switch (wall) {
    case 'Wall-2': return { pos: V(x2, y, (0.5 - u) * D), rotY: -Math.PI / 2 };
    case 'Wall-3': return { pos: V(x3, y, (0.5 - u) * D), rotY: Math.PI / 2 };
    case 'Wall-4': return { pos: V((u - 0.5) * W, y, z4), rotY: Math.PI };
    default: return { pos: V((u - 0.5) * W, y, z1), rotY: 0 };
  }
}

function addLight(group, deps, zoneId, light, base) {
  light.intensity = base;
  group.add(light);
  deps.lights.push({ zoneId, light, base });
}

/* ── 하늘 (야외 전용) ───────────────────────────────────── */
export function buildSky() {
  const c = document.createElement('canvas');
  c.width = 32; c.height = 512;
  const x = c.getContext('2d');
  const g = x.createLinearGradient(0, 0, 0, 512);
  g.addColorStop(0.0, '#5b93c9');
  g.addColorStop(0.45, '#9dc4e2');
  g.addColorStop(0.62, '#d9e8f1');
  g.addColorStop(0.72, '#eef2e4');
  g.addColorStop(1.0, '#cfd8c6');
  x.fillStyle = g; x.fillRect(0, 0, 32, 512);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  const dome = new THREE.Mesh(
    new THREE.SphereGeometry(300, 32, 24, 0, Math.PI * 2, 0, Math.PI * 0.62),
    new THREE.MeshBasicMaterial({ map: t, side: THREE.BackSide, fog: false, toneMapped: false, depthWrite: false })
  );
  dome.name = 'sky';
  return dome;
}

/* ── 중앙 로툰다 ─────────────────────────────────────────── */
export function buildRotunda(layout, slots, mats, deps) {
  const R = layout.rotunda;
  const g = new THREE.Group();
  g.name = 'rotunda';
  const H = R.wallHeight, rad = R.radius, pal = R.palette;

  const floorMap = TEX.marble(pal.floor, pal.floorInlay, 512);
  floorMap.repeat.set(4, 4);
  const floor = new THREE.Mesh(new THREE.CircleGeometry(rad, 64),
    new THREE.MeshStandardMaterial({ map: floorMap, roughness: 0.35, metalness: 0.05 }));
  floor.rotation.x = -Math.PI / 2;
  g.add(floor);

  const ringMat = new THREE.MeshStandardMaterial({ color: pal.floorInlay, roughness: 0.45 });
  for (const [rr, w] of [[2.9, 0.16], [4.9, 0.1], [7.0, 0.08]]) {
    const ring = new THREE.Mesh(new THREE.RingGeometry(rr - w, rr, 72), ringMat);
    ring.rotation.x = -Math.PI / 2; ring.position.y = 0.012;
    g.add(ring);
  }
  for (const s of slots) {
    const a = s.angleDeg * D2R;
    const spoke = new THREE.Mesh(new THREE.PlaneGeometry(0.16, rad - 3.1), ringMat);
    spoke.rotation.x = -Math.PI / 2;
    spoke.rotation.z = -a + Math.PI / 2;
    spoke.position.set(Math.cos(a) * (rad + 3.1) / 2, 0.013, Math.sin(a) * (rad + 3.1) / 2);
    g.add(spoke);
  }

  // 벽 (도어 개구부를 남긴 원호)
  const wallMap = TEX.plaster(pal.wall);
  wallMap.repeat.set(6, 2);
  const wallMat = new THREE.MeshStandardMaterial({ map: wallMap, color: '#ffffff', roughness: 0.92, side: THREE.DoubleSide });
  const halfAng = Math.asin(Math.min(0.9, (R.openingWidth / 2) / rad));
  const angles = slots
    .map((s) => ((Math.PI / 2 - s.angleDeg * D2R) % (Math.PI * 2) + Math.PI * 2) % (Math.PI * 2))
    .sort((a, b) => a - b);
  for (let i = 0; i < angles.length; i++) {
    const a0 = angles[i] + halfAng;
    const a1 = (i + 1 < angles.length ? angles[i + 1] : angles[0] + Math.PI * 2) - halfAng;
    const len = a1 - a0;
    if (len <= 0.002) continue;
    const seg = new THREE.Mesh(
      new THREE.CylinderGeometry(rad, rad, H, Math.max(6, Math.round(len * 14)), 1, true, a0, len), wallMat);
    seg.position.y = H / 2;
    g.add(seg);
  }
  // 출입구 위 인방(도어 상단 ~ 벽 상단): 개구부를 가로지르는 원호 패널
  const lintelH = H - R.openingHeight;
  if (lintelH > 0.05) {
    for (const s of slots) {
      const th = Math.PI / 2 - s.angleDeg * D2R;
      const seg = new THREE.Mesh(
        new THREE.CylinderGeometry(rad, rad, lintelH, 12, 1, true, th - halfAng, halfAng * 2), wallMat);
      seg.position.y = R.openingHeight + lintelH / 2;
      g.add(seg);
    }
  }
  const cornice = new THREE.Mesh(new THREE.TorusGeometry(rad - 0.05, 0.15, 8, 72),
    new THREE.MeshStandardMaterial({ color: pal.trim, roughness: 0.8 }));
  cornice.rotation.x = Math.PI / 2; cornice.position.y = H - 0.1;
  g.add(cornice);

  // 돔 + 천창
  const dome = new THREE.Mesh(new THREE.SphereGeometry(rad, 40, 16, 0, Math.PI * 2, 0, Math.PI / 2),
    new THREE.MeshStandardMaterial({ map: TEX.plaster(pal.dome), color: '#ffffff', roughness: 0.95, side: THREE.BackSide }));
  dome.position.y = H; dome.scale.y = 0.6;
  g.add(dome);
  const oculus = new THREE.Mesh(new THREE.CircleGeometry(1.6, 28),
    new THREE.MeshBasicMaterial({ color: '#fffaf0', toneMapped: false }));
  oculus.rotation.x = Math.PI / 2; oculus.position.y = H + rad * 0.6 - 0.1;
  g.add(oculus);
  const oculusRing = new THREE.Mesh(new THREE.TorusGeometry(1.65, 0.1, 8, 36),
    new THREE.MeshStandardMaterial({ color: pal.trim, metalness: 0.3, roughness: 0.5 }));
  oculusRing.rotation.x = Math.PI / 2; oculusRing.position.y = H + rad * 0.6 - 0.13;
  g.add(oculusRing);

  // 도어 프레임 + 명판
  for (const s of slots) {
    const a = s.angleDeg * D2R;
    const door = new THREE.Group();
    door.position.set(Math.cos(a) * (rad - 0.16), 0, Math.sin(a) * (rad - 0.16));
    door.rotation.y = Math.atan2(-Math.cos(a), -Math.sin(a));
    const hw = R.openingWidth / 2;
    const frameMat = new THREE.MeshStandardMaterial({ color: pal.trim, roughness: 0.75 });
    door.add(box(0.3, R.openingHeight, 0.36, frameMat, -hw - 0.15, R.openingHeight / 2, 0));
    door.add(box(0.3, R.openingHeight, 0.36, frameMat, hw + 0.15, R.openingHeight / 2, 0));
    door.add(box(R.openingWidth + 0.64, 0.3, 0.36, frameMat, 0, R.openingHeight + 0.15, 0));
    const label = signPlane(`${s.index} ${s.name}`, s.model, 3.1, 0.66, R.openingHeight + 0.62);
    door.add(label);
    g.add(door);
  }

  // 안내 키오스크
  const k = R.kiosk;
  const kiosk = new THREE.Group();
  kiosk.position.set(k.pos[0], 0, k.pos[2]);
  kiosk.rotation.y = (k.rotYDeg || 0) * D2R;
  const deskMat = new THREE.MeshStandardMaterial({ color: '#e6dcc8', roughness: 0.55 });
  const arc = new THREE.Mesh(new THREE.CylinderGeometry(1.85, 1.95, 1.02, 24, 1, false, -1.0, 2.0), deskMat);
  arc.position.y = 0.51;
  kiosk.add(arc);
  kiosk.add(blobShadow(2.15, 0.2));
  const top = new THREE.Mesh(new THREE.CylinderGeometry(1.98, 1.98, 0.08, 24, 1, false, -1.0, 2.0),
    new THREE.MeshStandardMaterial({ color: '#48525d', roughness: 0.4, metalness: 0.15 }));
  top.position.y = 1.06;
  kiosk.add(top);

  // 코스 안내는 카운터 상판에 눕힌 '지도 테이블'로 보여준다
  const tableCanvas = document.createElement('canvas');
  tableCanvas.width = 1024; tableCanvas.height = 420;
  const tx2 = tableCanvas.getContext('2d');
  tx2.fillStyle = '#232a31'; tx2.fillRect(0, 0, 1024, 420);
  tx2.strokeStyle = 'rgba(217,178,113,0.5)'; tx2.lineWidth = 3;
  tx2.strokeRect(12, 12, 1000, 396);
  tx2.fillStyle = '#d9b271'; tx2.textAlign = 'left';
  tx2.font = '600 34px "Apple SD Gothic Neo","Malgun Gothic",system-ui,sans-serif';
  tx2.fillText('관람 코스 안내', 40, 66);
  tx2.fillStyle = 'rgba(246,241,230,0.55)';
  tx2.font = '400 20px system-ui,sans-serif';
  tx2.fillText('이 테이블을 누르면 세 코스가 열립니다', 40, 100);
  (k.courses || []).forEach((c, i) => {
    const colW = 300, x0 = 40 + i * (colW + 20), y0 = 140;
    tx2.fillStyle = 'rgba(255,255,255,0.05)';
    tx2.fillRect(x0, y0, colW, 230);
    tx2.strokeStyle = 'rgba(217,178,113,0.35)'; tx2.lineWidth = 2;
    tx2.strokeRect(x0, y0, colW, 230);
    tx2.fillStyle = '#f6f1e6';
    tx2.font = '600 26px "Apple SD Gothic Neo","Malgun Gothic",system-ui,sans-serif';
    tx2.fillText(String(c.title).slice(0, 12), x0 + 20, y0 + 46);
    tx2.fillStyle = 'rgba(246,241,230,0.6)';
    tx2.font = '400 18px "Apple SD Gothic Neo","Malgun Gothic",system-ui,sans-serif';
    const words = String(c.subtitle).split(' ');
    let line = '', yy = y0 + 84;
    for (const w of words) {
      const t = line ? line + ' ' + w : w;
      if (tx2.measureText(t).width > colW - 40) { tx2.fillText(line, x0 + 20, yy); yy += 26; line = w; } else line = t;
    }
    if (line) tx2.fillText(line, x0 + 20, yy);
    tx2.fillStyle = '#d9b271';
    tx2.font = '600 20px system-ui,sans-serif';
    tx2.fillText(`약 ${c.minutes}분 · ${c.stops.length}곳`, x0 + 20, y0 + 200);
  });
  const tableTex = new THREE.CanvasTexture(tableCanvas);
  tableTex.colorSpace = THREE.SRGBColorSpace;
  const tableTop = new THREE.Mesh(new THREE.PlaneGeometry(2.3, 0.94),
    new THREE.MeshBasicMaterial({ map: tableTex, toneMapped: false }));
  tableTop.rotation.x = -Math.PI / 2;
  tableTop.rotation.z = 0;
  tableTop.position.set(0, 1.115, 1.05);
  kiosk.add(tableTop);

  const kioskHit = new THREE.Mesh(new THREE.CylinderGeometry(2.0, 2.0, 1.6, 20, 1, false, -1.05, 2.1),
    new THREE.MeshBasicMaterial({ visible: false }));
  kioskHit.position.y = 0.8;
  kioskHit.userData = { kind: 'kiosk' };
  kiosk.add(kioskHit);
  deps.interactives.push({ mesh: kioskHit, kind: 'kiosk', label: '관람 코스 안내' });
  g.add(kiosk);

  // 로툰다 벤치
  for (const ang of [30, 210]) {
    const b = buildBench(3.0, { metal: true }, mats);
    const a = ang * D2R;
    b.position.set(Math.cos(a) * 5.7, 0, Math.sin(a) * 5.7);
    b.rotation.y = -a + Math.PI / 2;
    g.add(b);
    const hit = new THREE.Mesh(new THREE.BoxGeometry(3.0, 1.0, 0.9), new THREE.MeshBasicMaterial({ visible: false }));
    hit.position.set(b.position.x, 0.5, b.position.z);
    hit.rotation.y = b.rotation.y;
    g.add(hit);
    deps.seats.push({
      hit, seatPos: V(b.position.x, 0.52, b.position.z),
      facing: b.rotation.y + Math.PI, label: '로툰다 벤치', zoneId: 'rotunda'
    });
  }

  const lamp = new THREE.PointLight('#fff2dc', 1, 28, 1.5);
  lamp.position.set(0, H - 1.4, 0);
  addLight(g, deps, 'rotunda', lamp, 58);

  deps.areas.push({ kind: 'circle', key: 'rotunda', c: [0, 0], r: rad - 0.5, zoneId: 'rotunda' });
  deps.zones.rotunda = { id: 'rotunda', name: R.name, group: g, center: [0, 0], radius: rad, kind: 'rotunda' };
  return g;
}

/* ── 복도 ───────────────────────────────────────────────── */
function buildCorridor(slot, mats, deps) {
  const r = slot.room;
  const zStart = r.depth / 2;                  // 방 앞벽
  const zEnd = slot.distance - 8.1;            // 로툰다 벽 안쪽
  const L = zEnd - zStart;
  if (L <= 0.2) return null;
  const g = new THREE.Group();
  const zc = (zStart + zEnd) / 2;
  const pal = r.palette || {};
  const wallMat = new THREE.MeshStandardMaterial({ color: pal.trim || '#cdc5b4', roughness: 0.9 });
  const floorMat = new THREE.MeshStandardMaterial({ color: pal.floor || '#cfc6b2', roughness: 0.7 });
  const ceilMat = new THREE.MeshStandardMaterial({ color: '#efe9dc', roughness: 0.95 });

  const floor = new THREE.Mesh(new THREE.PlaneGeometry(CORRIDOR_W, L), floorMat);
  floor.rotation.x = -Math.PI / 2; floor.position.set(0, 0.001, zc);
  g.add(floor);
  const ceil = new THREE.Mesh(new THREE.PlaneGeometry(CORRIDOR_W, L), ceilMat);
  ceil.rotation.x = Math.PI / 2; ceil.position.set(0, CORRIDOR_H, zc);
  g.add(ceil);
  g.add(box(0.24, CORRIDOR_H, L, wallMat, -CORRIDOR_W / 2 - 0.12, CORRIDOR_H / 2, zc));
  g.add(box(0.24, CORRIDOR_H, L, wallMat, CORRIDOR_W / 2 + 0.12, CORRIDOR_H / 2, zc));
  // 벽등 (은은한 빛)
  for (let i = 0; i < Math.max(1, Math.round(L / 5)); i++) {
    const z = zStart + 2 + i * 5;
    if (z > zEnd - 1) break;
    for (const s of [-1, 1]) {
      const lamp = new THREE.Mesh(new THREE.PlaneGeometry(0.5, 0.18),
        new THREE.MeshBasicMaterial({ color: '#ffe9c2', toneMapped: false }));
      lamp.position.set(s * (CORRIDOR_W / 2 - 0.02), 3.2, z);
      lamp.rotation.y = -s * Math.PI / 2;
      g.add(lamp);
    }
  }
  deps.areas.push({
    kind: 'rect', key: `${slot.id}-corridor`, zoneId: slot.id, c: [0, zc],
    halfW: CORRIDOR_W / 2 - 0.35, halfD: L / 2 + 0.4, rotY: 0, local: true
  });
  return g;
}

/* ── 방 골격 ─────────────────────────────────────────────── */
function buildShell(slot, mats, deps) {
  const r = slot.room;
  r.outdoor = !!slot.outdoor;           // 야외 여부는 슬롯이 정한다
  const W = r.width, D = r.depth, H = r.height || (r.outdoor ? 0 : 6);
  const pal = r.palette;
  const g = new THREE.Group(); g.name = slot.id;
  const t = 0.3;

  // 바닥 (야외는 정원이 잔디를 직접 깐다)
  let fmap;
  if (r.preset === 'uffizi') fmap = TEX.tiles(pal.floor, pal.floor2, 4);
  else if (r.preset === 'orsay' || r.preset === 'met') fmap = TEX.parquet(pal.floor, pal.floor2 || '#7a6448');
  else fmap = TEX.concrete(pal.floor, pal.floor2 || pal.floor);
  fmap.repeat.set(Math.max(2, W / 4), Math.max(2, D / 4));
  const floorMat = new THREE.MeshStandardMaterial({
    map: fmap, roughness: r.preset === 'orsay' ? 0.45 : 0.82,
    metalness: r.preset === 'moma' ? 0.06 : 0.02
  });
  if (!r.outdoor) {
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(W, D), floorMat);
    floor.rotation.x = -Math.PI / 2;
    g.add(floor);
  }

  if (!r.glass && !r.outdoor) {
    const wallMap = r.preset === 'met' ? TEX.hanji(pal.wall) : TEX.plaster(pal.wall2 || pal.wall);
    wallMap.repeat.set(Math.max(2, W / 3), 2);
    const wallMat = new THREE.MeshStandardMaterial({ map: wallMap, roughness: 0.94 });
    g.add(box(W + t * 2, H, t, wallMat, 0, H / 2, -D / 2 - t / 2));
    g.add(box(t, H, D, wallMat, -W / 2 - t / 2, H / 2, 0));
    g.add(box(t, H, D, wallMat, W / 2 + t / 2, H / 2, 0));
    const sideW = (W - DOOR_W) / 2;
    g.add(box(sideW, H, t, wallMat, -(DOOR_W / 2 + sideW / 2), H / 2, D / 2 + t / 2));
    g.add(box(sideW, H, t, wallMat, (DOOR_W / 2 + sideW / 2), H / 2, D / 2 + t / 2));
    g.add(box(DOOR_W, H - DOOR_H, t, wallMat, 0, DOOR_H + (H - DOOR_H) / 2, D / 2 + t / 2));
  } else {
    // 유리 파빌리온: 유리 벽 + 문 개구부
    const glass = mats.glass;
    g.add(box(W, H, 0.06, glass, 0, H / 2, -D / 2 + 0.03));
    g.add(box(0.06, H, D, glass, -W / 2 + 0.03, H / 2, 0));
    g.add(box(0.06, H, D, glass, W / 2 - 0.03, H / 2, 0));
    const sideW = (W - DOOR_W) / 2;
    g.add(box(sideW, H, 0.06, glass, -(DOOR_W / 2 + sideW / 2), H / 2, D / 2 - 0.03));
    g.add(box(sideW, H, 0.06, glass, (DOOR_W / 2 + sideW / 2), H / 2, D / 2 - 0.03));
    g.add(box(DOOR_W, H - DOOR_H, 0.06, glass, 0, DOOR_H + (H - DOOR_H) / 2, D / 2 - 0.03));
  }

  if (!r.outdoor && !r.glass) {
    const ceiling = new THREE.Mesh(new THREE.PlaneGeometry(W, D),
      new THREE.MeshStandardMaterial({ color: pal.ceiling || '#f0ece2', roughness: 0.96 }));
    ceiling.rotation.x = Math.PI / 2; ceiling.position.y = H;
    g.add(ceiling);
  }

  if (!r.outdoor) {
    const trimMat = new THREE.MeshStandardMaterial({ color: pal.trim, roughness: 0.7 });
    g.add(box(W, 0.14, 0.06, trimMat, 0, 0.07, -D / 2 + 0.03));
    g.add(box(0.06, 0.14, D, trimMat, -W / 2 + 0.03, 0.07, 0));
    g.add(box(0.06, 0.14, D, trimMat, W / 2 - 0.03, 0.07, 0));
    g.add(box(W, 0.12, 0.1, trimMat, 0, H - 0.2, -D / 2 + 0.05));
    g.add(box(0.1, 0.12, D, trimMat, -W / 2 + 0.05, H - 0.2, 0));
    g.add(box(0.1, 0.12, D, trimMat, W / 2 - 0.05, H - 0.2, 0));
    // 출입문 프레임 + 방 명판
    const frameMat = new THREE.MeshStandardMaterial({ color: pal.trim, roughness: 0.7 });
    g.add(box(0.2, DOOR_H, 0.44, frameMat, -DOOR_W / 2 - 0.1, DOOR_H / 2, D / 2 + 0.04));
    g.add(box(0.2, DOOR_H, 0.44, frameMat, DOOR_W / 2 + 0.1, DOOR_H / 2, D / 2 + 0.04));
    g.add(box(DOOR_W + 0.4, 0.24, 0.44, frameMat, 0, DOOR_H + 0.12, D / 2 + 0.04));
    const label = signPlane(`${slot.index} ${slot.name}`, slot.model, 3.8, 0.72, 0);
    label.position.set(0, DOOR_H + 0.78, D / 2 - 0.18);
    label.rotation.y = Math.PI;
    g.add(label);
  }
  return { group: g, W, D, H };
}

/* ── 프리셋 ─────────────────────────────────────────────── */
function presetUffizi(ctx, slot, mats, deps) {
  const { group: g, W, D } = ctx;
  const rug = new THREE.Mesh(new THREE.PlaneGeometry(6.2, 4.2),
    new THREE.MeshStandardMaterial({ color: '#6b4a35', roughness: 1 }));
  rug.rotation.x = -Math.PI / 2; rug.position.y = 0.012;
  g.add(rug);
  const win = new THREE.Mesh(new THREE.PlaneGeometry(1.5, 2.8),
    new THREE.MeshBasicMaterial({ map: TEX.landscape(), toneMapped: false }));
  win.position.set(-W / 2 + 0.1, 2.7, D / 2 - 1.8);
  win.rotation.y = Math.PI / 2;
  g.add(win);
  const warm = new THREE.PointLight('#ffd9a0', 1, 24, 1.5); warm.position.set(-2, 4.2, 2.6);
  addLight(g, deps, slot.id, warm, 55);
  const cool = new THREE.PointLight('#d3e3ff', 1, 24, 1.5); cool.position.set(4.5, 3.4, -2.5);
  addLight(g, deps, slot.id, cool, 32);
}

function presetOrsay(ctx, slot, mats, deps) {
  const { group: g, W, D, H } = ctx, r = slot.room;
  const w = r.window;
  const winGroup = new THREE.Group();
  winGroup.add(new THREE.Mesh(new THREE.PlaneGeometry(w.w, w.h),
    new THREE.MeshBasicMaterial({ map: TEX.landscape(), toneMapped: false })));
  const frameMat = new THREE.MeshStandardMaterial({ color: '#20242a', roughness: 0.6 });
  winGroup.add(box(w.w + 0.16, 0.12, 0.1, frameMat, 0, w.h / 2 + 0.06, 0.03));
  winGroup.add(box(w.w + 0.16, 0.12, 0.1, frameMat, 0, -w.h / 2 - 0.06, 0.03));
  winGroup.add(box(0.1, w.h, 0.1, frameMat, 0, 0, 0.03));
  winGroup.position.set(W / 2 - 0.16, 1.35 + w.h / 2, 1.0);
  winGroup.rotation.y = -Math.PI / 2;
  g.add(winGroup);

  for (const a of r.artworks) {
    const pl = wallPlacement(r, a.wall, a.u, a.v, a.height);
    const spot = new THREE.SpotLight('#fff0d2', 1, 14, 0.52, 0.72, 1.35);
    spot.position.set(pl.pos.x * 0.88, H - 0.6, pl.pos.z * 0.88);
    spot.target.position.copy(pl.pos);
    g.add(spot.target);
    addLight(g, deps, slot.id, spot, 130);
  }
  const fill = new THREE.PointLight('#b9c6d8', 1, 20, 1.5);
  fill.position.set(0, 3.2, 2.0);
  addLight(g, deps, slot.id, fill, 26);
}

function presetMet(ctx, slot, mats, deps) {
  const { group: g, W, D, H } = ctx, r = slot.room;
  const p = r.platform;
  g.add(box(W - 3.0, p.height, p.depth,
    new THREE.MeshStandardMaterial({ color: '#b8a37c', roughness: 0.9 }),
    0, p.height / 2, -D / 2 + p.depth / 2 + 0.02));

  for (const tb of r.tables) {
    const [tw, td] = tb.size;
    const tableMat = new THREE.MeshStandardMaterial({ color: '#5d452c', roughness: 0.5 });
    g.add(box(tw, 0.08, td, tableMat, tb.pos[0], tb.height, tb.pos[1]));
    for (const sx of [-1, 1]) for (const sz of [-1, 1]) {
      g.add(box(0.1, tb.height, 0.1, tableMat,
        tb.pos[0] + sx * (tw / 2 - 0.18), tb.height / 2, tb.pos[1] + sz * (td / 2 - 0.18)));
    }
    const art = deps.artworks[tb.art];
    const hs = buildArtworkFrame({ ...art, id: tb.art }, 'thin', 1.05, mats);
    hs.rotation.x = -Math.PI / 2;
    hs.position.set(tb.pos[0], tb.height + 0.05, tb.pos[1]);
    hs.userData.zoneId = slot.id;
    g.add(hs);
    deps.interactiveArt.push({ artId: tb.art, mesh: hs.userData.plane, zoneId: slot.id, frame: hs });
    const coverMat = new THREE.MeshStandardMaterial({
      color: '#dfeef2', transparent: true, opacity: 0.12, roughness: 0.05, depthWrite: false
    });
    g.add(box(tw - 0.1, 0.34, td - 0.1, coverMat, tb.pos[0], tb.height + 0.2, tb.pos[1]));
  }
  const strip = new THREE.Mesh(new THREE.PlaneGeometry(W - 4, 0.12),
    new THREE.MeshBasicMaterial({ color: '#f6ecd2', toneMapped: false }));
  strip.rotation.x = Math.PI / 2; strip.position.set(0, H - 0.07, -D / 2 + 2.2);
  g.add(strip);
  const wash = new THREE.PointLight('#ffeccd', 1, 22, 1.45);
  wash.position.set(0, H - 1.3, -D / 2 + 3.0);
  addLight(g, deps, slot.id, wash, 46);
}

function presetMoma(ctx, slot, mats, deps) {
  const { group: g, W, D, H } = ctx, r = slot.room;
  for (const pl of r.plinths) {
    const ph = pl.type === 'knot' ? 1.0 : 0.92;
    g.add(box(0.85, ph, 0.85,
      new THREE.MeshStandardMaterial({ color: '#f0efec', roughness: 0.8 }), pl.pos[0], ph / 2, pl.pos[1]));
    const sh = blobShadow(0.7, 0.2);
    sh.position.set(pl.pos[0], 0.02, pl.pos[1]);
    g.add(sh);
    const obj = new THREE.Group();
    if (pl.type === 'knot') {
      const knot = new THREE.Mesh(new THREE.TorusKnotGeometry(0.3, 0.1, 80, 12), mats.bronze);
      knot.position.y = 0.44; knot.rotation.x = 0.5;
      obj.add(knot);
    } else {
      const ring = new THREE.Mesh(new THREE.TorusGeometry(0.34, 0.09, 14, 36),
        new THREE.MeshStandardMaterial({ color: '#f4f2ee', roughness: 0.5 }));
      ring.position.y = 0.46; ring.rotation.y = 0.6;
      obj.add(ring);
      const ball = new THREE.Mesh(new THREE.SphereGeometry(0.16, 18, 12), mats.black);
      ball.position.set(0.16, 0.2, 0.1);
      obj.add(ball);
    }
    obj.position.set(pl.pos[0], ph, pl.pos[1]);
    g.add(obj);
  }
  const a1 = new THREE.PointLight('#ffffff', 1, 26, 1.4); a1.position.set(-3, H - 1.3, 2);
  addLight(g, deps, slot.id, a1, 58);
  const a2 = new THREE.PointLight('#f2f6ff', 1, 26, 1.4); a2.position.set(3.5, H - 1.3, -1.5);
  addLight(g, deps, slot.id, a2, 54);
}

function presetPavilion(ctx, slot, mats, deps) {
  const { group: g, W, D, H } = ctx, r = slot.room;
  const fm = new THREE.MeshStandardMaterial({ color: '#f7faf8', roughness: 0.5, metalness: 0.15 });
  for (let i = 0; i <= 6; i++) {
    const x = -W / 2 + (W / 6) * i;
    g.add(box(0.12, H, 0.12, fm, x, H / 2, -D / 2 + 0.08));
    if (Math.abs(x) > DOOR_W / 2 + 0.2) g.add(box(0.12, H, 0.12, fm, x, H / 2, D / 2 - 0.08));
  }
  for (let i = 0; i <= 5; i++) {
    const z = -D / 2 + (D / 5) * i;
    g.add(box(0.12, H, 0.12, fm, -W / 2 + 0.08, H / 2, z));
    g.add(box(0.12, H, 0.12, fm, W / 2 - 0.08, H / 2, z));
  }
  // 천창 지붕
  const rg = new THREE.Mesh(new THREE.PlaneGeometry(W, D), new THREE.MeshStandardMaterial({
    color: '#e8f6fb', transparent: true, opacity: 0.14, roughness: 0.05, side: THREE.DoubleSide, depthWrite: false
  }));
  rg.rotation.x = Math.PI / 2; rg.position.y = H;
  g.add(rg);
  for (let i = 0; i <= 8; i++) g.add(box(0.07, 0.1, D, fm, -W / 2 + (W / 8) * i, H - 0.03, 0));
  for (let i = 0; i <= 7; i++) g.add(box(W, 0.1, 0.07, fm, 0, H - 0.03, -D / 2 + (D / 7) * i));

  for (const p of r.partitions || []) {
    const part = new THREE.Group();
    part.position.set(p.pos[0], 0, p.pos[1]);
    part.rotation.y = (p.rotYDeg || 0) * D2R;
    part.add(box(p.len, 4.2, 0.18,
      new THREE.MeshStandardMaterial({ color: '#fbfbf9', roughness: 0.85 }), 0, 2.1, 0));
    part.add(box(p.len + 0.1, 0.1, 0.24,
      new THREE.MeshStandardMaterial({ color: '#d9dbd6', roughness: 0.6 }), 0, 4.2, 0));
    part.add(box(p.len + 0.3, 0.08, 0.5,
      new THREE.MeshStandardMaterial({ color: '#cfd2cc', roughness: 0.7 }), 0, 0.04, 0));
    g.add(part);
  }
  for (const bd of r.flowerBeds || []) {
    const [bw, bd2] = bd.size;
    g.add(box(bw, 0.5, bd2, new THREE.MeshStandardMaterial({ color: '#b9a98b', roughness: 0.9 }), bd.pos[0], 0.25, bd.pos[1]));
    g.add(box(bw - 0.16, 0.06, bd2 - 0.16, new THREE.MeshStandardMaterial({ color: '#4c3a26', roughness: 1 }), bd.pos[0], 0.5, bd.pos[1]));
    g.add(clusterFlowers(bd.pos[0], bd.pos[1], bw - 0.3, bd2 - 0.3, 26, 0.53));
  }
  const sign = signPlane(r.exhibition.title, r.exhibition.note, 4.6, 0.9, 0);
  sign.position.set(0, 4.85, -4.32);
  g.add(sign);

  const sun = new THREE.DirectionalLight('#fff6e2', 1);
  sun.position.set(-7, 16, 7);
  sun.target.position.set(0, 0, 0);
  g.add(sun.target);
  addLight(g, deps, slot.id, sun, 2.3);
  // 파티션 양면과 안쪽 벽을 채우는 부드러운 실내광
  const fill1 = new THREE.PointLight('#f2f7f4', 1, 22, 1.5);
  fill1.position.set(-1.5, 4.2, 2.0);
  addLight(g, deps, slot.id, fill1, 55);
}

/* ── 꽃 군락 ────────────────────────────────────────────── */
const FLOWER_COLORS = ['#e05a6b', '#f2c14e', '#e88fb4', '#f7f2e3', '#f28c4a', '#b57fd0'];
function clusterFlowers(cx, cz, w, d, count, y = 0.5) {
  const g = new THREE.Group();
  const stemMat = new THREE.MeshStandardMaterial({ color: '#4d6b32', roughness: 0.9 });
  const rng = (() => { let s = 99; return () => (s = (s * 16807) % 2147483647) / 2147483647; })();
  for (let i = 0; i < count; i++) {
    const x = cx + (rng() - 0.5) * w, z = cz + (rng() - 0.5) * d;
    const h = 0.18 + rng() * 0.26;
    const stem = new THREE.Mesh(new THREE.CylinderGeometry(0.008, 0.01, h, 5), stemMat);
    stem.position.set(x, y + h / 2, z);
    g.add(stem);
    const bloom = new THREE.Mesh(new THREE.SphereGeometry(0.045 + rng() * 0.035, 7, 5),
      new THREE.MeshStandardMaterial({ color: FLOWER_COLORS[Math.floor(rng() * FLOWER_COLORS.length)], roughness: 0.8 }));
    bloom.position.set(x, y + h, z);
    bloom.scale.y = 0.75;
    g.add(bloom);
  }
  return g;
}

// 로댕 <생각하는 사람> 스타일화 조각
function buildThinker(mats, h = 2.1) {
  const g = new THREE.Group();
  const bronze = new THREE.MeshStandardMaterial({ color: '#5f5344', metalness: 0.8, roughness: 0.42 });
  const s = h / 2.1;
  g.add(box(0.9 * s, 0.16 * s, 0.7 * s, bronze, 0, 0.55 * s, 0));
  const rock = new THREE.Mesh(new THREE.DodecahedronGeometry(0.8 * s, 0), bronze);
  rock.position.set(0, 0.32 * s, 0); rock.scale.y = 0.6;
  g.add(rock);
  const hip = new THREE.Mesh(new THREE.SphereGeometry(0.28 * s, 14, 10), bronze);
  hip.position.set(0, 0.72 * s, 0); hip.scale.set(1, 0.8, 0.9);
  g.add(hip);
  const torso = new THREE.Mesh(new THREE.CapsuleGeometry(0.24 * s, 0.42 * s, 6, 12), bronze);
  torso.position.set(0, 1.0 * s, 0.07 * s);
  torso.rotation.x = 0.55;
  g.add(torso);
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.17 * s, 16, 12), bronze);
  head.position.set(0, 1.3 * s, 0.26 * s);
  g.add(head);
  for (const sgn of [-1, 1]) {
    const upper = new THREE.Mesh(new THREE.CapsuleGeometry(0.075 * s, 0.36 * s, 5, 8), bronze);
    upper.position.set(sgn * 0.24 * s, 1.04 * s, 0.16 * s);
    upper.rotation.set(0.9, 0, sgn * 0.18);
    g.add(upper);
    const fore = new THREE.Mesh(new THREE.CapsuleGeometry(0.065 * s, 0.34 * s, 5, 8), bronze);
    fore.position.set(sgn * 0.14 * s, 1.2 * s, 0.3 * s);
    fore.rotation.set(2.0, 0, sgn * 0.35);
    g.add(fore);
  }
  for (const sgn of [-1, 1]) {
    const thigh = new THREE.Mesh(new THREE.CapsuleGeometry(0.11 * s, 0.42 * s, 5, 8), bronze);
    thigh.position.set(sgn * 0.19 * s, 0.66 * s, 0.2 * s);
    thigh.rotation.x = 1.5;
    g.add(thigh);
    const shin = new THREE.Mesh(new THREE.CapsuleGeometry(0.09 * s, 0.44 * s, 5, 8), bronze);
    shin.position.set(sgn * 0.19 * s, 0.4 * s, 0.42 * s);
    shin.rotation.x = 0.3;
    g.add(shin);
    const foot = new THREE.Mesh(new THREE.BoxGeometry(0.14 * s, 0.08 * s, 0.26 * s), bronze);
    foot.position.set(sgn * 0.19 * s, 0.06 * s, 0.52 * s);
    g.add(foot);
  }
  return g;
}

// 《바람의 고리》
function buildWindRing(mats, h = 2.6) {
  const g = new THREE.Group();
  const steel = new THREE.MeshStandardMaterial({ color: '#b9c4c9', metalness: 0.95, roughness: 0.18 });
  g.add(cyl(0.5, 0.62, 0.25, new THREE.MeshStandardMaterial({ color: '#9aa3a6', metalness: 0.6, roughness: 0.4 }), 0, 0.12, 0, 20));
  [0.75, 0.6, 0.45].forEach((r, i) => {
    const ring = new THREE.Mesh(new THREE.TorusGeometry(r, 0.055, 12, 44), steel);
    ring.position.set(Math.sin(i * 1.1) * 0.32, 0.9 + i * 0.5, Math.cos(i * 1.1) * 0.1);
    ring.rotation.set(1.1 + i * 0.12, i * 0.7, 0.2);
    g.add(ring);
  });
  return g;
}

/* ── 야외 정원 ──────────────────────────────────────────── */
function buildGarden(ctx, slot, mats, deps) {
  const { group: g, W, D } = ctx, r = slot.room, pal = r.palette;
  const grassMap = TEX.grass(pal.grass, pal.grass2);
  grassMap.repeat.set(W / 5, D / 5);
  const grass = new THREE.Mesh(new THREE.PlaneGeometry(W, D),
    new THREE.MeshStandardMaterial({ map: grassMap, roughness: 1 }));
  grass.rotation.x = -Math.PI / 2;
  g.add(grass);

  const gravelMap = TEX.gravel(pal.gravel, '#b3a385');
  gravelMap.repeat.set(2, 8);
  const gravelMat = new THREE.MeshStandardMaterial({ map: gravelMap, roughness: 1 });
  const path = new THREE.Mesh(new THREE.PlaneGeometry(4.4, 22), gravelMat);
  path.rotation.x = -Math.PI / 2; path.position.set(0, 0.02, 2.0);
  g.add(path);
  const plaza = new THREE.Mesh(new THREE.CircleGeometry(4.6, 40), gravelMat);
  plaza.rotation.x = -Math.PI / 2; plaza.position.set(0, 0.025, -2.0);
  g.add(plaza);
  for (const [x, z, ang] of [[-5.4, -4.2, 0.9], [5.4, -4.4, -0.9]]) {
    const side = new THREE.Mesh(new THREE.PlaneGeometry(2.6, 8.0), gravelMat);
    side.rotation.x = -Math.PI / 2; side.rotation.z = ang; side.position.set(x, 0.03, z);
    g.add(side);
  }

  // 분수
  g.add(cyl(1.9, 2.0, 0.55, new THREE.MeshStandardMaterial({ color: pal.stone, roughness: 0.85 }), 0, 0.27, -2.0, 28));
  const water = new THREE.Mesh(new THREE.CircleGeometry(1.75, 28),
    new THREE.MeshStandardMaterial({ map: TEX.water(), roughness: 0.15, metalness: 0.35 }));
  water.rotation.x = -Math.PI / 2; water.position.set(0, 0.56, -2.0);
  g.add(water);
  g.add(cyl(0.12, 0.2, 0.9, new THREE.MeshStandardMaterial({ color: pal.stone, roughness: 0.8 }), 0, 0.95, -2.0, 12));
  const spray = new THREE.Mesh(new THREE.ConeGeometry(0.42, 0.85, 12, 1, true),
    new THREE.MeshStandardMaterial({ color: '#dceff7', transparent: true, opacity: 0.26, roughness: 0.1, side: THREE.DoubleSide }));
  spray.position.set(0, 1.65, -2.0);
  g.add(spray);

  // 헤지 경계 (앞쪽은 출입구를 비운다)
  const hedgeMap = TEX.hedge(pal.hedge);
  hedgeMap.repeat.set(10, 1);
  const hedgeMat = new THREE.MeshStandardMaterial({ map: hedgeMap, roughness: 1 });
  const hh = 1.35;
  const gateW = 6.2;
  g.add(box((W - gateW) / 2, hh, 0.7, hedgeMat, -(gateW / 2 + (W - gateW) / 4), hh / 2, D / 2 - 0.35));
  g.add(box((W - gateW) / 2, hh, 0.7, hedgeMat, (gateW / 2 + (W - gateW) / 4), hh / 2, D / 2 - 0.35));
  g.add(box(0.7, hh, D, hedgeMat, -W / 2 + 0.35, hh / 2, 0));
  g.add(box(0.7, hh, D, hedgeMat, W / 2 - 0.35, hh / 2, 0));
  g.add(box(W, hh, 0.7, hedgeMat, 0, hh / 2, -D / 2 + 0.35));
  // 출입구 아치
  const archMat = new THREE.MeshStandardMaterial({ color: pal.stone, roughness: 0.9 });
  g.add(box(0.7, 3.4, 0.7, archMat, -3.0, 1.7, D / 2 - 0.35));
  g.add(box(0.7, 3.4, 0.7, archMat, 3.0, 1.7, D / 2 - 0.35));
  g.add(box(6.8, 0.5, 0.7, archMat, 0, 3.6, D / 2 - 0.35));

  // 나무
  const barkMat = new THREE.MeshStandardMaterial({ color: pal.bark, roughness: 0.95 });
  const leafMats = [
    new THREE.MeshStandardMaterial({ color: pal.leaf, roughness: 0.95 }),
    new THREE.MeshStandardMaterial({ color: pal.leafLight, roughness: 0.95 }),
    new THREE.MeshStandardMaterial({ color: '#4b6b38', roughness: 0.95 })
  ];
  const rng = (() => { let s = 7; return () => (s = (s * 48271) % 2147483647) / 2147483647; })();
  for (const [tx, tz] of r.trees) {
    const th = 2.6 + rng() * 1.6;
    g.add(cyl(0.15, 0.26, th, barkMat, tx, th / 2, tz, 8));
    for (let i = 0; i < 3; i++) {
      const ros = 1.0 + rng() * 0.6;
      const blob = new THREE.Mesh(new THREE.IcosahedronGeometry(ros, 1), leafMats[i % leafMats.length]);
      blob.position.set(tx + (rng() - 0.5) * 1.3, th + 0.25 + i * 0.5 + rng() * 0.3, tz + (rng() - 0.5) * 1.3);
      blob.scale.y = 0.85;
      g.add(blob);
    }
    const sh = blobShadow(1.5, 0.2);
    sh.position.set(tx, 0.04, tz);
    g.add(sh);
  }

  for (const [fx, fz, fw, fd] of [[-9.5, 8.6, 5.0, 2.2], [9.6, 8.4, 5.2, 2.2], [-12.4, 2.0, 2.6, 5.0], [12.6, 1.4, 2.6, 5.4]]) {
    g.add(clusterFlowers(fx, fz, fw, fd, 22, 0.05));
  }

  // 야외 조각
  for (const sc of r.sculptures || []) {
    const art = deps.artworks[sc.art];
    if (!art) continue;
    const sg = new THREE.Group();
    sg.position.set(sc.pos[0], 0, sc.pos[1]);
    sg.rotation.y = (sc.rotYDeg || 0) * D2R;
    const plinthH = 0.72;
    sg.add(box(1.5, plinthH, 1.5,
      new THREE.MeshStandardMaterial({ color: pal.stone, roughness: 0.9 }), 0, plinthH / 2, 0));
    const sh = blobShadow(1.25, 0.24);
    sh.position.y = 0.03;
    sg.add(sh);
    const obj = sc.art === 'thinker' ? buildThinker(mats, sc.height || 2.1) : buildWindRing(mats, sc.height || 2.6);
    obj.position.y = plinthH;
    sg.add(obj);
    const hit = new THREE.Mesh(new THREE.CylinderGeometry(1.4, 1.4, plinthH + (sc.height || 2), 10),
      new THREE.MeshBasicMaterial({ visible: false }));
    hit.position.y = (plinthH + (sc.height || 2)) / 2;
    hit.userData = { kind: 'artwork', artId: sc.art };
    sg.add(hit);
    deps.interactiveArt.push({ artId: sc.art, mesh: hit, zoneId: slot.id, sculpture: true });
    const plaque = new THREE.Mesh(new THREE.PlaneGeometry(0.72, 0.5),
      new THREE.MeshBasicMaterial({
        map: signTexture(art.title, art.artist, { w: 360, h: 250, bg: '#e9e3d4', fg: '#2a2a26', border: 'rgba(0,0,0,0.2)' }),
        toneMapped: false
      }));
    plaque.position.set(0.95, 0.86, 0.62);
    plaque.rotation.y = -0.6;
    sg.add(plaque);
    g.add(sg);
  }

  // 🎨 은서 개인전 포털
  const portal = r.portal;
  const pg = new THREE.Group();
  pg.position.set(portal.pos[0], 0, portal.pos[1]);
  pg.rotation.y = (portal.rotYDeg || 0) * D2R;
  const stoneMat = new THREE.MeshStandardMaterial({ color: '#cdc4b0', roughness: 0.9 });
  pg.add(box(0.5, 3.0, 0.5, stoneMat, -1.5, 1.5, 0));
  pg.add(box(0.5, 3.0, 0.5, stoneMat, 1.5, 1.5, 0));
  const archTop = new THREE.Mesh(new THREE.TorusGeometry(1.5, 0.24, 10, 26, Math.PI), stoneMat);
  archTop.position.y = 3.0;
  pg.add(archTop);
  const roseMat = new THREE.MeshStandardMaterial({ color: '#c8667f', roughness: 0.85 });
  const leafMat = new THREE.MeshStandardMaterial({ color: '#5d7f4a', roughness: 0.95 });
  for (let i = 0; i < 26; i++) {
    const a = Math.PI * i / 25;
    const b = new THREE.Mesh(new THREE.IcosahedronGeometry(0.1 + (i % 3) * 0.04, 0), i % 3 ? leafMat : roseMat);
    b.position.set(Math.cos(a) * 1.5, 3.0 + Math.sin(a) * 1.5, 0);
    pg.add(b);
  }
  const curtain = new THREE.Mesh(new THREE.PlaneGeometry(2.6, 3.0),
    new THREE.MeshBasicMaterial({ color: '#f3e7ee', transparent: true, opacity: 0.3, side: THREE.DoubleSide }));
  curtain.position.y = 1.5;
  pg.add(curtain);
  const signCanvas = document.createElement('canvas'); signCanvas.width = 640; signCanvas.height = 220;
  const sc2 = signCanvas.getContext('2d');
  sc2.fillStyle = '#f7eef2'; sc2.fillRect(0, 0, 640, 220);
  sc2.strokeStyle = '#c8667f'; sc2.lineWidth = 6; sc2.strokeRect(8, 8, 624, 204);
  sc2.fillStyle = '#7a3f52'; sc2.textAlign = 'center';
  sc2.font = '600 52px "Apple SD Gothic Neo","Malgun Gothic",system-ui,sans-serif';
  sc2.fillText(portal.title, 320, 92);
  sc2.font = 'italic 400 34px Georgia,serif';
  sc2.fillStyle = '#a2647a';
  sc2.fillText(portal.tagline, 320, 150);
  sc2.font = '400 20px system-ui,sans-serif'; sc2.fillStyle = '#9b8d92';
  sc2.fillText('coming soon', 320, 186);
  const stex = new THREE.CanvasTexture(signCanvas); stex.colorSpace = THREE.SRGBColorSpace;
  const signMesh = new THREE.Mesh(new THREE.PlaneGeometry(2.4, 0.82),
    new THREE.MeshBasicMaterial({ map: stex, toneMapped: false }));
  signMesh.position.set(0, 2.35, 0.08);
  pg.add(signMesh);
  const portalHit = new THREE.Mesh(new THREE.BoxGeometry(3.4, 3.6, 0.7), new THREE.MeshBasicMaterial({ visible: false }));
  portalHit.position.y = 1.8;
  portalHit.userData = { kind: 'portal' };
  pg.add(portalHit);
  deps.interactives.push({ mesh: portalHit, kind: 'portal', label: portal.title });
  g.add(pg);

  const sun = new THREE.DirectionalLight('#fffaf0', 1);
  sun.position.set(16, 28, 10);
  sun.target.position.set(0, 0, 0);
  g.add(sun.target);
  addLight(g, deps, slot.id, sun, 3.4);
  return g;
}

/* ── 슬롯(방 하나) 짓기 ─────────────────────────────────── */
export function buildSlot(slot, layout, mats, deps) {
  const ctx = buildShell(slot, mats, deps);  const { group: g, W, D, H } = ctx;
  const r = slot.room;

  if (r.preset === 'uffizi') presetUffizi(ctx, slot, mats, deps);
  if (r.preset === 'orsay') presetOrsay(ctx, slot, mats, deps);
  if (r.preset === 'met') presetMet(ctx, slot, mats, deps);
  if (r.preset === 'moma') presetMoma(ctx, slot, mats, deps);
  if (r.preset === 'pavilion') presetPavilion(ctx, slot, mats, deps);
  if (r.preset === 'garden') buildGarden(ctx, slot, mats, deps);

  for (const a of r.artworks || []) {
    const art = deps.artworks[a.art];
    if (!art) continue;
    const pl = wallPlacement(r, a.wall, a.u, a.v, a.height);
    const h = Math.min(a.height || art.defaultHeight || 2.2, H - 1.2);
    const frame = buildArtworkFrame({ ...art, id: a.art }, a.style || 'gold', h, mats);
    frame.position.copy(pl.pos);
    frame.rotation.y = pl.rotY;
    frame.userData.zoneId = slot.id;
    g.add(frame);
    deps.interactiveArt.push({ artId: a.art, mesh: frame.userData.plane, zoneId: slot.id, frame });
  }

  for (const b of r.benches || []) {
    const bench = buildBench(b.len || 3.2, { back: !!r.outdoor }, mats);
    bench.position.set(b.pos[0], 0, b.pos[1]);
    bench.rotation.y = (b.rotYDeg || 0) * D2R;
    g.add(bench);
    const hit = new THREE.Mesh(new THREE.BoxGeometry(b.len || 3.2, 1.0, 0.9), new THREE.MeshBasicMaterial({ visible: false }));
    hit.position.set(b.pos[0], 0.5, b.pos[1]);
    hit.rotation.y = bench.rotation.y;
    g.add(hit);
    deps.seats.push({
      hit, seatPos: V(b.pos[0], 0.52, b.pos[1]),
      facing: bench.rotation.y + Math.PI, label: b.label, zoneId: slot.id
    });
  }

  if (!deps.lights.some((l) => l.zoneId === slot.id)) {
    const l = new THREE.PointLight('#fff4e0', 1, 22, 1.5);
    l.position.set(0, H - 1.2, 0);
    addLight(g, deps, slot.id, l, 45);
  }

  deps.areas.push({
    kind: 'rect', key: slot.id, zoneId: slot.id,
    c: [0, 0], halfW: W / 2 - 0.55, halfD: D / 2 - 0.55, rotY: 0, local: true
  });
  deps.zones[slot.id] = {
    id: slot.id, name: slot.name, shortName: slot.shortName || slot.name,
    group: g, center: [0, 0], kind: 'room', preset: r.preset,
    radius: Math.max(W, D) / 2, outdoor: !!slot.outdoor, index: slot.index, model: slot.model
  };
  return g;
}

export { buildCorridor, buildBench };
