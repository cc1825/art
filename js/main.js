// main.js — 메타버스 미술관 3D 프로토타입
import * as THREE from '../vendor/three.module.js';
import { TEX, ImageLoader } from './textures.js';
import { createMaterials, buildRotunda, buildSlot, buildCorridor, buildSky, buildSurroundings } from './builders.js';
import { slotTransform, localToWorld, areaDistance, prepareLayout, overlappingPairs } from './geometry.js';
import { Player } from './controls.js';
import { Minimap } from './minimap.js';
import { createUI } from './ui.js';

const IS_TOUCH = window.matchMedia('(pointer: coarse)').matches || 'ontouchstart' in window;
if (IS_TOUCH) document.body.classList.add('touch');

const canvas = document.getElementById('scene');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, IS_TOUCH ? 1.6 : 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;

const scene = new THREE.Scene();
scene.background = TEX.sky();
scene.fog = new THREE.Fog(0xdfe6ea, 55, 150);

const camera = new THREE.PerspectiveCamera(64, window.innerWidth / window.innerHeight, 0.08, 420);

let layout, artData, deps, player, minimap, ui, imgLoader;
const zoneArt = {};          // zoneId -> [artId]
const frameByArt = {};       // artId -> [frame]
const zoneState = {};        // zoneId -> idle|loading|loaded
let lastZoneCheck = 0;

boot().catch((err) => {
  console.error(err);
  const msg = document.querySelector('.load-msg');
  if (msg) msg.textContent = '불러오지 못했습니다: ' + err.message;
});

function setLoad(p, msg) {
  const el = document.getElementById('loading');
  if (!el) return;
  el.querySelector('.load-bar i').style.width = `${Math.round(p * 100)}%`;
  if (msg) el.querySelector('.load-msg').textContent = msg;
}

async function boot() {
  setLoad(0.08, '설계도와 작품 목록을 불러오는 중…');

  const [l, a] = await Promise.all([
    fetch('data/museum-layout.json').then((r) => r.json()),
    fetch('data/artworks.json').then((r) => r.json())
  ]);
  // 방사형 자동 확장: 작품 수에 맞춰 방 길이·중심 거리를 먼저 계산해 둔다(입구 위치는 고정)
  layout = prepareLayout(l, a.artworks);
  artData = a.artworks;
  ui = createUI({ layout, artworks: artData, goToArt, goToZone });

  setLoad(0.2, '중앙 로툰다와 복도를 짓는 중…');
  scene.add(new THREE.HemisphereLight(0xd8e6f0, 0x7a6f5c, 0.72));
  scene.add(buildSky());

  const mats = createMaterials();
  deps = {
    areas: [], zones: {}, lights: [], seats: [], interactives: [], interactiveArt: [],
    artworks: artData
  };

  const rotundaGroup = buildRotunda(layout, layout.slots, mats, deps);
  scene.add(rotundaGroup);

  layout.slots.forEach((slot, i) => {    const tf = slotTransform(slot);
    const holder = new THREE.Group();
    holder.position.set(tf.x, 0, tf.z);
    holder.rotation.y = tf.rotY;
    holder.name = `slot-${slot.id}`;
    holder.add(buildSlot(slot, layout, mats, deps));
    const corr = buildCorridor(slot, mats, deps);
    if (corr) holder.add(corr);
    scene.add(holder);
    setLoad(0.2 + 0.5 * (i + 1) / layout.slots.length, `${slot.index} ${slot.name} 짓는 중…`);
  });

  // 미술관을 둘러싼 녹지 — 온실 파빌리온 사방이 정원으로 보이게 (방 안으로는 절대 들어가지 않는다)
  scene.add(buildSurroundings(layout, deps));

  // 로컬 좌표 영역 → 월드 좌표
  const slotById = {};
  layout.slots.forEach((s) => { slotById[s.id] = slotTransform(s); });
  for (const area of deps.areas) {
    if (!area.local) continue;
    const zoneId = area.zoneId;
    const tf = slotById[zoneId];
    if (!tf) continue;
    const [wx, wz] = localToWorld(tf, area.c[0], area.c[1]);
    area.c = [wx, wz];
    area.rotY = tf.rotY;
    delete area.local;
  }
  for (const z of Object.values(deps.zones)) {
    if (z.id === 'rotunda') { z.worldCenter = [0, 0]; continue; }
    const tf = slotById[z.id];
    z.worldCenter = [tf.x, tf.z];
    z.rotY = tf.rotY;
  }

  // 벤치 좌표·방향을 월드로 변환
  for (const s of deps.seats) {
    if (s.zoneId === 'rotunda') continue;
    const tf = slotById[s.zoneId];
    if (!tf) continue;
    const [wx, wz] = localToWorld(tf, s.seatPos.x, s.seatPos.z);
    s.seatPos = new THREE.Vector3(wx, s.seatPos.y, wz);
    s.facing += tf.rotY;
  }

  // 작품 → 존 매핑
  for (const slot of layout.slots) {
    const ids = [];
    (slot.room.artworks || []).forEach((x) => ids.push(x.art));
    (slot.room.tables || []).forEach((x) => x.art && ids.push(x.art));
    (slot.room.sculptures || []).forEach((x) => x.art && ids.push(x.art));
    zoneArt[slot.id] = [...new Set(ids)];
  }

  // 픽 대상 등록
  scene.updateMatrixWorld(true);
  const pickables = [];
  for (const e of deps.interactiveArt) {
    e.mesh.userData.pick = { kind: 'art', artId: e.artId, zoneId: e.zoneId, entry: e };
    pickables.push(e.mesh);
    const frame = e.frame;
    if (!frameByArt[e.artId]) frameByArt[e.artId] = [];
    if (frame) frameByArt[e.artId].push(frame);
  }
  for (const s of deps.seats) {
    s.hit.userData.pick = { kind: 'seat', seat: s };
    pickables.push(s.hit);
  }
  for (const it of deps.interactives) {
    it.mesh.userData.pick = { kind: it.kind, label: it.label };
    pickables.push(it.mesh);
  }

  player = new Player(camera, layout, deps.areas);
  player.obstacles = collectObstacles(layout);
  player.onStandUp = () => ui.hideSitCard();   // 앉은 채 이동 입력 → 자동 일어서기 + 앉기 카드 닫기
  player.isWalkable = (x, z) => {
    for (const o of player.obstacles) {
      if ((x - o.x) ** 2 + (z - o.z) ** 2 < o.r * o.r) {
        // 이미 그 장애물 안(벤치에 앉았던 자리 등)에 서 있으면 빠져나올 수 있게 통과시킨다
        const inside = (player.pos.x - o.x) ** 2 + (player.pos.z - o.z) ** 2 < o.r * o.r;
        if (!inside) return false;
      }
    }
    for (const a of deps.areas) {
      if (pointIn(a, x, z)) return true;
    }
    return false;
  };

  minimap = new Minimap(document.getElementById('minimap'), layout, layout.slots, (zoneId, worldPt) => goToZone(zoneId, true, worldPt), deps.surroundings);

  const maxTex = IS_TOUCH ? 640 : 896;
  imgLoader = new ImageLoader({ maxSize: maxTex, concurrency: IS_TOUCH ? 2 : 3 });

  wireInput(pickables);
  wireButtons();
  window.addEventListener('resize', onResize);

  setLoad(0.85, '문을 여는 중…');
  setTimeout(() => {
    setLoad(1, '준비 완료');
    ui.hideLoading();
    enterZone('rotunda', true);
    warmUpTextures();
    // 시야에 바로 보이는 입구 작품(각 방의 정면 히어로)만 먼저 불러온다
    setTimeout(() => {
      layout.slots.forEach((slot) => {
        const first = (slot.room.artworks || []).find((a) => a.wall === 'Wall-1');
        if (first) loadArt(first.art, slot.id).catch(() => { });
      });
    }, 700);
  }, 260);

  window.__museum = {
    get zone() { return player.zoneId(); },
    get pos() { return { ...player.pos }; },
    camera,
    get eyeY() { return camera.position.y; },
    get mode() { return player.mode; },
    overlaps: () => overlappingPairs(layout),
    rooms: () => layout.slots.map((s) => ({ id: s.id, index: s.index, angleDeg: s.angleDeg, ...s.layout })),
    stats: () => ({ ...imgLoader.stats(), zones: { ...zoneState } }),
    info: () => ({
      calls: renderer.info.render.calls,
      triangles: renderer.info.render.triangles,
      textures: renderer.info.memory.textures,
      geometries: renderer.info.memory.geometries,
      lights: deps.lights.length
    }),
    teleport(zoneId, lx = 0, lz = 0, yawDeg = 0) {
      const tf = zoneId === 'rotunda' ? { x: 0, z: 0, rotY: 0 } : slotById[zoneId];
      const [wx, wz] = localToWorld(tf, lx, lz);
      player.pos.x = wx; player.pos.z = wz;
      player.yaw = yawDeg * Math.PI / 180 + (tf.rotY || 0);
      player.pitch = 0;
      player.mode = 'free';
      player.seatedBase = null;
      player.bob = 0;
      ui.hideSitCard();
      ensureZone(zoneId);
      enterZone(zoneId);
      currentZoneShown = zoneId;
    },
    layout, artData, deps, player, ui,
    get loader() { return imgLoader; },
    probe(nx = 0, ny = 0.5) {
      const rc = new THREE.Raycaster();
      rc.setFromCamera(new THREE.Vector2(nx, ny), camera);
      const hits = rc.intersectObjects(scene.children, true);
      return hits.slice(0, 4).map((h) => ({
        name: h.object.name, type: h.object.geometry?.type,
        color: h.object.material?.color?.getHexString(), map: !!h.object.material?.map,
        dist: Math.round(h.distance), point: h.point.toArray().map((v) => +v.toFixed(1)),
        parent: h.object.parent?.name || ''
      }));
    },
    goToZone, goToArt, openArt: (id) => openArtById(id),
    sitZone(zoneId) {
      const s = deps.seats.find((x) => x.zoneId === zoneId);
      if (s) doSit(s);
      return !!s;
    }
  };

  animate();
}

function pointIn(a, x, z) {
  if (a.kind === 'circle') {
    const dx = x - a.c[0], dz = z - a.c[1];
    return dx * dx + dz * dz <= a.r * a.r;
  }
  const dx = x - a.c[0], dz = z - a.c[1];
  const c = Math.cos(a.rotY || 0), s = Math.sin(a.rotY || 0);
  const lx = dx * c - dz * s, lz = dx * s + dz * c;
  return Math.abs(lx) <= a.halfW && Math.abs(lz) <= a.halfD;
}

// 가구/조형물 충돌 (원형 근사)
function collectObstacles(layout) {
  const obs = [];
  const k = layout.rotunda.kiosk;
  obs.push({ x: k.pos[0], z: k.pos[2], r: 2.0 });
  for (const ang of [30, 210]) {
    const a = ang * Math.PI / 180;
    obs.push({ x: Math.cos(a) * 5.7, z: Math.sin(a) * 5.7, r: 1.35 });
  }
  for (const slot of layout.slots) {
    const tf = slotTransform(slot);
    const add = (lx, lz, r) => {
      const [x, z] = localToWorld(tf, lx, lz);
      obs.push({ x, z, r });
    };
    for (const b of slot.room.benches || []) add(b.pos[0], b.pos[1], Math.max(1.0, (b.len || 3) * 0.36));
    for (const p of slot.room.plinths || []) add(p.pos[0], p.pos[1], 0.75);
    for (const t of slot.room.tables || []) add(t.pos[0], t.pos[1], 1.75);
    for (const s of slot.room.sculptures || []) add(s.pos[0], s.pos[1], 1.45);
    for (const f of slot.room.flowerBeds || []) add(f.pos[0], f.pos[1], Math.min(f.size[0], f.size[1]) * 0.55);
    if (slot.room.portal) add(slot.room.portal.pos[0], slot.room.portal.pos[1], 1.5);
    if (slot.room.preset === 'garden') add(0, -2.0, 2.3); // 분수
  }
  return obs;
}

/* ── 지연 텍스처 로딩 ─────────────────────────────────── */
// 첫 방문 순간에 텍스처 업로드가 몰려 끊기지 않도록, 한 프레임에 하나씩 미리 올려 둔다
function warmUpTextures() {
  const seen = new Set();
  const list = [];
  scene.traverse((o) => {
    const m = o.material;
    if (!m) return;
    const mats = Array.isArray(m) ? m : [m];
    for (const mat of mats) {
      for (const key of ['map', 'emissiveMap']) {
        const t = mat[key];
        if (t && t.image && !seen.has(t.uuid)) { seen.add(t.uuid); list.push(t); }
      }
    }
  });
  let i = 0;
  const step = () => {
    if (i < list.length) {
      try { renderer.initTexture(list[i]); } catch (e) { /* noop */ }
      i++;
      requestAnimationFrame(step);
    }
  };
  requestAnimationFrame(step);
}

function loadArt(artId, zoneId) {
  const art = artData[artId];
  if (!art || !art.image) return Promise.resolve(null);
  const frames = frameByArt[artId] || [];
  if (frames.length && frames[0].userData.__loaded) return Promise.resolve(null);
  // CORS 헤더가 없는 출처(메트 등)는 프록시를 먼저 쓴다 → 콘솔 오류 없이 로드
  const primary = art.proxy || art.image;
  const secondary = art.proxy ? art.image : null;
  return imgLoader.load(primary, secondary).then((res) => {
    if (!res) return null;
    // GPU 업로드가 한 프레임에 몰리지 않도록 프레임 경계에서 교체한다
    return new Promise((resolve) => {
      requestAnimationFrame(() => {
        frames.forEach((f) => {
          f.userData.setTexture(res.texture);
          if (res.aspect && Math.abs(res.aspect - (art.ratio || 1)) > 0.06) {
            art.ratio = res.aspect;
            f.userData.setSize(f.userData.height);
          }
          f.userData.__loaded = true;
        });
        // 캔버스가 첫 프레임에 업로드되지 않는 경우가 있어 다음 프레임에 한 번 더 올린다
        requestAnimationFrame(() => { res.texture.needsUpdate = true; });
        resolve(res);
      });
    });
  });
}

function ensureZone(zoneId) {
  if (!zoneId || zoneState[zoneId] === 'loading' || zoneState[zoneId] === 'loaded') return;
  const ids = (zoneArt[zoneId] || []).filter((id) => artData[id] && artData[id].image);
  const zone = deps.zones[zoneId];
  if (!ids.length) { zoneState[zoneId] = 'loaded'; return; }
  zoneState[zoneId] = 'loading';
  const quiet = performance.now() < 4000;   // 부팅 직후에는 토스트를 띄우지 않는다
  if (!quiet) ui.toast(`${zone ? zone.name : ''} · 그림 ${ids.length}점 불러오는 중`);
  // 한 장씩 순서대로 올린다 (동시 업로드에서 첫 텍스처가 비는 현상 회피)
  const seq = ids.reduce(
    (p, id) => p.then(() => loadArt(id, zoneId).catch(() => null)).then(() => new Promise((r) => setTimeout(r, 260))),
    Promise.resolve()
  );
  seq
    .then(() => {
      zoneState[zoneId] = 'loaded';
      zoneLoadedAt[zoneId] = performance.now();
      evictFarZones(zoneId);
      if (!quiet) ui.toast(`${zone ? zone.name : ''} · 준비 완료`);
    });
}

// 멀리 떨어진 존의 텍스처는 놓아준다 (긴 관람에도 메모리가 쌓이지 않도록)
const zoneLoadedAt = {};
function evictFarZones(keepId) {
  const loaded = Object.keys(zoneState).filter((z) => zoneState[z] === 'loaded' && z !== keepId && z !== 'rotunda');
  if (loaded.length <= 4) return;
  const cur = deps.zones[keepId];
  const far = loaded
    .filter((z) => {
      const zz = deps.zones[z];
      if (!zz || !cur) return false;
      return Math.hypot(zz.worldCenter[0] - cur.worldCenter[0], zz.worldCenter[1] - cur.worldCenter[1]) > 42;
    })
    .sort((a, b) => (zoneLoadedAt[a] || 0) - (zoneLoadedAt[b] || 0));
  if (!far.length) return;
  for (const z of far.slice(0, loaded.length - 4)) {
    for (const id of zoneArt[z] || []) {
      const frames = frameByArt[id] || [];
      for (const f of frames) {
        const ud = f.userData;
        if (!ud.__loaded) continue;
        if (ud.planeMat.map && ud.planeMat.map !== ud.placeholder) ud.planeMat.map.dispose();
        ud.planeMat.map = ud.placeholder;
        ud.planeMat.needsUpdate = true;
        ud.__loaded = false;
      }
      const art = artData[id];
      if (art) {
        imgLoader.cache.delete(art.image);
        if (art.proxy) imgLoader.cache.delete(art.proxy);
      }
    }
    zoneState[z] = 'idle';
  }
}

function enterZone(zoneId, first) {
  const z = deps.zones[zoneId];
  if (!z) return;
  document.querySelector('#zone-badge b').textContent = z.name;
  document.querySelector('#zone-badge span').textContent =
    z.id === 'rotunda' ? '6개의 공간 · 정원 포함' :
      (z.outdoor ? '야외 · 조각과 벤치' : (z.model || ''));
  if (!first) ui.showBanner(z.name, z.id === 'rotunda' ? '평면도에서 방을 눌러 바로 이동할 수 있어요' : '');
}

/* ── 이동 경로 ─────────────────────────────────────────── */
// 방 안에서 나갈 때·들어갈 때는 방 중앙(벤치·탁자가 있는 자리)을 지나지 않고 출입문을 거친다
function zoneLocal(zoneId, lz) {
  const z = deps.zones[zoneId];
  const slot = layout.slots.find((s) => s.id === zoneId);
  if (!z || !slot) return null;
  const tf = { x: z.worldCenter[0], z: z.worldCenter[1], rotY: z.rotY || 0 };
  return localToWorld(tf, 0, lz);
}

function doorPoint(zoneId) {
  const slot = layout.slots.find((s) => s.id === zoneId);
  if (!slot) return null;
  return zoneLocal(zoneId, slot.room.depth / 2 - 1.4);
}

function corridorMid(zoneId) {
  const slot = layout.slots.find((s) => s.id === zoneId);
  if (!slot) return null;
  const zStart = slot.room.depth / 2;
  const zEnd = slot.distance - 8.1;
  if (zEnd - zStart < 1.2) return null;
  return zoneLocal(zoneId, (zStart + zEnd) / 2);
}

function routeFromTo(sx, sz, tx, tz, targetZoneId) {
  const pts = [];
  const cur = player.currentArea();
  const curZone = cur ? cur.zoneId : null;
  const inCorridor = cur && cur.key && String(cur.key).endsWith('-corridor');

  // 이미 같은 방 안이면 곧장 간다
  if (curZone && targetZoneId && curZone === targetZoneId && !inCorridor) {
    return [[tx, tz]];
  }
  // 방에서 나가기: 출입문 → 복도 순서
  if (curZone && curZone !== 'rotunda') {
    if (!inCorridor) { const d = doorPoint(curZone); if (d) pts.push(d); }
    const m = corridorMid(curZone); if (m) pts.push(m);
  }
  if (targetZoneId === 'rotunda' || !targetZoneId) {
    pts.push([tx, tz]);
  } else {
    if (curZone !== 'rotunda' || inCorridor) pts.push([0, 0]);
    const m = corridorMid(targetZoneId); if (m) pts.push(m);
    const d = doorPoint(targetZoneId); if (d) pts.push(d);
    pts.push([tx, tz]);
  }
  return pts.filter((p, i, arr) => i === 0 || Math.hypot(p[0] - arr[i - 1][0], p[1] - arr[i - 1][1]) > 0.6);
}

function zoneAt(x, z) {
  for (const a of deps.areas) {
    if (pointIn(a, x, z)) return a.zoneId;
  }
  // 가장 가까운 존
  let best = 'rotunda', bd = Infinity;
  for (const z2 of Object.values(deps.zones)) {
    const d = Math.hypot(z2.worldCenter[0] - x, z2.worldCenter[1] - z);
    if (d < bd) { bd = d; best = z2.id; }
  }
  return best;
}

function goToZone(zoneId, warp, worldPt) {
  const z = deps.zones[zoneId];
  if (!z) return;
  ui.close();
  let target;
  if (warp && worldPt && player.isWalkable(worldPt.x, worldPt.z)) {
    target = [worldPt.x, worldPt.z];
  } else if (zoneId === 'rotunda') {
    target = [0, 1.5];
  } else if (z.outdoor) {
    target = localToWorld({ x: z.worldCenter[0], z: z.worldCenter[1], rotY: z.rotY }, 0, 6.5);
  } else {
    const slot = layout.slots.find((s) => s.id === zoneId);
    target = localToWorld({ x: z.worldCenter[0], z: z.worldCenter[1], rotY: z.rotY }, 0, slot.room.depth / 2 - 2.4);
  }
  if (warp) {
    if (player.mode === 'seated') { player.standUp(); ui.hideSitCard(); }
    player.route = null;
    player.routeOnArrive = null;
    player.mode = 'free';
    player.vel.x = player.vel.z = 0;
    player.pos.x = target[0];
    player.pos.z = target[1];
    player.pitch = 0;
    player.bob = 0;
    if (zoneId !== 'rotunda' && z.worldCenter) {
      const distC = Math.hypot(z.worldCenter[0] - target[0], z.worldCenter[1] - target[1]);
      if (distC > 0.5) player.faceTo(z.worldCenter[0], z.worldCenter[1]);
    }
    player.applyCamera();
    ensureZone(zoneId);
    enterZone(zoneId);
    currentZoneShown = zoneId;
    ui.toast(`${z.name} · 바로 이동`);
    return;
  }
  const route = routeFromTo(player.pos.x, player.pos.z, target[0], target[1], zoneId);
  player.walkTo(route, {
    speed: 4.6,
    onArrive: () => { ensureZone(player.zoneId()); }
  });
  ui.toast(`${z.name} · 걸어갑니다`);
}

function openArtById(artId) {
  const art = artData[artId];
  if (!art) return;
  const zoneId = Object.keys(zoneArt).find((z) => zoneArt[z].includes(artId));
  ui.showDocent(art, zoneId && deps.zones[zoneId] ? deps.zones[zoneId].name : '');
}

function approachArt(entry) {
  const art = artData[entry.artId];
  if (!art) return;
  ensureZone(entry.zoneId);
  const mesh = entry.mesh;
  scene.updateMatrixWorld(true);
  const wp = new THREE.Vector3();
  mesh.getWorldPosition(wp);
  const normal = new THREE.Vector3(0, 0, 1);
  if (!entry.sculpture) {
    const q = new THREE.Quaternion();
    mesh.getWorldQuaternion(q);
    normal.applyQuaternion(q);
  } else {
    // 조각: 현재 위치에서 조각을 바라보는 방향의 반대로 선다
    normal.set(player.pos.x - wp.x, 0, player.pos.z - wp.z).normalize();
  }
  let vx = 0, vz = 0, ok = false;
  for (const dist of [2.8, 3.6, 4.6, 2.0, 5.6]) {
    const cx = wp.x + normal.x * dist, cz = wp.z + normal.z * dist;
    if (player.isWalkable(cx, cz) && !player.obstacles.some((o) => (cx - o.x) ** 2 + (cz - o.z) ** 2 < o.r * o.r)) {
      vx = cx; vz = cz; ok = true; break;
    }
  }
  if (!ok) { vx = player.pos.x; vz = player.pos.z; }

  const distNow = Math.hypot(player.pos.x - wp.x, player.pos.z - wp.z);
  const openIt = () => {
    player.faceTo(wp.x, wp.z);
    player.pitch = -0.02;
    ui.showDocent(art, deps.zones[entry.zoneId] ? deps.zones[entry.zoneId].name : '');
  };
  if (distNow < 3.4 && player.zoneId() === entry.zoneId) {
    openIt();
    return;
  }
  const route = routeFromTo(player.pos.x, player.pos.z, vx, vz, zoneAt(vx, vz));
  route.push([vx, vz]);
  player.walkTo(route, { speed: 6.2, onArrive: openIt });
  ui.toast(`${art.title} · 그 앞으로 이동`);
}

function goToArt(zoneId, artId) {
  const art = artData[artId];
  const entry = deps.interactiveArt.find((e) => e.artId === artId);
  if (!entry) { if (art) ui.showDocent(art, zoneId); return; }
  ui.close();
  ensureZone(entry.zoneId);
  approachArt(entry);
}

/* ── 입력 ─────────────────────────────────────────────── */
const input = { forward: false, back: false, left: false, right: false, run: false };

function wireInput(pickables) {
  const ray = new THREE.Raycaster();
  const keys = {};
  window.addEventListener('keydown', (e) => {
    keys[e.code] = true;
    if (['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Space'].includes(e.code)) e.preventDefault();
    sync();
  });
  window.addEventListener('keyup', (e) => { keys[e.code] = false; sync(); });
  function sync() {
    input.forward = !!(keys.KeyW || keys.ArrowUp);
    input.back = !!(keys.KeyS || keys.ArrowDown);
    input.left = !!(keys.KeyA || keys.ArrowLeft);
    input.right = !!(keys.KeyD || keys.ArrowRight);
    input.run = !!(keys.ShiftLeft || keys.ShiftRight);
  }

  let dragging = false, moved = 0, lastX = 0, lastY = 0, downT = 0;
  canvas.addEventListener('pointerdown', (e) => {
    if (e.button === 2) return;
    dragging = true; moved = 0; lastX = e.clientX; lastY = e.clientY; downT = performance.now();
    canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener('pointermove', (e) => {
    if (!dragging) return;
    const dx = e.clientX - lastX, dy = e.clientY - lastY;
    lastX = e.clientX; lastY = e.clientY;
    moved += Math.abs(dx) + Math.abs(dy);
    if (moved > 3) player.look(dx * (IS_TOUCH ? 0.0042 : 0.0028), dy * (IS_TOUCH ? 0.0034 : 0.0024));
  });
  canvas.addEventListener('pointerup', (e) => {
    const wasDrag = moved > 9 || performance.now() - downT > 800;
    dragging = false;
    if (wasDrag) return;
    tap(e.clientX, e.clientY);
  });

  function tap(px, py) {
    const ndc = new THREE.Vector2((px / window.innerWidth) * 2 - 1, -(py / window.innerHeight) * 2 + 1);
    ray.setFromCamera(ndc, camera);
    const hits = ray.intersectObjects(pickables, false);
    if (!hits.length) return;
    const pick = hits[0].object.userData.pick;
    if (!pick) return;
    if (pick.kind === 'art') approachArt(pick.entry);
    else if (pick.kind === 'seat') sitDown(pick.seat);
    else if (pick.kind === 'kiosk') ui.showCourses();
    else if (pick.kind === 'portal') {
      const gardenSlot = layout.slots.find((s) => s.id === 'garden');
      ui.showPortal(gardenSlot.room.portal, deps.zones.garden ? deps.zones.garden.name : '정원');
    }
  }

  // 조이스틱
  const joy = document.getElementById('joystick');
  const knob = joy.querySelector('.stick-knob');
  let joyId = null;
  const joyInput = { x: 0, y: 0 };
  joy.addEventListener('pointerdown', (e) => {
    joyId = e.pointerId;
    joy.setPointerCapture(e.pointerId);
    joyMove(e);
  });
  joy.addEventListener('pointermove', (e) => { if (joyId === e.pointerId) joyMove(e); });
  const joyEnd = (e) => {
    if (joyId !== e.pointerId) return;
    joyId = null; joyInput.x = 0; joyInput.y = 0;
    knob.style.transform = 'translate(0,0)';
    syncJoy();
  };
  joy.addEventListener('pointerup', joyEnd);
  joy.addEventListener('pointercancel', joyEnd);
  function joyMove(e) {
    const r = joy.getBoundingClientRect();
    let dx = e.clientX - (r.left + r.width / 2);
    let dy = e.clientY - (r.top + r.height / 2);
    const max = r.width / 2 - 12;
    const len = Math.hypot(dx, dy);
    if (len > max) { dx = dx / len * max; dy = dy / len * max; }
    knob.style.transform = `translate(${dx}px, ${dy}px)`;
    joyInput.x = dx / max; joyInput.y = dy / max;
    syncJoy();
  }
  function syncJoy() {
    const dead = 0.16;
    input.left = joyInput.x < -dead;
    input.right = joyInput.x > dead;
    input.forward = joyInput.y < -dead;
    input.back = joyInput.y > dead;
    input.run = Math.hypot(joyInput.x, joyInput.y) > 0.92;
  }
}

function sitDown(seat) {
  ensureZone(seat.zoneId);
  doSit(seat);
}

function doSit(seat) {
  player.sit(seat);
  const z = deps.zones[seat.zoneId];
  ui.showSitCard(`${seat.label} · ${z ? z.name : ''}`, seat.view || '');
  ui.close();
}

function wireButtons() {
  document.getElementById('btn-course').addEventListener('click', () => ui.showCourses());
  document.getElementById('btn-help').addEventListener('click', () => ui.showHelp());
  document.getElementById('btn-garden').addEventListener('click', () => goToZone('garden', true));
  document.getElementById('btn-stand').addEventListener('click', () => {
    player.standUp();
    ui.hideSitCard();
  });
}

function onResize() {
  renderer.setSize(window.innerWidth, window.innerHeight);
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
}

/* ── 루프 ─────────────────────────────────────────────── */
let last = performance.now();
let hudTimer = 0;
let currentZoneShown = 'rotunda';

function animate() {
  requestAnimationFrame(animate);
  const now = performance.now();
  const dt = Math.min(0.05, (now - last) / 1000);
  last = now;

  player.update(dt, input);

  // 조명 리깅: 거리에 따라 세기를 줄인다 (셰이더 재컴파일을 피하려 항상 켜 둔다)
  for (const l of deps.lights) {
    const z = deps.zones[l.zoneId];
    if (!z) continue;
    const d = Math.hypot(z.worldCenter[0] - player.pos.x, z.worldCenter[1] - player.pos.z);
    const f = Math.max(0, Math.min(1, 1.5 - d / (z.radius * 2.1)));
    l.light.intensity = l.base * f;
  }

  // 존 진입 감지 + 지연 로딩
  if (now - lastZoneCheck > 300) {
    lastZoneCheck = now;
    const zid = player.zoneId();
    if (zid && zid !== currentZoneShown) {
      currentZoneShown = zid;
      enterZone(zid);
    }
    if (zid) ensureZone(zid);
    // 인접 존(문 너머)도 미리 준비
    for (const z of Object.values(deps.zones)) {
      const d = Math.hypot(z.worldCenter[0] - player.pos.x, z.worldCenter[1] - player.pos.z);
      if (d < z.radius + 7) ensureZone(z.id);
    }
  }

  minimap.draw(player);
  renderer.render(scene, camera);
  if (now - hudTimer > 90) { hudTimer = now; }
}
